# backend_app/routers/replan.py
import re

from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional, List
from datetime import datetime
import uuid
import copy
from contextvars import ContextVar
from typing import Dict

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_mistralai import ChatMistralAI
from langchain_core.tools import tool

from backend_app.agents.nodes.replanning.coordinator_agent import CoordinatorAgent
from backend_app.agents.nodes.replanning.dayassignment_agent import DayAssignmentAgent
from backend_app.agents.nodes.replanning.route_optimizer_agent import RouteOptimizerAgent
from backend_app.core.replanning_chat_prompt import build_prompt

router = APIRouter()

current_session_id: ContextVar[str] = ContextVar("current_session_id", default=None)
# In-memory sessions (replace with Redis/DB later)
sessions: Dict[str, Dict] = {}  # session_id → {"messages": list, "trip_state": dict}

# LLM setup
llm = ChatMistralAI(model="mistral-large-latest", temperature=0.3)  # ← increased retries and concurrency limit

system_prompt = ChatPromptTemplate.from_messages([
    MessagesPlaceholder("messages"),
])

# ── STATE DEFAULTS ─────────────────────────────────────────────────────────────
DEFAULT_STATE = {
    "trip_id": "trip_" + str(uuid.uuid4()),
    "current_day": 1,
    "current_time": "09:00",
    "current_location": {"name": "Manali", "lat": 32.2432, "lon": 77.1892},
    "remaining_pois": [],
    "visited_pois": [],
    "dropped_pois": [],
    "event_type": None,
    "severity": None,
    "action": None,
    "new_itinerary": None,
    "changes": {},
    "event_data": {},  # ← important: default empty dict
    "time_left_today": 8.0,
    "user_preferences": {},
    "loop_count": 0,
    "needs_user_input": False,
}

# ── TOOLS (simplified for clarity – keep your real implementations) ───────────
@tool
def suggest_alternative_pois(
    poi_to_replace: str,
    reason: str,
    location_lat: float,
    location_lon: float,
    max_distance_km: float = 40.0,
    preferred_category: Optional[str] = None,
    indoor_only: bool = False
) -> Dict:
    """
    Suggest 3-5 alternative POIs when the current one cannot be visited.
    Useful for weather issues, user skip requests, or severe traffic.

    Returns a list of alternatives with name, category, duration, rating, approx distance.
    """
    # For demo: very simple hardcoded alternatives based on current demo POIs
    # In real app → call vector search, Google Places API, or your POI database

    current_poi_name = poi_to_replace.lower()
    alternatives = []

    state = get_current_state()
    remaining_pois = state.get('remaining_pois', [])
    
    outdoor_keywords = ['waterfall', 'trek', 'park', 'beach', 'hiking', 'outdoor', 'garden', 'view']
    
    def is_outdoor(name, category):
        name = name.lower()
        category = category.lower()
        for keyword in outdoor_keywords:
            if keyword in name or keyword in category:
                return True
        return False

    for poi in remaining_pois:
        poi_name = poi.get('poi_name', '')
        if poi_name.lower() == current_poi_name:
            continue
            
        category = poi.get('category', '')
        is_in = not is_outdoor(poi_name, category)
        
        if indoor_only and not is_in:
            continue
            
        if preferred_category and preferred_category.lower() not in category.lower():
            continue
            
        alternatives.append({
            "poi_name": poi_name,
            "category": category,
            "duration": poi.get('duration', 2.0),
            "rating": poi.get('rating', 4.0),
            "indoor": is_in,
            "day": poi.get('day'),
            "is_new": False
        })
        
    try:
        from backend_app.core.config import settings
        import requests
        GOOGLE_PLACES_URL = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
        
        results = []
        # Only fetch if we have valid coordinates
        if location_lat and location_lon:
            ptype = preferred_category if preferred_category else "tourist_attraction"
            keyword_q = "indoor" if indoor_only else "attraction"
            params = {
                "key": settings.GOOGLE_API_KEY,
                "location": f"{location_lat},{location_lon}",
                "radius": int(max_distance_km * 1000),
                "type": ptype,
                "keyword": keyword_q
            }
            res = requests.get(GOOGLE_PLACES_URL, params=params).json()
            results = res.get("results", [])
            
    except Exception as e:
        print(f"Error fetching real alternatives from Google API: {e}")
        results = []
        
    if not results:
        print("Google API returned no results. Using mock new indoor alternatives.")
        results = [
            {
                "name": "Salar Jung Museum",
                "types": ["museum", "indoor"],
                "rating": 4.6,
                "geometry": {"location": {"lat": 17.3714, "lng": 78.4804}}
            },
            {
                "name": "Inorbit Mall Cyberabad",
                "types": ["shopping_mall", "indoor"],
                "rating": 4.5,
                "geometry": {"location": {"lat": 17.4337, "lng": 78.3868}}
            },
            {
                "name": "Birla Science Museum",
                "types": ["museum", "indoor"],
                "rating": 4.4,
                "geometry": {"location": {"lat": 17.4062, "lng": 78.4691}}
            }
        ]
        
    for r in results[:4]:
        alternatives.append({
            "poi_name": r.get("name"),
            "category": "/".join(r.get("types", [])[:2]),
            "duration": 2.0,
            "rating": r.get("rating", 4.0),
            "indoor": indoor_only,
            "day": None, # indicates a NEW POI
            "is_new": True,
            "lat": r["geometry"]["location"]["lat"],
            "lon": r["geometry"]["location"]["lng"]
        })

    alternatives = sorted(alternatives, key=lambda x: x["rating"], reverse=True)

    return {
        "original_poi": poi_to_replace,
        "reason": reason,
        "suggested_alternatives": alternatives[:5],
        "count": len(alternatives)
    }

@tool
def check_weather(latitude: float, longitude: float) -> Dict:
    """Check current weather at a location."""
    # Your existing check_weather function (from document)
    # For demo, simulate or use real API call
    return {
        "condition": "rain",
        "temperature": 12.0,
        "is_outdoor_friendly": False,
        "description": "light rain"
    }  # Replace with real call


@tool
def check_traffic(origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float) -> Dict:
    """Check real-time traffic between two points."""
    # Your existing check_traffic (simulate)
    return {
        "distance_km": 15.0,
        "normal_duration_minutes": 30,
        "traffic_duration_minutes": 50,
        "traffic_condition": "heavy",
        "delay_minutes": 20
    }  # Replace with real


@tool
def run_coordinator(event_type: str, event_data: Optional[Dict] = None) -> Dict:
    """
    Run the CoordinatorAgent to analyze an event and propose how to replan.
    Returns the key decisions (severity, action, reason, changes).
    """

    state = get_current_state()
    state["event_type"] = event_type
    if event_data:
        state["event_data"] = event_data

    # Create and run your real coordinator
    coordinator = CoordinatorAgent()
    updated_state = coordinator.coordinate(state)
    update_current_state(updated_state)
    # Return only the most useful parts for the LLM
    return {
        "severity": updated_state.get("severity", "MINOR"),
        "proposed_action": updated_state.get("action", "no_change"),
        "reason": updated_state.get("reason", ""),
        "changes": updated_state.get("changes", {}),
        "time_left_today": updated_state.get("time_left_today"),
        "affected_pois": [p.get("poi_name") for p in updated_state.get("dropped_pois", [])],
        "weather_result": updated_state.get("weather_check_result"),
        "traffic_result": updated_state.get("traffic_check_result")
    }


@tool
def run_day_assignment(proposed_action: str, target_poi_name: Optional[str] = None) -> Dict:
    """
    Run the DayAssignmentAgent to re-assign POIs to different days.
    Expects the action proposed by the coordinator. Optionally provide a target_poi_name if the user wants to pull a specific alternative POI.
    """

    state = get_current_state()
    state["action"] = proposed_action
    if target_poi_name:
        state["target_poi_name"] = target_poi_name

    # Run your real day assignment agent
    day_agent = DayAssignmentAgent()
    updated_state = day_agent.assign(state)
    update_current_state(updated_state)
    # Summarize result for the LLM
    pois_by_day = {}
    for poi in updated_state.get("remaining_pois", []):
        day = poi.get("day", 1)
        pois_by_day.setdefault(day, []).append(poi["poi_name"])

    return {
        "pois_by_day": pois_by_day,
        "changes_made": updated_state.get("changes", {}),
        "dropped_pois": [p["poi_name"] for p in updated_state.get("dropped_pois", [])],
        "time_left_today": updated_state.get("time_left_today")
    }


@tool
def run_route_optimizer() -> Dict:
    """
    Run the RouteOptimizerAgent to create the final timed schedule.
    Returns the optimized itinerary.
    """

    state = get_current_state()

    # Run your real route optimizer
    optimizer = RouteOptimizerAgent()
    updated_state = optimizer.optimize(state)
    update_current_state(updated_state)
    return {
        "optimized_itinerary": updated_state.get("new_itinerary"),
        "total_days": updated_state.get("total_days"),
        "summary": updated_state.get("summary", {}),
        "warnings": updated_state.get("warnings", [])  # if your agent produces any
    }

@tool
def ask_user(question: str, choices: Optional[List[str]] = None, allow_free_text: bool = True) -> str:
    """This tool is called when user input is needed. It will trigger an interrupt."""
    # Not actually executed; interrupt happens before call
    return "Waiting for user input"

tools = [
    check_weather,
    check_traffic,
    run_coordinator,
    run_day_assignment,
    run_route_optimizer,
    ask_user,
    suggest_alternative_pois
]

tool_map = {t.name: t for t in tools}
llm_with_tools = llm.bind_tools(tools)
# ── HELPERS ─────────────────────────────────────────────────────────────────────
# def get_current_state(session_id: str) -> Dict:
#     return sessions.get(session_id, {}).get("trip_state", copy.deepcopy(DEFAULT_STATE))

# def update_current_state(session_id: str, updates: Dict):
#     if session_id not in sessions:
#         sessions[session_id] = {"messages": [], "trip_state": copy.deepcopy(DEFAULT_STATE)}
#     sessions[session_id]["trip_state"].update(updates)

def get_current_state() -> Dict:
    session_id = current_session_id.get()
    if session_id is None:
        raise RuntimeError("No session_id set in context")
    return sessions.get(session_id, {}).get("trip_state", copy.deepcopy(DEFAULT_STATE))


def update_current_state(updates: Dict):
    session_id = current_session_id.get()
    if session_id is None:
        raise RuntimeError("No session_id set in context")
    
    if session_id not in sessions:
        sessions[session_id] = {
            "messages": [],
            "trip_state": copy.deepcopy(DEFAULT_STATE)
        }
    sessions[session_id]["trip_state"].update(updates)

# ── ENDPOINT ────────────────────────────────────────────────────────────────────
class ReplanRequest(BaseModel):
    content: Optional[str] = None
    user_response: Optional[str] = None
    session_id: Optional[str] = None
    initial_state: Optional[Dict] = None

class InterruptInfo(BaseModel):
    waiting: bool = True
    question: str
    choices: Optional[List[str]] = None
    allow_free_text: bool = True

class ReplanResponse(BaseModel):
    session_id: str
    messages: List[Dict[str, Any]]
    interrupt: Optional[InterruptInfo] = None
    new_itinerary: Optional[Dict] = None
    event_type: Optional[str] = None
    severity: Optional[str] = None
    action: Optional[str] = None
    changes: Optional[Dict] = None
    timestamp: str
    error: Optional[str] = None

@router.post("/chat", response_model=ReplanResponse)
async def replan_chat(req: ReplanRequest = Body(...)):
    session_id = req.session_id or str(uuid.uuid4())
    token = current_session_id.set(session_id)
    # print("request to chat",req)
    # Initialize session if new
    if session_id not in sessions:
        initial_state = req.initial_state or copy.deepcopy(DEFAULT_STATE)
        # print("initial state", initial_state)
        system_content = build_prompt(initial_state)
        sessions[session_id] = {
            "messages": [SystemMessage(content=system_content)],
            "trip_state": initial_state
        }

    session = sessions[session_id]
    messages = session["messages"]
    trip_state = session["trip_state"]

    # ── Handle resume from user answer ──────────────────────────────────────
    if req.user_response is not None:
        last_msg = messages[-1]
        if isinstance(last_msg, AIMessage) and last_msg.tool_calls:
            for tc in last_msg.tool_calls:
                if tc["name"] == "ask_user":
                    tool_msg = ToolMessage(
                        content=req.user_response,
                        tool_call_id=tc["id"],
                        name="ask_user"
                    )
                    messages.append(tool_msg)
                    break

    # ── Add new user message if present ─────────────────────────────────────
    if req.content:
        messages.append(HumanMessage(content=req.content))

    # ── Agent loop with interrupt handling ──────────────────────────────────
    max_iterations = 25
    iteration = 0

    while iteration < max_iterations:
        iteration += 1

        # Invoke LLM with exponential backoff for rate limits
        import time
        max_invoke_retries = 6
        for attempt in range(max_invoke_retries):
            try:
                chain = system_prompt | llm_with_tools
                ai_msg: AIMessage = chain.invoke({"messages": messages})
                break
            except Exception as e:
                is_rate_limit = "429" in str(e) or "rate limit" in str(e).lower()
                if is_rate_limit and attempt < max_invoke_retries - 1:
                    sleep_time = 2 ** attempt
                    print(f"⚠️ Mistral rate limit hit. Retrying in {sleep_time}s... (Attempt {attempt+1})")
                    time.sleep(sleep_time)
                else:
                    raise e

        # Manual fallback for Mistral raw tool output if Langchain parsing fails
        if not ai_msg.tool_calls and ai_msg.content and "<function=" in ai_msg.content:
            import json
            parsed_tools = []
            pattern = re.compile(r"<function=\s*([^>]+)>\s*<parameters>\s*(.*?)\s*</parameters>\s*</function>", re.DOTALL)
            for match in pattern.finditer(ai_msg.content):
                fn_name = match.group(1).strip()
                params_str = match.group(2).strip()
                try:
                    args = json.loads(params_str)
                    parsed_tools.append({
                        "name": fn_name,
                        "args": args,
                        "id": "call_" + str(uuid.uuid4())[:8]
                    })
                except json.JSONDecodeError:
                    pass
            if parsed_tools:
                ai_msg.tool_calls = parsed_tools

        messages.append(ai_msg)

        if not ai_msg.tool_calls:
            break  # LLM finished without tools

        interrupted = False

        for tool_call in ai_msg.tool_calls:
            tool_name = tool_call["name"]
            args = tool_call["args"]

            if tool_name == "ask_user":
                # INTERRUPT – do NOT call tool
                interrupt = InterruptInfo(
                    question=args.get("question", "Please provide input"),
                    choices=args.get("choices"),
                    allow_free_text=args.get("allow_free_text", True)
                )
                interrupted = True
                break

            # Execute normal tool
            try:
                tool_func = tool_map[tool_name]
                result = tool_func.invoke(args)
                messages.append(ToolMessage(
                    content=str(result),
                    tool_call_id=tool_call["id"],
                    name=tool_name
                ))
            except Exception as e:
                messages.append(ToolMessage(
                    content=f"Error: {str(e)}",
                    tool_call_id=tool_call["id"],
                    name=tool_name
                ))

        if interrupted:
            # Save & return interrupt state
            session["messages"] = messages
            session["trip_state"] = trip_state
            return ReplanResponse(
                session_id=session_id,
                messages=[msg_to_dict(m) for m in get_visible_messages(messages)],  # ← skip last AI msg with tool calls
                interrupt=interrupt,
                timestamp=datetime.utcnow().isoformat(),
            )

    # ── Final response after loop ───────────────────────────────────────────
    updated_state = get_current_state()
    timestamp = datetime.utcnow().isoformat()

    # ── If the final AI reply is blank, ask the LLM to summarise what it did ─
    visible = get_visible_messages(messages)
    needs_summary = True
    if visible:
        last_msg = visible[-1]
        if isinstance(last_msg, AIMessage) and clean_llm_output(last_msg.content or ""):
            needs_summary = False  # LLM already gave a proper reply

    if needs_summary:
        messages.append(
            HumanMessage(
                content=(
                    "In 2-3 friendly sentences, summarise what you just did to update "
                    "the itinerary and why. Do not call any tools. "
                    "Speak directly to the traveller."
                )
            )
        )
        for attempt in range(4):
            try:
                summary_msg: AIMessage = (system_prompt | llm).invoke({"messages": messages})
                break
            except Exception as e:
                if ("429" in str(e) or "rate limit" in str(e).lower()) and attempt < 3:
                    import time
                    time.sleep(2 ** attempt)
                else:
                    summary_msg = AIMessage(
                        content="Your itinerary has been updated successfully."
                    )
                    break
        messages.append(summary_msg)

    session["messages"] = messages
    session["trip_state"] = updated_state

    return ReplanResponse(
        session_id=session_id,
        messages=[msg_to_dict(m) for m in get_visible_messages(messages)],
        new_itinerary=updated_state.get("new_itinerary"),
        event_type=updated_state.get("event_type"),
        severity=updated_state.get("severity"),
        action=updated_state.get("action"),
        changes=updated_state.get("changes"),
        timestamp=timestamp,
    )




def get_visible_messages(messages):
    """Only return messages the user should actually see in chat."""
    visible = []
    for m in messages:
        if isinstance(m, HumanMessage):
            visible.append(m)
        elif isinstance(m, AIMessage):
            if not m.tool_calls:  # Only the FINAL assistant message (no pending tools)
                visible.append(m)
        # ToolMessage and intermediate tool-calling AIMessages are hidden
    return visible

def msg_to_dict(msg):
    if isinstance(msg, HumanMessage):
        return {"role": "user", "content": msg.content}
    elif isinstance(msg, AIMessage):
        content = clean_llm_output(msg.content)
        return {"role": "assistant", "content": content}    
    elif isinstance(msg, ToolMessage):
        return {"role": "tool", "content": msg.content, "tool": msg.name}
    return {"role": "system", "content": str(msg)}

def clean_llm_output(text: str) -> str:
    # Remove <thinking>...</thinking>
    text = re.sub(r"<thinking>.*?</thinking>", "", text, flags=re.DOTALL)
    # Remove Mistral raw tool call XML blocks
    text = re.sub(r"<function=\s*[^>]+>.*?</function>", "", text, flags=re.DOTALL)
    # Also remove any stray <tool_call> blocks just in case
    text = re.sub(r"<tool_call>.*?</tool_call>", "", text, flags=re.DOTALL)
    # Remove any leaked python-style tool calls (e.g. run_coordinator(...))
    text = re.sub(r"(run_coordinator|run_day_assignment|run_route_optimizer|ask_user|suggest_alternative_pois)\s*\([\s\S]*?\)", "", text)
    return text.strip()

# ── LOCATION SYNC ENDPOINT ──────────────────────────────────────────────────────
class LocationRequest(BaseModel):
    session_id: str
    lat: float
    lng: float
    timestamp: Optional[int] = None

@router.post("/update_location")
async def update_location(req: LocationRequest = Body(...)):
    """Receives live GPS updates from the React Native app."""
    session_id = req.session_id
    token = current_session_id.set(session_id)
    
    # Initialize session if new (though it should exist)
    if session_id not in sessions:
        sessions[session_id] = {
            "messages": [],
            "trip_state": copy.deepcopy(DEFAULT_STATE)
        }
        
    state = get_current_state()
    state["user_current_location"] = {
        "lat": req.lat,
        "lng": req.lng,
        "timestamp": req.timestamp
    }
    update_current_state(state)
    
    # In a full production app, you might trigger your monitoring agents here 
    # if you want them to run synchronously on every location ping.
    # For demo stability, we just update the state so that when `replan_chat` 
    # or `simulateEventDetection` triggers, it uses the exact live location.
    
    return {"status": "success", "lat": req.lat, "lng": req.lng}
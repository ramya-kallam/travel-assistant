# backend_app/routers/replan.py
from fastapi import APIRouter, HTTPException, Body
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage, SystemMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_mistralai import ChatMistralAI
from langchain_core.tools import tool
import uuid
import copy
from backend_app.agents.nodes.replanning.coordinator_agent import CoordinatorAgent
from backend_app.agents.nodes.replanning.dayassignment_agent import DayAssignmentAgent
from backend_app.agents.nodes.replanning.route_optimizer_agent import RouteOptimizerAgent
from typing import TypedDict, List, Dict, Annotated, Optional, Literal
from datetime import datetime


current_trip_state = {}
class ReplanningState(TypedDict):
    messages: Annotated[List[Dict], "add_messages"]  # Chat history
    trip_id: str
    current_day: int
    current_time: str
    current_location: Dict[str, float]  # e.g. {"lat": 32.2432, "lon": 77.1892, "name": "Manali"}
    remaining_pois: List[Dict]
    visited_pois: List[Dict]
    dropped_pois: List[Dict]
    weather: Optional[Dict]
    traffic: Optional[Dict]
    event_type: str
    severity: str
    action: str
    new_itinerary: Optional[Dict]
    changes: Optional[Dict]
    weather_check_result: Optional[Dict]
    traffic_check_result: Optional[Dict]
    event_data: Optional[Dict]
    reason: Optional[str]
    time_left_today: float
    user_preferences: Dict[str, str]  # e.g. {"rain": "ask before skipping outdoor"}
    loop_count: int  # Prevent infinite loops
    needs_user_input: bool

def get_current_state() -> ReplanningState:
    return current_trip_state.copy()

def update_current_state(updates: Dict):
    current_trip_state.update(updates)


def _get_trip_summary(state: ReplanningState) -> str:
    return f"Trip ID: {state['trip_id']}, Current Day: {state['current_day']}, Current Time: {state['current_time']}, Location: {state['current_location']['name']}"

def _get_pois_summary(state: ReplanningState) -> str:
    remaining_names = [p['poi_name'] for p in state['remaining_pois']]
    return f"Remaining POIs: {', '.join(remaining_names)}"

@tool
def ask_user(question: str, choices: Optional[List[str]] = None, allow_free_text: bool = True) -> str:
    """This tool is called when user input is needed. It will trigger an interrupt."""
    # Not actually executed; interrupt happens before call
    return "Waiting for user input"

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

    # Very naive demo logic — improve this heavily later
    demo_alternatives = [
        {
            "poi_name": "Manali Mall Road",
            "category": "market / street",
            "duration": 2.0,
            "rating": 4.4,
            "indoor": False,
            "approx_distance_km": 1.5,
            "lat": 32.2390,
            "lon": 77.1885
        },
        {
            "poi_name": "Tibetan Monastery (Gadhan Thekchhokling)",
            "category": "religious / cultural",
            "duration": 1.5,
            "rating": 4.5,
            "indoor": True,
            "approx_distance_km": 2.8,
            "lat": 32.2650,
            "lon": 77.1850
        },
        {
            "poi_name": "Manali Club House",
            "category": "viewpoint / leisure",
            "duration": 2.0,
            "rating": 4.3,
            "indoor": False,
            "approx_distance_km": 3.2,
            "lat": 32.2550,
            "lon": 77.1800
        },
        {
            "poi_name": "Himalayan Nyinmapa Buddhist Monastery",
            "category": "monastery / cultural",
            "duration": 1.8,
            "rating": 4.6,
            "indoor": True,
            "approx_distance_km": 4.0,
            "lat": 32.2700,
            "lon": 77.1750
        },
        {
            "poi_name": "Manu Temple",
            "category": "temple / historical",
            "duration": 1.5,
            "rating": 4.2,
            "indoor": False,
            "approx_distance_km": 1.8,
            "lat": 32.2420,
            "lon": 77.1900
        }
    ]

    # Filter based on request
    for alt in demo_alternatives:
        if indoor_only and not alt["indoor"]:
            continue
        if preferred_category and preferred_category.lower() not in alt["category"].lower():
            continue
        if alt["approx_distance_km"] > max_distance_km:
            continue
        # Avoid suggesting the same POI
        if alt["poi_name"].lower() == current_poi_name:
            continue
        alternatives.append(alt)

    # Sort by rating descending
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
def run_day_assignment(proposed_action: str) -> Dict:
    """
    Run the DayAssignmentAgent to re-assign POIs to different days.
    Expects the action proposed by the coordinator.
    """

    state = get_current_state()
    state["action"] = proposed_action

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

router = APIRouter(prefix="/api/replan", tags=["replanning"])

# In-memory storage per conversation (replace with Redis/DB in production)
sessions: Dict[str, Dict] = {}  # session_id → {"messages": list, "trip_state": dict}

llm = ChatMistralAI(model="mistral-large-latest", temperature=0.3)
llm_with_tools = llm.bind_tools([
    suggest_alternative_pois,
    check_weather,
    check_traffic,
    run_coordinator,
    run_day_assignment,
    run_route_optimizer,
    ask_user,
])

system_prompt_template = ChatPromptTemplate.from_messages([
    MessagesPlaceholder("messages"),
])

class ReplanRequest(BaseModel):
    message: Optional[str] = None                     # new user message
    user_answer: Optional[str] = None                 # answer when paused
    session_id: Optional[str] = None                  # if continuing existing session
    initial_trip_state: Optional[Dict] = None         # only for first call

class InterruptInfo(BaseModel):
    waiting: bool = True
    question: str
    choices: Optional[List[str]] = None
    allow_free_text: bool = True

class ReplanResponse(BaseModel):
    session_id: str
    messages: List[Dict[str, Any]]                    # serialized messages for UI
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
    # 1. Get or create session
    session_id = req.session_id or str(uuid.uuid4())
    if session_id not in sessions:
        trip_state = req.initial_trip_state or get_default_trip_state()  # your function
        system_content = build_system_prompt(trip_state)  # your function from notebook
        sessions[session_id] = {
            "messages": [SystemMessage(content=system_content)],
            "trip_state": trip_state
        }

    session = sessions[session_id]
    messages = session["messages"]
    trip_state = session["trip_state"]

    # 2. Handle resume (user answered previous question)
    if req.user_answer is not None:
        # Find last AI message with ask_user tool call
        last_ai = next((m for m in reversed(messages) if isinstance(m, AIMessage)), None)
        if last_ai and last_ai.tool_calls:
            for tc in last_ai.tool_calls:
                if tc["name"] == "ask_user":
                    tool_msg = ToolMessage(
                        content=req.user_answer,
                        tool_call_id=tc["id"],
                        name="ask_user"
                    )
                    messages.append(tool_msg)
                    break

    # 3. Add new user message if provided
    if req.message:
        messages.append(HumanMessage(content=req.message))

    # 4. Agent loop with interrupt on ask_user
    max_iterations = 25
    iteration = 0

    while iteration < max_iterations:
        iteration += 1

        # Call LLM
        chain = system_prompt_template | llm_with_tools
        ai_response: AIMessage = chain.invoke({"messages": messages})

        messages.append(ai_response)

        if not ai_response.tool_calls:
            # Normal end — no more tools needed
            break

        interrupted = False

        for tool_call in ai_response.tool_calls:
            tool_name = tool_call["name"]
            args = tool_call["args"]

            if tool_name == "ask_user":
                # INTERRUPT HERE — do NOT execute the tool
                interrupt = InterruptInfo(
                    question=args.get("question", "Please provide input"),
                    choices=args.get("choices"),
                    allow_free_text=args.get("allow_free_text", True)
                )
                interrupted = True
                break  # stop processing further tools

            # Execute normal tools
            try:
                tool_func = globals()[tool_name] if tool_name in globals() else None
                if not tool_func:
                    tool_func = next(t for t in [suggest_alternative_pois, ...] if t.name == tool_name)

                result = tool_func.invoke(args)

                messages.append(ToolMessage(
                    content=str(result),
                    tool_call_id=tool_call["id"],
                    name=tool_name
                ))
            except Exception as e:
                messages.append(ToolMessage(
                    content=f"Tool error: {str(e)}",
                    tool_call_id=tool_call["id"],
                    name=tool_name
                ))

        if interrupted:
            # Save current state and return interrupt
            session["messages"] = messages
            session["trip_state"] = trip_state  # in case tools updated it
            return ReplanResponse(
                session_id=session_id,
                messages=[msg_to_dict(m) for m in messages],
                interrupt=interrupt,
                timestamp=datetime.utcnow().isoformat(),
            )

    # 5. Final response after loop ends
    final_trip_state = trip_state  # or extract from last tool result if needed

    session["messages"] = messages
    session["trip_state"] = final_trip_state

    return ReplanResponse(
        session_id=session_id,
        messages=[msg_to_dict(m) for m in messages],
        new_itinerary=final_trip_state.get("new_itinerary"),
        event_type=final_trip_state.get("event_type"),
        severity=final_trip_state.get("severity"),
        action=final_trip_state.get("action"),
        changes=final_trip_state.get("changes"),
        timestamp=datetime.utcnow().isoformat(),
    )


def msg_to_dict(msg):
    if isinstance(msg, HumanMessage):
        return {"role": "user", "content": msg.content}
    elif isinstance(msg, AIMessage):
        return {"role": "assistant", "content": msg.content, "tool_calls": msg.tool_calls}
    elif isinstance(msg, ToolMessage):
        return {"role": "tool", "content": msg.content, "tool": msg.name}
    return {"role": "system", "content": str(msg)}


def get_default_trip_state():
    # Return your default / demo state from the notebook
    return { ... }  # copy paste your current_trip_state dict


def build_system_prompt(state):
    # Your function that formats the long prompt with trip info
    return f"""You are an intelligent... (your full prompt)
Current trip summary: ...
Remaining POIs: ...
"""
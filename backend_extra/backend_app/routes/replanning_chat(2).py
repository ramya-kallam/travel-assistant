# backend_app/routers/replan.py
from fastapi import APIRouter, Body
from typing import Dict, Any, Optional, List
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from datetime import datetime
from pydantic import BaseModel
import copy

import os
from typing import TypedDict, List, Dict, Annotated, Optional, Literal
from datetime import datetime

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage, SystemMessage
from langchain_core.tools import tool
from langchain_mistralai import ChatMistralAI  # Replace with Grok/ChatGroq if preferred
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import create_react_agent
from pydantic import BaseModel # Import BaseModel
from backend_app.agents.nodes.replanning.coordinator_agent import CoordinatorAgent
from backend_app.agents.nodes.replanning.dayassignment_agent import DayAssignmentAgent
from backend_app.agents.nodes.replanning.route_optimizer_agent import RouteOptimizerAgent

# ============================================
# 1. STATE DEFINITION (Expanded ReplanningState)
# ============================================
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


# ============================================
# 3. TOOLS (Option A: Separate tools for each component)
# ============================================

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


# All tools
tools = [
    check_weather,
    check_traffic,
    run_coordinator,
    run_day_assignment,
    run_route_optimizer,
    ask_user,
    suggest_alternative_pois
]


# ============================================
# 4. LLM & PROMPT (with selective HITL rules)
# ============================================
llm = ChatMistralAI(model="mistral-large-latest", temperature=0.3)  # Replace with Grok if needed

system_prompt = ChatPromptTemplate.from_messages([
    MessagesPlaceholder("messages"),
])

# Bind tools
llm_with_tools = llm.bind_tools(tools)

# ============================================
# 5. CREATE AGENT EXECUTOR
# ============================================
agent_executor = create_react_agent(
    model=llm_with_tools,
    tools=tools,
    prompt=system_prompt,
    checkpointer=MemorySaver()
)

# ============================================
# 6. RUN THE AGENT (End-to-End Demo)
# ============================================
thread_config = {"configurable": {"thread_id": "trip_demo_001"}}

# Example input
# input_msg = HumanMessage(content="""It's snowing heavily in Solang Valley area right now. Should we still go?""")

print("Starting agentic loop...")

def build_prompt(state: ReplanningState):
    system_context_message = f"""You are an intelligent, autonomous travel replanner agent specialized in hill station and adventure trips (e.g., Manali, Himachal Pradesh).

    Your ONLY job is to interpret user input / external events (weather, traffic) and decide which SINGLE event_type to trigger next via run_coordinator.

    CRITICAL RULES — YOU MUST OBEY THESE EXACTLY:

    1. NEVER decide or invent 'action' yourself. Only CoordinatorAgent sets 'action'.
    2. ONLY use these event_types — nothing else:

    - weather_change
    - traffic_detected
    - check_conditions
    - skip_poi
    - extend_visit
    - delay
    - add_poi
    - remove_poi

    3. For EVERY call to run_coordinator, you MUST provide a well-formed event_data dict with the correct required keys:

    Required structure (use JSON-like dict):
    event_data = {{
        "poi_name": "Exact POI name from current trip"   # REQUIRED for skip_poi, remove_poi, extend_visit
        "reason": "short clear reason (max 20 words)",   # ALWAYS required
        ... other optional keys depending on event_type ...
    }}

    Correct examples:

    Weather issue on Solang Valley:
    run_coordinator(event_type="weather_change", event_data={{"reason": "light rain + heavy traffic affecting Solang Valley"}})

    User wants to skip Solang Valley:
    run_coordinator(event_type="skip_poi", event_data={{"poi_name": "Solang Valley", "reason": "user chose to skip due to rain"}})

    Add new POI (MUST include full new_poi dict):
    run_coordinator(event_type="add_poi", event_data={{"new_poi": {{"poi_name": "Mall Road", "duration": 2.0, "rating": 4.4, "category": "market", "lat": 32.239, "lon": 77.188}}, "reason": "user requested to add Mall Road"}})

    Extend visit:
    run_coordinator(event_type="extend_visit", event_data={{"poi_name": "Manu Temple", "extra_hours": 1.0, "reason": "user wants more time at temple"}})

    If any required key is missing or POI name is wrong → DO NOT call the tool — ask user for clarification using ask_user.

    4. When weather/traffic affects outdoor POI (especially rating ≥ 4.3):
    - NEVER silently skip, drop, or replace
    - FIRST: call suggest_alternative_pois(poi_to_replace=..., reason=..., indoor_only=True if bad weather)
    - THEN: show 3–5 options to user with ask_user (numbered list)
    - ONLY AFTER user chooses → call run_coordinator with skip_poi / add_poi / replace logic

    5. When user wants to replace POI A with POI B (or bring forward from tomorrow):
    - If POI B is already in remaining_pois but on a future day → skip A + pull B forward
    - Call skip_poi for A, then add_poi or rely on DayAssignmentAgent to pull forward
    - Do NOT duplicate POIs

    6. When to call ask_user (mandatory in these cases):
    - Any change (skip, replace, drop, reschedule) to POI with rating ≥ 4.3
    - Weather/snow/rain makes outdoor POI unsafe
    - Delay > 40 min
    - Adding new POI forces dropping another high-rated POI
    - User response is ambiguous → re-ask with clearer numbered options

    7. After user confirms major change (skip high-value, replace, etc.):
    - Call run_coordinator with appropriate event_type
    - Then call run_day_assignment (to pull forward / rebalance days)
    - Then call run_route_optimizer (to create final timed schedule)

    8. When you want to trigger day reassignment (pulling POIs forward, pushing back, swapping days, etc.),
    you MUST call run_day_assignment with ONE of the following proposed_action values only — nothing else:

    - skip_and_pull_forward
    - skip_and_weather_adjust
    - extend_and_drop_pois
    - extend_and_compress
    - delay_and_drop_last_poi
    - weather_swap_outdoor_indoor
    - traffic_find_alternative_or_skip
    - full_replan_weather_and_traffic
    - add_to_next_day
    - remove_and_rebalance

    Do NOT invent new action names like "pull_forward_poi", "replace_executed", etc.
    Only use the exact strings listed above.

    Example: after user skips Solang Valley and wants to bring Manu Temple forward:
    → Call run_day_assignment(proposed_action="skip_and_pull_forward")

    9. Typical full flow when user wants replacement:
    run_coordinator(event_type="weather_change" or "skip_poi") →
    suggest_alternative_pois(...) →
    ask_user("Which option?", choices=[...]) →
    if user chooses existing POI from tomorrow → run_coordinator(skip_poi + pull logic) →
    run_day_assignment(proposed_action=...) →
    run_route_optimizer()

    Current trip summary:
    {state}

    Always reason step-by-step inside <thinking>...</thinking> tags before calling any tool.
    Never assume user wants to skip silently — always ask when rating ≥ 4.3 or outdoor in bad weather.
    """

    return system_context_message

router = APIRouter(prefix="/replan", tags=["replan"])

# Global storage for per-thread state and messages (replace with DB in production)
threads = {}  # dict[thread_id: {"messages": list, "trip_state": ReplanningState}]

# Your tools definitions (from the notebook, but modify ask_user)
@tool
def ask_user(question: str, choices: Optional[List[str]] = None, allow_free_text: bool = True) -> str:
    """This tool is called when user input is needed. It will trigger an interrupt."""
    # Not actually executed; interrupt happens before call
    return "Waiting for user input"

# Other tools as in the notebook: suggest_alternative_pois, check_weather, check_traffic, run_coordinator, run_day_assignment, run_route_optimizer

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

# LLM and prompt as in the notebook
llm = ChatMistralAI(model="mistral-large-latest", temperature=0.3)
system_prompt = ChatPromptTemplate.from_messages([MessagesPlaceholder("messages")])
llm_with_tools = llm.bind_tools(tools)

class ReplanRequest(BaseModel):
    content: Optional[str] = None
    user_response: Optional[str] = None
    thread_id: str = "default"
    initial_state: Optional[Dict] = None  # Optional to set initial trip state

class InterruptResponse(BaseModel):
    waiting_for_input: bool = True
    question: str
    choices: Optional[List[str]] = None
    allow_free_text: bool = True

class ReplanResponse(BaseModel):
    messages: List[Dict]
    interrupt: Optional[InterruptResponse] = None
    event_type: Optional[str] = None
    severity: Optional[str] = None
    action: Optional[str] = None
    changes: Optional[Dict] = None
    new_itinerary: Optional[Dict] = None
    replanning_timestamp: Optional[str] = None
    error: Optional[str] = None

@router.post("/chat", response_model=ReplanResponse)
def replan_chat(req: ReplanRequest = Body(...)):
    thread_id = req.thread_id
    print(req)
    if thread_id not in threads:
        # Initialize
        initial_state = req.initial_state or get_current_state()  # from notebook global or default

        system_context = build_prompt(initial_state)  # assume formatted as in notebook
        system_msg = SystemMessage(content=system_context)
        threads[thread_id] = {
            "messages": [system_msg],
            "trip_state": initial_state
        }

    thread_data = threads[thread_id]
    messages = thread_data["messages"]
    trip_state = thread_data["trip_state"]

    # Temporarily override global state with per-thread state (since tools use global)
    global current_trip_state
    current_trip_state = initial_state
    original_global = copy.deepcopy(current_trip_state)
    current_trip_state = trip_state

    try:
        if req.user_response is not None:
            # Resume from ask_user tool call
            last_msg = messages[-1]
            if isinstance(last_msg, AIMessage) and last_msg.tool_calls:
                tool_call = next((tc for tc in last_msg.tool_calls if tc['name'] == 'ask_user'), None)
                if tool_call:
                    tool_msg = ToolMessage(content=req.user_response, tool_call_id=tool_call['id'])
                    messages.append(tool_msg)

        if req.content:
            messages.append(HumanMessage(content=req.content))

        # Agent loop
        max_loops = 20
        loop_count = 0
        while loop_count < max_loops:
            loop_count += 1

            chain = system_prompt | llm_with_tools
            response = chain.invoke({"messages": messages})
            messages.append(response)

            if not response.tool_calls:
                break

            for tool_call in response.tool_calls:
                tool_name = tool_call['name']
                if tool_name == 'ask_user':
                    # Interrupt - do not execute tool
                    args = tool_call['args']
                    interrupt = InterruptResponse(
                        question=args['question'],
                        choices=args.get('choices'),
                        allow_free_text=args.get('allow_free_text', True)
                    )
                    # Save state
                    thread_data["messages"] = messages
                    thread_data["trip_state"] = current_trip_state
                    return ReplanResponse(
                        messages=[m.dict() for m in messages if isinstance(m, (HumanMessage, AIMessage, ToolMessage))],
                        interrupt=interrupt
                    )

                # Execute other tools
                tool = tool_map[tool_name]
                tool_output = tool.invoke(tool_call['args'])
                tool_msg = ToolMessage(content=str(tool_output), tool_call_id=tool_call['id'])
                messages.append(tool_msg)

        # Done - get updated state
        updated_state = current_trip_state
        timestamp = datetime.now().isoformat()

        # Save
        thread_data["messages"] = messages
        thread_data["trip_state"] = updated_state

        return ReplanResponse(
            messages=[m.dict() for m in messages if isinstance(m, (HumanMessage, AIMessage, ToolMessage))],
            event_type=updated_state.get('event_type'),
            severity=updated_state.get('severity'),
            action=updated_state.get('action'),
            changes=updated_state.get('changes'),
            new_itinerary=updated_state.get('new_itinerary'),
            replanning_timestamp=timestamp
        )

    except Exception as e:
        return ReplanResponse(error=str(e))

    finally:
        # Restore global if needed
        current_trip_state = original_global

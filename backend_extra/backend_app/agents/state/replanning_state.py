# backend_app/agents/state/replanning_state.py

from typing import List, Dict, Optional
from typing_extensions import TypedDict
from langgraph.graph import StateGraph

class ReplanningState(TypedDict):
    # Trip info
    trip_id: str
    current_day: int
    current_time: str
    current_location: Dict

    # POIs
    remaining_pois: List[Dict]
    visited_pois: List[str]
    dropped_pois: List[Dict]

    # External conditions
    weather: Optional[Dict]
    traffic: Optional[Dict]

    # Replanning decisions
    event_type: Optional[str]
    severity: Optional[str]
    action: Optional[str]

    # Results
    new_itinerary: Optional[Dict]
    changes: Optional[Dict]

    # Tool results
    weather_check_result: Optional[Dict]
    traffic_check_result: Optional[Dict]

    weather_events: Optional[List[Dict]]
    
    event_data: Optional[Dict]
    reason: Optional[str]
    time_left_today: float
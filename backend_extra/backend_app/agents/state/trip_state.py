# from typing import TypedDict, Optional, Dict, Any, List

# class TripState(TypedDict, total=False):
#     # Identifiers
#     user_id: str
#     trip_id: Optional[str]

#     # Conversation
#     user_message: str
#     intent: Optional[str]
#     entities: Optional[Dict[str, Any]]

#     # Control flags
#     needs_clarification: bool

#     # Constraints
#     hard_constraints: Optional[Dict[str, Any]]
#     soft_constraints: Optional[Dict[str, Any]]
#     missing_constraints: Optional[List[str]]

#     # Response
#     response_to_user: Optional[str]
# 

from typing import Optional, List
from langchain_core.messages import BaseMessage
from uuid import UUID
from typing_extensions import TypedDict

class TripState(TypedDict):
    # Conversation memory
    messages: List[BaseMessage]

    # Intent understanding
    intent: Optional[str]
    needs_clarification: bool
    response_to_user: Optional[str]

    # Identity
    user_id: UUID
    trip_id: UUID | None

    # Lifecycle
    current_phase: str
    # conversation | planning | itinerary

    # Data snapshots (optional but useful)
    hard_constraints: dict
    soft_constraints: dict

    interests_collected: bool
    constraint_prompts: str

    plan_generated: bool
    # Output
    itinerary: Optional[dict]

    pois_considered: Optional[List[dict]]
    pois_scored: Optional[List[dict]]
    pois_ranked: Optional[List[dict]]
    pois_finalized: Optional[List[dict]]

    excluded_pois: Optional[List[str]]

    pois_raw: Optional[List[dict]]

    # ── Pipeline-wide timing fields ──────────────────────────────
    # Set by constraint_agent at the very start of each generation.
    # Read by itinerary_agent at the end to print the full breakdown.
    _pipeline_start_time:      Optional[float]
    _constraint_agent_time_s:  Optional[float]
    _poi_pipeline_time_s:      Optional[float]
    _fetch_time_s:             Optional[float]
    _llm_score_time_s:         Optional[float]

from backend_app.services.poi_scoring import score_pois_batch
from backend_app.services.poi_ranking import rank_pois
from backend_app.services.poi_trip_validation import validate_trip_pois
from backend_app.services.poi_hard_filter import hard_filter_pois
from backend_app.services.poi_llm_validation import llm_validate_pois_batch
from backend_app.services.poi_scoring import score_pois_batch
from backend_app.services.poi_ranking import rank_pois
from backend_app.services.poi_trip_validation import validate_trip_pois
from backend_app.agents.state.trip_state import TripState
from backend_app.services.ga_itinerary_service import generate_itinerary_from_ga

def plan_refinement_agent(state):
    """
    Applies user feedback to an existing itinerary.
    """

    trip_id = state["trip_id"]
    intent = state["intent"]
    entities = state.get("entities", {})

    print("🔧 Plan refinement agent running", intent, entities)

    # -----------------------------
    # 1. Handle POI removal
    # -----------------------------
    hard_filter_pois(trip_id, state)
    llm_validate_pois_batch(trip_id, state)
    score_pois_batch(trip_id, state)
    rank_pois(trip_id, state)
    validate_trip_pois(trip_id, state)

    itinerary = generate_itinerary_from_ga(
        trip_id=state["trip_id"],
        num_days=3,
        resp=state["pois_finalized"]
    )
    print(f"Itinerary generated for trip_id {state['trip_id']}: {itinerary}")
    state["itinerary"] = itinerary
    state["current_phase"] = "itinerary"
    state["response_to_user"] = "Let me know what you'd like to change."
    state["needs_clarification"] = True
    return {
        "response_to_user": "Let me know what you'd like to change."
    }

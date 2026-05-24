from backend_app.services.soft_constraints import (
    extract_and_merge_all_preferences,
    store_trip_soft_constraints,
    fetch_user_preference_memory
)

from backend_app.services.poi_intent_service import generate_poi_query_intent
from backend_app.services.poi_raw_service import fetch_raw_pois_for_trip
from backend_app.services.poi_hard_filter import hard_filter_pois
from backend_app.services.poi_hard_scoring import llm_validate_and_score_pois_batch
from backend_app.services.poi_ranking import rank_pois
from backend_app.services.poi_ga_prep import prepare_ga_pois
from backend_app.services.ga_itinerary_service import generate_itinerary_from_ga

from backend_app.core.supabase_client import sb
from backend_app.core.preference_schema import SoftPreferences


def run_full_pipeline(
    trip_id: str,
    user_id: str,
    preference_text: str
):
    """
    Master orchestrator that runs the entire planning pipeline
    """

    # --------------------------------------------------
    # STEP 1, 2, 3 — Unified soft constraints extraction
    # --------------------------------------------------
    memory = fetch_user_preference_memory(user_id)
    hard_constraints = (
        sb.table("trip_hard_constraints")
        .select("*")
        .eq("trip_id", trip_id)
        .single()
        .execute()
        .data
    )
    
    extracted = extract_and_merge_all_preferences(
        user_text=preference_text,
        memory_rows=memory,
        hard_constraints=hard_constraints
    )
    
    store_trip_soft_constraints(trip_id, extracted)

    # --------------------------------------------------
    # STEP 4 — Generate POI intent
    # --------------------------------------------------
    generate_poi_query_intent(trip_id)

    # --------------------------------------------------
    # STEP 5 — Fetch raw POIs
    # --------------------------------------------------
    fetch_raw_pois_for_trip(trip_id)

    # --------------------------------------------------
    # STEP 6 — Hard filter
    # --------------------------------------------------
    hard_filter_pois(trip_id)

    # --------------------------------------------------
    # STEP 7 & 8 — LLM POI validation and scoring
    # --------------------------------------------------
    llm_validate_and_score_pois_batch(trip_id)

    # --------------------------------------------------
    # STEP 9 — Rank POIs
    # --------------------------------------------------
    rank_pois(trip_id)



    # --------------------------------------------------
    # STEP 11 — Prepare GA input
    # --------------------------------------------------
    ga_ready = prepare_ga_pois(trip_id)

        # --------------------------------------------------
    # STEP 12 — Run GA & generate itinerary
    # --------------------------------------------------
    itinerary = generate_itinerary_from_ga(
        trip_id=trip_id,
        num_days=3  # legacy path — num_days not passed here; kept for reference
    )

    return {
        "status": "success",
        "trip_id": trip_id,
        "itinerary": itinerary
    }


def poi_filtering_pipeline(
    trip_id: str
):
    """
    POI filtering pipeline for use within conversational agent
    """

    # --------------------------------------------------
    # STEP 1 — Fetch raw POIs
    # --------------------------------------------------
    fetch_raw_pois_for_trip(trip_id)

    # --------------------------------------------------
    # STEP 2 — Hard filter
    # --------------------------------------------------
    hard_filter_pois(trip_id)

    # --------------------------------------------------
    # STEP 3 & 4 — LLM POI validation and Score POIs
    # --------------------------------------------------
    llm_validate_and_score_pois_batch(trip_id)

    # --------------------------------------------------
    # STEP 5 — Rank POIs
    # --------------------------------------------------
    rank_pois(trip_id)



    return {
        "status": "success",
        "trip_id": trip_id
    }

def run_full_constraint_pipeline(
    user_id: str,
    trip_id: str,
    preference_text: str
):
    """
    Executes the full soft constraint + POI intent pipeline.
    This is your EXISTING logic wrapped as-is.
    """

    # STEP 1, 2, 3 — Unified soft constraints extraction
    memory = fetch_user_preference_memory(user_id)
    print("Fetched memory:", memory)
    
    hard_constraints = (
        sb.table("trip_hard_constraints")
        .select("*")
        .eq("trip_id", trip_id)
        .single()
        .execute()
        .data
    )

    extracted = extract_and_merge_all_preferences(
        user_text=preference_text,
        memory_rows=memory,
        hard_constraints=hard_constraints
    )
    
    print("Final unified soft constraints:", extracted)
    store_trip_soft_constraints(trip_id, extracted)

    # STEP 4 — Generate POI intent
    generate_poi_query_intent(trip_id)
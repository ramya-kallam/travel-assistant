from backend_app.services.poi_intent_service import generate_poi_query_intent
from backend_app.services.poi_raw_service import fetch_raw_pois_for_trip, normalize_pois_after_fetch
from backend_app.services.poi_hard_filter import hard_filter_pois
from backend_app.services.poi_llm_validation import llm_validate_pois_batch
from backend_app.services.poi_scoring import score_pois_batch
from backend_app.services.poi_ranking import rank_pois
from backend_app.services.poi_trip_validation import validate_trip_pois
from backend_app.agents.state.trip_state import TripState
from backend_app.services.poi_hard_scoring import llm_validate_and_score_pois_batch
from backend_app.services.clear_poi_data_for_trip import reset_trip_poi_pipeline
from backend_app.core.supabase_client import sb

# def poi_pipeline_agent(state: TripState) -> TripState:
#     trip_id = state["trip_id"]

#     reset_trip_poi_pipeline(trip_id)
#     generate_poi_query_intent(trip_id)
#     fetch_raw_pois_for_trip(trip_id, state["hard_constraints"]["destination"], state)
#     # hard_filter_pois(trip_id, state)
#     # llm_validate_pois_batch(trip_id, state)
#     # score_pois_batch(trip_id, state)
#     print("POIs fetched, starting combined LLM validation and scoring...")
#     llm_validate_and_score_pois_batch(trip_id, state)
#     rank_pois(trip_id, state)
#     validate_trip_pois(trip_id, state)
#     return state
def poi_pipeline_agent(state):
    import time
    start_time = time.time()
    trip_id = state["trip_id"]
    print(f"[{time.strftime('%X')}] === STARTING POI PIPELINE GENERATION ===")
    print(f"[{time.strftime('%X')}] Trip ID: {trip_id}")
    is_feedback_optimize = state.get("constraint_prompts", "").strip().lower() == "optimize using feedback"

    if not is_feedback_optimize:
        # Full pipeline: reset + fetch new POIs.
        # Reset and intent generation are independent — run them concurrently.
        print(f"[{time.strftime('%X')}] Resetting POI pipeline and generating intent in parallel...")
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=2) as ex:
            reset_future  = ex.submit(reset_trip_poi_pipeline, trip_id)
            intent_future = ex.submit(generate_poi_query_intent, trip_id)
            reset_future.result()   # propagate any exception
            intent_future.result()  # propagate any exception
        print(f"[{time.strftime('%X')}] Reset complete and intent generated. Fetching raw POIs...")
        _fetch_t0 = time.time()
        fetch_raw_pois_for_trip(trip_id, state["hard_constraints"]["destination"], state)
        state["_fetch_time_s"] = round(time.time() - _fetch_t0, 2)
        print(f"[{time.strftime('%X')}] Successfully fetched raw POIs in {state['_fetch_time_s']:.2f}s.")
    else:
        # Feedback optimization: reuse existing raw POIs from DB, just re-score & re-rank
        print("Feedback optimization: loading existing POIs from DB, skipping re-fetch...")
        # Clear only the scored/ranked/validated tables so we re-score with new preferences
        for table in ["filtered_pois_validated", "poi_scores", "ranked_pois", "final_candidate_pois", "poi_rejections"]:
            sb.table(table).delete().eq("trip_id", trip_id).execute()
        # Load existing raw_pois from DB into state["pois_considered"]
        normalize_pois_after_fetch(trip_id, state)
        print(f"Loaded {len(state.get('pois_considered', []))} existing POIs for re-scoring")

        # --- Exclude specifically disliked places ---
        # Fetch all disliked place_ids for this trip (includes processed and unprocessed)
        disliked_rows = (
            sb.table("user_feedback")
            .select("place_id")
            .eq("trip_id", trip_id)
            .eq("feedback_type", "dislike")
            .execute()
        ).data or []

        disliked_ids = {row["place_id"] for row in disliked_rows if row.get("place_id")}

        if disliked_ids:
            before = len(state.get("pois_considered", []))
            state["pois_considered"] = [
                p for p in state.get("pois_considered", [])
                if p.get("raw_poi_id") not in disliked_ids
                and p.get("poi_snapshot", {}).get("name") not in disliked_ids
                and p.get("poi_snapshot", {}).get("id") not in disliked_ids
            ]
            after = len(state.get("pois_considered", []))
            print(f"Excluded {before - after} disliked POIs from scoring pool. Remaining: {after}")


    # Always re-score and re-rank with the new preferences
    print(f"[{time.strftime('%X')}] Starting LLM validation and POI scoring...")
    _llm_t0 = time.time()
    llm_validate_and_score_pois_batch(trip_id, state)
    state["_llm_score_time_s"] = round(time.time() - _llm_t0, 2)
    print(f"[{time.strftime('%X')}] LLM scoring done in {state['_llm_score_time_s']:.2f}s. Ranking POIs...")
    rank_pois(trip_id, state)
    
    # Skip LLM validation entirely. Simply flow ranked POIs straight to the GA pipeline.
    print(f"[{time.strftime('%X')}] Bypassing LLM validation, finalizing ranked POIs...")
    ranked_pois = state.get("pois_ranked", [])
    
    # Convert ranked to final format
    final = [{"trip_id": trip_id, "raw_poi_id": p["raw_poi_id"]} for p in ranked_pois]
    state["pois_finalized"] = final
    print("finalized pois:", len(final))
    
    # Store directly in final_candidate_pois
    sb.table("final_candidate_pois").delete().eq("trip_id", trip_id).execute()
    if final:
        sb.table("final_candidate_pois").insert(final).execute()
    
    end_time = time.time()
    state["_poi_pipeline_time_s"] = round(end_time - start_time, 2)
    print(f"[{time.strftime('%X')}] === POI PIPELINE GENERATION COMPLETED in {state['_poi_pipeline_time_s']:.2f} seconds ===")

    return state

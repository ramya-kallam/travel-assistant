from backend_app.services.soft_constraints import (
    store_trip_soft_constraints,
    fetch_user_preference_memory,
    extract_and_merge_all_preferences
)
from backend_app.core.preference_schema import SoftPreferences
from backend_app.agents.state.trip_state import TripState
from backend_app.core.supabase_client import sb
import uuid

FEEDBACK_OPTIMIZE_SENTINEL = "optimize using feedback"

def trip_exists(trip_id: str) -> bool:
    """Check if a trip_id exists in the trips table before storing soft constraints."""
    try:
        res = sb.table("trips").select("trip_id").eq("trip_id", trip_id).execute()
        return bool(res.data)
    except Exception as e:
        print(f"Error checking trip existence for {trip_id}: {e}")
        return False

def constraint_agent(state: TripState) -> TripState:
    import time
    # ── Pipeline-wide timer ─────────────────────────────────────────────
    # Record the very start of the full itinerary generation pipeline.
    # itinerary_agent will read this to print total end-to-end time.
    pipeline_start = time.time()
    state["_pipeline_start_time"] = pipeline_start
    print(f"[{time.strftime('%X')}] ════════════════════════════════════════")
    print(f"[{time.strftime('%X')}] ▶  PIPELINE START — full itinerary generation")
    print(f"[{time.strftime('%X')}] ════════════════════════════════════════")
    print("Running constraint agent...")
    trip_id = state.get("trip_id")
    user_id = state["user_id"]
    preference_text = state.get("constraint_prompts", "")

    is_feedback_optimize = preference_text.strip().lower() == FEEDBACK_OPTIMIZE_SENTINEL

    # --- Hydrate hard_constraints from DB if missing ---
    # In update_preferences / feedback-optimize flows, we start from a fresh state
    # with no hard_constraints. The poi_pipeline_agent needs state["hard_constraints"]["destination"]
    # so we fetch them from the trips table using trip_id.
    if trip_id and not state.get("hard_constraints", {}).get("destination"):
        try:
            trip_row = sb.table("trips").select("*").eq("trip_id", trip_id).single().execute().data
            if trip_row:
                state["hard_constraints"] = state.get("hard_constraints") or {}
                state["hard_constraints"].update({
                    "destination": trip_row.get("destination"),
                    "source": trip_row.get("source"),
                    "start_date": trip_row.get("start_date"),
                    "end_date": trip_row.get("end_date"),
                    "number_of_days": trip_row.get("number_of_days"),
                    "total_budget": trip_row.get("total_budget"),
                    "trip_type": trip_row.get("trip_type"),
                    "budget_level": trip_row.get("budget_level"),
                    "group_type": trip_row.get("group_type"),
                })
                print(f"Hydrated hard_constraints from DB: destination={trip_row.get('destination')}")
        except Exception as e:
            print(f"Warning: could not hydrate hard_constraints from DB: {e}")

    # Fetch long-term memory preferences for the user
    memory = fetch_user_preference_memory(user_id)
    print(f"Fetched {len(memory)} memory preferences for user {user_id}")

    hard_constraints = state.get("hard_constraints", {})

    if is_feedback_optimize:
        print("Feedback-based optimization requested. Using memory and hard constraints only.")
        user_text = "I want to optimize my trip using my past feedback. Please rely on my long-term memory."
    else:
        user_text = preference_text

    final_soft = extract_and_merge_all_preferences(
        user_text=user_text,
        memory_rows=memory,
        hard_constraints=hard_constraints
    )
    
    normalized = final_soft


        # Store final merged result (only if trip exists)
    if trip_id:
        if trip_exists(trip_id):
            # Print before storing for debug
            print(f"Final soft constraints to store: {final_soft}")
            store_trip_soft_constraints(trip_id, final_soft)
            print(f"Stored final soft constraints for trip {trip_id}: {final_soft}")
        else:
            print(f"Warning: trip_id {trip_id} not found in trips table. Cannot store final soft constraints.")

    state["soft_constraints"] = final_soft

    # --- Persist explicit interests to long-term memory (for FUTURE trips) ---
    # Done AFTER the full merge so it doesn't contaminate the current trip's
    # memory fetch + LLM merge. This is purely a write for the next trip.
    if not is_feedback_optimize:
        interest_weights = normalized.get("interest_weights", {})
        if interest_weights and user_id:
            for interest, weight in interest_weights.items():
                try:
                    existing = (
                        sb.table("user_preference_memory")
                        .select("*")
                        .eq("user_id", user_id)
                        .eq("preference_type", "interest")
                        .eq("preference_value", interest)
                        .execute()
                    ).data

                    if existing:
                        # Nudge confidence up (capped at 1.0) — user re-stated this interest
                        current_conf = existing[0]["confidence"]
                        new_conf = min(1.0, round(current_conf + 0.1, 2))
                        sb.table("user_preference_memory").update({
                            "confidence": new_conf,
                            "evidence": f"Explicitly stated in trip planning (weight {weight})"
                        }).eq("id", existing[0]["id"]).execute()
                        print(f"Memory updated for future trips: interest='{interest}' {current_conf} -> {new_conf}")
                    else:
                        # New interest — seed at 0.6 (above recall threshold of 0.6)
                        sb.table("user_preference_memory").insert({
                            "id": uuid.uuid4().hex,
                            "user_id": user_id,
                            "preference_type": "interest",
                            "preference_value": interest,
                            "confidence": 0.6,
                            "evidence": f"Explicitly stated in trip planning (weight {weight})"
                        }).execute()
                        print(f"Memory seeded for future trips: interest='{interest}' @ 0.6")
                except Exception as e:
                    print(f"Warning: could not update memory for interest '{interest}': {e}")

    import time
    state["_constraint_agent_time_s"] = round(time.time() - state.get("_pipeline_start_time", time.time()), 2)
    return state

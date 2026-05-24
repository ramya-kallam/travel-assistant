from backend_app.services.ga_itinerary_service import generate_itinerary_from_ga
from backend_app.agents.state.trip_state import TripState
from langchain_core.messages import AIMessage
from backend_app.core.supabase_client import sb

from backend_app.services.assign_transport import GoogleMapsRoutingProvider, assign_transportation

def itinerary_agent(state: TripState) -> TripState:
    import time
    start_time = time.time()
    print(f"[{time.strftime('%X')}] === STARTING ITINERARY GA GENERATION ===")
    print(f"[{time.strftime('%X')}] trip_id: {state['trip_id']} - Generating Itinerary schedule via Genetic Algorithm...")
    pace = state.get("soft_constraints", {}).get("pace_preference", "moderate")
    if pace == "relaxed":
        day_start = 10.0
        day_end = 20.0  # 10am to 8pm
    elif pace == "fast":
        day_start = 8.0
        day_end = 22.5  # 8am to 10:30pm
    else:  # moderate
        day_start = 9.0
        day_end = 21.0  # 9am to 9pm
        
    cost_level = state.get("soft_constraints", {}).get("cost_sensitivity", "moderate")
    if cost_level == "budget":
        transport_cost = 5.0
    elif cost_level == "luxury":
        transport_cost = 25.0
    else:
        transport_cost = 15.0

    hc = state["hard_constraints"]
    num_days = hc.get("number_of_days") or hc.get("num_days") or 3
    try:
        num_days = int(num_days)
    except (TypeError, ValueError):
        num_days = 3

    itinerary = generate_itinerary_from_ga(
        trip_id=state["trip_id"],
        num_days=num_days,
        state=state,
        total_budget=float(state["hard_constraints"].get("total_budget", 12000.0) or 12000.0),
        day_start_time=day_start,
        day_end_time=day_end,
        cost_per_km=transport_cost,
        pace_preference=pace
    )

    # print(f"Itinerary generated for trip_id {state['trip_id']}: {itinerary}")
    #state["itinerary"] = itinerary

    ga_end_time = time.time()
    print(f"[{time.strftime('%X')}] GA Itinerary generation completed in {ga_end_time - start_time:.2f} seconds.")

    print(f"[{time.strftime('%X')}] Starting Transportation assignment (Google Maps Routing API)...")
    import os
    routing_provider = GoogleMapsRoutingProvider(api_key=os.environ.get("GOOGLE_API_KEY"))
    updated_itinerary = assign_transportation(itinerary, routing_provider)
    routing_end_time = time.time()
    print(f"[{time.strftime('%X')}] Transportation assignment completed in {routing_end_time - ga_end_time:.2f} seconds.")

    print(f"[{time.strftime('%X')}] Itinerary fully generated and routed for trip_id {state['trip_id']}")
    state["current_phase"] = "itinerary"
    state["itinerary"] = updated_itinerary
    response = sb.table("travel_plans").insert({
    "user_id": state["user_id"],
    "trip_id": state["trip_id"],
    "trip_name": state.get("trip_name", "My Trip"),
    "initial_plan": updated_itinerary,          # This should be a dict (JSON-serializable)
    "status": "active"
}).execute()
    state["response_to_user"] = (
        "Here's your travel itinerary! 🗺️\n\n"
        "Would you like to:\n"
        "- Remove any points of interest?\n"
        "- Update your preferences?\n"
        "- Ask questions about the plan?"
    )
    state["messages"].append(
        AIMessage(content=state["response_to_user"])
    )
    state["needs_clarification"] = True 
    agent_end_time = time.time()
    print(f"[{time.strftime('%X')}] === ITINERARY AGENT COMPLETED in {agent_end_time - start_time:.2f} seconds ===")

    # ──────────────────────────────────────────────────
    # Full pipeline timing summary
    # ──────────────────────────────────────────────────
    pipeline_start = state.get("_pipeline_start_time")
    total_time = agent_end_time - pipeline_start if pipeline_start else None

    constraint_time  = state.get("_constraint_agent_time_s")
    poi_time         = state.get("_poi_pipeline_time_s")
    fetch_time       = state.get("_fetch_time_s")
    llm_score_time   = state.get("_llm_score_time_s")
    ga_time          = agent_end_time - start_time  # this agent = GA + transport

    print(f"[{time.strftime('%X')}] ════════════════════════════════════════════════")
    print(f"[{time.strftime('%X')}] ⏱  FULL PIPELINE TIMING BREAKDOWN")
    print(f"[{time.strftime('%X')}] ════════════════════════════════════════════════")
    if constraint_time:  print(f"    Constraint agent         : {constraint_time:>7.2f}s")
    if poi_time:
        print(f"    POI pipeline (total)     : {poi_time:>7.2f}s")
        if fetch_time:       print(f"       ├─ Fetch (Places API)  : {fetch_time:>7.2f}s")
        if llm_score_time:   print(f"       └─ LLM scoring         : {llm_score_time:>7.2f}s")
    print(f"    GA + transport assign    : {ga_time:>7.2f}s")
    if total_time:
        print(f"  ──────────────────────────────────────────────")
        print(f"    TOTAL end-to-end         : {total_time:>7.2f}s  (≈ {total_time/60:.1f} min)")
    print(f"[{time.strftime('%X')}] ════════════════════════════════════════════════")

    return state
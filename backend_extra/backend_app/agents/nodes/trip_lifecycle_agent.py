from backend_app.services.trip_service import create_trip
from backend_app.agents.state.trip_state import TripState

def trip_lifecycle_agent(state: TripState) -> TripState:
    print("Trip lifecycle agent running")
    trip_id = state.get("trip_id")
    if trip_id is not None:
        return state

    trip_id = create_trip(
        user_id=state["user_id"],
        hard_constraints=state["hard_constraints"]
    )

    state["trip_id"] = trip_id
    state["current_phase"] = "planning"
    print(f"Trip created with ID: {state['trip_id']}")

    return state
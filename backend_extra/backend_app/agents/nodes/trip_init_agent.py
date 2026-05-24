from backend_app.services.trip_service import create_trip, update_trip

def trip_init_agent(state):
    """
    Creates a trip if this is a new trip and no trip_id exists.
    Updates the trip if it already exists.
    """

    intent = state.get("intent")
    trip_id = state.get("trip_id")
    user_id = state.get("user_id")
    entities = state.get("entities", {})

    print("Running trip initialization agent...")
    print("intent:", intent)
    print("trip_id:", trip_id)
    print("user_id:", user_id)
    print("entities:", entities)

    # Only act for new_trip intent
    if intent != "new_trip":
        return state

    # 🆕 Create new trip
    if not trip_id:
        try:
            new_trip_id = create_trip(
                user_id=user_id,
                hard_constraints=state["hard_constraints"]
            )
            state["trip_id"] = new_trip_id
        except Exception as e:
            print(f"Error creating trip: {e}")
            return {
                **state,
                "needs_clarification": True,
                "response_to_user": "There was an error creating your trip. Please try again."
            }

        print(f"New trip created with ID: {new_trip_id}")
        return {
            **state,
            "trip_id": new_trip_id
        }

    # 🔁 Update existing trip
    try:
        update_trip(
            trip_id=trip_id,
            hard_constraints=state["hard_constraints"]
        )
    except Exception as e:
        print(f"Error updating trip: {e}")
        return {
            **state,
            "needs_clarification": True,
            "response_to_user": "There was an error updating your trip. Please try again."
        }

    print(f"Trip {trip_id} updated successfully.")
    return state

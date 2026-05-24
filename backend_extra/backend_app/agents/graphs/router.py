from backend_app.agents.state.trip_state import TripState
from langgraph.graph import END

def route_after_conversation(state: TripState):
    # Always stop and return to user when clarification is needed
    if state.get("needs_clarification"):
        return END

    if state["intent"] == "poi_elimination":
        return "poi_elimination_agent"

    if state["intent"] == "new_trip":
        # Don't start the pipeline until we have preferences/interests
        if not state.get("interests_collected"):
            return END  # Let the bot's clarification question reach the user
        return "trip_lifecycle_agent"

    if state["intent"] in ["update_preferences", "refine_itinerary"]:
        if state.get("interests_collected"):
            return "constraint_agent"
        else:
            return "conversation_agent"

    return "conversation_agent"
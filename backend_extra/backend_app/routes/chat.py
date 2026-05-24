from fastapi import APIRouter
from backend_app.agents.graph import build_conversation_graph

router = APIRouter()
graph = build_conversation_graph()

@router.post("/chat")
def chat(payload: dict):
    initial_state = {
        "user_id": payload.get("user_id"),
        "trip_id": payload.get("trip_id"),
        "user_message": payload["message"]
    }

    final_state = graph.invoke(initial_state)
    print("Conversation graph execution completed.")
    print(graph.get_graph().draw_mermaid())
    return {
        "intent": final_state.get("intent"),
        "entities": final_state.get("entities"),
        "needs_clarification": final_state.get("needs_clarification"),
        "response": final_state.get("response_to_user")
    }
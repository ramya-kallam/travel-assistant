# backend_app/routes/conversation.py
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from langchain_core.messages import HumanMessage, BaseMessage
from backend_app.agents.graphs.graph import graph  # Your compiled LangGraph
import asyncio
import json

router = APIRouter()

class UserMessage(BaseModel):
    thread_id: str | None = None
    user_id: str | None = None
    trip_id: str | None = None
    message: str

# Friendly mapping for node names to descriptive steps
NODE_DESCRIPTIONS = {
    "conversation_agent": {
        "start": "Analyzing user query and generating response...",
        "end": "Conversation response generated."
    },
    "route_after_conversation": {
        "start": "Determining next action based on conversation...",
        "end": "Routing decision made."
    },
    # Add more mappings based on your actual graph nodes, e.g.:
    # "flight_search": {
    #     "start": "Searching for available flights...",
    #     "end": "Flights retrieved."
    # },
    # "hotel_booking": {
    #     "start": "Checking hotel availability...",
    #     "end": "Hotels found."
    # },
    # Default for unknown nodes
    "default": {
        "start": "Executing {node_name}...",
        "end": "{node_name} completed."
    }
}

# def serialize_output(obj):
#     """Helper to make LangChain objects (like messages) JSON-serializable."""
#     if isinstance(obj, BaseMessage):
#         return {
#             "type": obj.__class__.__name__,
#             "content": obj.content,
#             "additional_kwargs": obj.additional_kwargs,
#         }
#     elif isinstance(obj, list):
#         return [serialize_output(item) for item in obj]
#     elif isinstance(obj, dict):
#         return {key: serialize_output(value) for key, value in obj.items()}
#     else:
#         return obj

def serialize_output(obj):
    """Make LangChain objects JSON serializable and safe for streaming."""
    
    if isinstance(obj, BaseMessage):
        return {
            "type": obj.__class__.__name__,
            "content": str(obj.content).replace("\n", " ").replace("\r", " "),
            "additional_kwargs": obj.additional_kwargs,
        }

    elif isinstance(obj, list):
        return [serialize_output(item) for item in obj]

    elif isinstance(obj, dict):
        return {key: serialize_output(value) for key, value in obj.items()}

    elif isinstance(obj, str):
        return obj.replace("\n", " ").replace("\r", " ")

    else:
        return obj

@router.post("/send_message")
async def send_message(user_msg: UserMessage):
    thread_id = user_msg.thread_id or "user-default-thread"
    print(f"Received message from thread {thread_id}: {user_msg.message}")

    async def event_generator():
        try:
            initial_state = {
                "messages": [HumanMessage(user_msg.message)],
                "user_id": user_msg.user_id,
                "trip_id": user_msg.trip_id
            }
            config = {"configurable": {"thread_id": thread_id}}

            final_result = None

            # Stream events — collect state from chain_end on the top-level graph node
            async for event in graph.astream_events(
                initial_state,
                config=config,
                version="v2"
            ):
                event_type = event["event"]
                node_name = event.get("name")

                # Capture the final graph output from the last on_chain_end of the graph itself
                if event_type == "on_chain_end" and node_name == "LangGraph":
                    final_result = event.get("data", {}).get("output", {})

                if node_name:
                    desc = NODE_DESCRIPTIONS.get(node_name, NODE_DESCRIPTIONS["default"])

                    if event_type == "on_chain_start":
                        message = desc["start"].format(node_name=node_name)
                        yield json.dumps({
                            "type": "node_start",
                            "node": node_name,
                            "message": message
                        }) + "\n"
                    elif event_type == "on_chain_end":
                        message = desc["end"].format(node_name=node_name)
                        output = serialize_output(event.get("data", {}).get("output", {}))
                        yield json.dumps({
                            "type": "node_end",
                            "node": node_name,
                            "message": message,
                            "data": output
                        }) + "\n"
                elif event_type == "on_chain_stream":
                    chunk = event.get("data", {}).get("chunk", "")
                    if chunk:
                        yield json.dumps({
                            "type": "token",
                            "message": chunk
                        }) + "\n"

            # Use state captured from streaming; no second graph.ainvoke needed
            bot_msg = ""
            safe_state = {}
            if final_result:
                bot_msg = final_result.get("response_to_user") or ""
                safe_state = serialize_output({
                    "itinerary": final_result.get("itinerary"),
                    "intent": final_result.get("intent"),
                    "needs_clarification": final_result.get("needs_clarification"),
                    "trip_id": final_result.get("trip_id"),
                    "hard_constraints": final_result.get("hard_constraints"),
                })

            yield json.dumps({
                "type": "final",
                "message": bot_msg,
                "state": safe_state,
                "thread_id": thread_id
            }) + "\n"

        except Exception as e:
            yield json.dumps({"type": "error", "message": str(e)}) + "\n"

    return StreamingResponse(event_generator(), media_type="application/json")
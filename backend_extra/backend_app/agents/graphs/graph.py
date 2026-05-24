from langgraph.graph import END
from langgraph.graph import StateGraph
from langgraph.checkpoint.memory import InMemorySaver
from backend_app.agents.nodes.conversation_agent import conversation_agent
from backend_app.agents.nodes.trip_lifecycle_agent import trip_lifecycle_agent
from backend_app.agents.nodes.constraint_agent import constraint_agent
from backend_app.agents.nodes.poi_pipeline_agent import poi_pipeline_agent
from backend_app.agents.nodes.itinerary_agent import itinerary_agent
from backend_app.agents.graphs.router import route_after_conversation
from backend_app.agents.nodes.poi_elimination import plan_refinement_agent
from backend_app.agents.state.trip_state import TripState

builder = StateGraph(TripState)

builder.add_node("conversation_agent", conversation_agent)
builder.add_node("trip_lifecycle_agent", trip_lifecycle_agent)
builder.add_node("constraint_agent", constraint_agent)
builder.add_node("poi_pipeline_agent", poi_pipeline_agent)
builder.add_node("itinerary_agent", itinerary_agent)
builder.add_node("poi_elimination_agent", plan_refinement_agent)

builder.set_entry_point("conversation_agent")

builder.add_conditional_edges(
    "conversation_agent",
    route_after_conversation,
)

builder.add_edge("trip_lifecycle_agent", "constraint_agent")
builder.add_edge("constraint_agent", "poi_pipeline_agent")
builder.add_edge("poi_pipeline_agent", "itinerary_agent")
builder.add_conditional_edges(
    "itinerary_agent",
    route_after_conversation,
)

builder.add_edge("poi_elimination_agent", END)

graph = builder.compile(
    checkpointer=InMemorySaver()
)
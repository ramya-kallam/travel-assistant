from langgraph.graph import StateGraph, END
from backend_app.agents.nodes.conversation_agent import conversation_agent
from backend_app.agents.nodes.constraint_agent import constraint_agent
from backend_app.agents.state.trip_state import TripState

# def build_conversation_graph():
#     graph = StateGraph(TripState)

#     graph.add_node("conversation_agent", conversation_agent)
#     graph.add_node("constraint_agent", constraint_agent)

#     graph.set_entry_point("conversation_agent")

#     graph.add_edge("conversation_agent", "constraint_agent")

#     def route_after_constraints(state):
#         if state.get("needs_clarification"):
#             return END
#         return END  # later → POI agent

#     graph.add_conditional_edges(
#         "constraint_agent",
#         route_after_constraints
#     )

#     return graph.compile()

from backend_app.agents.nodes.trip_init_agent import trip_init_agent

def build_conversation_graph():
    graph = StateGraph(TripState)

    graph.add_node("conversation_agent", conversation_agent)
    graph.add_node("trip_init_agent", trip_init_agent)
    graph.add_node("constraint_agent", constraint_agent)

    graph.set_entry_point("conversation_agent")

    graph.add_edge("conversation_agent", "trip_init_agent")
    graph.add_edge("trip_init_agent", "constraint_agent")
    graph.add_edge("constraint_agent", END)

    return graph.compile()
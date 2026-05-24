from langgraph.graph import StateGraph, END
from backend_app.agents.state.replanning_state import ReplanningState
from backend_app.agents.nodes.replanning.coordinator_agent import CoordinatorAgent
from backend_app.agents.nodes.replanning.dayassignment_agent import DayAssignmentAgent
from backend_app.agents.nodes.replanning.route_optimizer_agent import RouteOptimizerAgent

def create_complete_replanning_workflow():
    """
    Create complete replanning workflow
    """

    # Initialize agents
    coordinator = CoordinatorAgent()
    day_assigner = DayAssignmentAgent()
    route_optimizer = RouteOptimizerAgent()

    # Create graph
    workflow = StateGraph(ReplanningState)

    # Add nodes
    workflow.add_node("coordinator", coordinator.coordinate)
    workflow.add_node("assign_days", day_assigner.assign)
    workflow.add_node("optimize_routes", route_optimizer.optimize)

    # Set entry point
    workflow.set_entry_point("coordinator")

    # Conditional routing
    def should_replan(state: ReplanningState):
        """Decide if replanning is needed"""
        #print("Coordinator decision state:", state)
        if state.get('action') == 'no_change':
            return "end"
        else:
            return "assign_days"

    workflow.add_conditional_edges(
        "coordinator",
        should_replan,
        {
            "assign_days": "assign_days",
            "end": END
        }
    )

    workflow.add_edge("assign_days", "optimize_routes")
    workflow.add_edge("optimize_routes", END)

    return workflow.compile()
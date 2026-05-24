# backend_app/services/graph_runner.py
from backend_app.agents.graph import build_conversation_graph, END

# In-memory session store
sessions = {}  # {thread_id: {"state": TripState, "current_node": str}}

graph = build_conversation_graph()

def step_conversation(thread_id, user_input):
    # Create new session if needed
    if thread_id not in sessions:
        sessions[thread_id] = {"state": {}, "current_node": graph.entry_point}

    session = sessions[thread_id]
    state = session["state"]
    node_name = session["current_node"]

    # Get current node function
    node_fn = graph.nodes[node_name].fn

    # Call node with user input
    message, expects_input, input_type, options = node_fn(state, user_input)

    # Move to next node if input not expected
    if not expects_input:
        next_node = graph.edges.get(node_name, END)
        session["current_node"] = next_node
    else:
        session["current_node"] = node_name

    # Save updated state
    session["state"] = state

    return {
        "message": message,
        "expects_input": expects_input,
        "input_type": input_type,
        "options": options,
        "thread_id": thread_id,
    }

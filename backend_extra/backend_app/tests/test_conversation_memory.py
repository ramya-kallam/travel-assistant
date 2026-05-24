# from langchain_core.messages import HumanMessage
# from backend_app.agents.graphs.graph import graph
# from backend_app.agents.state.trip_state import TripState

# THREAD_ID = "memory_test_trip"

# def run(msg):
#     result = graph.invoke(
#         {"messages": [HumanMessage(msg)]},
#         config={"configurable": {"thread_id": THREAD_ID}}
#     )

#     print("\n--- RESULT STATE ---")
#     print("Intent:", result.get("intent"))
#     print("Needs clarification:", result.get("needs_clarification"))
#     print("Trip ID:", result.get("trip_id"))
#     print("Messages count:", len(result["messages"]))
#     print("--------------------")

#     return result

# print("TURN 1")
# run("I want to go to Paris")

# print("\nTURN 2")
# run("For 3 days")

# # print("\nTURN 3")
# # run("I like museums and cafes")

from langchain_core.messages import HumanMessage
from backend_app.agents.graphs.graph import graph

THREAD_ID = "terminal-user-1"  # same ID = same memory


def send(user_input: str):
    result = graph.invoke(
        {"messages": [HumanMessage(user_input)]},
        config={"configurable": {"thread_id": THREAD_ID}},
    )

    bot_msg = result.get("response_to_user") or ""
    print("\nBOT:", bot_msg)

    # Optional: debug snapshot
    print("\n--- STATE SNAPSHOT ---")
    for k in ["intent", "needs_clarification", "trip_id", "hard_constraints"]:
        print(f"{k}: {result.get(k)}")
    print("----------------------")

    return result


def main():
    print("🧳 Travel Assistant (type 'exit' to quit)\n")

    while True:
        user_input = input("YOU: ").strip()
        if user_input.lower() in {"exit", "quit"}:
            print("👋 Goodbye!")
            break

        send(user_input)


if __name__ == "__main__":
    main()

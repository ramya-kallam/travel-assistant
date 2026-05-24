import json
from backend_app.services.llm_client import call_gemini
from backend_app.agents.nodes.trip_init_agent import trip_init_agent
from backend_app.agents.state.trip_state import TripState
from langchain_core.messages import AIMessage
from backend_app.services.poi_elimination import plan_refinement_agent

INTENT_PROMPT = """
You are an intent detection agent for a travel assistant.

User message:
"{user_message}"

Classify the intent into ONE of:
- new_trip
- update_preferences
- regenerate_plan
- ask_question
- small_talk
- poi_elimination

Extract relevant entities if present:
- destination
- dates
- number_of_days
- total_budget
-if there are any interests or constraints mentioned, give the same input as constraints.
IMPORTANT RULES (follow strictly):
If the message is ambiguous or requires more information, set needs_clarification to true
and provide a specific question in the response field.
HOWEVER, if the user asks to "optimize", "regenerate", or update the trip based on "feedback" or "preferences" they already provided, do NOT set needs_clarification to true. Set intent to "update_preferences" and set constraint_prompt to "optimize using feedback".
CRITICAL RULE: If the Current State already has Destination and Number of days (even if user only provides stand-alone interests like "famous places", "food", "museums" without full sentences), DO NOT set needs_clarification to true. Accept it as intent "update_preferences" and store their message in constraint_prompt.
call update preferences only if interests or constraints are mentioned.
call new_trip when all the hard constraints for a new trip are provided.
if all the hard constraints are provides but no constraints or interests are mentioned, ask the user for interests or constraints.
if all the hard constraints are not provided, ask only for the missing hard constraints.
give intent as update_preferences only if the constraints or interests are mentioned only after a new_trip intent has been set.
if any question asked to clarify set needs_clarification to true.
Make the intent as poi_elimination only if the user specifically mentions removing or eliminating points of interest from the plan.
------------------------------------------------------------------------
Current State:
Destination: {destination}
Number of days: {number_of_days}
Total budget: {total_budget}
interests_collected: {interests_collected}
------------------------------------------------------------------------
Return STRICT JSON:
{{
  "intent": "<intent>",
  "entities": {{ }},
  "excluded_pois": [<list of POI names/IDs to eliminate if intent is poi_elimination, else empty list>],
  "needs_clarification": true/false,
  "constraint_prompt": <store the user message if it contains interests or constraints, else empty string>,
  "response": "<short response if clarification or question>"
}}
"""

def conversation_agent(state):
    messages = state["messages"]
    user_message = messages[-1].content

    # prompt = prompt1.format(
    #     user_message=user_message,
    #     destination=state.get("hard_constraints", {}).get("destination", "N/A"),
    #     number_of_days=state.get("hard_constraints", {}).get("number_of_days", "N/A"),
    #     interests=state.get("hard_constraints", {}).get("interests", "N/A"),
    # )

    prompt = INTENT_PROMPT.format(user_message=user_message, destination=state.get("hard_constraints", {}).get("destination", "N/A"), number_of_days=state.get("hard_constraints", {}).get("number_of_days", "N/A"), total_budget=state.get("hard_constraints", {}).get("total_budget", "N/A"), interests=state.get("hard_constraints", {}).get("interests", "N/A"), interests_collected=state.get("interests_collected", False))
    
    # print("Conversation agent running", state, "with prompt:\n", prompt)
    llm_response = call_gemini(prompt)
    cleaned_response = extract_json(llm_response)

    try:
        parsed = json.loads(cleaned_response, strict=False)
        # print("Parsed LLM response:", parsed)
    except json.JSONDecodeError:
        # fallback safety
        return {
            "intent": "ask_question",
            "needs_clarification": True,
            "response_to_user": "Can you please rephrase your request?"
        }

    # 🔒 Lock intent after it is first set
    state["intent"] = parsed.get("intent", state.get("intent"))
    state["response_to_user"] = parsed.get("response")
    if state["response_to_user"]:
        state["messages"].append(
            AIMessage(content=state["response_to_user"])
        )

    entities = parsed.get("entities", {})
    if state.get("hard_constraints") is None:
        state["hard_constraints"] = {}

    # Merge extracted entities
    state["hard_constraints"].update(entities)
    if parsed.get("excluded_pois"):
        if state.get("excluded_pois"):
            state["excluded_pois"].extend(parsed.get("excluded_pois"))
        else:
            state["excluded_pois"] = parsed.get("excluded_pois")
    state["needs_clarification"] = parsed.get("needs_clarification", False)
    if(parsed.get("constraint_prompt")):
        state["interests_collected"] = True
        if state.get("constraint_prompts"):
            state["constraint_prompts"] += " " + parsed.get("constraint_prompt")
        else:
            state["constraint_prompts"] = parsed.get("constraint_prompt")

    if(state.get("intent") == "new_trip"):
        updated = trip_init_agent(state)
        if updated:
            state = updated
    
    print("Intent",state.get("intent"))
    return state

import re

def extract_json(text: str) -> str:
    """
    Removes markdown code fences and extracts raw JSON.
    """
    # Remove ```json and ```
    text = re.sub(r"```json", "", text)
    text = re.sub(r"```", "", text)
    return text.strip()

REQUIRED_FIELDS = ["destination", "number_of_days"]

def has_minimum_trip_requirements(hard_constraints: dict) -> bool:
    return all(hard_constraints.get(f) for f in REQUIRED_FIELDS)
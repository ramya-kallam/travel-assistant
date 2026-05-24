import json
from backend_app.core.supabase_client import sb
from backend_app.services.llm_client import call_mistral_small
from backend_app.core.poi_intent_prompt import build_poi_intent_prompt

def generate_poi_query_intent(trip_id: str):
    # ---- Phase 0: Preconditions ----
    hard = (
        sb.table("trips")
        .select("*")
        .eq("trip_id", trip_id)
        .single()
        .execute()
        .data
    )

    soft = (
        sb.table("trip_soft_constraints")
        .select("*")
        .eq("trip_id", trip_id)
        .single()
        .execute()
        .data
    )

    if not hard or not soft:
        raise ValueError("Hard or Soft constraints missing")

    # ---- Phase 1: LLM Intent Generation ----
    prompt = build_poi_intent_prompt(hard, soft)
    llm_output = call_mistral_small(prompt)

    try:
        clean_json = extract_json(llm_output)
        intent_json = json.loads(clean_json, strict=False)
    except Exception as e:
        raise ValueError(f"Failed to parse LLM JSON: {e}")

    # ---- Store Intent ----
    sb.table("poi_query_intents").upsert({
        "trip_id": trip_id,
        "intent": intent_json
    }).execute()

    return intent_json


import re

def extract_json(text: str) -> str:
    # Remove markdown fences
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text)
    text = re.sub(r"```$", "", text)

    # Extract first JSON object
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        raise ValueError("No JSON object found in LLM output")

    return match.group(0)


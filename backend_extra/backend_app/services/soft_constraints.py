from uuid import UUID
from backend_app.core.supabase_client import sb
from backend_app.core.preference_schema import SoftPreferences
from backend_app.services.llm_client import call_mistral_small

def extract_preferences_with_llm(user_text: str) -> SoftPreferences:
#     prompt = f"""
# You are a travel preference extraction agent.

# Extract ONLY EXPLICIT preferences stated by the user.
# Do NOT infer anything.
# If not stated, return null.

# User text:
# "{user_text}"

# Return JSON exactly in this format:
# {{
#   "interest_weights": {{ "history": 0.0 }},
#   "pace_preference": null,
#   "crowd_tolerance": null,
#   "cost_sensitivity": null,
#   "explanation": "..."
# }}
# """
    prompt = f"""You are extracting explicit user preferences for a travel planner.

IMPORTANT RULES:
- Output must be valid JSON ONLY
- Do NOT use words like "low", "medium", or "high"
- Use numeric values only
- All scores must be between 0.0 and 1.0

Schema:
{{
  "interest_weights": {{ "<interest>": <float 0.0-1.0> }},
  "pace_preference": "relaxed | moderate | fast | null",
  "crowd_tolerance": <float 0.0-1.0 or null>,
  "cost_sensitivity": <float 0.0-1.0 or null>,
  "explanation": "<short natural language explanation>"
}}

Rules:
- explanation MUST always be present
- explanation should briefly explain how preferences were extracted

Interpretation rules:
- "I don't like crowded places" → crowd_tolerance ≈ 0.2
- "I love crowds" → crowd_tolerance ≈ 0.9
- If not mentioned → null

User text:
"{user_text}"

Return JSON only. No explanations."""

    print("explicit preference with llm")
    response = call_mistral_small(prompt)
    data = safe_json_parse(response)
    print("Extracted preferences data:", data)
    return SoftPreferences(
        interest_weights=data.get("interest_weights", {}),
        pace_preference=data.get("pace_preference"),
        crowd_tolerance=data.get("crowd_tolerance"),
        cost_sensitivity=data.get("cost_sensitivity"),
        explanation=data.get("explanation")
    )

def normalize_soft_preferences(data: dict) -> dict:
    print("Normalizing soft preferences:", data)
    crowd_map = {
        "low": 0.2,
        "medium": 0.5,
        "high": 0.8
    }

    ct = data.get("crowd_tolerance")
    if isinstance(ct, str):
        data["crowd_tolerance"] = crowd_map.get(ct.lower())

    return data

def store_trip_soft_constraints(trip_id: str, prefs: dict):
    """
    Store or update trip-level soft constraints.
    """
    print("storing soft preferences:", prefs)
    
    # Handle both flattened and nested formats just in case
    interest_weights = prefs.get("interest_weights")
    if interest_weights is None and "merged_preferences" in prefs:
        interest_weights = prefs["merged_preferences"].get("interest_weights")

    payload = {
        "id": trip_id,
        "trip_id": trip_id,
        "interest_weights": interest_weights,
        "pace_preference": prefs.get("pace_preference"),
        "crowd_tolerance": prefs.get("crowd_tolerance"),
        "cost_sensitivity": prefs.get("cost_sensitivity"),
        "visit_duration_preference": prefs.get("visit_duration_preference"),
        "explanation": prefs.get("explanation"),
    }

    # UPSERT (trip_id should be unique)
    sb.table("trip_soft_constraints").upsert(payload).execute()

def fetch_user_preference_memory(user_id: UUID, min_confidence: float = 0.6):
    """
    STEP 2A:
    Retrieve high-confidence long-term preferences for the user
    """

    print("Fetching user preference memory for user_id:", user_id)
    response = (
        sb
        .table("user_preference_memory")
        .select("*")
        .eq("user_id", user_id)
        .gte("confidence", min_confidence)
        .execute()
    )

    print("Fetched user preference memory:", response.data)
    return response.data or []

def merge_with_memory(
    explicit: SoftPreferences,
    memory_rows: list
) -> SoftPreferences:
    """
    STEP 2B:
    Merge explicit soft constraints with long-term memory
    """
    print("Merging explicit preferences with memory:", explicit, memory_rows)
    merged_interests = dict(explicit.interest_weights)

    explanations = ["Explicit preferences applied first."]

    for row in memory_rows:
        pref_type = row["preference_type"]
        value = row["preference_value"]
        confidence = row["confidence"]

        # Interest merging
        if pref_type == "interest":
            if value not in merged_interests:
                merged_interests[value] = round(confidence, 2)
                explanations.append(
                    f"Added interest '{value}' from memory (confidence {confidence})"
                )

        # Pace preference
        if pref_type == "pace" and explicit.pace_preference is None:
            explicit.pace_preference = value
            explanations.append(
                f"Applied pace '{value}' from memory"
            )

        # Crowd tolerance
        if pref_type == "crowd" and explicit.crowd_tolerance is None:
            explicit.crowd_tolerance = confidence
            explanations.append(
                f"Applied crowd tolerance from memory"
            )

        # Cost sensitivity
        if pref_type == "cost" and explicit.cost_sensitivity is None:
            explicit.cost_sensitivity = confidence
            explanations.append(
                f"Applied cost sensitivity from memory"
            )

    explicit.interest_weights = merged_interests
    explicit.explanation = " | ".join(explanations)

    return explicit

def llm_merge_explicit_and_memory(
    explicit: dict,
    memory: list
) -> dict:
    prompt = f"""
You are a preference reconciliation agent.

Explicit preferences (higher priority):
{explicit}

User long-term memory:
{memory}

Rules:
- Explicit overrides memory
- Memory fills missing preferences only
- Do NOT invent new interests
- Output JSON only

Return JSON:
{{
  "merged_preferences": {{ ... }},
  "explanation": "..."
}}
"""

    response = call_mistral_small(prompt)
    parsed = safe_json_parse(response)
    
    # The LLM prompt asks for {"merged_preferences": {...}, "explanation": "..."}
    # We must unnest `merged_preferences` so downstream code can use top-level keys like `interest_weights`
    merged = parsed.get("merged_preferences", parsed)  # fallback to parsed if not nested
    merged["explanation"] = parsed.get("explanation", "")
    
    return merged


def update_trip_soft_constraints(trip_id: str, prefs: SoftPreferences):
    """
    STEP 2C:
    Update trip soft constraints after memory merge
    """

    # If prefs.interest_weights is somehow empty but merged_preferences was passed inside it
    interest_weights = prefs.interest_weights
    
    # We must ensure it's a valid dict for JSONB
    if not isinstance(interest_weights, dict):
        interest_weights = {}

    payload = {
        "interest_weights": interest_weights,
        "pace_preference": prefs.pace_preference,
        "crowd_tolerance": prefs.crowd_tolerance,
        "cost_sensitivity": prefs.cost_sensitivity,
        "explanation": prefs.explanation,
    }

    sb.table("trip_soft_constraints") \
        .update(payload) \
        .eq("trip_id", trip_id) \
        .execute()
    
# next part functions
def build_implicit_inference_prompt(
    hard_constraints: dict,
    soft_constraints: dict
) -> str:
    return f"""
You are a travel preference inference agent.

Given:
HARD CONSTRAINTS:
{hard_constraints}

EXPLICIT + MEMORY-BASED SOFT CONSTRAINTS:
{soft_constraints}

Infer ONLY reasonable implicit preferences.
Rules:
- Do NOT override explicit preferences
- Infer softly (0.3–0.6 range)
- Be conservative
- Output JSON only

Expected JSON schema:
{{
  "pace_preference": string | null,
  "cost_sensitivity": number | null,
  "crowd_tolerance": number | null,
  "visit_duration_preference": {{
      "short": number,
      "half_day": number,
      "full_day": number
  }},
  "explanation": string
}}
"""

import json
import re

def safe_json_parse(text: str) -> dict:
    print("LLM response for implicit inference:", text)
    json_match = re.search(r"\{.*\}", text, re.DOTALL)
    if not json_match:
        raise ValueError("No JSON found in LLM response")
    ans = json.loads(json_match.group(), strict=False)
    print("Parsed JSON:", ans)
    return ans

def infer_implicit_soft_constraints(
    hard_constraints: dict,
    current_soft_constraints: dict
) -> dict:
    prompt = build_implicit_inference_prompt(
        hard_constraints,
        current_soft_constraints
    )

    llm_response = call_mistral_small(prompt)
    print("Raw LLM response:", llm_response)
    inferred = safe_json_parse(llm_response)

    return inferred

def merge_implicit_preferences(
    current: dict,
    implicit: dict
) -> dict:
    explanation = current.get("explanation", "") + " | " + implicit.get("explanation", "")
    
    # Ensure interest weights are preserved
    if "interest_weights" not in current and "merged_preferences" in current:
        current["interest_weights"] = current["merged_preferences"].get("interest_weights", {})
    if "interest_weights" not in current:
        current["interest_weights"] = {}

    for field in ["pace_preference", "cost_sensitivity", "crowd_tolerance"]:
        if current.get(field) is None and implicit.get(field) is not None:
            current[field] = implicit[field]

    if implicit.get("visit_duration_preference"):
        current["visit_duration_preference"] = implicit["visit_duration_preference"]

    current["explanation"] = explanation
    return current


def extract_and_merge_all_preferences(
    user_text: str,
    memory_rows: list,
    hard_constraints: dict
) -> dict:
    prompt = f"""You are a travel preference extraction and reconciliation agent.

In ONE pass, you must:
1. Extract explicit preferences from the user's text.
2. Fill missing fields from the user's long-term memory (explicit text overrides memory). Do NOT invent new interests, only use what is explicitly stated or in memory.
3. Infer implicit preferences from the hard constraints (e.g. tight budget -> high cost sensitivity, short trip -> fast pace). 

User text:
"{user_text}"

User long-term memory:
{memory_rows}

Hard constraints:
{hard_constraints}

IMPORTANT RULES:
- Output must be valid JSON ONLY
- Do NOT use words like "low", "medium", or "high" for preferences. Use numeric values only (0.0 to 1.0).
- "pace_preference" must be one of: "relaxed", "moderate", "fast", or null.
- "visit_duration_preference" must be a dict with "short", "half_day", "full_day" numeric values.

Expected JSON schema:
{{
  "interest_weights": {{ "<interest>": <float 0.0-1.0> }},
  "pace_preference": "relaxed | moderate | fast | null",
  "crowd_tolerance": <float 0.0-1.0 or null>,
  "cost_sensitivity": <float 0.0-1.0 or null>,
  "visit_duration_preference": {{
      "short": <float>,
      "half_day": <float>,
      "full_day": <float>
  }},
  "explanation": "<short natural language explanation of how you merged explicitly stated preferences, memory, and inferred from hard constraints>"
}}

Return JSON only. No explanations outside JSON.
"""
    response = call_mistral_small(prompt)
    data = safe_json_parse(response)
    print("Unified extracted and merged preferences:", data)
    return data

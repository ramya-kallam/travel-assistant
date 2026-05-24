def build_poi_intent_prompt(hard, soft):
    return f"""
You are a travel planning assistant.

User context:
Hard constraints:
- Budget max: {hard.get("budget_max")}
- Travelers: {hard.get("travelers")}
- Must exclude: {hard.get("must_exclude")}

Soft preferences:
- Interests: {soft.get("interest_weights")}
- Pace: {soft.get("pace_preference")}
- Crowd tolerance: {soft.get("crowd_tolerance")}
- Cost sensitivity: {soft.get("cost_sensitivity")}

Task:
Generate Google Places search intents.
CRITICAL RULE: You MUST always include at least one food or dining related place type (like "restaurant", "cafe", or "food") in `place_types`, so that dining options are included for the trip.

Output STRICT JSON:
{{
  "place_types": ["museum", "park", "restaurant", "cafe"],
  "keywords": ["history", "family friendly", "free", "local cuisine"],
  "radius_km": {{
    "museum": 3,
    "park": 5
  }},
  "price_level": "low | medium | high",
  "priority_order": ["museum", "park"]
}}
don't give any explanation, only output the JSON. don't add the json word at the start also.
"""
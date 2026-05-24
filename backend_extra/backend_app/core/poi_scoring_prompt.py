def build_batch_poi_scoring_prompt(pois: list, soft: dict) -> str:
    return f"""
You are scoring places for a trip.

User preferences:
{soft}

Score each POI from 0 to 100.

Return ONLY valid JSON:
{{
  "scores": [
    {{
      "raw_poi_id": "<id>",
      "score": 0-100,
      "breakdown": {{
        "interest_match": 0-25,
        "pace_fit": 0-25,
        "crowd_fit": 0-25,
        "cost_fit": 0-25
      }}
    }}
  ]
}}

POIs:
{pois}
don't change the raw_poi_id values provided
"""
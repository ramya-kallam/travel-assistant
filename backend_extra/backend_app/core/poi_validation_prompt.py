def build_batch_poi_validation_prompt(pois: list, hard: dict) -> str:
    return f"""
You are validating places for a trip.

Hard constraints:
{hard}

For each POI below, decide if it is suitable.
Be strict.

Return ONLY valid JSON:
{{
  "results": [
    {{
      "raw_poi_id": "<id>",
      "suitable": true | false,
      "reason": "<short reason if false>"
    }}
  ]
}}

POIs:
{pois}

don't change the raw_poi_id values provided
"""

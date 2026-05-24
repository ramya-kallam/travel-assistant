from typing import Optional

def build_trip_validation_prompt(pois: list, days: int, interest_weights: Optional[dict] = None) -> str:
    if interest_weights:
        interest_str = (
            "User's stated interests (weights 0-1): " + ", ".join(
                f"{k}: {v}" for k, v in interest_weights.items()
            )
        )
    else:
        interest_str = (
            "User has not specified specific interest weights. "
            "Use a balanced default: favour a mix of dining, sightseeing/cultural, and nature/outdoor places."
        )

    min_keep = max(30, days * 8)

    return f"""
You are selecting the best set of Points of Interest (POIs) for a {days}-day trip.

{interest_str}

Goal:
- Keep AT LEAST {min_keep} POIs. The downstream Genetic Algorithm routing engine will later select the final daily schedule from this pool, so it is crucial to over-keep rather than under-keep!
- Remove POIs only if they are:
  * Truly redundant (e.g., 4 nearly identical cafes when 1-2 is enough)
  * Geographically absurd (extreme outliers far from all others)
  * Clearly misaligned with the user's stated interests
- Keep as many relevant options as possible to give the routing engine flexibility.
- Preserve variety aligned with the user's interests. Avoid keeping a set that is all food/cafes or all parks — unless the user explicitly requested that.
- If interest_weights are empty or broad, ensure the kept set spans multiple activity types (dining, sightseeing, nature, etc.).

Return ONLY JSON in this exact format:
{{
  "keep": ["<raw_poi_id>", ...],
  "remove": [
    {{ "raw_poi_id": "...", "reason": "..." }}
  ]
}}

POIs (each includes id, name, types, category, score):
{pois}

Rules:
- Do NOT change raw_poi_id values.
- You MUST keep at least {min_keep} POIs. If all are suitable, keep all of them.
- The "keep" list must contain raw_poi_id strings only.
"""

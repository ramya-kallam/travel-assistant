def build_batch_poi_validate_and_score_prompt(pois: list, hard: dict, soft: dict) -> str:
    destination = hard.get("destination", "the destination")
    num_days = hard.get("num_days", 3)
    interest_weights = soft.get("interest_weights", {})

    if interest_weights:
        interest_context = (
            "The user's interest weights are: " +
            ", ".join(f"{k}: {v}" for k, v in interest_weights.items()) +
            ". Score higher for POIs that match these interests."
        )
    else:
        interest_context = (
            "The user has not specified particular interests. "
            "Score a diverse mix of place types fairly — sightseeing/cultural, nature/parks, "
            "and dining should all score in the 55–75 range unless there is a clear reason to differ. "
            "Do NOT systematically score food/cafes higher than museums, parks, or attractions."
        )

    return f"""
You are evaluating places for a {num_days}-day trip to {destination}.

Step 1 — Validation:
Use ONLY hard constraints to decide if a POI must be rejected.
Reject a POI only if it violates a true deal-breaker (e.g., permanently closed, unsafe, outside destination, age-restricted when not allowed).
Do NOT reject a POI just because it does not match preferences.

Step 2 — Scoring:
For all suitable POIs, score them 0–100 based on how well they fit user preferences.
If a POI is rejected, set score to null and provide a short reason.

Hard constraints (deal-breakers only):
{hard}

User preferences (used only for scoring, not rejection):
{soft}

{interest_context}

Scoring guidelines:
- Use the FULL range: most POIs should score between 45 and 80.
- Reserve scores below 30 only for places that actively clash with stated preferences.
- Reserve scores above 85 only for places that are an excellent, direct match.
- A good {num_days}-day itinerary needs VARIETY — score different types of places fairly.
  Do not cluster all high scores on one category (e.g., all cafes scoring 75+ while museums score 40).
- Consider variety — a good itinerary needs multiple types of places each day.
- Do NOT cluster all scores near 0 or 100; spread them across the realistic 45–80 band.

Return ONLY valid JSON in the format below.
It MUST be a flat dictionary mapping each POI's `raw_poi_id` directly to its integer score (0-100).
If a POI is NOT suitable, return a score of 0.
Do NOT return a list. Do NOT return an object with a "results" key. Just the flat dictionary.

{{
  "<raw_poi_id>": 85,
  "<raw_poi_id>": 0,
  "<another_poi_id>": 60
}}

POIs:
{pois}

Important rules:
- Do NOT change raw_poi_id values. Use the exact string provided.
- Only return a score of 0 if it clearly violates a hard constraint.
- Nearly all POIs should be suitable (score > 0) unless they clearly violate a hard constraint.
- Aim for a realistic score distribution: most scores should fall between 45 and 80.
- Ensure a spread of categories in the top scores — do not let food dominate if the user has not asked for food-only.
"""

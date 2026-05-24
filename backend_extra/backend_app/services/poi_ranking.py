from backend_app.core.supabase_client import sb
from datetime import date
from backend_app.agents.state.trip_state import TripState


def rank_pois(trip_id: str, state: TripState, min_score: int = 40, multiplier: int = 15):
    # scores = (
    #     sb.table("poi_scores")
    #     .select("raw_poi_id, score")
    #     .eq("trip_id", trip_id)
    #     .gte("score", min_score)
    #     .order("score", desc=True)
    #     .execute()
    #     .data
    # )

    scores = [
        {
            "raw_poi_id": poi["raw_poi_id"],
            "score": poi["score"],
        }
        for poi in sorted(
            state["pois_scored"],
            key=lambda x: x.get("score", 0),
            reverse=True
        )
        if poi.get("score", 0) >= min_score
    ]

    print(f"Ranking POIs for trip_id {trip_id} with min_score {min_score}...", len(scores))

    # Read trip duration from state instead of making a DB call.
    # The previous DB fetch for start_date/end_date was never actually used
    # (days was hardcoded to 3). Use num_days from hard_constraints.
    hc = state.get("hard_constraints", {})
    days = hc.get("number_of_days") or hc.get("num_days") or 3
    try:
        days = int(days)
    except (TypeError, ValueError):
        days = 3

    limit = days * multiplier
    selected = scores[:limit]

    print("Selected POIs:", len(selected))

    # ranked_pois table write is skipped — it is not read downstream.
    # final_candidate_pois is the authoritative sink used by the GA pipeline.

    result = []
    for p in selected:
        result.append({
            "trip_id": trip_id,
            "raw_poi_id": p["raw_poi_id"],
            "score": p["score"]
        })

    state["pois_ranked"] = result
    print("POIs ranked:", len(result))

    return {
        "days": days,
        "ranked": len(selected)
    }
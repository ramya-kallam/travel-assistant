import json
from backend_app.core.supabase_client import sb
from backend_app.services.llm_client import call_gemini
from backend_app.core.poi_scoring_prompt import build_batch_poi_scoring_prompt
from backend_app.services.poi_intent_service import extract_json
from backend_app.agents.state.trip_state import TripState


def score_pois_batch(trip_id: str, state: TripState):
    soft = (
        sb.table("trip_soft_constraints")
        .select("*")
        .eq("trip_id", trip_id)
        .single()
        .execute()
        .data
    )

    pois = (
        sb.table("filtered_pois_validated")
        .select("raw_poi_id, poi_snapshot")
        .eq("trip_id", trip_id)
        .execute()
        .data
    )

    pois = state["pois_considered"]
    prompt = build_batch_poi_scoring_prompt(
        pois=[{
            "raw_poi_id": p["raw_poi_id"],
            "name": p["poi_snapshot"]["name"],
            "types": p["poi_snapshot"]["types"],
            "rating": p["poi_snapshot"]["rating"],
            "price_level": p["poi_snapshot"]["price_level"]
        } for p in pois],
        soft=soft
    )

    llm_output = call_gemini(prompt)
    scores = json.loads(extract_json(llm_output), strict=False)["scores"]

    records = [{
        "trip_id": trip_id,
        "raw_poi_id": s["raw_poi_id"],
        "score": s["score"],
        "breakdown": s["breakdown"]
    } for s in scores]

    sb.table("poi_scores").insert(records).execute()
    state["pois_scored"] = records
    print("POIs scored and stored:", records)
    return {"scored": len(records)}
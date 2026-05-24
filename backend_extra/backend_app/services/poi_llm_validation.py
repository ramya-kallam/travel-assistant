import json
from backend_app.core.supabase_client import sb
from backend_app.services.llm_client import call_gemini
from backend_app.core.poi_validation_prompt import build_batch_poi_validation_prompt
from backend_app.services.poi_intent_service import extract_json
from backend_app.agents.state.trip_state import TripState

def llm_validate_pois_batch(trip_id: str, state: TripState):
    hard = (
        sb.table("trip_hard_constraints")
        .select("*")
        .eq("trip_id", trip_id)
        .single()
        .execute()
        .data
    )

    # pois = (
    #     sb.table("filtered_pois_hard")
    #     .select("raw_poi_id, poi_snapshot")
    #     .eq("trip_id", trip_id)
    #     .execute()
    #     .data
    # )

    pois = state["pois_considered"]

    if not pois:
        raise ValueError("No POIs to validate")

    prompt = build_batch_poi_validation_prompt(
        pois=[{
            "raw_poi_id": p["raw_poi_id"],
            "name": p["poi_snapshot"]["name"],
            "types": p["poi_snapshot"]["types"],
            "rating": p["poi_snapshot"]["rating"],
            "price_level": p["poi_snapshot"]["price_level"]
        } for p in pois],
        hard=hard
    )

    llm_output = call_gemini(prompt)
    results = json.loads(extract_json(llm_output), strict=False)["results"]

    approved, rejected = [], []

    for r in results:
        if r["suitable"]:
            approved.append({
                "trip_id": trip_id,
                "raw_poi_id": r["raw_poi_id"],
                "poi_snapshot": next(
                    p["poi_snapshot"] for p in pois if p["raw_poi_id"] == r["raw_poi_id"]
                )
            })
        else:
            rejected.append({
                "trip_id": trip_id,
                "raw_poi_id": r["raw_poi_id"],
                "reasons": [r.get("reason", "llm_unsuitable")]
            })

    if approved:
        sb.table("filtered_pois_validated").insert(approved).execute()

    if rejected:
        sb.table("poi_rejections").insert(rejected).execute()

    state["pois_considered"] = approved
    print("pois considered updated after LLM validation:", state["pois_considered"])
    return {
        "validated": len(approved),
        "rejected": len(rejected)
    }
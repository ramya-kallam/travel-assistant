import json
from backend_app.core.supabase_client import sb
from backend_app.services.llm_client import call_gemini
from backend_app.core.poi_trip_validation_prompt import build_trip_validation_prompt
from backend_app.services.poi_intent_service import extract_json
from backend_app.agents.state.trip_state import TripState


def validate_trip_pois(trip_id: str, state: TripState):
    ranked_pois = state["pois_ranked"]

    # Build a lookup from pois_considered (which has full POI snapshot data)
    considered = state.get("pois_considered", [])
    poi_meta_by_id = {}
    for p in considered:
        rid = p.get("raw_poi_id")
        snap = p.get("poi_snapshot", {})
        if rid:
            poi_meta_by_id[rid] = {
                "name": snap.get("name", "Unknown"),
                "types": snap.get("types", []),
                "category": snap.get("types", ["unknown"])[0] if snap.get("types") else "unknown",
            }

    # Enrich ranked POIs with full metadata before sending to LLM
    enriched_pois = []
    for p in ranked_pois:
        rid = p["raw_poi_id"]
        meta = poi_meta_by_id.get(rid, {"name": "Unknown", "types": [], "category": "unknown"})
        enriched_pois.append({
            "raw_poi_id": rid,
            "score": p.get("score"),
            "name": meta["name"],
            "types": meta["types"],
            "category": meta["category"],
        })

    # Extract user interest_weights from soft constraints
    soft = state.get("soft_constraints", {})
    interest_weights = soft.get("interest_weights", {}) if soft else {}

    days = 3
    prompt = build_trip_validation_prompt(enriched_pois, days, interest_weights=interest_weights)
    llm_output = call_gemini(prompt)
    result = json.loads(extract_json(llm_output), strict=False)

    kept_ids = result.get("keep", [])

    # Guarantee minimum: if LLM returned fewer than max(30, days*8), just keep all ranked POIs
    min_keep = max(30, days * 8)
    if len(kept_ids) < min_keep:
        print(f"⚠️  LLM kept only {len(kept_ids)} POIs (< min {min_keep}). Keeping all {len(ranked_pois)} ranked POIs instead.")
        kept_ids = [p["raw_poi_id"] for p in ranked_pois]

    final = [{"trip_id": trip_id, "raw_poi_id": pid} for pid in kept_ids]

    state["pois_finalized"] = final
    print("finalized pois:", len(final))
    # Note: poi_ranking already inserted into final_candidate_pois; we upsert here to
    # reflect the updated validated set without duplicate key errors.
    sb.table("final_candidate_pois").delete().eq("trip_id", trip_id).execute()
    sb.table("final_candidate_pois").insert(final).execute()

    return {
        "final_count": len(final),
        "removed": len(result.get("remove", []))
    }
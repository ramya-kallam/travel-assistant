from backend_app.core.supabase_client import sb


def prepare_ga_pois(trip_id: str):
    pois = (
        sb.table("final_candidate_pois")
        .select("raw_poi_id, raw_pois(*)")
        .eq("trip_id", trip_id)
        .execute()
        .data
    )

    records = []

    for p in pois:
        poi = p["raw_pois"]
        records.append({
            "trip_id": trip_id,
            "raw_poi_id": p["raw_poi_id"],
            "visit_duration_min": 60,
            "visit_duration_max": 120,
            "estimated_cost": (poi.get("price_level") or 1) * 10,
            "lat": poi.get("lat"),
            "lng": poi.get("lng"),
            "category": poi.get("types", [None])[0]
        })

    sb.table("ga_candidate_pois").insert(records).execute()
    return {"ga_ready": len(records)}
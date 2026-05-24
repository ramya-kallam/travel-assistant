from backend_app.core.supabase_client import sb
from backend_app.agents.state.trip_state import TripState


def hard_filter_pois(trip_id: str, state: TripState):
    print(f"Hard filtering POIs for trip_id {trip_id}...")
    # ---- Read Constraints ----
    hard = (
        sb.table("trip_hard_constraints")
        .select("*")
        .eq("trip_id", trip_id)
        .single()
        .execute()
        .data
    )

    if not hard:
        raise ValueError("Hard constraints missing")

    max_price = hard.get("max_price_level")
    has_child = hard.get("has_child", False)
    excluded_types = set(hard.get("exclude_place_types", []) or [])
    if state.get("excluded_pois") is not None:
        excluded_types.update(set(state["excluded_pois"]))

    # ---- Read Raw POIs ----
    raw_pois = (
        sb.table("raw_pois")
        .select("*")
        .eq("trip_id", trip_id)
        .execute()
        .data
    )

    # if state.get("pois_raw") is not None:
    #     raw_pois = state["pois_raw"]
    if not raw_pois:
        raise ValueError("No raw POIs found")

    passed = []
    rejected = []
    print("Applying hard filters to", len(raw_pois))
    for poi in raw_pois:
        reasons = []

        # # ---- Price Check ----
        # if max_price is not None and poi.get("price_level") is not None:
        #     if poi["price_level"] > max_price:
        #         reasons.append("price_exceeds_budget")

        # # ---- Child Safety (basic heuristic) ----
        # if has_child:
        #     if "night_club" in (poi.get("types") or []):
        #         reasons.append("not_child_safe")

        # # ---- Excluded Types ----
        # if excluded_types.intersection(set(poi.get("types") or [])):
        #     reasons.append("explicitly_excluded")

        # # # ---- Opening Status ----
        # # if poi.get("is_open_now") is False:
        # #     reasons.append("currently_closed")

        # if reasons:
        #     rejected.append({
        #         "trip_id": trip_id,
        #         "raw_poi_id": poi["id"],
        #         "reasons": reasons
        #     })
        #else:
        passed.append({
            "trip_id": trip_id,
            "raw_poi_id": poi["id"],
            "poi_snapshot": poi
        })

    # ---- Store Results ----
    if passed:
        sb.table("filtered_pois_hard").insert(passed).execute()

    if rejected:
        sb.table("poi_rejections").insert(rejected).execute()

    print(f"Hard filtering completed for trip_id {trip_id}: {len(passed)} passed, {len(rejected)} rejected.")

    state["pois_considered"] = passed
    return {
        "total_raw": len(raw_pois),
        "passed": len(passed),
        "rejected": len(rejected)
    }
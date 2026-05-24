from backend_app.core.supabase_client import sb
from backend_app.routes.google_places import get_google_places_service
from backend_app.agents.state.trip_state import TripState


def fetch_raw_pois_for_trip(trip_id: str, destination: str, state: TripState):
    import time
    start_time = time.time()
    print(f"[{time.strftime('%X')}] Service: fetch_raw_pois_for_trip started for {destination}")
    # ---- Read Intent ----
    intent_row = (
        sb.table("poi_query_intents")
        .select("intent")
        .eq("trip_id", trip_id)
        .single()
        .execute()
        .data
    )

    if not intent_row:
        raise ValueError("POI query intent not found")

    intent = intent_row["intent"]
    print("Fetched POI intent for trip_id", trip_id, ":", intent)
    interests = intent.get("place_types", [])

    if not destination or not interests:
        raise ValueError("Destination or interests missing in POI intent")

    # ---- Fetch Places ----
    # New Places API (v1) returns name, rating, types, price_level,
    # lat/lng, AND real opening hours in a single concurrent call.
    # No separate enrichment step is needed.
    places_service = get_google_places_service()
    raw_places = places_service.search_places(
        destination=destination,
        interests=interests
    )

    # ---- Normalize + Store ----
    records = []
    for p in raw_places:
        records.append({
            "trip_id":      trip_id,
            "place_id":     p.get("place_id"),
            "name":         p.get("name"),
            "rating":       p.get("rating"),
            "types":        p.get("types"),
            "address":      p.get("address"),
            "lat":          p.get("geometry", {}).get("location", {}).get("lat"),
            "lng":          p.get("geometry", {}).get("location", {}).get("lng"),
            "opening_time": p.get("opening_time", 9.0),
            "closing_time": p.get("closing_time", 18.0),
            "is_open_now":  p.get("is_open_now", True),
            "price_level":  p.get("price_level"),
            "raw_payload":  p,
        })

    response = sb.table("raw_pois").upsert(records).execute()
    inserted = response.data or []

    # Use the upsert response directly — it includes server-generated UUIDs.
    # This eliminates a redundant SELECT (normalize_pois_after_fetch used to
    # immediately re-read the same rows we just inserted).
    normalized = [
        {"trip_id": trip_id, "raw_poi_id": poi["id"], "poi_snapshot": poi}
        for poi in inserted
    ]
    state["pois_considered"] = normalized
    state["pois_raw"] = records

    end_time = time.time()
    print(f"[{time.strftime('%X')}] Inserted {len(records)} raw POIs for trip_id {trip_id}")
    print(f"[{time.strftime('%X')}] Service: fetch_raw_pois_for_trip completed in {end_time - start_time:.2f} seconds.")

    return {
        "trip_id": trip_id,
        "total_fetched": len(records)
    }

def normalize_pois_after_fetch(trip_id: str, state: TripState):
    raw_pois = (
        sb.table("raw_pois")
        .select("*")
        .eq("trip_id", trip_id)
        .execute()
        .data
    )

    if not raw_pois:
        raise ValueError("No raw POIs found")

    normalized = [
        {
            "trip_id": trip_id,
            "raw_poi_id": poi["id"],   # UUID from DB
            "poi_snapshot": poi
        }
        for poi in raw_pois
    ]

    state["pois_considered"] = normalized
    return {"normalized": len(normalized)}
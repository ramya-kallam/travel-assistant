import httpx
from typing import List, Dict

class GooglePlacesService:
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base = "https://maps.googleapis.com/maps/api/place/textsearch/json"

    def _build_query(self, destination: str, interest: str) -> str:
        return f"{interest} in {destination}"

    def search_places(self, destination: str, interests: List[str]) -> List[Dict]:
        results = []
        for interest in interests:
            q = self._build_query(destination, interest)
            params = {"query": q, "key": self.api_key}

            with httpx.Client(timeout=10.0) as client:
                r = client.get(self.base, params=params)
                r.raise_for_status()
                data = r.json()

                for item in data.get("results", []):
                    results.append({
                        "place_id": item.get("place_id"),
                        "name": item.get("name"),
                        "rating": item.get("rating", 0),
                        "types": item.get("types", []),
                        "address": item.get("formatted_address"),
                    })

        # Deduplicate
        seen = {}
        for p in results:
            pid = p.get("place_id")
            if pid and pid not in seen:
                seen[pid] = p
        
        return list(seen.values())

from backend_app.core.supabase_client import sb

def fetch_raw_pois_for_trip(trip_id: str):
    # ---- Read POI Query Intent ----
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

    all_pois = []

    # ---- Fetch POIs per place type ----
    for place_type in intent.get("place_types", []):
        pois = fetch_places_by_intent(
            place_type=place_type,
            keywords=intent.get("keywords", []),
            radius_km=intent.get("radius_km", {}).get(place_type, 5),
            price_level=intent.get("price_level"),
        )

        for poi in pois:
            poi["trip_id"] = trip_id
            poi["source_place_type"] = place_type

        all_pois.extend(pois)

    # ---- Store Raw POIs (No Filtering) ----
    if all_pois:
        sb.table("raw_pois").insert(all_pois).execute()

    return {
        "trip_id": trip_id,
        "poi_count": len(all_pois)
    }

import requests
from backend_app.core.config import settings


GOOGLE_PLACES_URL = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"


def fetch_places_by_intent(
    place_type: str,
    keywords: list[str],
    radius_km: int,
    price_level: str | None
):
    params = {
        "key": settings.GOOGLE_API_KEY,
        "type": place_type,
        "radius": radius_km * 1000,
        "keyword": " ".join(keywords),
    }

    response = requests.get(GOOGLE_PLACES_URL, params=params)
    #print("Google Places API URL:", response)
    response.raise_for_status()

    results = response.json().get("results", [])
    #print(results)

    pois = []
    for r in results:
        pois.append({
            "place_id": r.get("place_id"),
            "name": r.get("name"),
            "types": r.get("types"),
            "rating": r.get("rating"),
            "user_ratings_total": r.get("user_ratings_total"),
            "price_level": r.get("price_level"),
            "lat": r["geometry"]["location"]["lat"],
            "lng": r["geometry"]["location"]["lng"],
            "is_open_now": r.get("opening_hours", {}).get("open_now"),
            "raw_payload": r
        })

    return pois
import asyncio
import httpx
from typing import List, Dict, Tuple
import os
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# Price level mapping: new Places API returns string enum, we store int 0-4
# ---------------------------------------------------------------------------
PRICE_LEVEL_MAP = {
    "PRICE_LEVEL_UNSPECIFIED": None,
    "PRICE_LEVEL_FREE": 0,
    "PRICE_LEVEL_INEXPENSIVE": 1,
    "PRICE_LEVEL_MODERATE": 2,
    "PRICE_LEVEL_EXPENSIVE": 3,
    "PRICE_LEVEL_VERY_EXPENSIVE": 4,
}

# Fields requested from the new Places API in a single Text Search call.
# This replaces the old two-step flow (textsearch → details).
# Opening hours (regularOpeningHours) is now included in the first call.
FIELD_MASK = ",".join([
    "places.id",
    "places.displayName",
    "places.rating",
    "places.types",
    "places.primaryType",
    "places.formattedAddress",
    "places.location",
    "places.priceLevel",
    "places.regularOpeningHours",
    "places.currentOpeningHours",
    "places.photos",
])


class GooglePlacesService:
    def __init__(self, api_key: str = None):
        self.api_key = os.environ.get("GOOGLE_API_KEY")
        if not self.api_key:
            raise ValueError("Google Places API key is required.")

        # New Places API endpoint — single POST call, returns all fields at once
        self.search_url = "https://places.googleapis.com/v1/places:searchText"

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _parse_opening_hours(self, regular_hours: dict) -> Tuple[float, float]:
        """
        Parse regularOpeningHours.periods (new API format) into
        (opening_time, closing_time) as decimal hours.
        Falls back to 9.0, 18.0 if no hours are available.
        """
        periods = (regular_hours or {}).get("periods", [])
        if not periods:
            return 9.0, 18.0

        first = periods[0]
        open_info  = first.get("open",  {})
        close_info = first.get("close", {})

        opening_time = open_info.get("hour",  9) + open_info.get("minute",  0) / 60.0
        closing_time = close_info.get("hour", 18) + close_info.get("minute", 0) / 60.0

        return opening_time, closing_time

    def _normalize_place(self, place: dict) -> dict:
        """
        Convert a raw new-API place object into the canonical dict format
        used by the rest of the pipeline.
        """
        regular_hours  = place.get("regularOpeningHours", {})
        current_hours  = place.get("currentOpeningHours", {})
        opening_time, closing_time = self._parse_opening_hours(regular_hours)

        price_level_str = place.get("priceLevel", "PRICE_LEVEL_MODERATE")
        price_level     = PRICE_LEVEL_MAP.get(price_level_str, 2)

        return {
            "place_id":     place.get("id"),
            "name":         place.get("displayName", {}).get("text"),
            "rating":       place.get("rating", 4.0),
            "types":        place.get("types", []),
            "address":      place.get("formattedAddress"),
            "geometry": {
                "location": {
                    "lat": place.get("location", {}).get("latitude"),
                    "lng": place.get("location", {}).get("longitude"),
                }
            },
            "price_level":    price_level,
            "opening_time":   opening_time,
            "closing_time":   closing_time,
            "is_open_now":    current_hours.get("openNow", True),
            "photos":         place.get("photos", []),
        }

    # ------------------------------------------------------------------
    # Async search — one POST per interest type, all concurrent
    # ------------------------------------------------------------------

    async def _asearch_places(self, destination: str, interests: List[str]) -> List[Dict]:
        headers = {
            "Content-Type":     "application/json",
            "X-Goog-Api-Key":   self.api_key,
            "X-Goog-FieldMask": FIELD_MASK,
        }

        async def _search_single(interest: str, client: httpx.AsyncClient) -> List[Dict]:
            body = {
                "textQuery":      f"{interest} in {destination}",
                "languageCode":   "en",
                "maxResultCount": 20,
            }
            try:
                r = await client.post(self.search_url, json=body, headers=headers)
                r.raise_for_status()
                data = r.json()

                if "error" in data:
                    print(f"❌ API error for '{interest}': {data['error'].get('message')}")
                    return []

                return [self._normalize_place(p) for p in data.get("places", [])]

            except Exception as e:
                print(f"❌ Error searching '{interest} in {destination}': {e}")
                return []

        async with httpx.AsyncClient(timeout=30.0) as client:
            tasks        = [_search_single(i, client) for i in interests]
            results_list = await asyncio.gather(*tasks, return_exceptions=True)

            all_results = []
            for res in results_list:
                if isinstance(res, list):
                    all_results.extend(res)

            # Deduplicate by place_id
            seen = {}
            for p in all_results:
                pid = p.get("place_id")
                if pid and pid not in seen:
                    seen[pid] = p

            print(
                f"✅ Found {len(seen)} unique places for '{destination}' "
                f"(New Places API — opening hours included, no enrichment step needed)"
            )
            return list(seen.values())

    # ------------------------------------------------------------------
    # Public sync wrapper (handles both running-loop and fresh-loop cases)
    # ------------------------------------------------------------------

    def search_places(self, destination: str, interests: List[str]) -> List[Dict]:
        print(f"Searching places in {destination} for {len(interests)} interest types (New Places API v1)")
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                return executor.submit(
                    lambda: asyncio.run(self._asearch_places(destination, interests))
                ).result()
        else:
            return asyncio.run(self._asearch_places(destination, interests))

    # ------------------------------------------------------------------
    # enrich_places_with_details — NO LONGER NEEDED.
    # The new Places API returns opening hours, price_level, and all other
    # fields in the same search call. Kept as a no-op for compatibility
    # in case anything still calls it.
    # ------------------------------------------------------------------

    def enrich_places_with_details(self, places: List[Dict]) -> List[Dict]:
        print("ℹ️  enrich_places_with_details is a no-op — new API already returns all fields.")
        return places

    def get_place_details(self, place_id: str) -> Dict:
        """Legacy method stub — not used in current pipeline."""
        return {}


def get_google_places_service() -> GooglePlacesService:
    return GooglePlacesService()

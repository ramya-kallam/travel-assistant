from typing import List, Dict

class SimplePlanner:
    def __init__(self, places_per_day: int = 2):
        self.places_per_day = places_per_day

    def create_itinerary(self, places: List[Dict], days: int) -> Dict:
        # Sort by highest rating first
        sorted_places = sorted(
            places,
            key=lambda x: (x.get("rating", 0), x.get("name", "")),
            reverse=True,
        )

        itinerary = {}
        index = 0

        for day in range(1, days + 1):
            key = f"Day {day}"
            itinerary[key] = []

            for _ in range(self.places_per_day):
                if index < len(sorted_places):
                    itinerary[key].append(sorted_places[index]["name"])
                    index += 1

        return itinerary

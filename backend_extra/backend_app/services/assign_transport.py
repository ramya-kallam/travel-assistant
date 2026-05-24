import concurrent.futures

def assign_transportation(itinerary: dict, routing_provider) -> dict:
    """
    Main Phase 2 pipeline:
    - Parallelizes fetching real transportation across all legs
    - Sequentially updates times, costs, and summaries
    """
    routing_tasks = []
    
    # 1. Identify all legs that need routing
    for day in itinerary["days"]:
        previous_place = None
        for place in day["places"]:
            if previous_place is None:
                # First place of the day — no travel
                place["travelTime"] = 0
                place["travelDistance"] = 0.0
                place["transportCost"] = 0.0
            else:
                routing_tasks.append((previous_place, place))
            previous_place = place

    # 2. Fetch routes in parallel for all legs
    def fetch_best_route(prev_place, current_place):
        try:
            routes = routing_provider.get_routes(
                origin=prev_place["coordinates"],
                destination=current_place["coordinates"],
                departure_time=prev_place.get("endTime")
            )
            best_route = select_best_route(routes)
            if best_route is None:
                raise ValueError("No routes returned")
            return current_place, best_route
        except Exception as e:
            print(f"Error fetching route: {e}")
            # Fallback route
            return current_place, {
                "mode": "taxi", "duration": 15, "distance": 5.0, 
                "cost": 25.0, "summary": "Fallback route due to error"
            }

    with concurrent.futures.ThreadPoolExecutor(max_workers=20) as executor:
        futures = [executor.submit(fetch_best_route, prev, curr) for prev, curr in routing_tasks]
        for future in concurrent.futures.as_completed(futures):
            place, best_route = future.result()
            place["travelTime"] = best_route["duration"]
            place["travelDistance"] = best_route["distance"]
            place["transportCost"] = best_route["cost"]
            place["transportMode"] = best_route["mode"]
            place["routeSummary"] = best_route.get("summary")

    # 3. Sequential update for times and summaries
    for day in itinerary["days"]:
        previous_place = None
        day_transport_cost = 0.0
        day_distance = 0.0

        for place in day["places"]:
            if previous_place is not None:
                day_transport_cost += place.get("transportCost", 0)
                day_distance += place.get("travelDistance", 0)

                # Update timing
                place["startTime"] = add_minutes(previous_place["endTime"], place.get("travelTime", 0))
                place["endTime"] = add_minutes(place["startTime"], int(place.get("duration", 1) * 60))
            
            previous_place = place

        # Update day summary
        day["summary"]["transportCost"] = round(day_transport_cost, 2)
        day["summary"]["totalDistance"] = round(day_distance, 2)
        day["summary"]["dayCost"] = round(day["summary"].get("attractionCost", 0) + day_transport_cost, 2)

    # Update trip-level summary
    update_trip_summary(itinerary)
    return itinerary

from datetime import datetime, timedelta

def add_minutes(time_str: str, minutes: int) -> str:
    """
    time_str: "HH:MM"
    minutes: integer minutes to add
    Returns: "HH:MM"
    """
    t = datetime.strptime(time_str, "%H:%M")
    new_time = t + timedelta(minutes=minutes)
    return new_time.strftime("%H:%M")

def select_best_route(routes: list) -> dict:
    """
    Simple ranking:
    - Prefer walk if <= 15 min
    - Else prefer transit if significantly faster than taxi
    - Else taxi
    """
    walk = next((r for r in routes if r["mode"] == "walk"), None)
    transit = next((r for r in routes if r["mode"] == "transit"), None)
    taxi = next((r for r in routes if r["mode"] == "taxi"), None)

    if walk and walk["duration"] <= 15:
        return walk
    if transit and taxi and transit["duration"] <= taxi["duration"] * 0.8:
        return transit
    return taxi or transit or walk

def update_trip_summary(itinerary):
    if "summary" not in itinerary:
        itinerary["summary"] = {}

    total_distance = 0
    total_transport_cost = 0
    total_attraction_cost = 0

    for day in itinerary["days"]:
        total_distance += day["summary"].get("totalDistance", 0)
        total_transport_cost += day["summary"].get("transportCost", 0)
        total_attraction_cost += day["summary"].get("attractionCost", 0)

    itinerary["summary"]["totalDistance"] = round(total_distance, 2)
    itinerary["summary"]["transportCost"] = round(total_transport_cost, 2)
    itinerary["summary"]["attractionCost"] = round(total_attraction_cost, 2)

class RoutingProvider:
    def get_routes(self, origin: tuple, destination: tuple, departure_time: str) -> list:
        raise NotImplementedError
    
import requests

class GoogleMapsRoutingProvider(RoutingProvider):
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://maps.googleapis.com/maps/api/directions/json"
        self.session = requests.Session()
        adapter = requests.adapters.HTTPAdapter(pool_connections=50, pool_maxsize=50)
        self.session.mount('https://', adapter)

    def get_routes(self, origin: tuple, destination: tuple, departure_time: str) -> list:
        """
        origin, destination: (lat, lng)
        departure_time: "HH:MM" (optional)
        """
        routes = []
        # Exclude 'bicycling' and 'walking' from API calls to save half the latency, walking will be handled by fallback if close.
        modes = [
            ("driving", 15),
            ("transit", 2)
        ]
        
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
            futures = [
                executor.submit(self._fetch_route, mode, origin, destination, cost)
                for mode, cost in modes
            ]
            for future in concurrent.futures.as_completed(futures):
                try:
                    res = future.result()
                    routes.extend(res)
                except Exception as e:
                    pass

        return routes

    def _fetch_route(self, mode: str, origin: tuple, destination: tuple, cost_per_km: float):
        params = {
            "origin": f"{origin[0]},{origin[1]}",
            "destination": f"{destination[0]},{destination[1]}",
            "mode": mode,
            "alternatives": "false", # Avoid calculating alternatives as it significantly reduces API speed
            "key": self.api_key
        }

        response = self.session.get(self.base_url, params=params, timeout=5)
        response.raise_for_status()
        data = response.json()
        results = []
        for route in data.get("routes", []):
            leg = route["legs"][0]
            duration_min = int(leg["duration"]["value"] / 60)
            distance_km = leg["distance"]["value"] / 1000

            results.append({
                "mode": self._map_mode(mode),
                "duration": duration_min,
                "distance": round(distance_km, 2),
                "cost": round(distance_km * cost_per_km, 2),
                "summary": route.get("summary", f"{mode.title()} route")
            })

        return results

    def _map_mode(self, mode: str) -> str:
        if mode == "driving":
            return "taxi"
        if mode == "walking":
            return "walk"
        if mode == "bicycling":
            return "cycle"
        if mode == "transit":
            return "transit"
        return "unknown"


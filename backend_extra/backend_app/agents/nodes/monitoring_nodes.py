from backend_app.agents.state.replanning_state import ItineraryState, WeatherEvent, TrafficEvent, POIStatusEvent, ScheduleDeviation, GOOGLE_API_KEY, OPENWEATHER_API_KEY, USE_REAL_WEATHER, MOCK_WEATHER_EVENT, UserAction
from datetime import datetime, timedelta
import requests
from typing import List
import random

import math

def calculate_distance(lat1, lon1, lat2, lon2):
    R = 6371  # Radius of earth in km
    dLat = math.radians(lat2 - lat1)
    dLon = math.radians(lon2 - lon1)
    a = math.sin(dLat/2) * math.sin(dLat/2) + \
        math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * \
        math.sin(dLon/2) * math.sin(dLon/2)
    c = 2 * math.asin(math.sqrt(a))
    return R * c

class MonitoringNodes:
    """All monitoring nodes for the LangGraph"""

    @staticmethod
    def location_tracker(state: ItineraryState) -> ItineraryState:
        """Track user's current GPS location and determine commuting status"""
        print(f"📍 Tracking location for trip {state['trip_id']}")
        print("From location tracker, state:", state.get('user_current_location'))
        
        current_day = state['current_itinerary'].days[state['current_day_number'] - 1]

        if state['current_poi_index'] < len(current_day.places):
            current_poi = current_day.places[state['current_poi_index']]
            
            # Use the live tracked location from the tracker if available
            user_loc = state.get('user_current_location')
            if user_loc and 'lat' in user_loc and 'lng' in user_loc:
                user_lat = user_loc['lat']
                user_lng = user_loc['lng']
            else:
                # Fallback purely for safety if no updates arrived yet
                user_lat = 32.2432
                user_lng = 77.1892
                state['user_current_location'] = {'lat': user_lat, 'lng': user_lng, 'timestamp': datetime.now()}
            
            # Fetch POI coordinates (fallback to Manali if missing)
            poi_lat = getattr(current_poi, 'lat', None) or (getattr(current_poi, 'coordinates', {}) or {}).get('lat', 32.2432)
            poi_lng = getattr(current_poi, 'lng', None) or (getattr(current_poi, 'coordinates', {}) or {}).get('lng', 77.1892)
            
            try:
                distance_km = calculate_distance(user_lat, user_lng, getattr(current_poi, 'lat', poi_lat), getattr(current_poi, 'lng', poi_lng))
                if distance_km > 0.15:
                    state['user_status'] = 'COMMUTING'
                    print(f"[Location Tracker] User is {distance_km:.2f}km away from {current_poi.name}. Tracking traffic.")
                else:
                    state['user_status'] = 'AT_LOCATION'
                    print(f"[Location Tracker] Distance is {distance_km:.2f}km. User arrived at {current_poi.name}.")
            except Exception as e:
                print(f"[Location Tracker] Error in Geofencing: {e}")
                state['user_status'] = 'UNKNOWN'

        state['last_update_timestamp'] = datetime.now()
        state['current_node'] = 'location_tracker'
        return state

    @staticmethod
    def weather_monitor(state: ItineraryState) -> ItineraryState:
        """Monitor weather conditions – now with real OpenWeatherMap One Call 3.0 data"""
        print(f"🌤️ Checking weather for trip {state['trip_id']}")

        current_time = datetime.now()

        # ────────────────────────────────────────────────
        # Get user location (fallback if missing)
        # ────────────────────────────────────────────────
        location = state.get('user_current_location', {})
        lat = location.get('lat', 32.2432)   # default Manali
        lon = location.get('lng', 77.1892)

        weather_events: List[WeatherEvent] = state.get("active_weather_events", [])

        if USE_REAL_WEATHER:
            try:
                url = (
                    f"https://api.openweathermap.org/data/2.5/weather"
                    f"?lat={lat}&lon={lon}"
                    f"&exclude=minutely,daily,alerts"   # we need current + hourly
                    f"&appid={OPENWEATHER_API_KEY}"
                    f"&units=metric"
                )

                response = requests.get(url, timeout=12)
                response.raise_for_status()
                data = response.json()
                print("OpenWeather API call successful",data)

                print("Real weather API call successful")

                # ────────────────────────────────
                # Current weather
                # ────────────────────────────────
                if "current" in data:
                    curr = data["current"]
                    temp = curr.get("temp", 15.0)
                    wind = curr.get("wind_speed", 5.0)
                    condition = curr["weather"][0]["main"].lower() if curr.get("weather") else "clear"
                    rain_1h = curr.get("rain", {}).get("1h", 0.0)

                    # Simple severity logic
                    severity = "low"
                    if rain_1h > 2 or "rain" in condition or "storm" in condition:
                        severity = "medium" if rain_1h < 7 else "severe"

                    # Create event (duration ~3 hours as approximation)
                    event = WeatherEvent(
                        severity=severity,
                        condition=condition,
                        temperature=temp,
                        precipitation_probability=0.0,       # not in current – see hourly below
                        wind_speed=wind,
                        affected_areas=["Manali area"],     # can improve with reverse geocoding later
                        start_time=datetime.fromtimestamp(curr["dt"]),
                        end_time=datetime.fromtimestamp(curr["dt"]) + timedelta(hours=3),
                        source="openweathermap_3.0_current"
                    )
                    weather_events.append(event)

                # ────────────────────────────────
                # Hourly – best source for pop (probability)
                # Look at next 1–3 hours
                # ────────────────────────────────
                if "hourly" in data and len(data["hourly"]) > 0:
                    for h in data["hourly"][:3]:  # next 3 hours
                        dt = datetime.fromtimestamp(h["dt"])
                        pop = h.get("pop", 0.0)          # 0.0–1.0
                        if pop > 0.4:                    # only if meaningful probability
                            condition = h["weather"][0]["main"].lower() if h.get("weather") else "clouds"
                            severity = "medium" if pop > 0.7 else "low"

                            event = WeatherEvent(
                                severity=severity,
                                condition=condition,
                                temperature=h.get("temp", 15.0),
                                precipitation_probability=pop,   # ← this is the real value!
                                wind_speed=h.get("wind_speed", 5.0),
                                affected_areas=["Manali area"],
                                start_time=dt,
                                end_time=dt + timedelta(hours=1),
                                source="openweathermap_3.0_hourly"
                            )
                            weather_events.append(event)

            except Exception as e:
                print(f"⚠️  OpenWeather API failed: {e}")
                print("→ falling back to mock weather")
                if not any(e.source == "mock" for e in weather_events):
                    weather_events.append(MOCK_WEATHER_EVENT)

        else:
            # No API key → mock
            print("No API key → using simulated weather")
            if not any(e.source == "mock" for e in weather_events):
                weather_events.append(MOCK_WEATHER_EVENT)

        # ────────────────────────────────────────────────
        # Deduplicate & update state (avoid adding same event many times)
        # ────────────────────────────────────────────────
        existing_conditions = {(e.condition, e.start_time) for e in weather_events if hasattr(e, 'condition')}
        unique_events = []
        for ev in weather_events:
            key = (getattr(ev, 'condition', ''), getattr(ev, 'start_time', None))
            if key not in existing_conditions:
                unique_events.append(ev)
                existing_conditions.add(key)

        state["active_weather_events"] = unique_events

        state['current_node'] = 'weather_monitor'
        print("From weather (updated events count:", len(state["active_weather_events"]), ")")
        # print(state)

        return state

    import random
    @staticmethod
    def traffic_monitor(state: ItineraryState) -> ItineraryState:
        """Monitor traffic conditions – now with real Google Maps Directions API"""
        print(f"🚦 Checking traffic for trip {state['trip_id']}")

        # ────────────────────────────────────────────────
        # Get current and next POI
        # ────────────────────────────────────────────────
        current_day = state['current_itinerary'].days[state['current_day_number'] - 1]

        if state['current_poi_index'] >= len(current_day.places) - 1:
            print("No next POI → skipping traffic check")
            state['current_node'] = 'traffic_monitor'
            print("From traffic", state)
            return state

        current_poi = current_day.places[state['current_poi_index']]
        next_poi = current_day.places[state['current_poi_index'] + 1]

        # ────────────────────────────────────────────────
        # Use real coordinates (you need to add lat/lng to POI model)
        # If not present → fallback to simulation
        # ────────────────────────────────────────────────
        origin_lat = getattr(current_poi, 'lat') or (getattr(current_poi, 'coordinates', {}) or {}).get('lat', 32.2432)
        origin_lon = getattr(current_poi, 'lng') or (getattr(current_poi, 'coordinates', {}) or {}).get('lng', 77.1892)

        dest_lat = getattr(next_poi, 'lat') or (getattr(next_poi, 'coordinates', {}) or {}).get('lat', 32.2432)
        dest_lon = getattr(next_poi, 'lng') or (getattr(next_poi, 'coordinates', {}) or {}).get('lng', 77.1892)
        use_real_traffic = bool(GOOGLE_API_KEY)

        if use_real_traffic:
            try:
                print(f"Checking real traffic: {current_poi.name} → {next_poi.name}")
                print(f"Coords: {origin_lat},{origin_lon} → {dest_lat},{dest_lon}")

                url = "https://maps.googleapis.com/maps/api/directions/json"
                params = {
                    'origin': f"{origin_lat},{origin_lon}",
                    'destination': f"{dest_lat},{dest_lon}",
                    'key': GOOGLE_API_KEY,
                    'departure_time': 'now',
                    'mode': 'driving'
                }

                response = requests.get(url, params=params, timeout=8)
                response.raise_for_status()
                data = response.json()
                print(data)
                if data['status'] != 'OK':
                    raise ValueError(f"API error: {data.get('status')} - {data.get('error_message')}")

                leg = data['routes'][0]['legs'][0]

                normal_duration_sec = leg['duration']['value']
                traffic_duration_sec = leg.get('duration_in_traffic', leg['duration'])['value']

                normal_min = normal_duration_sec / 60
                traffic_min = traffic_duration_sec / 60
                delay_min = traffic_min - normal_min

                # Classify
                if delay_min <= 2:
                    severity = "low"
                    condition = "light"
                elif delay_min <= 10:
                    severity = "low"
                    condition = "normal"
                elif delay_min <= 25:
                    severity = "medium"
                    condition = "heavy"
                else:
                    severity = "high"
                    condition = "severe"

                traffic_event = TrafficEvent(
                    severity=severity,
                    delay_minutes=round(delay_min),
                    affected_route=f"{current_poi.name} to {next_poi.name}",
                    from_location=current_poi.name,
                    to_location=next_poi.name,
                    cause=condition.capitalize() + " traffic",
                    timestamp=datetime.now(),
                    source="google_directions_api",
                    extra_info={
                        "distance_km": round(leg['distance']['value'] / 1000, 1),
                        "normal_duration_min": round(normal_min),
                        "traffic_duration_min": round(traffic_min)
                    }
                )

                print("traffic event",traffic_event)
                # Only add if meaningful delay
                if delay_min > 3:
                    state['active_traffic_events'].append(traffic_event)
                    print(f"→ Real delay detected: {delay_min:.1f} min ({condition})")

                else:
                    print("→ No significant delay")

            except Exception as e:
                print(f"Google Maps API failed: {e}")
                print("→ falling back to simulation")

                # Fall back to your original random simulation
                if random.random() < 0.3:
                    delay = random.randint(10, 45)
                    traffic_event = TrafficEvent(
                        severity="medium" if delay > 20 else "low",
                        delay_minutes=delay,
                        affected_route=f"{current_poi.name} to {next_poi.name}",
                        from_location=current_poi.name,
                        to_location=next_poi.name,
                        cause="congestion (simulated fallback)",
                        timestamp=datetime.now(),
                        source="simulation"
                    )
                    state['active_traffic_events'].append(traffic_event)

        else:
            # No key → pure simulation (your original logic)
            print("No API key → using simulated traffic")
            if random.random() < 0.3:
                delay = random.randint(10, 45)
                traffic_event = TrafficEvent(
                    severity="medium" if delay > 20 else "low",
                    delay_minutes=delay,
                    affected_route=f"{current_poi.name} to {next_poi.name}",
                    from_location=current_poi.name,
                    to_location=next_poi.name,
                    cause="congestion",
                    timestamp=datetime.now(),
                    source="simulation"
                )
                state['active_traffic_events'].append(traffic_event)

        state['current_node'] = 'traffic_monitor'
        print("From traffic", state)
        return state

    @staticmethod
    def poi_status_checker(state: ItineraryState) -> ItineraryState:
        """Check POI opening hours and current status"""
        print(f"🏛️ Checking POI status for trip {state['trip_id']}")

        # In production: Call Google Places API for real-time data
        current_day = state['current_itinerary'].days[state['current_day_number'] - 1]

        # Check upcoming POIs in current day
        for i, poi in enumerate(current_day.places[state['current_poi_index']:]):
            # Simulate status check
            # In production: actual API call

            # Example: 10% chance POI has issue
            import random
            if random.random() < 0.1:
                status_event = POIStatusEvent(
                    poi_name=poi.name,
                    status="crowded",
                    wait_time_minutes=random.randint(30, 90),
                    timestamp=datetime.now(),
                    source="google_places"
                )
                state['active_poi_status'].append(status_event)

        state['current_node'] = 'poi_status_checker'
        print("From poi status", state)
        return state

    @staticmethod
    def schedule_analyzer(state: ItineraryState) -> ItineraryState:
        """Analyze if user is on schedule"""
        print(f"⏰ Analyzing schedule for trip {state['trip_id']}")

        current_time = datetime.now()
        current_day = state['current_itinerary'].days[state['current_day_number'] - 1]

        if state['current_poi_index'] < len(current_day.places):
            current_poi = current_day.places[state['current_poi_index']]

            # Parse expected time
            expected_time = datetime.strptime(current_poi.startTime, "%H:%M").replace(
                year=current_time.year,
                month=current_time.month,
                day=current_time.day
            )

            # Calculate deviation
            time_diff = (current_time - expected_time).total_seconds() / 60

            if abs(time_diff) > 15:  # More than 15 minutes off
                deviation = ScheduleDeviation(
                    deviation_type="running_late" if time_diff > 0 else "running_early",
                    minutes_difference=int(abs(time_diff)),
                    current_poi_index=state['current_poi_index'],
                    day_number=state['current_day_number'],
                    current_location=state['user_current_location'] or {},
                    expected_location={'poi': current_poi.name},
                    timestamp=current_time
                )
                state['schedule_deviations'].append(deviation)

        state['current_node'] = 'schedule_analyzer'
        print("From schedule", state)
        return state

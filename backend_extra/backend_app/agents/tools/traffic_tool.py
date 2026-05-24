# backend_app/tools/traffic_tool.py

from langchain.tools import tool
import requests

@tool
def check_traffic(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float,
    departure_time: str = 'now'
) -> dict:
    """
    Check real-time or predictive traffic conditions between two locations.
    Returns travel time with traffic.

    Args:
        origin_lat: Starting point latitude
        origin_lon: Starting point longitude
        dest_lat: Destination latitude
        dest_lon: Destination longitude
        departure_time: 'now' or a UNIX timestamp (in seconds) for predictive traffic
    """
    import os
    api_key = os.environ.get("GOOGLE_API_KEY")
    url = "https://maps.googleapis.com/maps/api/directions/json"

    params = {
        'origin': f"{origin_lat},{origin_lon}",
        'destination': f"{dest_lat},{dest_lon}",
        'key': api_key,
        'departure_time': departure_time,
        'mode': 'driving'
    }

    try:
        response = requests.get(url, params=params, timeout=5)
        data = response.json()

        if data['status'] == 'OK':
            leg = data['routes'][0]['legs'][0]

            normal_duration = leg['duration']['value'] / 60  # minutes
            traffic_duration = leg.get('duration_in_traffic', {}).get('value', normal_duration * 60) / 60

            delay_ratio = traffic_duration / normal_duration if normal_duration > 0 else 1.0

            # Classify traffic
            if delay_ratio < 1.1:
                condition = 'light'
            elif delay_ratio < 1.3:
                condition = 'normal'
            elif delay_ratio < 1.6:
                condition = 'heavy'
            else:
                condition = 'severe'

            return {
                'distance_km': leg['distance']['value'] / 1000,
                'normal_duration_minutes': normal_duration,
                'traffic_duration_minutes': traffic_duration,
                'traffic_condition': condition,
                'delay_minutes': traffic_duration - normal_duration
            }
        else:
            return {'error': 'Traffic API failed', 'traffic_condition': 'unknown'}

    except Exception as e:
        return {'error': str(e), 'traffic_condition': 'unknown'}

@tool
def find_alternative_route(
    origin_lat: float,
    origin_lon: float,
    dest_lat: float,
    dest_lon: float
) -> dict:
    """
    Find alternative routes to avoid traffic.

    Args:
        origin_lat: Starting point latitude
        origin_lon: Starting point longitude
        dest_lat: Destination latitude
        dest_lon: Destination longitude
    """
    import os
    api_key = os.environ.get("GOOGLE_API_KEY")
    url = "https://maps.googleapis.com/maps/api/directions/json"

    params = {
        'origin': f"{origin_lat},{origin_lon}",
        'destination': f"{dest_lat},{dest_lon}",
        'key': api_key,
        'alternatives': 'true',
        'departure_time': 'now',
        'mode': 'driving'
    }

    try:
        response = requests.get(url, params=params, timeout=5)
        data = response.json()
        print(data)

        if data['status'] == 'OK':
            routes = []
            for idx, route in enumerate(data['routes'][:3]):  # Max 3 alternatives
                leg = route['legs'][0]
                routes.append({
                    'route_number': idx + 1,
                    'distance_km': leg['distance']['value'] / 1000,
                    'duration_minutes': leg.get('duration_in_traffic', leg['duration']).get('value') / 60,
                    'summary': route['summary']
                })

            return {'alternative_routes': routes}
        else:
            return {'error': 'No alternatives found'}

    except Exception as e:
        return {'error': str(e)}
    
import numpy as np
from backend_app.routes.google_places import GooglePlacesService
from backend_app.core.config import settings
from backend_app.routes.ga_planner import Place

places_service = GooglePlacesService(settings.GOOGLE_API_KEY)
def fetch_places_from_google(place_name, preferences=None):
    """
    Fetch places using your existing google_places.py implementation
    """
    # Use your existing Google Places API function
    places_data = places_service.search_places(place_name, preferences)  # Adjust based on your actual function name
    return places_data

def create_place_objects(places_data):
    """
    Convert raw Google Places data to Place objects for GA
    """
    places = []
    i = 0
    for place in places_data:
        place_obj = Place(
            id=i,
            name=place.get('name', 'Unknown'),
            lat=place['geometry']['location']['lat'],
            lon=place['geometry']['location']['lng'],
            category=place.get('type', 'attraction'),
            opening_time=float(place.get('opening_time', 9.0)),
            closing_time=float(place.get('closing_time', 18.0)),
            visit_duration=float(place.get('visit_duration', 3.0)),
            popularity=float(place.get('rating', 4.0)),
            optimal_time=place.get('optimal_time', 'morning'),
            entry_cost=float(place.get('entry_cost', 100.0))
        )
        places.append(place_obj)
        i+=1
    
    return places

def create_preference_weights(preferences):
    """
    Create preference multipliers based on user selections
    Example: ['historical', 'food', 'museum'] -> {'historical': 1.5, 'food': 1.4, ...}
    """
    default_weights = {
        'historical': 1.0,
        'food': 1.0,
        'museum': 1.0,
        'nature': 1.0,
        'shopping': 1.0,
        'religious': 1.0,
        'adventure': 1.0,
        'cultural': 1.0
    }

    user_preferences = {
        'historical': 1.5,
        'museum': 1.3,
        'nature': 1.2,
        'food': 1.4,
        'shopping': 0.8,
        'art': 1.1,
        'religious': 0.9,
        'viewpoint': 1.2,
        'cultural': 1.1
    }
    
    # Boost selected preferences
    if preferences:
        for pref in preferences:
            if pref.lower() in default_weights:
                default_weights[pref.lower()] = 1.5
    
    return default_weights

def format_itinerary_response(best_itinerary, places, distance_matrix):
    """
    Format GA output into JSON response for frontend
    """
    formatted_days = []
    print("Start")
    for day_idx, day in enumerate(best_itinerary):
        day_places = []
        current_time = 8.0  # Start time
        
        for i, place_id in enumerate(day):
            # Validate place_id
            if place_id < 0 or place_id >= len(places):
                print(f"⚠️ Invalid place_id: {place_id}")
                continue
            
            print(f"Day {day_idx+1}, Place index {i}: {place_id}")
            place = places[place_id]
            print(f"Processing place: {place.name}")
            # Calculate travel time from previous place
            travel_time = 0.0
            travel_distance = 0.0
            
            if i > 0:
                prev_place_id = day[i-1]
                
                # Validate prev_place_id
                if prev_place_id < 0 or prev_place_id >= len(places):
                    print(f"⚠️ Invalid prev_place_id: {prev_place_id}")
                    continue
                
                # Extract scalar value from distance matrix
                # Convert to float to ensure it's a scalar
                print(f"Distance matrix lookup for ({prev_place_id}, {place_id})")
                distance_value = distance_matrix[prev_place_id, place_id]
                print(f"Distance from place {prev_place_id} to {place_id}: {distance_value}")
                # Handle case where distance_value might be an array
                if isinstance(distance_value, np.ndarray):
                    travel_distance = float(distance_value.item())
                else:
                    travel_distance = float(distance_value)
                
                travel_time = travel_distance / 40.0  # Assuming 40 km/h avg speed
                current_time += travel_time
            
            # Wait if place not open yet
            if current_time < place.opening_time:
                current_time = place.opening_time
            
            start_time = current_time
            end_time = current_time + place.visit_duration
            
            # Convert all numpy types to Python native types
            day_places.append({
                'name': str(place.name),
                'category': str(place.category),
                'startTime': f"{int(start_time):02d}:{int((start_time % 1) * 60):02d}",
                'endTime': f"{int(end_time):02d}:{int((end_time % 1) * 60):02d}",
                'duration': float(place.visit_duration),
                'cost': float(place.entry_cost),
                'rating': float(place.popularity),
                'travelDistance': round(float(travel_distance), 2),
                'travelTime': int(round(travel_time * 60, 0))  # In minutes
            })
            
            current_time = end_time
        
        formatted_days.append({
            'day': day_idx + 1,
            'places': day_places
        })
    
    return {'days': formatted_days}
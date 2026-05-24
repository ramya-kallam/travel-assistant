import os
from dotenv import load_dotenv
load_dotenv()
from backend_app.services.poi_intent_service import generate_poi_query_intent
from backend_app.core.supabase_client import sb

def check():
    # Get a random trip id
    trip = sb.table("trips").select("*").limit(1).execute().data
    if trip:
        trip_id = trip[0]['trip_id']
        intent = generate_poi_query_intent(trip_id)
        print("Generated intent for trip", trip_id, ":")
        print(intent)
        
        # Check if restaurant or food is in the types
        types = intent.get('place_types', [])
        has_food = any('restaurant' in t.lower() or 'food' in t.lower() or 'cafe' in t.lower() for t in types)
        print("Has food-related type:", has_food)
    else:
        print("No trip found")

if __name__ == "__main__":
    check()

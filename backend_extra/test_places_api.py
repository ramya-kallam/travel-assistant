import os
from dotenv import load_dotenv
import requests

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")

location_lat, location_lon = 17.3850, 78.4867  # Hyderabad approx
GOOGLE_PLACES_URL = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
params = {
    "key": api_key,
    "location": f"{location_lat},{location_lon}",
    "radius": 40000,
    "type": "tourist_attraction",
    "keyword": "indoor"
}
res = requests.get(GOOGLE_PLACES_URL, params=params).json()
print(res)

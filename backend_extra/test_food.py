from backend_app.core.supabase_client import sb

def check_food():
    # Get latest trip
    trips = sb.table("trips").select("*").order("created_at", desc=True).limit(1).execute().data
    if not trips:
        print("No trips found")
        return
    trip_id = trips[0]["trip_id"]
    print(f"Latest trip: {trip_id}")
    
    # Check raw pois
    raw_pois = sb.table("raw_pois").select("*").eq("trip_id", trip_id).execute().data
    print(f"Raw POIs: {len(raw_pois)}")
    food_raw = [p for p in raw_pois if any(t in p.get("types", []) for t in ["restaurant", "food", "cafe", "bakery", "meal_takeaway"])]
    print(f"Raw Food POIs: {len(food_raw)}")
    
    # Check final candidate
    final = sb.table("final_candidate_pois").select("*").eq("trip_id", trip_id).execute().data
    print(f"Final Candidate POIs: {len(final)}")
    
    scores = sb.table("poi_scores").select("*").eq("trip_id", trip_id).execute().data
    
    for f in final:
        raw = next((r for r in raw_pois if r["id"] == f["raw_poi_id"]), None)
        score = next((s for s in scores if s["raw_poi_id"] == f["raw_poi_id"]), {}).get("score", "N/A")
        if raw:
            is_food = any(t in raw.get("types", []) for t in ["restaurant", "food", "cafe", "bakery", "meal_takeaway"])
            print(f"Selected: {raw['name'][:30]} - Score: {score} - Is Food: {is_food}")

if __name__ == "__main__":
    check_food()

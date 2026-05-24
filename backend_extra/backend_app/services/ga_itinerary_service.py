import json
import os
from backend_app.core.supabase_client import sb
from backend_app.routes.ga_planner import (
    TravelPlannerGA,
    Place,
    calculate_distance_matrix,
    format_itinerary_for_ui
)
from backend_app.agents.state.trip_state import TripState

# Directory where GA metrics JSON files will be saved.
# This folder is created automatically if it doesn't exist.
GA_METRICS_DIR = os.path.join(os.path.dirname(__file__), "..", "ga_metrics")


def parse_time_to_float(value, default: float = 9.0) -> float:
    """
    Convert a time value to a decimal float hour.
    Handles: None, numeric (int/float), and 'HH:MM' strings.
    Examples:
        '12:00' → 12.0
        '09:30' → 9.5
        None    → 9.0 (default)
        18.0    → 18.0
    """
    if value is None:
        return default
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        value = value.strip()
        if ":" in value:
            try:
                parts = value.split(":")
                hours = int(parts[0])
                minutes = int(parts[1]) if len(parts) > 1 else 0
                return hours + minutes / 60.0
            except (ValueError, IndexError):
                pass
        try:
            return float(value)
        except ValueError:
            pass
    return default


def generate_itinerary_from_ga(
    trip_id: str,
    num_days: int,
    state: TripState,
    total_budget: float,
    day_start_time: float = 8.0,
    day_end_time: float = 22.0,
    cost_per_km: float = 15.0,
    pace_preference: str = "moderate"
):
    """
    Final step: Generate travel itinerary using GA
    """

    # --------------------------------------------------
    # 1. Fetch GA-ready POIs
    # --------------------------------------------------
    # resp = (
    #     sb
    #     .table("final_candidate_pois")
    #     .select("*, raw_pois(*)")
    #     .eq("trip_id", trip_id)
    #     .execute()
    # )

    # print(f"Fetched {len(resp)} GA-ready POIs")
    # if not resp:
    #     raise Exception("No GA-ready POIs found")

    raw_pois = (
        sb.table("raw_pois")
        .select("*")
        .eq("trip_id", trip_id)
        .execute()
        .data
    )
    raw_poi_by_id = {poi["id"]: poi for poi in raw_pois}
    print(f"Fetched {len(raw_pois)} raw POIs for trip_id {trip_id}")
    final_candidate_pois = state["pois_finalized"]
    print(f"Final candidate POIs from state (pois_finalized): {len(final_candidate_pois)}")
    ga_ready_pois = []

    for fc_poi in final_candidate_pois:
        raw_poi_id = fc_poi["raw_poi_id"]
        raw_poi = raw_poi_by_id.get(raw_poi_id)
        if not raw_poi:
            print(f"  ⚠️  WARNING: raw_poi lookup FAILED for raw_poi_id={raw_poi_id!r} — not found in raw_pois table")
            continue

        ga_ready_pois.append({
            **fc_poi,
            "raw_pois": raw_poi
        })

    print(f"GA-ready POIs after lookup matching: {len(ga_ready_pois)} (out of {len(final_candidate_pois)} finalized)")

    # --------------------------------------------------
    # 2. Convert DB POIs → GA Place objects
    # --------------------------------------------------
    places = []
    for idx, row in enumerate(ga_ready_pois):
        raw = row["raw_pois"]

        is_food = any(t in raw.get("types", []) for t in ["restaurant", "food", "cafe", "bakery", "meal_takeaway"])
        
        # Dynamic duration scaling
        if pace_preference == "relaxed":
            duration = 2.0 if is_food else 2.5
        elif pace_preference == "fast":
            duration = 1.0 if is_food else 1.5
        else: # moderate
            duration = 1.5 if is_food else 2.0
            
        place = Place(
            id=idx,
            name=raw["name"],
            lat=raw["lat"],
            lon=raw["lng"],
            category="food" if is_food else (raw["types"][0] if raw.get("types") else "attraction"),
            opening_time=parse_time_to_float(raw.get("opening_time"), default=9.0),
            closing_time=parse_time_to_float(raw.get("closing_time"), default=22.0),
            visit_duration=duration,
            popularity=float(raw.get("rating") or 4.0),
            optimal_time="any",
            entry_cost=float(raw.get("price_level") or 0) * 100
        )

        places.append(place)

    print(f"\n🗺️  Total Place objects available for GA scheduling: {len(places)}")

    if not places:
        raise Exception("No valid places for GA")

    # --------------------------------------------------
    # 2b. Build GA preference weights from user interests
    # --------------------------------------------------
    # Dynamically map the user's specific interests to the actual categories present in this trip's places
    soft = state.get("soft_constraints", {}) or {}
    raw_interest_weights = soft.get("interest_weights", {}) or {}
    
    available_categories = list(set(p.category for p in places))
    ga_preference_weights = {}

    ga_preference_weights = {cat: 1.0 for cat in available_categories}
    
    if raw_interest_weights:
        print("Mapping interests dynamically via rules instead of LLM...")
        for cat in available_categories:
            cat_lower = cat.lower()
            weight = 1.0
            
            # Food baseline rule
            is_food = any(k in cat_lower for k in ["restaurant", "cafe", "food", "bakery", "meal"])
            
            # Find best matching interest score
            best_score = None
            for interest, score in raw_interest_weights.items():
                if not isinstance(score, (int, float)):
                    try:
                        score = float(score)
                    except (ValueError, TypeError):
                        continue
                interest_lower = interest.lower()
                
                # Check direct substring matching or common aliases
                mapped = False
                if interest_lower in cat_lower or cat_lower in interest_lower:
                    mapped = True
                elif interest_lower in ["history", "culture", "historical"] and any(k in cat_lower for k in ["museum", "church", "temple", "historic", "landmark", "place_of_worship"]):
                    mapped = True
                elif interest_lower in ["nature", "outdoors", "adventure"] and any(k in cat_lower for k in ["park", "natural_feature", "campground", "zoo", "hiking", "beach"]):
                    mapped = True
                elif interest_lower in ["shopping", "retail"] and any(k in cat_lower for k in ["mall", "store", "market"]):
                    mapped = True
                elif interest_lower in ["art"] and any(k in cat_lower for k in ["art", "gallery", "museum"]):
                    mapped = True
                elif interest_lower in ["food", "dining", "culinary"] and is_food:
                    mapped = True
                    
                if mapped:
                    if best_score is None or score > best_score:
                        best_score = score
            
            # Apply multiplier based on score
            if best_score is not None:
                if best_score >= 0.7:
                    weight = 2.0
                elif best_score >= 0.4:
                    weight = 1.3
                else:
                    weight = 0.8
                    
            # Rule 5 fallback: food is generally at least 1.0
            if is_food and weight < 1.0:
                weight = 1.0
                
            ga_preference_weights[cat] = weight

    print(f"📊  GA preference weights dynamically mapped: {ga_preference_weights}")

    # --------------------------------------------------
    # 3. Distance matrix
    # --------------------------------------------------
    distance_matrix = calculate_distance_matrix(places)

    # --------------------------------------------------
    # 4. Run GA
    # --------------------------------------------------
    import time
    ga_start_time = time.time()
    print(f"[{time.strftime('%X')}] GA Service: distance matrix generated. Initializing GA engine...")
    ga = TravelPlannerGA(
        places=places,
        num_days=num_days,
        day_start_time=day_start_time,
        day_end_time=day_end_time,
        user_preferences=ga_preference_weights,  # ← real weights from user interests
        distance_matrix=distance_matrix,
        total_budget=total_budget,
        cost_per_km=cost_per_km
    )

    print(f"[{time.strftime('%X')}] GA Service: running optimization...")
    best_solution = ga.run()
    ga_end_time = time.time()
    print(f"[{time.strftime('%X')}] GA Service: Core GA optimization completed in {ga_end_time - ga_start_time:.2f} seconds.")

    # --------------------------------------------------
    # 5. Save GA metrics to JSON (picked up by metrics_plotter.py)
    # --------------------------------------------------
    try:
        os.makedirs(GA_METRICS_DIR, exist_ok=True)
        metrics_path = os.path.join(GA_METRICS_DIR, f"ga_metrics_{trip_id}.json")

        ga_metrics = {
            "trip_id": trip_id,
            "num_days": num_days,
            "num_places_available": len(places),
            "population_size": ga.population_size,
            "generations": ga.generations,
            "best_fitness_history": [float(v) for v in ga.best_fitness_history],
            "avg_fitness_history": [float(v) for v in ga.avg_fitness_history],
            "final_best_fitness": float(ga.best_fitness_history[-1]) if ga.best_fitness_history else None,
            "final_avg_fitness": float(ga.avg_fitness_history[-1]) if ga.avg_fitness_history else None,
            "run_time_seconds": round(ga_end_time - ga_start_time, 2),
            "day_start_time": day_start_time,
            "day_end_time": day_end_time,
            "total_budget": total_budget,
            "pace_preference": pace_preference,
        }

        with open(metrics_path, "w") as f:
            json.dump(ga_metrics, f, indent=2)
        print(f"[{time.strftime('%X')}] GA metrics saved to: {metrics_path}")
    except Exception as _metrics_err:
        print(f"[WARNING] Could not save GA metrics JSON: {_metrics_err}")

    # --------------------------------------------------
    # 6. Format itinerary for UI
    # --------------------------------------------------
    itinerary = format_itinerary_for_ui(
        best_solution,
        places,
        distance_matrix,
        day_start_time,
        day_end_time,
        cost_per_km,
        total_budget
    )

    # Append itinerary quality data into the same metrics file
    try:
        ga_metrics["itinerary_quality"] = {
            "total_places": itinerary["summary"]["totalPlaces"],
            "total_distance_km": itinerary["summary"]["totalDistance"],
            "total_cost": itinerary["summary"]["totalCost"],
            "budget": itinerary["summary"]["budget"],
            "budget_utilized_pct": itinerary["summary"]["budgetUtilizedPct"],
            "over_budget": itinerary["summary"]["overBudget"],
            "per_day": [
                {
                    "day": d["dayNumber"],
                    "places": d["summary"]["totalPlaces"],
                    "time_utilization_pct": d["summary"]["timeUtilization"],
                    "distance_km": d["summary"]["totalDistance"],
                    "day_cost": d["summary"]["dayCost"],
                    "attraction_cost": d["summary"]["attractionCost"],
                    "transport_cost": d["summary"]["transportCost"],
                    "has_meal_breaks": len(d["mealBreaks"]) > 0,
                    "categories": list({p["category"] for p in d["places"]}),
                }
                for d in itinerary["days"]
                if not d.get("isEmpty", False)
            ]
        }
        with open(metrics_path, "w") as f:
            json.dump(ga_metrics, f, indent=2)
        print(f"[{time.strftime('%X')}] Itinerary quality metrics appended to: {metrics_path}")
    except Exception as _qual_err:
        print(f"[WARNING] Could not append itinerary quality to metrics JSON: {_qual_err}")

    return itinerary
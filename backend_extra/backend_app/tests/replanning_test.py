from backend_app.agents.graphs.replanning_graph import create_complete_replanning_workflow

def test_scenario(scenario_name, initial_state):
    print(f"\n\n{'#'*60}")
    print(f"# TEST: {scenario_name}")
    print(f"{'#'*60}")

    # -------- BEFORE --------
    initial_itinerary = build_initial_itinerary_from_state(initial_state)
    print(initial_itinerary)
    print_itinerary("INITIAL PLAN (Before Replanning)", initial_itinerary)

    workflow = create_complete_replanning_workflow()
    result = workflow.invoke(initial_state)

    # -------- AFTER --------
    # print_itinerary(
    #     "FINAL PLAN (After Replanning)",
    #     result.get("new_itinerary")
    # )

    # # -------- META RESULTS --------
    # print(f"\n{'='*60}")
    # print(f"🧠 REPLANNING METADATA")
    # print(f"{'='*60}")
    # print(f"✓ Event: {result.get('event_type')}")
    # print(f"✓ Severity: {result.get('severity')}")
    # print(f"✓ Action: {result.get('action')}")
    # print(f"✓ Changes: {result.get('changes')}")
    # print(f"✓ Replanned at: {result.get('replanning_timestamp')}")

    print(result)
    return result

def build_initial_itinerary_from_state(state):
    days = {}

    for poi in state["remaining_pois"]:
        day = poi.get("day", state["current_day"])
        days.setdefault(day, []).append({
            "name": poi["poi_name"],
            "startTime": "N/A",
            "endTime": "N/A",
            "duration": poi.get("duration", 0),
            "rating": poi.get("rating", 0)
        })

    return {
        "days": [
            {"dayNumber": d, "places": p}
            for d, p in sorted(days.items())
        ],
        "summary": {
            "totalDays": len(days),
            "totalPlaces": sum(len(p) for p in days.values()),
            "optimized": False
        }
    }

def print_itinerary(title, itinerary):
    print(f"\n{'='*60}")
    print(f"📋 {title}")
    print(f"{'='*60}")

    if not itinerary or not itinerary.get("days"):
        print("❌ No itinerary available")
        return

    for day in itinerary["days"]:
        print(f"\n🗓️ Day {day['dayNumber']}")
        for place in day["places"]:
            print(
                f"  • {place['name']} "
                f"({place['startTime']} - {place['endTime']}, "
                f"{place['duration']}h, ⭐ {place['rating']})"
            )

    print(f"\n📊 Summary:")
    print(itinerary.get("summary", {}))


def create_day_overflow_test_state():
    return {
        "trip_id": "overflow_trip_001",
        "current_day": 1,
        "current_time": "14:00",   # Already afternoon
        "time_left_today": 3.5,    # Only 3.5h left today
        "total_days": 3,

        "current_location": {
            "name": "Manali Mall Road",
            "lat": 32.2432,
            "lon": 77.1892
        },

        "remaining_pois": [
            # -------- DAY 1 (WILL OVERFLOW) --------
            {
                "poi_name": "Mall Road Walk",
                "duration": 2.5,
                "rating": 4.3,
                "day": 1,
                "category": "outdoor"
            },

            # -------- DAY 2 (ALSO TIGHT) --------
            {
                "poi_name": "Solang Valley",
                "duration": 4.0,
                "rating": 4.7,
                "day": 2,
                "category": "outdoor"
            },
            {
                "poi_name": "Atal Tunnel",
                "duration": 2.5,
                "rating": 4.6,
                "day": 2,
                "category": "outdoor"
            },
            {
                "poi_name": "Cafe 1947",
                "duration": 1.5,
                "rating": 4.4,
                "day": 2,
                "category": "food"
            },

            # -------- DAY 3 (HAS SPACE) --------
            {
                "poi_name": "Naggar Castle",
                "duration": 2.5,
                "rating": 4.5,
                "day": 3,
                "category": "indoor"
            },
            {
                "poi_name": "Art Gallery",
                "duration": 1.5,
                "rating": 4.2,
                "day": 3,
                "category": "indoor"
            }
        ],

        "visited_pois": ["Hadimba Temple","Manu Temple","Van Vihar"],
        "dropped_pois": [],

        "event_type": "delay",
        "event_data": {
            "delay_minutes": 90,
            "reason": "Heavy traffic near Solang"
        },

        "severity": None,
        "action": None,
        "changes": {},
        "new_itinerary": None
    }

state = create_day_overflow_test_state()
test_scenario("MULTI-DAY OVERFLOW TEST", state)
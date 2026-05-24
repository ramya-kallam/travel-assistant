from backend_app.agents.graphs.replanning_graph import create_complete_replanning_workflow
from backend_app.agents.state.replanning_state import ReplanningState
from fastapi import APIRouter

router = APIRouter()

@router.post("/replan")
def replan_trip(state: dict):
    print("Received replanning request")
    if not state.get('remaining_pois') and state.get('new_itinerary'):
        current_day = state.get('current_day', 1)
        all_pois = []
        
        for day in state['new_itinerary'].get('days', []):
            day_number = day.get('dayNumber', 1)
            if day_number >= current_day:  # only today and future days
                for place in day.get('places', []):
                    all_pois.append({
                        'poi_name': place.get('name'),
                        'duration': place.get('duration', 3),
                        'rating': place.get('rating', 4.0),
                        'day': day_number,
                        'category': place.get('category', 'establishment'),
                        'lat': place.get('coordinates', [0, 0])[0],
                        'lon': place.get('coordinates', [0, 0])[1],
                    })
        
        state['remaining_pois'] = all_pois
        print(f"✅ Auto-populated {len(all_pois)} remaining_pois from itinerary")
    
    workflow = create_complete_replanning_workflow()
    print("Workflow created, invoking with state...")
    result = workflow.invoke(state)

    return {
        "event_type": result.get("event_type"),
        "severity": result.get("severity"),
        "action": result.get("action"),
        "changes": result.get("changes"),
        "new_itinerary": result.get("new_itinerary"),
        "replanning_timestamp": result.get("replanning_timestamp"),
    }



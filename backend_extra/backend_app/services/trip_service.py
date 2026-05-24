import uuid
from backend_app.core.supabase_client import sb
from datetime import datetime

def create_trip(user_id: str, hard_constraints: dict) -> str:
    """
    Creates a new trip row and returns trip_id.
    """
    trip_id = uuid.uuid4().hex
    destination = hard_constraints.get("destination", "Unknown")

    print(f"Generated trip ID: {trip_id}")
    print(f"Creating trip with ID: {trip_id}")
    sb.table("trips").insert({
        "trip_id": trip_id,
        "user_id": user_id,
        "source": None,
        "destination": destination,
        "start_date": None,
        "end_date": None,
        "trip_type": None,
        "budget_level": None,
        "group_type": None,
        "created_at": datetime.utcnow().isoformat(),
        "number_of_days": hard_constraints.get("number_of_days"),
        "total_budget": hard_constraints.get("total_budget"),
    }).execute()

    sb.table("trip_hard_constraints").insert({
        "id": uuid.uuid4().hex,
        "trip_id": trip_id,
        "budget_max": None,
        "budget_min": None,
    }).execute()
    print(f"Trip created successfully with ID: {trip_id}")
    return trip_id

def update_trip(trip_id: str, hard_constraints: dict):
    """
    Updates an existing trip row.
    """
    print(f"Updating trip with ID: {trip_id}")
    sb.table("trips").update({
        "destination": hard_constraints.get("destination"),
        "number_of_days": hard_constraints.get("number_of_days"),
        "total_budget": hard_constraints.get("total_budget"),
    }).eq("trip_id", trip_id).execute()  
    print(f"Trip {trip_id} updated successfully.")
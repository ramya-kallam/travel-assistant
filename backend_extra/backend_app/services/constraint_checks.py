from backend_app.core.supabase_client import sb

REQUIRED_HARD_CONSTRAINTS = [
    "destination",
    "start_date",
    "end_date",
    "number_of_days"
]

def has_all_required_hard_constraints(trip_id: str) -> bool:
    """
    Returns True if all required hard constraints
    are present and non-null for the trip.
    """

    result = (
        sb.table("trips")
        .select(*REQUIRED_HARD_CONSTRAINTS)
        .eq("trip_id", trip_id)
        .single()
        .execute()
    )

    data = result.data
    if not data:
        return False

    for field in REQUIRED_HARD_CONSTRAINTS:
        if data.get(field) in (None, "", []):
            return False

    return True
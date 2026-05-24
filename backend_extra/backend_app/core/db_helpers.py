import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from .supabase_client import sb


def create_user(email: str, user_id: Optional[str] = None, name: Optional[str] = None) -> Dict[str, Any]:
    """Insert a user row. user_id should be the Supabase auth UID for consistency."""
    if not user_id:
        user_id = str(uuid.uuid4())  # fallback only
    payload = {
        "user_id": user_id,
        "email": email,
        "name": name,
        "created_at": datetime.utcnow().isoformat(),
    }
    res = sb.table("userss").insert(payload).execute()
    return res.data


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    res = sb.table("users").select("*").eq("email", email).limit(1).execute()
    return res.data[0] if res.data else None


def get_user(user_id: str) -> Optional[Dict[str, Any]]:
    res = sb.table("users").select("*").eq("user_id", user_id).limit(1).execute()
    return res.data[0] if res.data else None


def create_trip(
    user_id: str,
    source: str,
    destination: str,
    start_date: str,
    end_date: str,
    trip_type: Optional[str] = None,
    budget_level: Optional[str] = None,
    group_type: Optional[str] = None,
) -> Dict[str, Any]:
    trip_id = str(uuid.uuid4())
    payload = {
        "trip_id": trip_id,
        "user_id": user_id,
        "source": source,
        "destination": destination,
        "start_date": start_date,
        "end_date": end_date,
        "trip_type": trip_type,
        "budget_level": budget_level,
        "group_type": group_type,
        "created_at": datetime.utcnow().isoformat(),
    }
    res = sb.table("trips").insert(payload).execute()
    return res.data


def get_trips_for_user(user_id: str) -> List[Dict[str, Any]]:
    res = sb.table("trips").select("*").eq("user_id", user_id).order("created_at", desc=True).execute()
    return res.data or []


__all__ = [
    "create_user",
    "get_user",
    "get_user_by_email",
    "create_trip",
    "get_trips_for_user",
]

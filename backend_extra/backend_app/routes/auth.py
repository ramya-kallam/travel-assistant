from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from backend_app.core.supabase_client import sb
from backend_app.core.db_helpers import create_user, get_user_by_email
import uuid

router = APIRouter()

class AuthIn(BaseModel):
    email: str
    password: str
    name: Optional[str] = None
    interests: Optional[List[str]] = []  # max 3 travel interest tags
    budget_preference: Optional[str] = None
    travel_style: Optional[str] = None

@router.post("/register")
def register(payload: AuthIn):
    resp = sb.auth.sign_up({"email": payload.email, "password": payload.password})

    # Extract the Supabase auth user ID — this is the canonical user_id
    user = getattr(resp, "user", None)
    if isinstance(resp, dict):
        user = resp.get("user")
    auth_user_id = (user.get("id") if isinstance(user, dict) else getattr(user, "id", None))

    err = resp.get("error") if isinstance(resp, dict) else getattr(resp, "error", None)
    if err:
        raise HTTPException(status_code=400, detail=str(err))

    # Check if profile row already exists (re-registration guard)
    existing = get_user_by_email(payload.email)
    if existing:
        return {"user_id": existing["user_id"], "message": "User already registered"}

    # Create profile row using the SAME ID as Supabase auth
    res = create_user(
        email=payload.email,
        user_id=auth_user_id,
        name=payload.name,
    )
    new_row = None
    if isinstance(res, list) and res:
        new_row = res[0]
    elif isinstance(res, dict):
        new_row = res
    if not new_row:
        raise HTTPException(status_code=500, detail="Failed to create user profile")

    final_user_id = new_row.get("user_id")

    # Seed user_preference_memory with top 3 interests (confidence 0.5 = neutral start)
    interests = (payload.interests or [])[:5]  # enforce max 5
    for interest in interests:
        interest = interest.strip().lower()
        if not interest:
            continue
        try:
            sb.table("user_preference_memory").insert({
                "id": uuid.uuid4().hex,
                "user_id": final_user_id,
                "preference_type": "interest",
                "preference_value": interest,
                "confidence": 0.5,
                "evidence": "Selected by user at registration"
            }).execute()
        except Exception as e:
            print(f"Warning: could not seed interest '{interest}': {e}")

    if payload.budget_preference:
        try:
            sb.table("user_preference_memory").insert({
                "id": uuid.uuid4().hex,
                "user_id": final_user_id,
                "preference_type": "budget_preference",
                "preference_value": payload.budget_preference.strip().lower(),
                "confidence": 0.5,
                "evidence": "Selected by user at registration"
            }).execute()
        except Exception as e:
             print(f"Warning: could not seed budget: {e}")

    if payload.travel_style:
        try:
            sb.table("user_preference_memory").insert({
                "id": uuid.uuid4().hex,
                "user_id": final_user_id,
                "preference_type": "travel_style",
                "preference_value": payload.travel_style.strip().lower(),
                "confidence": 0.5,
                "evidence": "Selected by user at registration"
            }).execute()
        except Exception as e:
             print(f"Warning: could not seed travel style: {e}")

    return {"user_id": final_user_id, "message": "Registration successful"}

@router.post("/login")
def login(payload: AuthIn):
    print("Login attempt for", payload.email)
    resp = sb.auth.sign_in_with_password(
        {"email": payload.email, "password": payload.password}
    )

    # In supabase-py, errors are raised, not returned, so this may be unnecessary,
    # but keeping your pattern:
    err = resp.get("error") if isinstance(resp, dict) else getattr(resp, "error", None)
    if err:
        raise HTTPException(status_code=400, detail=str(err))

    # session + token
    if isinstance(resp, dict):
        session = resp.get("session")
        user = resp.get("user")
    else:
        session = getattr(resp, "session", None)
        user = getattr(resp, "user", None)

    access_token = (
        session.get("access_token")
        if isinstance(session, dict)
        else getattr(session, "access_token", None)
    )

    # auth user id from Supabase
    auth_user_id = None
    if isinstance(user, dict):
        auth_user_id = user.get("id")
    else:
        auth_user_id = getattr(user, "id", None)

    return {
        "access_token": access_token,
        "user_id": auth_user_id,  # this is the Supabase auth.users.id
    }

# routes/feedback.py
import uuid
from fastapi import APIRouter, Depends, HTTPException
from backend_app.services.feedback_learning import learn_from_feedback
from backend_app.core.supabase_client import sb
from uuid import UUID
from pydantic import BaseModel
from typing import Optional
import uuid

class UserFeedbackIn(BaseModel):
    trip_id: UUID
    place_id: str
    feedback_type: str  # like | dislike | skip
    comment: Optional[str] = None

router = APIRouter()

@router.post("/api/feedback")
def submit_feedback(
    req: UserFeedbackIn,
    user_id: UUID  # assume extracted from auth middleware
):
    if req.feedback_type not in {"like", "dislike", "skip"}:
        raise HTTPException(status_code=400, detail="Invalid feedback_type")

    data = {
        "id": uuid.uuid4().hex,
        "user_id": str(user_id),
        "trip_id": str(req.trip_id),
        "place_id": req.place_id,
        "feedback_type": req.feedback_type,
        "comment": req.comment if req.comment is not None else "",
    }

    res = sb.table("user_feedback").insert(data).execute()

    if not res.data:
        raise HTTPException(status_code=500, detail="Failed to store feedback")

    return {"status": "ok"}

class LearnRequest(BaseModel):
    user_id: str
    trip_id: str

@router.post("/feedback/learn")
def trigger_learning(payload: LearnRequest):
    return learn_from_feedback(
        user_id=payload.user_id,
        trip_id=payload.trip_id
    )

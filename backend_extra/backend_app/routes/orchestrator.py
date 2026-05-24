from fastapi import APIRouter
from pydantic import BaseModel
from backend_app.services.trip_orchestrator import run_full_pipeline
from backend_app.services.ga_itinerary_service import generate_itinerary_from_ga

router = APIRouter()


class FullPipelineRequest(BaseModel):
    trip_id: str
    user_id: str
    preference_text: str


@router.post("/trip/run-full-pipeline")
def run_pipeline(req: FullPipelineRequest):
    return run_full_pipeline(
        trip_id=req.trip_id,
        user_id=req.user_id,
        preference_text=req.preference_text
    )

@router.post("/trip/ga-pipeline")
def run_pipeline(trip_id: str):
    return generate_itinerary_from_ga(
        trip_id=trip_id,
        num_days=3,
    )
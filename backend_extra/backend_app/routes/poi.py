from fastapi import APIRouter, HTTPException
from backend_app.services.poi_intent_service import generate_poi_query_intent
from backend_app.services.poi_raw_service import fetch_raw_pois_for_trip
from backend_app.services.poi_hard_filter import hard_filter_pois
from backend_app.services.poi_llm_validation import llm_validate_pois_batch
from backend_app.services.poi_scoring import score_pois_batch
from backend_app.services.poi_ranking import rank_pois
from backend_app.services.poi_trip_validation import validate_trip_pois
from backend_app.services.poi_ga_prep import prepare_ga_pois


router = APIRouter()

@router.post("/generate-intent")
def generate_intent(trip_id: str):
    try:
        print("Generating POI query intent for trip_id:", trip_id)
        intent = generate_poi_query_intent(trip_id)
        return {
            "status": "success",
            "poi_query_intent": intent
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
@router.post("/fetch-raw")
def fetch_raw_pois(trip_id: str):
    try:
        result = fetch_raw_pois_for_trip(trip_id)
        return {
            "status": "success",
            "data": result
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    
@router.post("/filter-hard")
def run_hard_filter(trip_id: str):
    return hard_filter_pois(trip_id)

@router.post("/validate-llm")
def run_llm_validation(trip_id: str):
    return llm_validate_pois_batch(trip_id)

@router.post("/score")
def score_pois(trip_id: str):
    try:
        return {
            "status": "success",
            "data": score_pois_batch(trip_id)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/rank")
def rank_filtered_pois(
    trip_id: str,
    min_score: int = 60,
    multiplier: int = 4
):
    try:
        return {
            "status": "success",
            "data": rank_pois(
                trip_id=trip_id,
                min_score=min_score,
                multiplier=multiplier
            )
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/validate-trip")
def validate_trip(trip_id: str):
    try:
        return {
            "status": "success",
            "data": validate_trip_pois(trip_id)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/prepare-ga")
def prepare_ga(trip_id: str):
    try:
        return {
            "status": "success",
            "data": prepare_ga_pois(trip_id)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

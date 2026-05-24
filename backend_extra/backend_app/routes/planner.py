# from fastapi import APIRouter, HTTPException, Query
# from pydantic import BaseModel
# from typing import List, Optional
# from backend_app.routes.google_places import GooglePlacesService
# from backend_app.routes.simple_planner import SimplePlanner
# from backend_app.core.config import settings

# router = APIRouter()

# places_service = GooglePlacesService(settings.GOOGLE_API_KEY)
# planner = SimplePlanner()

# class PlanRequest(BaseModel):
#     destination: str
#     days: Optional[int] = 3
#     preferences: Optional[List[str]] = None

# @router.get("/places")
# def get_places(destination: str = Query(...), interests: List[str] = Query(...)):
#     print("getting places")
#     try:
#         print("hello")
#         places = places_service.search_places(destination, interests)
#         return {"places": places}
#     except Exception as e:
#         raise HTTPException(status_code=500, detail=str(e))

# @router.post("/plan")
# def plan_trip(req: PlanRequest):
#     print("planning tripp", req)
#     try:
#         print("hi")
#         print(req.destination, req.preferences)
#         places = places_service.search_places(req.destination, req.preferences)
#         itinerary = planner.create_itinerary(places, req.days)
#         return itinerary
#     except Exception as e:
#         print("error", e)
#         raise HTTPException(status_code=500, detail=str(e))

from fastapi import APIRouter, HTTPException, Request
import numpy as np
from fastapi.responses import JSONResponse
from .ga_planner import TravelPlannerGA, Place, calculate_distance_matrix, create_sample_places, format_itinerary_for_ui, get_itinerary_output
from backend_app.routes.google_places import GooglePlacesService
from backend_app.core.config import settings
from backend_app.core.db_helpers import create_trip
from flask import jsonify, request
from backend_app.services.soft_constraints import extract_preferences_with_llm, normalize_soft_preferences, store_trip_soft_constraints
from pydantic import BaseModel
from backend_app.services.soft_constraints import fetch_user_preference_memory, merge_with_memory, update_trip_soft_constraints, llm_merge_explicit_and_memory
from backend_app.core.supabase_client import sb
from backend_app.core.preference_schema import SoftPreferences
from backend_app.services.soft_constraints import infer_implicit_soft_constraints, merge_implicit_preferences
from backend_app.services.planner_helper import fetch_places_from_google, create_place_objects, create_preference_weights, format_itinerary_response

router = APIRouter()
places_service = GooglePlacesService(settings.GOOGLE_API_KEY)

class SoftConstraintRequest(BaseModel):
    trip_id: str
    user_id: str
    preference_text: str

class SoftConstraintMemoryRequest(BaseModel):
    trip_id: str
    user_id: str

@router.post('/generate-itinerary')
async def generate_itinerary(request: Request):
    try:
        data = await request.json()  # await the async json() method
        print("Received itinerary generation request:", data)
        # Extract inputs from UI
        place_name = data.get('destination')
        days = int(data.get('days', 3))
        preferences = data.get('preferences', [])

        # Fetch places from Google Places API
        places_data = fetch_places_from_google(place_name, preferences)

        if places_data is None or (hasattr(places_data, "__len__") and len(places_data) == 0):
           return {"success": False, "error": "No places found for the given location"}
        
        #print(places_data)
        # Convert to Place objects
        places = create_place_objects(places_data)

        #places = create_sample_places()
        # Create preference multipliers
        preference_weights = create_preference_weights(preferences)
        distance_matrix = calculate_distance_matrix(places)
        #print(places)
        # Run GA (pass reasonable defaults for missing params)
        ga = TravelPlannerGA(
            places=places,
            num_days=days,
            day_start_time=8.0,
            day_end_time=22.0,
            user_preferences=preference_weights,
            distance_matrix=distance_matrix,
            total_budget=12000.0,
            cost_per_km=15.0,
        )
        best_itinerary = ga.run()
        print("Best itinerary from GA:", best_itinerary)
        # Format response
        # formatted_itinerary = format_itinerary_response(best_itinerary, places, distance_matrix)
        formatted_itinerary = format_itinerary_for_ui(
            best_itinerary, 
            places, 
            ga.distance_matrix,
            day_start_time=8.0,
            day_end_time=22.0,
            cost_per_km=15.0,
            total_budget=12000.0
        )

        print("Formatted itinerary:", formatted_itinerary['days'])

        # Persist trip if frontend provided a user_id
        try:
            user_id = data.get('user_id')
            print("User ID for trip persistence:", user_id)
            if user_id:
                # Minimal trip record — adjust fields if frontend provides more
                create_trip(
                    user_id=user_id,
                    source=data.get('source', ''),
                    destination=place_name,
                    start_date=data.get('start_date', None),
                    end_date=data.get('end_date', None),
                    trip_type=data.get('trip_type', None),
                    budget_level=data.get('budget_level', None),
                    group_type=data.get('group_type', None),
                )
        except Exception as _e:
            # Don't fail itinerary generation for persistence errors
            print("Warning: failed to persist trip:", _e)

        return JSONResponse(status_code=200, content={'success': True, 'itinerary': formatted_itinerary})

    except Exception as e:
        print("Error generating itinerary:", Exception)
        return {"success": False, "error": str(e)}


@router.route('/generate-itinerary', methods=['POST'])
def generate_itinerary():
    try:
        data = request.json
        
        # Extract inputs from UI
        place_name = data.get('placeName')
        days = int(data.get('days', 3))
        preferences = data.get('preferences', [])
        
        # Fetch places from Google Places API
        places_data = fetch_places_from_google(place_name, preferences)
        
        if not places_data or len(places_data) == 0:
            return jsonify({
                'success': False,
                'error': 'No places found for the given location'
            }), 404
        
        # Convert to Place objects
        places = create_place_objects(places_data)
        
        # Create preference multipliers
        preference_weights = create_preference_weights(preferences)
        
        # Run GA
        ga = TravelPlannerGA(
            places=places,
            num_days=days,
            day_start_time=8.0,
            day_end_time=22.0,
            preference_multipliers=preference_weights
        )
        
        best_itinerary = ga.run()
        
        # Format response
        formatted_itinerary = format_itinerary_response(
            best_itinerary, places, ga.distance_matrix
        )

        # Persist trip if frontend provided a user_id
        try:
            user_id = data.get('user_id')
            if user_id:
                create_trip(
                    user_id=user_id,
                    source=data.get('source', ''),
                    destination=place_name,
                    start_date=data.get('start_date', None),
                    end_date=data.get('end_date', None),
                    trip_type=data.get('trip_type', None),
                    budget_level=data.get('budget_level', None),
                    group_type=data.get('group_type', None),
                )
        except Exception as _e:
            print("Warning: failed to persist trip:", _e)

        return jsonify({
            'success': True,
            'itinerary': formatted_itinerary
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
    
@router.post("/trip/soft-constraints/explicit")
def extract_explicit_soft_constraints(req: SoftConstraintRequest):
    """
    STEP 1:
    Extract explicit soft constraints from user text
    """
    print("Extracting explicit soft constraints for trip:", req.trip_id)
    prefs = extract_preferences_with_llm(req.preference_text)
    normalized = normalize_soft_preferences(prefs.dict())
    validated = SoftPreferences(**normalized)
    store_trip_soft_constraints(req.trip_id, validated)

    return {
        "status": "success",
        "trip_id": req.trip_id,
        "soft_constraints": prefs.dict()
    }

@router.post("/trip/soft-constraints/merge-memory")
def merge_soft_constraints_with_memory(req: SoftConstraintMemoryRequest):
    """
    STEP 2:
    Merge explicit soft constraints with long-term user memory
    """

    # 1. Fetch explicit trip soft constraints
    response = (
        sb
        .table("trip_soft_constraints")
        .select("*")
        .eq("trip_id", req.trip_id)
        .single()
        .execute()
    )

    if not response.data:
        return {"error": "Trip soft constraints not found. Run Step 1 first."}

    explicit_prefs = SoftPreferences(
        interest_weights=response.data.get("interest_weights", {}),
        pace_preference=response.data.get("pace_preference"),
        crowd_tolerance=response.data.get("crowd_tolerance"),
        cost_sensitivity=response.data.get("cost_sensitivity"),
        explanation=response.data.get("explanation"),
    )

    # 2. Fetch user memory
    memory_rows = fetch_user_preference_memory(req.user_id)

    # 3. Merge
    llm_result = llm_merge_explicit_and_memory(
        explicit_prefs.dict(),
        memory_rows
    )

    merged_prefs = SoftPreferences(**llm_result)

    # 4. Update trip soft constraints
    update_trip_soft_constraints(req.trip_id, merged_prefs)

    return {
        "status": "success",
        "trip_id": req.trip_id,
        "merged_soft_constraints": merged_prefs.dict()
    }

@router.post("/trip/soft-constraints/infer-implicit")
def infer_implicit_soft_constraints_endpoint(req: SoftConstraintMemoryRequest):
    """
    STEP 3:
    Infer implicit soft constraints using Gemini
    """

    print("Inferring implicit soft constraints for trip:", req.trip_id)
    # 1. Fetch hard constraints
    hard_resp = (
        sb
        .table("trip_hard_constraints")
        .select("*")
        .eq("trip_id", req.trip_id)
        .single()
        .execute()
    )
    print("Hard constraints response:", hard_resp)
    if not hard_resp.data:
        return {"error": "Hard constraints not found"}

    hard_constraints = hard_resp.data

    # 2. Fetch current soft constraints
    soft_resp = (
        sb
        .table("trip_soft_constraints")
        .select("*")
        .eq("trip_id", req.trip_id)
        .single()
        .execute()
    )

    if not soft_resp.data:
        return {"error": "Soft constraints not found"}

    current_soft = soft_resp.data

    # 3. Infer implicit preferences
    implicit = infer_implicit_soft_constraints(
        hard_constraints,
        current_soft
    )

    # 4. Merge
    updated_soft = merge_implicit_preferences(current_soft, implicit)

    # 5. Persist
    sb.table("trip_soft_constraints") \
        .update(updated_soft) \
        .eq("trip_id", req.trip_id) \
        .execute()

    return {
        "status": "success",
        "trip_id": req.trip_id,
        "implicit_inference": implicit,
        "final_soft_constraints": updated_soft
    }

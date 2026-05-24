# services/feedback_learning.py
import json
import re
import uuid
from datetime import datetime
from backend_app.services.llm_client import call_gemini
from backend_app.core.supabase_client import sb

def analyze_feedback_with_llm(feedback, current_soft_constraints):
    prompt = f"""
You are analyzing user travel feedback to learn long-term preferences.

Recent feedback:
{json.dumps(feedback, indent=2)}

Current soft constraints:
{json.dumps(current_soft_constraints, indent=2)}

Return ONLY valid JSON in this schema (no markdown, no code fences, no preamble):

{{
  "confirmed_preferences": [
    {{
      "type": "interest",
      "value": "museums",
      "confidence_delta": 0.15,
      "evidence": "User loved the interactive museum"
    }}
  ],
  "new_preferences": [
    {{
      "type": "pace",
      "value": "relaxed",
      "initial_confidence": 0.6,
      "evidence": "User mentioned feeling rushed"
    }}
  ]
}}
"""
    
    response = call_gemini(prompt)
    
    # More robust JSON extraction using regex
    response = response.strip()
    
    # Try to extract JSON from markdown code blocks
    json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', response, re.DOTALL)
    if json_match:
        response = json_match.group(1)
    else:
        # Try to find JSON object directly
        json_match = re.search(r'\{.*\}', response, re.DOTALL)
        if json_match:
            response = json_match.group(0)
    
    try:
        parsed = json.loads(response.strip(), strict=False)
        
        # Validate structure
        if not isinstance(parsed, dict):
            raise ValueError(f"Expected dict, got {type(parsed)}")
        
        # Ensure required keys exist
        if "confirmed_preferences" not in parsed:
            parsed["confirmed_preferences"] = []
        if "new_preferences" not in parsed:
            parsed["new_preferences"] = []
            
        print(f"Successfully parsed LLM response: {parsed}")
        return parsed
        
    except (json.JSONDecodeError, ValueError) as e:
        print(f"Failed to parse LLM response: {response}")
        print(f"Error: {e}")
        # Return empty structure instead of crashing
        return {
            "confirmed_preferences": [],
            "new_preferences": []
        }


def fetch_recent_feedback(user_id: str, trip_id: str | None = None, limit: int = 20):
    """
    Fetch unprocessed feedback for a user, optionally scoped to a specific trip.
    Scoping to trip_id prevents cross-trip feedback from interfering with the
    current optimization. Cross-trip preferences are already in user_preference_memory.
    """
    query = (
        sb.table("user_feedback")
        .select("*")
        .eq("user_id", user_id)
        .is_("processed_at", "null")   # only unprocessed rows
        .order("created_at", desc=True)
        .limit(limit)
    )
    if trip_id:
        query = query.eq("trip_id", trip_id)
    res = query.execute()
    return res.data or []


def mark_feedback_as_processed(feedback_rows: list):
    """Stamp feedback rows with processed_at so they are not re-analyzed."""
    ids = [row["id"] for row in feedback_rows if row.get("id")]
    if not ids:
        return
    from datetime import datetime, timezone
    sb.table("user_feedback").update({
        "processed_at": datetime.now(timezone.utc).isoformat()
    }).in_("id", ids).execute()
    print(f"Marked {len(ids)} feedback rows as processed")


def clamp(value: float) -> float:
    """Clamp value between 0.0 and 1.0"""
    return max(0.0, min(1.0, value))


def update_user_memory(user_id: str, llm_result):
    """Update user preference memory based on LLM analysis"""
    
    # Validate input
    if not isinstance(llm_result, dict):
        print(f"ERROR: llm_result must be a dict, got {type(llm_result)}")
        return
    
    # ---- Confirmed Preferences ----
    confirmed = llm_result.get("confirmed_preferences", [])
    print(f"Processing {len(confirmed)} confirmed preferences")
    
    for pref in confirmed:
        try:
            # Check if preference already exists
            existing = (
                sb.table("user_preference_memory")
                .select("*")
                .eq("user_id", user_id)
                .eq("preference_type", pref["type"])
                .eq("preference_value", pref["value"])
                .execute()
            ).data

            if existing:
                # Update existing preference
                current = existing[0]
                new_conf = clamp(current["confidence"] + pref["confidence_delta"])

                sb.table("user_preference_memory").update({
                    "confidence": new_conf,
                    "evidence": pref["evidence"]
                    # Don't set last_updated - let Supabase trigger handle it
                }).eq("id", current["id"]).execute()
                
                print(f"Updated preference: {pref['type']}={pref['value']} (confidence: {current['confidence']:.2f} -> {new_conf:.2f})")

            else:
                # Insert new preference
                initial_confidence = clamp(0.5 + pref["confidence_delta"])
                
                sb.table("user_preference_memory").insert({
                    "id": uuid.uuid4().hex,
                    "user_id": user_id,
                    "preference_type": pref["type"],
                    "preference_value": pref["value"],
                    "confidence": initial_confidence,
                    "evidence": pref["evidence"]
                }).execute()
                
                print(f"Created preference: {pref['type']}={pref['value']} (confidence: {initial_confidence:.2f})")
                
        except Exception as e:
            print(f"Error processing confirmed preference {pref}: {e}")
            continue

    # ---- New Preferences ----
    new_prefs = llm_result.get("new_preferences", [])
    print(f"Processing {len(new_prefs)} new preferences")
    
    for pref in new_prefs:
        try:
            # Check if it already exists (avoid duplicates)
            existing = (
                sb.table("user_preference_memory")
                .select("*")
                .eq("user_id", user_id)
                .eq("preference_type", pref["type"])
                .eq("preference_value", pref["value"])
                .execute()
            ).data
            
            if existing:
                print(f"Skipping new preference (already exists): {pref['type']}={pref['value']}")
                continue
            
            confidence = clamp(pref["initial_confidence"])
            
            sb.table("user_preference_memory").insert({
                "id": uuid.uuid4().hex,
                "user_id": user_id,
                "preference_type": pref["type"],
                "preference_value": pref["value"],
                "confidence": confidence,
                "evidence": pref["evidence"]
            }).execute()
            
            print(f"Created new preference: {pref['type']}={pref['value']} (confidence: {confidence:.2f})")
            
        except Exception as e:
            print(f"Error processing new preference {pref}: {e}")
            continue


def learn_from_feedback(user_id: str, trip_id: str):
    """Main function to learn from user feedback and update memory"""
    
    try:
        # Fetch only unprocessed feedback for this trip
        feedback = fetch_recent_feedback(user_id, trip_id=trip_id)
        print(f"Fetched {len(feedback)} unprocessed feedback items for user {user_id}, trip {trip_id}")
        
        if not feedback:
            print("No feedback found, skipping learning")
            return {"status": "no_feedback", "message": "No feedback to learn from"}
        
        # Fetch soft constraints for context
        soft_constraints = (
            sb.table("trip_soft_constraints")
            .select("*")
            .eq("trip_id", trip_id)
            .execute()
        ).data
        print(f"Fetched {len(soft_constraints)} soft constraints for trip {trip_id}")
        
        # Analyze with LLM
        llm_result = analyze_feedback_with_llm(feedback, soft_constraints)
        print(f"LLM analysis complete: {llm_result}")
        
        # Update user memory
        update_user_memory(user_id, llm_result)

        # Mark feedback rows as processed so they aren't re-analyzed on next optimize
        mark_feedback_as_processed(feedback)
        
        return {
            "status": "memory_updated",
            "confirmed_preferences": len(llm_result.get("confirmed_preferences", [])),
            "new_preferences": len(llm_result.get("new_preferences", []))
        }
        
    except Exception as e:
        print(f"Error in learn_from_feedback: {e}")
        return {
            "status": "error",
            "message": str(e)
        }
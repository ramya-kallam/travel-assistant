from backend_app.core.poi_scoring_hard_prompt import (
    build_batch_poi_validate_and_score_prompt
)
from backend_app.services.poi_intent_service import extract_json
from backend_app.agents.state.trip_state import TripState
from backend_app.core.supabase_client import sb
from datetime import date
from backend_app.agents.state.trip_state import TripState
from backend_app.services.llm_client import call_gemini, call_mistral_small
import json
from langgraph.config import get_stream_writer

def chunk_list(lst, size=20):
    for i in range(0, len(lst), size):
        yield lst[i:i + size]

def llm_validate_and_score_pois_batch(trip_id: str, state: TripState):
    print(f"Starting combined LLM validation and scoring for trip_id {trip_id} with POIs")

    # Read constraints directly from state — already loaded by constraint agent upstream.
    # This avoids 2 redundant sequential Supabase SELECTs.
    hard = state.get("hard_constraints", {})
    soft = state.get("soft_constraints", {})

    pois = state["pois_considered"]
    writer = get_stream_writer()

    writer({
        "type": "progress_message",
        "content": "Analyzing all places with AI – this usually takes 10–20 seconds...",
        "node": "llm_validate_and_score_pois_batch"
    })
    if not pois:
        raise ValueError("No POIs to evaluate")

    # prompt = build_batch_poi_validate_and_score_prompt(
    #     pois=[{
    #         "raw_poi_id": p["raw_poi_id"],
    #         "name": p["poi_snapshot"]["name"],
    #         "types": p["poi_snapshot"]["types"],
    #         "rating": p["poi_snapshot"]["rating"],
    #         "price_level": p["poi_snapshot"]["price_level"]
    #     } for p in pois],
    #     hard=hard,
    #     soft=soft
    # )

    # llm_output = call_gemini(prompt)
    # results = json.loads(extract_json(llm_output))["results"]

    import concurrent.futures

    # Slim each POI to only the 5 fields the scoring prompt actually uses.
    # The full poi_snapshot contains a large raw_payload blob from Google Places
    # that the LLM never reads. Stripping it reduces token count by ~60-70%
    # per Mistral call without changing the number of API calls made.
    slim_pois = [
        {
            "raw_poi_id": p["raw_poi_id"],
            "name":       p["poi_snapshot"].get("name"),
            "types":      p["poi_snapshot"].get("types"),
            "rating":     p["poi_snapshot"].get("rating"),
            "price_level":p["poi_snapshot"].get("price_level"),
        }
        for p in pois
    ]

    def process_chunk(ch):
        try:
            prompt = build_batch_poi_validate_and_score_prompt(ch, hard, soft)
            llm_output = call_mistral_small(prompt)
            parsed_json = json.loads(extract_json(llm_output), strict=False)
            
            chunk_results = []
            if isinstance(parsed_json, dict):
                # Handle accidental "results" wrapping
                if "results" in parsed_json and isinstance(parsed_json["results"], dict):
                    parsed_json = parsed_json["results"]
                elif "results" in parsed_json and isinstance(parsed_json["results"], list):
                    # It fell back to the old format
                    return ch, parsed_json["results"]

                for poi_id, score in parsed_json.items():
                    try:
                        score_int = int(score) if score is not None else 0
                    except (ValueError, TypeError):
                        score_int = 0
                        
                    chunk_results.append({
                        "raw_poi_id": poi_id,
                        "suitable": score_int > 0,
                        "score": score_int if score_int > 0 else None
                    })
            elif isinstance(parsed_json, list):
                # It ignored instructions and returned a list
                chunk_results = parsed_json
                
            return ch, chunk_results
        except Exception as e:
            print(f"Error processing chunk: {e}")
            return ch, []

    results = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        future_to_chunk = {executor.submit(process_chunk, chunk): chunk for chunk in chunk_list(slim_pois, size=50)}
        for future in concurrent.futures.as_completed(future_to_chunk):
            chunk = future_to_chunk[future]
            try:
                _, chunk_results = future.result()
                if chunk_results:
                    results.extend(chunk_results)

                    chunk_approved = []
                    for r in chunk_results:
                        if r.get("suitable"):
                            matching = [p for p in chunk if p.get("raw_poi_id") == r.get("raw_poi_id")]
                            if matching:
                                # slim_pois items have 'name' directly (no poi_snapshot wrapper)
                                chunk_approved.append(matching[0].get("name", "Unknown"))

                    if chunk_approved:
                        names_str = ", ".join(chunk_approved[:3])
                        more = f" and {len(chunk_approved)-3} more" if len(chunk_approved) > 3 else ""
                        try:
                            writer({
                                "type": "progress_message",
                                "content": f"\u2705 AI approved: {names_str}{more}",
                                "node": "llm_validate_and_score_pois_batch"
                            })
                        except Exception:
                            pass
            except Exception as exc:
                print(f"Chunk generated an exception: {exc}")

    print("LLM validation and scoring completed. Processing results...")
    approved = []
    rejected = []
    scored_records = []

    # for r in results:
    #     if r["suitable"]:
    #         poi_snapshot = next(
    #             p["poi_snapshot"] for p in pois if p["raw_poi_id"] == r["raw_poi_id"]
    #         )

    #         approved.append({
    #             "trip_id": trip_id,
    #             "raw_poi_id": r["raw_poi_id"],
    #             "poi_snapshot": poi_snapshot
    #         })

    #         scored_records.append({
    #             "trip_id": trip_id,
    #             "raw_poi_id": r["raw_poi_id"],
    #             "score": int(round(r["score"])) if r["score"] is not None else None,
    #             "breakdown": r["breakdown"]
    #         })
    #     else:
    #         rejected.append({
    #             "trip_id": trip_id,
    #             "raw_poi_id": r["raw_poi_id"],
    #             "reasons": [r.get("reason", "llm_unsuitable")]
    #         })

    for r in results:
        print(f"  \u2192 Processing LLM result: raw_poi_id = {repr(r.get('raw_poi_id'))} | suitable = {r.get('suitable')}")

        # Skip malformed LLM output (e.g. null raw_poi_id or null suitable)
        if r.get("raw_poi_id") is None or r.get("suitable") is None:
            print(f"  ⚠️  Skipping malformed result: {r}")
            continue

        if r["suitable"]:
            matching_pois = [p for p in pois if p["raw_poi_id"] == r["raw_poi_id"]]

            if not matching_pois:
                print(f"!!! NO MATCH FOUND for raw_poi_id = {repr(r['raw_poi_id'])}")
                print(f"    First 3 available IDs: {[repr(p['raw_poi_id']) for p in pois[:3]]}")
                # Decide what to do — for debug: skip or reject
                rejected.append({
                    "trip_id": trip_id,
                    "raw_poi_id": r["raw_poi_id"],
                    "reasons": ["no_matching_poi_found_in_state"]
                })
                continue

            poi_snapshot = matching_pois[0]["poi_snapshot"]

            approved.append({
                "trip_id": trip_id,
                "raw_poi_id": r["raw_poi_id"],
                "poi_snapshot": poi_snapshot
            })

            scored_records.append({
                "trip_id": trip_id,
                "raw_poi_id": r["raw_poi_id"],
                "score": int(round(r["score"])) if r.get("score") is not None else None,
                "breakdown": r.get("breakdown", {})
            })
        else:
            rejected.append({
                "trip_id": trip_id,
                "raw_poi_id": r["raw_poi_id"],
                "reasons": [r.get("reason", "llm_unsuitable")]
            })

    # Persist results
    if approved:
        sb.table("filtered_pois_validated").insert(approved).execute()

    if rejected:
        sb.table("poi_rejections").insert(rejected).execute()

    if scored_records:
        sb.table("poi_scores").insert(scored_records).execute()

    # Update state
    state["pois_considered"] = approved
    state["pois_scored"] = scored_records

    print("POIs validated and scored in one pass.", len(approved), len(scored_records), len(rejected))

    return {
        "validated": len(approved),
        "rejected": len(rejected),
        "scored": len(scored_records)
    }

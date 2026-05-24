from backend_app.core.supabase_client import sb
from concurrent.futures import ThreadPoolExecutor

def reset_trip_poi_pipeline(trip_id: str):
    tables = [
        "poi_query_intents",
        "raw_pois",
        "filtered_pois_hard",
        "filtered_pois_validated",
        "poi_scores",
        "ranked_pois",
        "final_candidate_pois",
        "poi_rejections",
    ]

    def delete_table(table):
        try:
            sb.table(table).delete().eq("trip_id", trip_id).execute()
        except Exception as e:
            print(f"[reset] Warning: failed to delete from {table}: {e}")

    # Run all 8 DELETEs concurrently — they are fully independent
    with ThreadPoolExecutor(max_workers=8) as executor:
        list(executor.map(delete_table, tables))

    print(f"[reset] All POI pipeline tables cleared for trip_id {trip_id}")

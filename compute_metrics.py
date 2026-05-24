"""
compute_metrics.py
==================
Aggregates metrics across ALL real GA run JSON files and prints
research-paper style statistics (mean ± std, min, max).
"""
import json
import os
import statistics

GA_METRICS_DIR = os.path.join(
    os.path.dirname(__file__),
    "backend_extra", "backend_app", "ga_metrics"
)

# ── Collect all JSON files ─────────────────────────────────────────────
files = [f for f in os.listdir(GA_METRICS_DIR) if f.endswith(".json")]
print(f"Found {len(files)} metric files.\n")

# ── Accumulators ──────────────────────────────────────────────────────
run_times           = []
final_best_fitness  = []
final_avg_fitness   = []
convergence_gens    = []
num_places_avail    = []
num_places_selected = []
budget_utilized_pct = []
avg_time_util       = []
total_distance_km   = []
poi_per_day         = []
meal_coverage_days  = []
total_cost_list     = []

for fname in files:
    path = os.path.join(GA_METRICS_DIR, fname)
    with open(path) as f:
        d = json.load(f)

    # Skip degenerate runs (flat fitness from gen 0 = no improvement)
    best_hist = d.get("best_fitness_history", [])
    if not best_hist or max(best_hist) == min(best_hist):
        print(f"  [SKIP] {fname} — degenerate (flat) fitness, ignoring.")
        continue

    run_times.append(d["run_time_seconds"])
    final_best_fitness.append(d["final_best_fitness"])
    final_avg_fitness.append(d["final_avg_fitness"])
    num_places_avail.append(d["num_places_available"])

    # Convergence = first gen where improvement < 0.1% of final
    threshold = d["final_best_fitness"] * 0.999
    conv_gen = len(best_hist)  # default: last gen
    for i, v in enumerate(best_hist):
        if v >= threshold:
            conv_gen = i
            break
    convergence_gens.append(conv_gen)

    iq = d.get("itinerary_quality", {})
    if iq:
        num_places_selected.append(iq["total_places"])
        budget_utilized_pct.append(iq["budget_utilized_pct"])
        total_distance_km.append(iq["total_distance_km"])
        total_cost_list.append(iq["total_cost"])

        per_day = iq.get("per_day", [])
        if per_day:
            utils = [d2["time_utilization_pct"] for d2 in per_day if d2["time_utilization_pct"] <= 100]
            if utils:
                avg_time_util.append(statistics.mean(utils))
            poi_per_day.extend([d2["places"] for d2 in per_day])
            meals = sum(1 for d2 in per_day if d2["has_meal_breaks"])
            meal_coverage_days.append(meals / len(per_day) * 100)


def stats(data, label, unit=""):
    if not data:
        print(f"  {label}: No data")
        return
    mn  = statistics.mean(data)
    sd  = statistics.stdev(data) if len(data) > 1 else 0
    lo  = min(data)
    hi  = max(data)
    print(f"  {label:45s}  {mn:8.2f} ± {sd:.2f}  (min {lo:.2f}, max {hi:.2f}) {unit}")


n = len(run_times)
print(f"{'='*70}")
print(f"  RESEARCH-STYLE AGGREGATED METRICS  (n = {n} valid runs)")
print(f"{'='*70}\n")

print("── GA Optimization ─────────────────────────────────────────────────")
stats(run_times,           "GA Run Time (seconds)")
stats(final_best_fitness,  "Final Best Fitness")
stats(final_avg_fitness,   "Final Avg Fitness (population)")
stats(convergence_gens,    "Convergence Generation")
print()

print("── Itinerary Quality ───────────────────────────────────────────────")
stats(num_places_avail,    "POI Pool Size (input to GA)")
stats(num_places_selected, "Places Scheduled (selected by GA)")
stats(avg_time_util,       "Avg Time Utilization per Day",      unit="%")
stats(poi_per_day,         "Places per Day (across all days)")
stats(total_distance_km,   "Total Trip Distance",               unit="km")
print()

print("── Budget & Cost ────────────────────────────────────────────────────")
stats(budget_utilized_pct, "Budget Utilization",                unit="%")
stats(total_cost_list,     "Total Trip Cost Generated",         unit="₹")
print()

print("── Constraint Satisfaction ──────────────────────────────────────────")
stats(meal_coverage_days,  "Days with Meal Breaks",             unit="%")

# Selection ratio
if num_places_avail and num_places_selected:
    ratios = [s/a*100 for s, a in zip(num_places_selected, num_places_avail)]
    stats(ratios, "POI Selection Rate (selected / pool)",   unit="%")

print()
print(f"{'='*70}")

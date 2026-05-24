"""
test_ga_dummy.py
─────────────────────────────────────────────────────────────────────────────
Standalone GA convergence test with 50 dummy POIs.

PURPOSE
  Verify that the convergence fixes in ga_planner.py work correctly.
  A healthy GA should show:
    ✅  Gen 0:  Max > Avg > Min  (diverse initial population)
    ✅  Over generations: Max climbs, Avg follows
    ✅  NOT all three stuck at the same value from Gen 0

USAGE
  From the project root  (backend_extra folder):
    cd "c:/Users/Ramya/Desktop/travelassistant - Copy (2)/backend_extra"
    python test_ga_dummy.py

WHAT IT DOES
  1. Builds 50 dummy Place objects across 8 categories, varied lat/lon,
     opening hours, and entry costs — a realistic-scale search space.
  2. Runs the GA for a 3-day trip with pop=150, gen=255.
  3. Prints per-generation stats and a convergence verdict at the end.
  4. Draws a fitness-over-generations chart (matplotlib).
"""

import sys, os
# Make sure our edited ga_planner is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.dirname(__file__))

import random
import math
import matplotlib
matplotlib.use("Agg")          # headless – saves PNG instead of popping a window
import matplotlib.pyplot as plt
import numpy as np

from backend_app.routes.ga_planner import (
    Place,
    TravelPlannerGA,
    calculate_distance_matrix,
)

# ──────────────────────────────────────────────────────────────────────────────
# 1.  Build 50 dummy POIs
# ──────────────────────────────────────────────────────────────────────────────

def make_places(n: int = 50) -> list:
    """
    Generate n diverse dummy Places spread across a city-scale bounding box
    (~17.30–17.50 lat, 78.40–78.55 lon  → roughly 25×17 km  → Hyderabad-sized).
    """
    # Use a fixed seed so results are reproducible across runs.
    # We intentionally do NOT use random.seed here so every run shows
    # genuine stochastic variation (good for thesis demonstrations).
    # If you want reproducibility, uncomment: random.seed(42)

    # ── Design principles for a HARD GA problem ───────────────────────────────
    # 1. Narrow time windows (2-4 h) so only a few places can physically coexist
    #    in the same day → many ordering choices, most of which are infeasible.
    # 2. Wide geographic spread across 3 distinct clusters far apart
    #    → travel between clusters is expensive; good clustering = big reward.
    # 3. High, varied entry costs that interact with a tight trip budget.
    # 4. Popularity spread from 3.0 to 9.5 → large difference between good/bad.
    # ─────────────────────────────────────────────────────────────────────────

    # Three geographic clusters ~8-12 km apart (realistic city sub-areas)
    CLUSTERS = [
        (17.31, 78.41),   # South-West zone
        (17.40, 78.48),   # Central zone
        (17.49, 78.55),   # North-East zone
    ]

    # Place templates: each entry is
    # (category, open_h, close_h, visit_dur, cost_range, meal_type, popularity_range)
    TEMPLATES = [
        # Tight morning-only windows (must visit early)
        ("museum",    8,  11, 2.0, (300, 600), None,        (7.0, 9.5)),
        ("historical",6,   9, 2.5, (150, 400), None,        (6.5, 9.0)),
        ("nature",    6,  10, 2.0, ( 50, 200), None,        (5.0, 8.5)),
        # Tight afternoon-only windows (conflict with morning visits)
        ("art",      13,  17, 1.5, (100, 350), None,        (5.5, 8.0)),
        ("cultural", 14,  18, 1.5, (150, 300), None,        (5.0, 7.5)),
        ("museum",   12,  16, 2.0, (200, 500), None,        (6.5, 9.0)),
        # Evening-only (must visit late, conflict with dinner)
        ("viewpoint", 17, 21, 1.0, (100, 300), None,        (6.0, 9.5)),
        ("shopping",  17, 22, 2.0, (  0, 100), None,        (4.0, 7.0)),
        # Full-day but expensive (budget pressure)
        ("religious",  5, 20, 1.5, (  0,  50), None,        (7.5, 9.5)),
        ("historical", 7, 19, 2.5, (400, 800), None,        (8.0, 9.5)),
        # Meals in narrow windows
        ("food",       7, 10, 1.0, (150, 300), "breakfast", (5.0, 8.0)),
        ("food",      12, 15, 1.0, (250, 500), "lunch",     (6.0, 8.5)),
        ("food",      19, 22, 1.5, (400, 700), "dinner",    (7.0, 9.5)),
    ]

    places = []
    idx = 0
    while len(places) < n:
        tmpl = TEMPLATES[idx % len(TEMPLATES)]
        cat, t_open, t_close, dur, cost_range, meal, pop_range = tmpl

        # Assign to a cluster with slight scatter
        cluster_lat, cluster_lon = CLUSTERS[idx % len(CLUSTERS)]
        lat = cluster_lat + random.uniform(-0.025, 0.025)
        lon = cluster_lon + random.uniform(-0.025, 0.025)

        # Vary the time window: open ±1 h, close ±1 h — keep window ≥ dur+1
        open_h  = t_open  + random.randint(-1, 1)
        close_h = t_close + random.randint(-1, 1)
        open_h  = max(5, open_h)
        close_h = max(open_h + int(dur) + 1, close_h)   # enforce minimum window
        close_h = min(23, close_h)

        popularity  = round(random.uniform(*pop_range), 1)
        entry_cost  = random.randint(*cost_range)

        places.append(Place(
            id            = len(places),
            name          = f"{cat.capitalize()} {chr(65 + idx % 26)}{idx // 26 + 1}",
            lat           = round(lat, 4),
            lon           = round(lon, 4),
            category      = cat,
            opening_time  = float(open_h),
            closing_time  = float(close_h),
            visit_duration = dur,
            optimal_time  = "morning" if t_open < 10 else ("afternoon" if t_open < 14 else "evening"),
            popularity    = popularity,
            entry_cost    = float(entry_cost),
            meal_type     = meal,
        ))
        idx += 1

    print(f"✅  Built {len(places)} dummy Place objects (hard scheduling problem)")
    category_counts = {}
    for p in places:
        category_counts[p.category] = category_counts.get(p.category, 0) + 1
    for cat, cnt in sorted(category_counts.items()):
        print(f"   {cat:<15} {cnt} places")
    print()
    return places

# ──────────────────────────────────────────────────────────────────────────────
# 2.  Run GA
# ──────────────────────────────────────────────────────────────────────────────

def run_test(num_days: int = 3, pop_size: int = 150, generations: int = 255):
    places          = make_places(n=50)
    distance_matrix = calculate_distance_matrix(places)

    user_preferences = {
        "museum":     1.5,
        "historical": 1.3,
        "nature":     1.2,
        "food":       1.1,
        "art":        1.0,
        "shopping":   0.8,
        "religious":  1.0,
        "viewpoint":  1.1,
    }

    ga = TravelPlannerGA(
        places           = places,
        num_days         = num_days,
        day_start_time   = 8.0,
        day_end_time     = 22.0,
        user_preferences = user_preferences,
        distance_matrix  = distance_matrix,
        total_budget     = 15000.0,
        cost_per_km      = 15.0,
    )

    # Override size so the test is quick but meaningful
    ga.population_size = pop_size
    ga.generations     = generations

    best = ga.run()

    # ── convergence analysis ──────────────────────────────────────────────────
    hist_max = ga.best_fitness_history
    hist_avg = ga.avg_fitness_history

    print("\n" + "=" * 60)
    print("CONVERGENCE VERDICT")
    print("=" * 60)

    gen0_max = hist_max[0]
    gen0_avg = hist_avg[0]
    final_max = hist_max[-1]
    final_avg = hist_avg[-1]

    diverse_start = abs(gen0_max - gen0_avg) > 50
    improving     = final_max > gen0_max + 10
    not_flat      = len(set(round(v, 1) for v in hist_max[-50:])) > 1

    print(f"  Gen 0   → Max={gen0_max:.1f}  Avg={gen0_avg:.1f}  (gap={gen0_max-gen0_avg:.1f})")
    print(f"  Final   → Max={final_max:.1f}  Avg={final_avg:.1f}")
    print()
    print(f"  {'✅' if diverse_start else '❌'}  Diverse start   (Max-Avg gap > 50 at Gen 0)")
    print(f"  {'✅' if improving     else '❌'}  Fitness improves over generations")
    print(f"  {'✅' if not_flat      else '❌'}  Not stuck flat in last 50 gens")

    overall = diverse_start and improving
    print()
    print(f"  Overall: {'✅  GA is evolving correctly!' if overall else '❌  GA still shows premature convergence!'}")
    print("=" * 60)

    # ── plot ─────────────────────────────────────────────────────────────────
    out_path = os.path.join(os.path.dirname(__file__), "ga_convergence_test.png")
    gens = list(range(len(hist_max)))

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(gens, hist_max, label="Best Fitness",  color="#2196F3", linewidth=2)
    ax.plot(gens, hist_avg, label="Avg Fitness",   color="#FF9800", linewidth=1.5, linestyle="--")
    ax.set_xlabel("Generation")
    ax.set_ylabel("Fitness Score")
    ax.set_title(f"GA Convergence — {num_days}-day trip, {len(places)} POIs, pop={pop_size}")
    ax.legend()
    ax.grid(alpha=0.3)
    plt.tight_layout()
    fig.savefig(out_path, dpi=120)
    print(f"\n📊  Convergence chart saved → {out_path}")
    plt.close(fig)

    return ga, best


if __name__ == "__main__":
    run_test(num_days=3, pop_size=150, generations=255)

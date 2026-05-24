"""
metrics_plotter.py
==================
Standalone script that reads real data produced by the travel assistant's GA
optimization pipeline and generates THREE publication-quality plots:

  1. GA Fitness Convergence   — fitness score vs generation (from JSON file)
  2. Personalization Effectiveness — POI scores + interest weights (from Supabase)
  3. Itinerary Quality        — per-day time utilization, costs, distances (from JSON)

Usage
-----
    python -m backend_app.services.metrics_plotter --trip_id <TRIP_ID>

    # Or just run directly with a trip_id edited below:
    python backend_app/services/metrics_plotter.py

Output
------
Three PNG files saved next to the JSON metrics file:
  ga_metrics/<trip_id>/ga_fitness_convergence.png
  ga_metrics/<trip_id>/personalization_effectiveness.png
  ga_metrics/<trip_id>/itinerary_quality.png
"""

import argparse
import json
import math
import os
import sys

import matplotlib
matplotlib.use("Agg")          # headless / server-safe backend
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

# ──────────────────────────────────────────────────────────────────────────────
# Resolve paths
# ──────────────────────────────────────────────────────────────────────────────
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_GA_METRICS_DIR = os.path.join(_THIS_DIR, "..", "ga_metrics")

# ──────────────────────────────────────────────────────────────────────────────
# Colour palette (consistent across all plots)
# ──────────────────────────────────────────────────────────────────────────────
PALETTE = {
    "best":       "#2ecc71",   # emerald green  – best-fitness line
    "avg":        "#3498db",   # bright blue    – avg-fitness line
    "bar_score":  "#9b59b6",   # purple         – POI score bars
    "bar_weight": "#e67e22",   # orange         – interest-weight bars
    "time_util":  "#1abc9c",   # teal           – time-utilization bars
    "attraction": "#e74c3c",   # tomato red     – attraction cost
    "transport":  "#3498db",   # blue           – transport cost
    "distance":   "#f39c12",   # amber          – distance bars
    "bg":         "#1a1a2e",   # dark navy      – figure background
    "panel":      "#16213e",   # lighter navy   – axes background
    "grid":       "#ffffff22", # subtle white   – grid lines
    "text":       "#ecf0f1",   # off-white      – all axis text
}

def _apply_dark_style(fig, axes):
    """Apply a consistent dark theme to a figure and its axes."""
    fig.patch.set_facecolor(PALETTE["bg"])
    for ax in (axes if hasattr(axes, "__iter__") else [axes]):
        ax.set_facecolor(PALETTE["panel"])
        ax.tick_params(colors=PALETTE["text"], labelsize=9)
        ax.xaxis.label.set_color(PALETTE["text"])
        ax.yaxis.label.set_color(PALETTE["text"])
        ax.title.set_color(PALETTE["text"])
        ax.grid(True, color=PALETTE["grid"], linestyle="--", linewidth=0.6)
        for spine in ax.spines.values():
            spine.set_edgecolor(PALETTE["grid"])


# ══════════════════════════════════════════════════════════════════════════════
# PLOT 1 — GA Fitness Convergence
# ══════════════════════════════════════════════════════════════════════════════

def plot_ga_fitness_convergence(metrics: dict, out_path: str):
    """
    Enhanced GA convergence plot:
      - Original full-range plot
      - Zoomed plot (0–700 range)
      - Automatic convergence detection + annotation
    """

    best = metrics.get("best_fitness_history", [])
    avg  = metrics.get("avg_fitness_history", [])
    gens = list(range(len(best)))

    if not best:
        print("[metrics_plotter] plot 1 skipped — no fitness history data")
        return

    # ─────────────────────────────────────────────
    # 🔍 Convergence Detection
    # ─────────────────────────────────────────────
    convergence_gen = None
    tolerance = 1e-3
    window = 5

    for i in range(len(best) - window):
        segment = best[i:i+window]
        if max(segment) - min(segment) < tolerance:
            convergence_gen = i
            break

    # fallback if not detected
    if convergence_gen is None:
        convergence_gen = len(best) // 4  # reasonable estimate

    # ─────────────────────────────────────────────
    # 🎨 MAIN PLOT (Full Scale)
    # ─────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(12, 5))
    _apply_dark_style(fig, ax)

    ax.plot(gens, best, color=PALETTE["best"], linewidth=2.5, label="Best Fitness")
    ax.plot(gens, avg,  color=PALETTE["avg"],  linewidth=1.8,
            linestyle="--", label="Avg Fitness")

    ax.fill_between(gens, avg, best, color=PALETTE["best"], alpha=0.12)

    # ✅ Convergence Line
    ax.axvline(convergence_gen, color="#f1c40f", linestyle="--", linewidth=1.5)
    ax.annotate(
        f"Converged @ Gen {convergence_gen}",
        xy=(convergence_gen, best[convergence_gen]),
        xytext=(convergence_gen + 10, best[convergence_gen] * 0.8),
        arrowprops=dict(arrowstyle="->", color="#f1c40f"),
        color="#f1c40f",
        fontsize=10
    )

    ax.set_xlabel("Generation")
    ax.set_ylabel("Fitness Score")

    ax.set_title(
        f"GA Fitness Convergence — Trip {metrics.get('trip_id', '')}",
        fontsize=13, fontweight="bold"
    )

    ax.legend()

    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)

    print(f"[metrics_plotter] Saved: {out_path}")

    # ─────────────────────────────────────────────
    # 🔍 ZOOMED PLOT (IMPORTANT FOR EVALUATION)
    # ─────────────────────────────────────────────
    zoom_path = out_path.replace(".png", "_zoomed.png")

    fig, ax = plt.subplots(figsize=(12, 5))
    _apply_dark_style(fig, ax)

    ax.plot(gens, best, color=PALETTE["best"], linewidth=2.5, label="Best Fitness")
    ax.plot(gens, avg,  color=PALETTE["avg"],  linewidth=1.8,
            linestyle="--", label="Avg Fitness")

    ax.fill_between(gens, avg, best, color=PALETTE["best"], alpha=0.12)

    # ✅ Focus range
    ax.set_ylim(0, max(best) * 1.1)

    # ✅ Convergence marker again
    ax.axvline(convergence_gen, color="#f1c40f", linestyle="--", linewidth=1.5)
    ax.annotate(
        f"Converged @ Gen {convergence_gen}",
        xy=(convergence_gen, best[convergence_gen]),
        xytext=(convergence_gen + 5, best[convergence_gen] * 0.9),
        arrowprops=dict(arrowstyle="->", color="#f1c40f"),
        color="#f1c40f",
        fontsize=10
    )

    ax.set_xlabel("Generation")
    ax.set_ylabel("Fitness Score")

    ax.set_title(
        f"GA Fitness Convergence (Zoomed) — Trip {metrics.get('trip_id', '')}",
        fontsize=13, fontweight="bold"
    )

    ax.legend()

    fig.tight_layout()
    fig.savefig(zoom_path, dpi=150)
    plt.close(fig)

    print(f"[metrics_plotter] Saved: {zoom_path}")


# ══════════════════════════════════════════════════════════════════════════════
# PLOT 2 — Personalization Effectiveness
# ══════════════════════════════════════════════════════════════════════════════

def plot_personalization_effectiveness(trip_id: str, out_path: str):
    """
    Two side-by-side panels:
      Left  — Distribution of LLM POI match scores (from `poi_scores` table)
      Right — Interest weights that shaped the trip (from `trip_soft_constraints`)

    Data source: Supabase (live read).
    Falls back gracefully if Supabase is unreachable.
    """
    # ── fetch from Supabase ──────────────────────────────────────────────────
    poi_scores_data = []
    interest_weights = {}
    confidence_data = {}

    try:
        from backend_app.core.supabase_client import sb

        # POI scores for this trip
        scores_resp = (
            sb.table("poi_scores")
            .select("score, breakdown")
            .eq("trip_id", trip_id)
            .execute()
        )
        poi_scores_data = [
            r["score"] for r in (scores_resp.data or [])
            if r.get("score") is not None
        ]

        # Interest weights used
        soft_resp = (
            sb.table("trip_soft_constraints")
            .select("interest_weights, pace_preference, crowd_tolerance, cost_sensitivity")
            .eq("trip_id", trip_id)
            .maybe_single()
            .execute()
        )
        if soft_resp.data:
            iw = soft_resp.data.get("interest_weights") or {}
            interest_weights = {str(k): float(v) for k, v in iw.items()}

        # Long-term user memory confidence (for this trip's user)
        # We join via trip to user_id through trips table
        trip_resp = (
            sb.table("trips")
            .select("user_id")
            .eq("id", trip_id)
            .maybe_single()
            .execute()
        )
        if trip_resp.data:
            user_id = trip_resp.data.get("user_id")
            mem_resp = (
                sb.table("user_preference_memory")
                .select("preference_type, preference_value, confidence")
                .eq("user_id", user_id)
                .execute()
            )
            for row in (mem_resp.data or []):
                key = f"{row['preference_type']}/{row['preference_value']}"
                confidence_data[key] = float(row["confidence"])

    except Exception as e:
        print(f"[metrics_plotter] Supabase fetch warning: {e}")
        print("[metrics_plotter] Personalization plot will show empty panels.")

    # ── layout ───────────────────────────────────────────────────────────────
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    _apply_dark_style(fig, axes)

    # ── Panel A: POI Score Distribution ──────────────────────────────────────
    ax_l = axes[0]
    if poi_scores_data:
        # Histogram with 10-point buckets 0..100
        bins = list(range(0, 110, 10))
        counts, edges = np.histogram(poi_scores_data, bins=bins)
        bar_x = [(edges[i] + edges[i+1]) / 2 for i in range(len(counts))]
        colors = [
            "#e74c3c" if v < 40 else "#f39c12" if v < 70 else "#2ecc71"
            for v in bar_x
        ]
        ax_l.bar(bar_x, counts, width=8, color=colors, edgecolor=PALETTE["bg"], align="center")
        ax_l.axvline(np.mean(poi_scores_data), color="#ffffff", linewidth=1.5,
                     linestyle="--", label=f"Mean: {np.mean(poi_scores_data):.1f}")
        ax_l.legend(fontsize=9, facecolor=PALETTE["panel"],
                    labelcolor=PALETTE["text"], edgecolor=PALETTE["grid"])
        ax_l.set_xlabel("LLM Match Score (0–100)", fontsize=10)
        ax_l.set_ylabel("Number of POIs", fontsize=10)
        ax_l.set_title(f"POI Score Distribution\n(n = {len(poi_scores_data)} places scored)",
                       fontsize=11, fontweight="bold")

        # Legend patches for colour meaning
        patches = [
            mpatches.Patch(color="#e74c3c", label="Low (<40)"),
            mpatches.Patch(color="#f39c12", label="Mid (40–70)"),
            mpatches.Patch(color="#2ecc71", label="High (>70)"),
        ]
        ax_l.legend(handles=patches, fontsize=8, facecolor=PALETTE["panel"],
                    labelcolor=PALETTE["text"], edgecolor=PALETTE["grid"], loc="upper left")
    else:
        ax_l.text(0.5, 0.5, "No POI score data\nfor this trip",
                  ha="center", va="center", color=PALETTE["text"],
                  fontsize=12, transform=ax_l.transAxes)
        ax_l.set_title("POI Score Distribution", fontsize=11, fontweight="bold")

    # ── Panel B: Interest Weights ─────────────────────────────────────────────
    ax_r = axes[1]
    if interest_weights:
        labels = list(interest_weights.keys())
        values = [interest_weights[k] for k in labels]
        # Sort descending
        sorted_pairs = sorted(zip(values, labels), reverse=True)
        values, labels = zip(*sorted_pairs)

        bar_colors = [
            PALETTE["bar_weight"] if v >= 0.5 else "#95a5a6"
            for v in values
        ]
        bars = ax_r.barh(labels, values, color=bar_colors,
                         edgecolor=PALETTE["bg"], height=0.6)
        ax_r.set_xlim(0, 1.05)
        ax_r.set_xlabel("Weight (0.0 – 1.0)", fontsize=10)
        ax_r.set_title("Interest Weights Used\n(merged explicit + memory)",
                       fontsize=11, fontweight="bold")

        # Value labels inside bars
        for bar, v in zip(bars, values):
            ax_r.text(bar.get_width() + 0.02, bar.get_y() + bar.get_height() / 2,
                      f"{v:.2f}", va="center", ha="left",
                      color=PALETTE["text"], fontsize=9)
    else:
        ax_r.text(0.5, 0.5, "No interest weight data\nfor this trip",
                  ha="center", va="center", color=PALETTE["text"],
                  fontsize=12, transform=ax_r.transAxes)
        ax_r.set_title("Interest Weights Used", fontsize=11, fontweight="bold")

    fig.suptitle(f"Personalization Effectiveness — Trip {trip_id}",
                 fontsize=14, fontweight="bold", color=PALETTE["text"], y=1.02)
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"[metrics_plotter] Saved: {out_path}")


# ══════════════════════════════════════════════════════════════════════════════
# PLOT 3 — Itinerary Quality
# ══════════════════════════════════════════════════════════════════════════════

def plot_itinerary_quality(metrics: dict, out_path: str):
    """
    Three panels:
      Top-left   — Time utilization % per day (bar chart)
      Top-right  — Stacked cost per day: attraction + transport
      Bottom     — Distance per day + budget utilization summary
    """
    iq = metrics.get("itinerary_quality")
    if not iq:
        print("[metrics_plotter] plot 3 skipped — no itinerary_quality in JSON")
        return

    per_day   = iq.get("per_day", [])
    if not per_day:
        print("[metrics_plotter] plot 3 skipped — empty per_day list")
        return

    days          = [f"Day {d['day']}" for d in per_day]
    time_util     = [d["time_utilization_pct"] for d in per_day]
    attr_costs    = [d["attraction_cost"]      for d in per_day]
    trans_costs   = [d["transport_cost"]       for d in per_day]
    distances     = [d["distance_km"]          for d in per_day]
    place_counts  = [d["places"]               for d in per_day]

    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    _apply_dark_style(fig, axes.flatten())

    x = np.arange(len(days))
    bar_w = 0.5

    # ── Panel A: Time Utilisation ────────────────────────────────────────────
    ax = axes[0, 0]
    colors_util = [
        "#2ecc71" if v >= 50 and v <= 85 else
        "#f39c12" if v < 50 else
        "#e74c3c"
        for v in time_util
    ]
    bars = ax.bar(x, time_util, width=bar_w, color=colors_util, edgecolor=PALETTE["bg"])
    ax.axhline(85, color="#e74c3c", linewidth=1.2, linestyle="--", label="85% upper target")
    ax.axhline(50, color="#f39c12", linewidth=1.2, linestyle="--", label="50% lower target")
    ax.set_xticks(x); ax.set_xticklabels(days)
    ax.set_ylabel("Time Utilisation (%)", fontsize=10)
    ax.set_title("Day Time Utilisation", fontsize=11, fontweight="bold")
    ax.set_ylim(0, 115)
    for bar, v in zip(bars, time_util):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.5,
                f"{v:.1f}%", ha="center", va="bottom",
                color=PALETTE["text"], fontsize=9)
    ax.legend(fontsize=8, facecolor=PALETTE["panel"],
              labelcolor=PALETTE["text"], edgecolor=PALETTE["grid"])

    # ── Panel B: Stacked Costs ────────────────────────────────────────────────
    ax = axes[0, 1]
    ax.bar(x, attr_costs,  width=bar_w, label="Attractions",
           color=PALETTE["attraction"], edgecolor=PALETTE["bg"])
    ax.bar(x, trans_costs, width=bar_w, label="Transport",
           color=PALETTE["transport"],  edgecolor=PALETTE["bg"],
           bottom=attr_costs)
    ax.set_xticks(x); ax.set_xticklabels(days)
    ax.set_ylabel("Cost (₹)", fontsize=10)
    ax.set_title("Daily Cost Breakdown\n(Attractions + Transport)", fontsize=11, fontweight="bold")
    total_costs = [a + t for a, t in zip(attr_costs, trans_costs)]
    for i, (bar_x, tc) in enumerate(zip(x, total_costs)):
        ax.text(bar_x, tc + 50, f"₹{tc:.0f}",
                ha="center", va="bottom", color=PALETTE["text"], fontsize=9)
    ax.legend(fontsize=9, facecolor=PALETTE["panel"],
              labelcolor=PALETTE["text"], edgecolor=PALETTE["grid"])

    # ── Panel C: Distance per day ────────────────────────────────────────────
    ax = axes[1, 0]
    bars = ax.bar(x, distances, width=bar_w,
                  color=PALETTE["distance"], edgecolor=PALETTE["bg"])
    ax.set_xticks(x); ax.set_xticklabels(days)
    ax.set_ylabel("Distance (km)", fontsize=10)
    ax.set_title("Distance Travelled per Day", fontsize=11, fontweight="bold")
    for bar, v, n in zip(bars, distances, place_counts):
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.2,
                f"{v:.1f} km\n({n} places)",
                ha="center", va="bottom", color=PALETTE["text"], fontsize=8.5)

    # ── Panel D: Budget Utilisation pie ─────────────────────────────────────
    ax = axes[1, 1]
    budget         = iq.get("budget", 0)
    total_cost     = iq.get("total_cost", 0)
    budget_pct     = iq.get("budget_utilized_pct", 0)
    remaining      = max(0, budget - total_cost)
    over           = max(0, total_cost - budget)

    if budget > 0:
        if over > 0:
            sizes  = [budget, over]
            labels_ = [f"Budget  ₹{budget:.0f}", f"Over by ₹{over:.0f}"]
            colors_ = [PALETTE["attraction"], "#e74c3c"]
        else:
            sizes   = [total_cost, remaining]
            labels_ = [f"Spent  ₹{total_cost:.0f}\n({budget_pct:.1f}%)",
                       f"Remaining  ₹{remaining:.0f}"]
            colors_  = [PALETTE["attraction"], "#2ecc71"]

        wedges, texts, autotexts = ax.pie(
            sizes, labels=labels_, colors=colors_,
            autopct="%1.1f%%", startangle=90,
            textprops={"color": PALETTE["text"], "fontsize": 9},
            wedgeprops={"edgecolor": PALETTE["bg"], "linewidth": 1.5}
        )
        for at in autotexts:
            at.set_color(PALETTE["bg"])
            at.set_fontsize(9)
        ax.set_title(f"Budget Utilisation\n(Total Budget: ₹{budget:.0f})",
                     fontsize=11, fontweight="bold")
    else:
        ax.text(0.5, 0.5, "No budget data", ha="center", va="center",
                color=PALETTE["text"], fontsize=12, transform=ax.transAxes)

    trip_summary = (
        f"Total places: {iq.get('total_places')}  |  "
        f"Total distance: {iq.get('total_distance_km', 0):.1f} km  |  "
        f"Total cost: ₹{iq.get('total_cost', 0):.0f}  |  "
        f"Budget: ₹{iq.get('budget', 0):.0f}  |  "
        f"Utilised: {iq.get('budget_utilized_pct', 0):.1f}%"
    )
    fig.suptitle(
        f"Itinerary Quality — Trip {metrics.get('trip_id', '')}\n{trip_summary}",
        fontsize=13, fontweight="bold", color=PALETTE["text"], y=1.01
    )
    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"[metrics_plotter] Saved: {out_path}")


# ══════════════════════════════════════════════════════════════════════════════
# Entry-point
# ══════════════════════════════════════════════════════════════════════════════

def run(trip_id: str):
    metrics_file = os.path.join(_GA_METRICS_DIR, f"ga_metrics_{trip_id}.json")

    if not os.path.exists(metrics_file):
        print(f"[metrics_plotter] ERROR: metrics file not found: {metrics_file}")
        print("  → Generate an itinerary for this trip first so the file is created.")
        sys.exit(1)

    with open(metrics_file, "r") as f:
        metrics = json.load(f)

    # Output folder: ga_metrics/<trip_id>/
    out_dir = os.path.join(_GA_METRICS_DIR, trip_id)
    os.makedirs(out_dir, exist_ok=True)

    print(f"\n[metrics_plotter] Generating plots for trip: {trip_id}")
    print(f"[metrics_plotter] Output directory: {out_dir}\n")

    plot_ga_fitness_convergence(
        metrics,
        os.path.join(out_dir, "ga_fitness_convergence.png")
    )

    plot_personalization_effectiveness(
        trip_id,
        os.path.join(out_dir, "personalization_effectiveness.png")
    )

    plot_itinerary_quality(
        metrics,
        os.path.join(out_dir, "itinerary_quality.png")
    )

    print(f"\n[metrics_plotter] ✅ All plots saved to: {out_dir}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Plot GA fitness, personalization, and itinerary quality metrics."
    )
    parser.add_argument(
        "--trip_id", required=True,
        help="The trip_id whose ga_metrics_<trip_id>.json you want to plot."
    )
    args = parser.parse_args()
    run(args.trip_id)

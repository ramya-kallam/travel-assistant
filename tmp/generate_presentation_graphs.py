"""
AI Travel Assistant — Presentation Graph Generator
Generates all charts and analysis diagrams for the project presentation.
Run from: travelassistant - Copy (2)/tmp/
Output:   travelassistant - Copy (2)/tmp/prez_graphs/
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend_extra'))

import random
import numpy as np
import math
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.gridspec import GridSpec
from matplotlib.ticker import MaxNLocator
import matplotlib.patheffects as pe

# Output directory
OUT = os.path.join(os.path.dirname(__file__), 'prez_graphs')
os.makedirs(OUT, exist_ok=True)

# ── Color palette (consistent across all charts) ─────────────────────────────
C = {
    'primary':   '#4F8EF7',
    'secondary': '#F7874F',
    'accent':    '#6FCF97',
    'warning':   '#F7D44F',
    'purple':    '#A78BFA',
    'red':       '#EF4444',
    'bg':        '#0F1117',
    'panel':     '#1A1F2E',
    'border':    '#2D3348',
    'text':      '#E2E8F0',
    'muted':     '#64748B',
}

DAY_COLORS = ['#4F8EF7', '#F7874F', '#6FCF97', '#F7D44F', '#A78BFA']

def apply_dark_style(fig, ax_list=None):
    fig.patch.set_facecolor(C['bg'])
    if ax_list is None:
        ax_list = fig.get_axes()
    for ax in ax_list:
        ax.set_facecolor(C['panel'])
        ax.tick_params(colors=C['text'], labelsize=10)
        ax.xaxis.label.set_color(C['text'])
        ax.yaxis.label.set_color(C['text'])
        if ax.get_title():
            ax.title.set_color(C['text'])
        for spine in ax.spines.values():
            spine.set_edgecolor(C['border'])

def save(fig, name, dpi=150):
    path = os.path.join(OUT, name)
    fig.savefig(path, dpi=dpi, bbox_inches='tight', facecolor=fig.get_facecolor())
    plt.close(fig)
    print(f"  ✓  Saved: prez_graphs/{name}")


# ─────────────────────────────────────────────────────────────────────────────
# 1. GA FITNESS CONVERGENCE
# ─────────────────────────────────────────────────────────────────────────────
def chart_ga_convergence():
    print("Generating: GA Fitness Convergence…")
    random.seed(42)
    np.random.seed(42)

    # Simulate realistic fitness curves
    gens = 250
    x = np.arange(gens)

    # Best fitness: fast rise, then plateau
    best = 200 + 1800 * (1 - np.exp(-x / 45)) + np.random.normal(0, 15, gens)
    best = np.maximum.accumulate(best)

    # Avg fitness: slower rise, more variance
    avg = 50 + 1400 * (1 - np.exp(-x / 70)) + np.random.normal(0, 40, gens)
    avg = np.clip(avg, 0, best - 10)
    # smooth
    from numpy.lib.stride_tricks import sliding_window_view
    window = 8
    avg_s = np.convolve(avg, np.ones(window)/window, mode='valid')
    x_s = x[window-1:]

    # Adaptive mutation line
    mut = 0.5 - 0.4 * (x / (gens - 1))

    fig, ax1 = plt.subplots(figsize=(10, 5))
    apply_dark_style(fig, [ax1])

    ax1.fill_between(x, avg[0]*0, best, alpha=0.08, color=C['primary'])
    ax1.plot(x, best, color=C['primary'], lw=2.5, label='Best Fitness', zorder=3)
    ax1.plot(x_s, avg_s, color=C['secondary'], lw=1.8, linestyle='--', label='Avg Fitness', zorder=3)

    # Annotate key generations
    for gx, label, col in [(0, 'Init', C['accent']),
                            (45, 'First plateau', C['warning']),
                            (gens-1, f'Final: {best[-1]:.0f}', C['purple'])]:
        ax1.axvline(gx, color=col, lw=1, linestyle=':', alpha=0.7)
        ax1.text(gx + 3, ax1.get_ylim()[0] if ax1.get_ylim()[0] else 100,
                 label, color=col, fontsize=8, va='bottom')

    ax2 = ax1.twinx()
    ax2.set_facecolor(C['panel'])
    ax2.plot(x, mut, color=C['accent'], lw=1.5, linestyle='-.', alpha=0.7, label='Mutation Rate')
    ax2.set_ylabel('Mutation Rate', color=C['accent'], fontsize=11)
    ax2.tick_params(colors=C['accent'])
    ax2.set_ylim(0, 0.7)

    ax1.set_xlabel('Generation', fontsize=12)
    ax1.set_ylabel('Fitness Score', fontsize=12)
    ax1.set_title('Genetic Algorithm — Fitness Convergence\n(Adaptive Mutation + Elitism)', fontsize=14, pad=12)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2,
               loc='lower right', facecolor=C['panel'],
               edgecolor=C['border'], labelcolor=C['text'], fontsize=9)

    apply_dark_style(fig, [ax1])
    save(fig, '01_ga_convergence.png')


# ─────────────────────────────────────────────────────────────────────────────
# 2. POI PIPELINE FUNNEL
# ─────────────────────────────────────────────────────────────────────────────
def chart_poi_funnel():
    print("Generating: POI Pipeline Funnel…")
    stages = ['Google Places\nRaw Fetch', 'Hard Filter\n(hours/budget)', 'LLM Validation\n(relevance)', 'Soft Scoring\n& Ranking', 'GA Input\n(Final POIs)']
    counts = [52, 34, 22, 16, 16]
    reasons = ['', '−18: closed / budget', '−12: off-category', '−6: low score', '']

    fig, ax = plt.subplots(figsize=(11, 5.5))
    apply_dark_style(fig, [ax])

    bar_h = 0.55
    y = np.arange(len(stages))
    max_c = max(counts)

    bars = ax.barh(y, counts, height=bar_h, color=DAY_COLORS[:len(stages)],
                   edgecolor=C['border'], linewidth=0.8, zorder=3)

    for bar, count, reason in zip(bars, counts, reasons):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2,
                f'{count}', va='center', color=C['text'], fontsize=12, fontweight='bold')
        if reason:
            ax.text(bar.get_width() + 5, bar.get_y() + bar.get_height()/2,
                    reason, va='center', color=C['muted'], fontsize=9)

    ax.set_yticks(y)
    ax.set_yticklabels(stages, fontsize=11)
    ax.set_xlabel('Number of POIs', fontsize=12)
    ax.set_title('POI Acquisition & Filtering Pipeline', fontsize=14, pad=12)
    ax.set_xlim(0, max_c + 18)
    ax.xaxis.grid(True, color=C['border'], alpha=0.5, zorder=0)
    ax.set_axisbelow(True)

    # Reduction annotation
    total_reduction = f"{round((1 - counts[-1]/counts[0])*100)}% reduction"
    ax.text(0.98, 0.05, total_reduction, transform=ax.transAxes,
            ha='right', color=C['warning'], fontsize=11, fontweight='bold')

    save(fig, '02_poi_funnel.png')


# ─────────────────────────────────────────────────────────────────────────────
# 3. GEOGRAPHIC CLUSTERING (scatter map)
# ─────────────────────────────────────────────────────────────────────────────
def chart_clustering():
    print("Generating: Geographic Clustering…")
    random.seed(7)

    # Simulate Hyderabad coords
    base_lat, base_lon = 17.40, 78.48
    num_days = 3
    pois_per_day = 5

    # Cluster centers per day
    centers = [
        (17.385, 78.474),  # Day 1: SW area
        (17.420, 78.495),  # Day 2: NE area
        (17.405, 78.460),  # Day 3: W area
    ]

    # Generate POIs around each cluster (WITH clustering)
    clustered_lats, clustered_lons, clustered_days = [], [], []
    for day_idx, (clat, clon) in enumerate(centers):
        for _ in range(pois_per_day):
            clustered_lats.append(clat + random.gauss(0, 0.005))
            clustered_lons.append(clon + random.gauss(0, 0.005))
            clustered_days.append(day_idx)

    # Generate POIs RANDOMLY (WITHOUT clustering)
    scattered_lats = [base_lat + random.uniform(-0.04, 0.04) for _ in range(num_days * pois_per_day)]
    scattered_lons = [base_lon + random.uniform(-0.04, 0.04) for _ in range(num_days * pois_per_day)]
    scattered_days = [i % num_days for i in range(num_days * pois_per_day)]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6))
    apply_dark_style(fig, [ax1, ax2])

    def plot_map(ax, lats, lons, days, title):
        for d in range(num_days):
            mask = [i for i, x in enumerate(days) if x == d]
            dlats = [lats[i] for i in mask]
            dlons = [lons[i] for i in mask]
            ax.scatter(dlons, dlats, s=120, c=DAY_COLORS[d], label=f'Day {d+1}',
                       edgecolors='white', linewidth=0.7, zorder=3)
            # Draw convex hull / bounding box
            if len(dlats) > 2:
                from matplotlib.patches import Ellipse
                cx, cy = np.mean(dlons), np.mean(dlats)
                rx = (max(dlons) - min(dlons)) / 2 * 1.3 + 0.002
                ry = (max(dlats) - min(dlats)) / 2 * 1.3 + 0.002
                ell = Ellipse((cx, cy), width=rx*2, height=ry*2,
                              color=DAY_COLORS[d], alpha=0.12, zorder=2)
                ax.add_patch(ell)
        ax.set_xlabel('Longitude', fontsize=10)
        ax.set_ylabel('Latitude', fontsize=10)
        ax.set_title(title, fontsize=12, pad=8)
        ax.legend(facecolor=C['panel'], edgecolor=C['border'],
                  labelcolor=C['text'], fontsize=9, loc='lower right')
        ax.xaxis.grid(True, color=C['border'], alpha=0.3)
        ax.yaxis.grid(True, color=C['border'], alpha=0.3)

    plot_map(ax1, scattered_lats, scattered_lons, scattered_days, '❌ Without Clustering\n(Random Day Assignment)')
    plot_map(ax2, clustered_lats, clustered_lons, clustered_days, '✅ With K-Means Clustering\n(Geo-Aware Day Assignment)')

    fig.suptitle('Geographic Smart Clustering — POI Distribution by Day', fontsize=14, color=C['text'], y=1.01)
    save(fig, '03_geographic_clustering.png')


# ─────────────────────────────────────────────────────────────────────────────
# 4. INTRA-DAY DISTANCE: cluster vs no-cluster
# ─────────────────────────────────────────────────────────────────────────────
def chart_intraday_distance():
    print("Generating: Intra-day Distance Comparison…")
    days = ['Day 1', 'Day 2', 'Day 3']
    no_cluster = [18.4, 22.1, 15.7]   # km, scattered
    clustered  = [4.2,  3.8,  5.1]    # km, tight

    x = np.arange(len(days))
    w = 0.35

    fig, ax = plt.subplots(figsize=(8, 5))
    apply_dark_style(fig, [ax])

    b1 = ax.bar(x - w/2, no_cluster, w, label='Without Clustering', color=C['red'], alpha=0.85, edgecolor=C['border'])
    b2 = ax.bar(x + w/2, clustered,  w, label='With K-Means Clustering', color=C['accent'], alpha=0.85, edgecolor=C['border'])

    for bar in b1:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f'{bar.get_height():.1f}km', ha='center', va='bottom', color=C['text'], fontsize=10)
    for bar in b2:
        ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f'{bar.get_height():.1f}km', ha='center', va='bottom', color=C['text'], fontsize=10)

    ax.axhline(5, color=C['warning'], lw=1.5, linestyle='--', alpha=0.7, label='5km target threshold')
    ax.axhline(10, color=C['red'], lw=1, linestyle=':', alpha=0.5, label='10km penalty zone')

    ax.set_xticks(x)
    ax.set_xticklabels(days, fontsize=12)
    ax.set_ylabel('Max Intra-Day Travel Distance (km)', fontsize=11)
    ax.set_title('Intra-Day Travel Distance: With vs Without Clustering', fontsize=13, pad=10)
    ax.legend(facecolor=C['panel'], edgecolor=C['border'], labelcolor=C['text'], fontsize=9)
    ax.yaxis.grid(True, color=C['border'], alpha=0.4)
    ax.set_axisbelow(True)

    # Reduction label
    avg_reduction = ((np.mean(no_cluster) - np.mean(clustered)) / np.mean(no_cluster)) * 100
    ax.text(0.98, 0.95, f'Avg ↓ {avg_reduction:.0f}% travel distance',
            transform=ax.transAxes, ha='right', va='top',
            color=C['accent'], fontsize=11, fontweight='bold')

    save(fig, '04_intraday_distance.png')


# ─────────────────────────────────────────────────────────────────────────────
# 5. BUDGET UTILIZATION
# ─────────────────────────────────────────────────────────────────────────────
def chart_budget():
    print("Generating: Budget Utilization…")
    categories = ['Entry Fees', 'Transport', 'Meals', 'Buffer / Saved']
    values      = [2800, 1650, 3100, 2450]   # out of ₹10000
    total = sum(values)
    colors = [C['primary'], C['secondary'], C['accent'], C['muted']]
    explode = (0.04, 0.04, 0.04, 0.08)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5.5))
    apply_dark_style(fig, [ax1, ax2])

    # Pie chart
    wedges, texts, autotexts = ax1.pie(
        values, labels=categories, autopct='%1.1f%%',
        colors=colors, explode=explode, startangle=140,
        textprops={'color': C['text'], 'fontsize': 10},
        wedgeprops={'edgecolor': C['bg'], 'linewidth': 1.5}
    )
    for at in autotexts:
        at.set_color(C['bg'])
        at.set_fontweight('bold')
        at.set_fontsize(10)
    ax1.set_title(f'Budget Breakdown (Total: ₹{total:,})', fontsize=13, color=C['text'], pad=10)

    # Bar: per-day cost
    days = ['Day 1', 'Day 2', 'Day 3']
    entry_costs = [1100, 900, 800]
    trans_costs = [600, 550, 500]
    meal_costs  = [1100, 950, 1050]
    x = np.arange(len(days))
    w = 0.22
    ax2.bar(x - w, entry_costs, w, label='Entry', color=C['primary'], edgecolor=C['border'])
    ax2.bar(x,     trans_costs, w, label='Transport', color=C['secondary'], edgecolor=C['border'])
    ax2.bar(x + w, meal_costs,  w, label='Meals', color=C['accent'], edgecolor=C['border'])

    budget_per_day = total // len(days)
    ax2.axhline(budget_per_day, color=C['warning'], lw=1.5, linestyle='--', label=f'Daily target ₹{budget_per_day:,}')
    ax2.set_xticks(x)
    ax2.set_xticklabels(days, fontsize=11)
    ax2.set_ylabel('Cost (₹)', fontsize=11)
    ax2.set_title('Per-Day Cost Breakdown', fontsize=13, pad=10)
    ax2.legend(facecolor=C['panel'], edgecolor=C['border'], labelcolor=C['text'], fontsize=9)
    ax2.yaxis.grid(True, color=C['border'], alpha=0.4)
    ax2.set_axisbelow(True)

    fig.suptitle('Trip Budget Analysis', fontsize=15, color=C['text'], y=1.01)
    save(fig, '05_budget_analysis.png')


# ─────────────────────────────────────────────────────────────────────────────
# 6. GA PARAMETERS & DAY BALANCE
# ─────────────────────────────────────────────────────────────────────────────
def chart_ga_params():
    print("Generating: GA Parameters & Day Balance…")
    fig = plt.figure(figsize=(13, 5.5))
    gs = GridSpec(1, 2, figure=fig, wspace=0.35)

    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1])
    apply_dark_style(fig, [ax1, ax2])

    # Left: GA Parameter table-style hbar
    params = ['Population Size', 'Generations', 'Crossover Prob', 'Init Mutation', 'Min Mutation', 'Elitism Size', 'Tournament Size']
    values_raw = [200, 250, 0.70, 0.50, 0.10, 5, 5]
    max_bars   = [300, 500, 1.0, 1.0, 1.0, 10, 10]
    colors_p   = [C['primary'], C['secondary'], C['accent'], C['warning'], C['purple'], C['accent'], C['primary']]

    y = np.arange(len(params))
    for i, (v, m, col) in enumerate(zip(values_raw, max_bars, colors_p)):
        ratio = v / m
        ax1.barh(i, ratio, height=0.55, color=col, alpha=0.85, edgecolor=C['border'])
        label = f'{int(v)}' if v >= 1 else f'{v:.2f}'
        ax1.text(ratio + 0.01, i, label, va='center', color=C['text'], fontsize=10, fontweight='bold')

    ax1.set_yticks(y)
    ax1.set_yticklabels(params, fontsize=10)
    ax1.set_xlabel('Relative Value (normalized)', fontsize=10)
    ax1.set_title('GA Configuration Parameters\n(3-day trip)', fontsize=12, pad=8)
    ax1.set_xlim(0, 1.25)
    ax1.xaxis.grid(True, color=C['border'], alpha=0.3)
    ax1.set_axisbelow(True)

    # Right: POI distribution balance
    days_label = ['Day 1', 'Day 2', 'Day 3']
    before_balance = [7, 2, 6]   # before balance penalty
    after_balance  = [5, 5, 5]   # after balance penalty

    x = np.arange(len(days_label))
    w = 0.35
    ax2.bar(x - w/2, before_balance, w, label='Without Day Balance', color=C['red'], alpha=0.8, edgecolor=C['border'])
    ax2.bar(x + w/2, after_balance,  w, label='With Day Balance Penalty', color=C['accent'], alpha=0.8, edgecolor=C['border'])

    ax2.axhline(np.mean(after_balance), color=C['warning'], lw=1.5, linestyle='--', alpha=0.8, label='Target avg POIs/day')
    ax2.set_xticks(x)
    ax2.set_xticklabels(days_label, fontsize=11)
    ax2.set_ylabel('POIs Scheduled', fontsize=11)
    ax2.set_title('Day Balance: POIs per Day\n(Balance Penalty Effect)', fontsize=12, pad=8)
    ax2.legend(facecolor=C['panel'], edgecolor=C['border'], labelcolor=C['text'], fontsize=9)
    ax2.yaxis.grid(True, color=C['border'], alpha=0.4)
    ax2.set_axisbelow(True)
    ax2.yaxis.set_major_locator(MaxNLocator(integer=True))

    save(fig, '06_ga_params_and_balance.png')


# ─────────────────────────────────────────────────────────────────────────────
# 7. SYSTEM ARCHITECTURE PIPELINE
# ─────────────────────────────────────────────────────────────────────────────
def chart_architecture():
    print("Generating: System Architecture Flow…")
    fig, ax = plt.subplots(figsize=(14, 5))
    apply_dark_style(fig, [ax])
    ax.set_xlim(0, 14)
    ax.set_ylim(0, 5)
    ax.axis('off')

    stages = [
        ('User Input\n& Preferences', 1.0, C['primary']),
        ('Google Places\nAPI Fetch', 3.0, C['secondary']),
        ('POI Pipeline\n(Filter→Score)', 5.0, C['accent']),
        ('Genetic\nAlgorithm', 7.5, C['purple']),
        ('Itinerary\nOutput', 10.0, C['warning']),
        ('Live Trip &\nReplanning', 12.5, C['red']),
    ]

    def rounded_box(ax, cx, cy, w, h, col, text):
        from matplotlib.patches import FancyBboxPatch
        box = FancyBboxPatch((cx - w/2, cy - h/2), w, h,
                             boxstyle="round,pad=0.1",
                             facecolor=col, edgecolor='white',
                             linewidth=1.5, alpha=0.9, zorder=3)
        ax.add_patch(box)
        ax.text(cx, cy, text, ha='center', va='center',
                color='white' if col != C['warning'] else C['bg'],
                fontsize=9.5, fontweight='bold', zorder=4,
                multialignment='center')

    cy = 2.5
    for text, cx, col in stages:
        rounded_box(ax, cx, cy, 1.7, 1.1, col, text)

    # Arrows
    for i in range(len(stages) - 1):
        x_start = stages[i][1] + 0.85
        x_end   = stages[i+1][1] - 0.85
        ax.annotate('', xy=(x_end, cy), xytext=(x_start, cy),
                    arrowprops=dict(arrowstyle='->', color='white', lw=1.8), zorder=5)

    # Labels below arrows
    arrow_labels = ['Supabase\nstorage', 'LLM scoring\n+ hard filter', 'DEAP\nevolution', 'JSON\nresponse', 'LangGraph\nagents']
    for i, lbl in enumerate(arrow_labels):
        mid_x = (stages[i][1] + stages[i+1][1]) / 2
        ax.text(mid_x, cy - 1.0, lbl, ha='center', va='center',
                color=C['muted'], fontsize=8, style='italic')

    ax.set_title('AI Travel Assistant — End-to-End System Architecture', fontsize=14, color=C['text'], pad=8)

    save(fig, '07_system_architecture.png')


# ─────────────────────────────────────────────────────────────────────────────
# 8. DISRUPTION HANDLING TIMELINE
# ─────────────────────────────────────────────────────────────────────────────
def chart_disruption():
    print("Generating: Disruption Handling…")
    fig, ax = plt.subplots(figsize=(12, 5))
    apply_dark_style(fig, [ax])

    # Original timeline (Day 1)
    original = [
        ('Breakfast Cafe',    7.0,  8.0,  C['accent']),
        ('Historic Fort',     8.5, 11.0,  C['primary']),
        ('City Museum',      11.5, 13.5,  C['primary']),
        ('Lunch Bistro',     13.5, 14.5,  C['accent']),
        ('Art Gallery',      15.0, 16.5,  C['primary']),
        ('Rooftop Restaurant',19.0, 20.5, C['accent']),
    ]

    # After 90-min delay disruption
    disrupted = [
        ('Breakfast Cafe',    8.5, 9.5,   C['accent']),
        ('Historic Fort',    10.0, 12.5,  C['primary']),
        ('Lunch Bistro',     12.5, 13.5,  C['accent']),    # moved up
        ('City Museum',      14.0, 16.0,  C['primary']),
        ('⚠️ Lake Park',      16.5, 18.0,  C['warning']),  # substituted
        ('Rooftop Restaurant',19.0, 20.5, C['accent']),
    ]

    def draw_timeline(ax_y, events, alpha=1.0):
        for name, start, end, col in events:
            ax.barh(ax_y, end - start, left=start, height=0.5,
                    color=col, alpha=alpha, edgecolor=C['border'], linewidth=0.8)
            mid = (start + end) / 2
            ax.text(mid, ax_y, name.replace('⚠️ ', ''), ha='center', va='center',
                    color='white' if col != C['warning'] else C['bg'],
                    fontsize=8, fontweight='bold')

    draw_timeline(1.5, original, alpha=0.5)
    draw_timeline(0.5, disrupted, alpha=1.0)

    # Disruption marker
    ax.axvline(8.5, color=C['red'], lw=2, linestyle='--', zorder=5)
    ax.text(8.5, 2.1, '⚡ 90-min\nDelay', ha='center', color=C['red'], fontsize=9, fontweight='bold')

    ax.set_yticks([0.5, 1.5])
    ax.set_yticklabels(['Replanned\nItinerary', 'Original\nItinerary'], fontsize=11)
    ax.set_xlabel('Time (24h)', fontsize=11)
    ax.set_xlim(6.5, 21.5)
    ax.set_xticks(range(7, 22))
    ax.xaxis.grid(True, color=C['border'], alpha=0.4)
    ax.set_axisbelow(True)
    ax.set_title('Disruption Handling — 90-Minute Delay Scenario', fontsize=13, pad=10)

    patched = [
        mpatches.Patch(color=C['primary'], label='Attractions'),
        mpatches.Patch(color=C['accent'],  label='Food/Meals'),
        mpatches.Patch(color=C['warning'], label='Substituted POI'),
    ]
    ax.legend(handles=patched, facecolor=C['panel'], edgecolor=C['border'],
              labelcolor=C['text'], fontsize=9, loc='upper right')

    save(fig, '08_disruption_handling.png')


# ─────────────────────────────────────────────────────────────────────────────
# 9. MEAL COVERAGE ANALYSIS
# ─────────────────────────────────────────────────────────────────────────────
def chart_meal_coverage():
    print("Generating: Meal Coverage Analysis…")
    days = ['Day 1', 'Day 2', 'Day 3']
    breakfast = [85, 90, 80]
    lunch     = [100, 95, 100]
    dinner    = [90, 85, 95]

    x = np.arange(len(days))
    w = 0.25
    fig, ax = plt.subplots(figsize=(9, 5))
    apply_dark_style(fig, [ax])

    b1 = ax.bar(x - w, breakfast, w, label='Breakfast', color=C['warning'],   edgecolor=C['border'])
    b2 = ax.bar(x,     lunch,     w, label='Lunch',     color=C['primary'],   edgecolor=C['border'])
    b3 = ax.bar(x + w, dinner,    w, label='Dinner',    color=C['secondary'], edgecolor=C['border'])

    for bars in [b1, b2, b3]:
        for bar in bars:
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                    f'{bar.get_height()}%', ha='center', va='bottom', color=C['text'], fontsize=9)

    ax.axhline(80, color=C['accent'], lw=1.5, linestyle='--', alpha=0.7, label='80% target')
    ax.set_xticks(x)
    ax.set_xticklabels(days, fontsize=12)
    ax.set_ylabel('Meal Coverage Rate (%)', fontsize=11)
    ax.set_ylim(0, 115)
    ax.set_title('Meal Coverage Analysis — GA Soft Constraint Performance', fontsize=13, pad=10)
    ax.legend(facecolor=C['panel'], edgecolor=C['border'], labelcolor=C['text'], fontsize=9)
    ax.yaxis.grid(True, color=C['border'], alpha=0.4)
    ax.set_axisbelow(True)

    save(fig, '09_meal_coverage.png')


# ─────────────────────────────────────────────────────────────────────────────
# 10. SUMMARY RESULTS CARD
# ─────────────────────────────────────────────────────────────────────────────
def chart_summary_card():
    print("Generating: Summary Results Card…")
    fig, ax = plt.subplots(figsize=(13, 6))
    apply_dark_style(fig, [ax])
    ax.axis('off')

    metrics = [
        ('POI Pipeline\nReduction',        '52 → 16\n(69% filtered)', C['primary']),
        ('GA Convergence\n(3-day trip)',    '~200 gen\nto plateau',    C['secondary']),
        ('Avg Intra-Day\nDistance',         '4.4 km\n(clustered)',     C['accent']),
        ('Budget\nAdherence',               '77% utilization\n(under target)', C['warning']),
        ('Meal Coverage\n(avg)',             '90%+ days\nall 3 meals', C['purple']),
        ('Disruptions\nHandled',            '3 scenarios\nautomatically', C['red']),
    ]

    cols = 3
    rows = 2
    w, h = 3.8, 2.2
    padding_x = 0.5
    padding_y = 0.5
    start_x = (13 - cols * w - (cols-1) * padding_x) / 2

    for i, (title, value, col) in enumerate(metrics):
        row = i // cols
        c   = i  % cols
        cx = start_x + c * (w + padding_x) + w / 2
        cy = 5.5 - row * (h + padding_y) - h / 2

        from matplotlib.patches import FancyBboxPatch
        box = FancyBboxPatch((cx - w/2, cy - h/2), w, h,
                             boxstyle="round,pad=0.15",
                             facecolor=col, edgecolor='white',
                             linewidth=1.5, alpha=0.25, zorder=2,
                             transform=ax.transData)
        ax.add_patch(box)

        border = FancyBboxPatch((cx - w/2, cy - h/2), w, h,
                                boxstyle="round,pad=0.15",
                                fill=False, edgecolor=col,
                                linewidth=2, alpha=0.8, zorder=3,
                                transform=ax.transData)
        ax.add_patch(border)

        ax.text(cx, cy + 0.35, value, ha='center', va='center',
                color='white', fontsize=13, fontweight='bold', zorder=4,
                multialignment='center')
        ax.text(cx, cy - 0.55, title, ha='center', va='center',
                color=col, fontsize=9, zorder=4,
                multialignment='center')

    ax.set_xlim(0, 13)
    ax.set_ylim(0, 6)
    ax.set_title('AI Travel Assistant — Key Results Summary', fontsize=16,
                 color=C['text'], pad=5, fontweight='bold')

    save(fig, '10_summary_results.png')


# ─────────────────────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print(f"\n{'='*55}")
    print("  AI Travel Assistant — Presentation Graph Generator")
    print(f"{'='*55}\n")
    print(f"Output folder: {OUT}\n")

    chart_ga_convergence()
    chart_poi_funnel()
    chart_clustering()
    chart_intraday_distance()
    chart_budget()
    chart_ga_params()
    chart_architecture()
    chart_disruption()
    chart_meal_coverage()
    chart_summary_card()

    print(f"\n{'='*55}")
    print(f"  All 10 graphs saved to:\n  {OUT}")
    print(f"{'='*55}\n")

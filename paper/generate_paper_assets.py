"""
Generates all verified empirical outputs and 300-DPI IEEE-formatted figures
for the GeoDC-EcoNet IEEE paper directly from the project's Python models
and JSON datasets.
"""

import json
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

# Add project root to path
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from models.ml_resource_engine import MLResourcePredictor
from models.opportunity_cost_optimizer import OpportunityCostOptimizer
from models.macro_economic_simulator import MacroEconomicSimulator

FIG_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(FIG_DIR, exist_ok=True)

# IEEE Publication Styling
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "font.size": 8.5,
    "axes.titlesize": 9,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.5,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "axes.linewidth": 0.7,
    "grid.linewidth": 0.4,
    "grid.alpha": 0.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

# Colorblind-safe IEEE palette
NAVY = "#1B365D"
TEAL = "#007A87"
AMBER = "#D97706"
CRIMSON = "#B91C1C"
SLATE = "#475569"
LIGHT_BG = "#F8FAFC"


def make_fig1_architecture():
    """Fig. 1: GeoDC-EcoNet System & Computational Pipeline (Double-column width 7.16 in)."""
    fig, ax = plt.subplots(figsize=(7.16, 2.55))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 3.6)
    ax.axis("off")

    def draw_box(x, y, w, h, title, body, fc, ec, title_color="white"):
        rect = patches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.04,rounding_size=0.08",
            facecolor=fc, edgecolor=ec, linewidth=1.1
        )
        ax.add_patch(rect)
        # Header band
        hdr_h = 0.42
        hdr = patches.FancyBboxPatch(
            (x, y + h - hdr_h), w, hdr_h,
            boxstyle="round,pad=0.04,rounding_size=0.08",
            facecolor=ec, edgecolor=ec, linewidth=0.8
        )
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - hdr_h / 2 + 0.01, title,
                ha="center", va="center", fontsize=7.8, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + (h - hdr_h) / 2, body,
                ha="center", va="center", fontsize=6.9, color="#1E293B", linespacing=1.35)

    # Column 1: Data Ingestion Layer
    draw_box(0.12, 0.25, 2.25, 3.05, "1. Empirical Data Corpus",
             "8 National DC Clusters\n(3,670 MW Total)\n\nMoEFCC / PARIVESH\nEIA & Facility Records\n\nCGWB Groundwater &\nState HT Tariff Baselines\n\nRegulatory News Radar",
             "#EFF6FF", NAVY)

    # Column 2: Three Computational Engines
    draw_box(2.85, 2.35, 3.15, 0.95, "2A. Multi-Task Resource Engine",
             "Parametric PUE, WUE, Substation MVA,\nLifecycle CapEx, OpEx & Scope-2 CO2",
             "#F0FDFA", TEAL)

    draw_box(2.85, 1.30, 3.15, 0.95, "2B. Spatial Opportunity Optimizer",
             "DC vs. IT SEZ / Electronics / Pharma\nComposite Resource Strain Index (0-100)",
             "#FFFBEB", AMBER)

    draw_box(2.85, 0.25, 3.15, 0.95, "2C. Macro-Fiscal DCF Simulator",
             "Leontief I-O Multipliers (2.15x / 1.38x)\n15-Yr Fiscal NPV, BCR & Breakeven",
             "#FEF2F2", CRIMSON)

    # Column 3: Decision Outputs
    draw_box(6.50, 0.25, 3.35, 3.05, "3. Policy & Siting Outputs",
             "Interactive GIS Cluster Map\n(Leaflet Spatial Layer)\n\nEmployment Density Paradox\n(Jobs/Acre & Payroll Foregone)\n\nCost-to-Exchequer / Job\n& Deadweight Loss Verdict\n\nConditional Subsidy Policy\n& Cooling Mandate Rules",
             "#F8FAFC", SLATE)

    # Arrows Col 1 -> Col 2
    arrow_kw = dict(arrowstyle="-|>", color="#334155", lw=1.0, mutation_scale=10)
    for y_t in [2.82, 1.77, 0.72]:
        ax.annotate("", xy=(2.82, y_t), xytext=(2.42, 1.77), arrowprops=arrow_kw)
        ax.annotate("", xy=(6.46, 1.77), xytext=(6.05, y_t), arrowprops=arrow_kw)

    plt.tight_layout(pad=0.2)
    out = os.path.join(FIG_DIR, "fig1_architecture.png")
    plt.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()
    print("Saved", out)


def make_fig2_cooling_and_capex(predictor):
    """Fig. 2: Cooling Topology Trade-offs (PUE & Daily Water) + CapEx Breakdown for 200 MW Vizag."""
    coolings = ["evaporative", "air_cooled", "liquid_direct_chip", "immersion"]
    labels = ["Evaporative\nChiller", "Dry Air-\nCooled", "Direct-to-Chip\nLiquid", "Immersion\nCooling"]

    pues, waters, opexs = [], [], []
    for c in coolings:
        res = predictor.predict(200, "Tier IV", c, "coastal_humid", green_power_pct=65.0, land_acres=130)
        pues.append(res["power_metrics"]["predicted_pue"])
        waters.append(res["water_metrics"]["daily_water_kl"])
        opexs.append(res["opex_breakdown_annual_inr_cr"]["total_annual_opex"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.65), gridspec_kw={"width_ratios": [1.25, 1.0]})

    # Panel (a): Dual-axis PUE vs Daily Water Withdrawal
    x = np.arange(len(labels))
    w = 0.36
    bars1 = ax1.bar(x - w/2, waters, width=w, color=TEAL, label="Daily Water (kL/day)", edgecolor="white", linewidth=0.5)
    ax1.set_ylabel("Daily Water Withdrawal (kL/day)", color=TEAL, fontweight="bold")
    ax1.tick_params(axis="y", labelcolor=TEAL)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels)
    ax1.set_ylim(0, 10200)
    ax1.grid(axis="y", linestyle="--")
    ax1.set_title("(a) Water–Energy Trade-off (200 MW, Vizag Coastal)", fontweight="bold", pad=6)

    for b in bars1:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width()/2, h + 180, f"{int(round(h)):,}", ha="center", va="bottom", fontsize=6.8, color=TEAL, fontweight="bold")

    ax1b = ax1.twinx()
    ax1b.spines["top"].set_visible(False)
    ax1b.spines["right"].set_visible(True)
    ax1b.spines["right"].set_color(CRIMSON)
    bars2 = ax1b.bar(x + w/2, pues, width=w, color=CRIMSON, alpha=0.88, label="Effective PUE", edgecolor="white", linewidth=0.5)
    ax1b.set_ylabel("Effective PUE", color=CRIMSON, fontweight="bold")
    ax1b.tick_params(axis="y", labelcolor=CRIMSON)
    ax1b.set_ylim(1.0, 1.50)

    for b in bars2:
        h = b.get_height()
        ax1b.text(b.get_x() + b.get_width()/2, h + 0.008, f"{h:.2f}", ha="center", va="bottom", fontsize=6.8, color=CRIMSON, fontweight="bold")

    lines1, lab1 = ax1.get_legend_handles_labels()
    lines2, lab2 = ax1b.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, lab1 + lab2, loc="upper right", frameon=True, facecolor="white", framealpha=0.9)

    # Panel (b): Infrastructure CapEx Decomposition across Tiers (200 MW, Air-Cooled)
    tiers = ["Tier I", "Tier II", "Tier III", "Tier IV"]
    elec, mech, civil, other = [], [], [], []
    for t in tiers:
        r = predictor.predict(200, t, "air_cooled", "coastal_humid", green_power_pct=65.0, land_acres=130)
        cb = r["capex_breakdown_inr_cr"]
        elec.append(cb["electrical_infrastructure"])
        mech.append(cb["mechanical_cooling"])
        civil.append(cb["civil_and_structural"])
        other.append(cb["security_and_monitoring"] + cb["contingency_and_permits"])

    xt = np.arange(len(tiers))
    elec, mech, civil, other = map(np.array, [elec, mech, civil, other])
    ax2.bar(xt, elec, width=0.52, label="Electrical (44%)", color=NAVY)
    ax2.bar(xt, civil, width=0.52, bottom=elec, label="Civil/Struct (22%)", color=TEAL)
    ax2.bar(xt, mech, width=0.52, bottom=elec+civil, label="Mech/Cooling (19%)", color=AMBER)
    ax2.bar(xt, other, width=0.52, bottom=elec+civil+mech, label="Sec/Conting (15%)", color=SLATE)

    totals = elec + civil + mech + other
    for i, tot in enumerate(totals):
        ax2.text(i, tot + 250, f"INR {int(tot):,}", ha="center", va="bottom", fontsize=6.6, fontweight="bold", color="#1E293B")

    ax2.set_xticks(xt)
    ax2.set_xticklabels(tiers)
    ax2.set_ylabel("Non-IT Infra CapEx (INR Crores)", fontweight="bold")
    ax2.set_ylim(0, 16500)
    ax2.grid(axis="y", linestyle="--")
    ax2.set_title("(b) Non-IT CapEx by Uptime Tier (200 MW)", fontweight="bold", pad=6)
    ax2.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.95, fontsize=6.4, ncol=2)

    plt.tight_layout(pad=0.8)
    out = os.path.join(FIG_DIR, "fig2_cooling_capex.png")
    plt.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()
    print("Saved", out)


def make_fig3_opportunity_and_clusters(optimizer):
    """Fig. 3: (a) Employment Density Paradox on 130 Acres in Vizag; (b) 5-Cluster Composite Resource Strain."""
    vizag_res = optimizer.evaluate_land_allocation("vizag", 130, 200)
    opts = vizag_res["options_comparison"]

    names = ["Hyperscale\nData Centre", "IT Software\nSEZ Park", "Electronics\nMfg.", "Pharma\nFormulation"]
    jobs = [o["total_jobs"] for o in opts]
    payrolls = [o["annual_payroll_cr"] for o in opts]
    powers = [o["power_mw"] for o in opts]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.65), gridspec_kw={"width_ratios": [1.15, 1.0]})

    # Panel (a): Jobs vs Power (Log/Dual comparison)
    x = np.arange(len(names))
    w = 0.36
    b1 = ax1.bar(x - w/2, [j / 1000.0 for j in jobs], width=w, color=NAVY, label="Permanent Jobs (Thousands)")
    ax1.set_ylabel("Permanent Jobs (Thousands)", color=NAVY, fontweight="bold")
    ax1.tick_params(axis="y", labelcolor=NAVY)
    ax1.set_xticks(x)
    ax1.set_xticklabels(names)
    ax1.set_ylim(0, 44)
    ax1.grid(axis="y", linestyle="--")
    ax1.set_title("(a) Employment Density Paradox (130 Acres, Vizag)", fontweight="bold", pad=6)

    for b, j in zip(b1, jobs):
        ax1.text(b.get_x() + b.get_width()/2, b.get_height() + 0.8, f"{j:,}", ha="center", va="bottom", fontsize=6.7, color=NAVY, fontweight="bold")

    ax1b = ax1.twinx()
    ax1b.spines["top"].set_visible(False)
    ax1b.spines["right"].set_visible(True)
    ax1b.spines["right"].set_color(AMBER)
    b2 = ax1b.bar(x + w/2, powers, width=w, color=AMBER, alpha=0.9, label="Power Demand (MW)")
    ax1b.set_ylabel("Peak Power Demand (MW)", color=AMBER, fontweight="bold")
    ax1b.tick_params(axis="y", labelcolor=AMBER)
    ax1b.set_ylim(0, 240)

    for b, p in zip(b2, powers):
        ax1b.text(b.get_x() + b.get_width()/2, b.get_height() + 4, f"{p:.0f}", ha="center", va="bottom", fontsize=6.7, color="#B45309", fontweight="bold")

    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax1b.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper right", frameon=True, facecolor="white", fontsize=6.8)

    # Panel (b): 5-Cluster Composite Resource Strain Breakdown (200 MW, 130 Acres benchmark)
    clusters = ["vizag", "mumbai", "chennai", "hyderabad", "noida"]
    clabels = ["Vizag", "Mumbai", "Chennai", "Hyderabad", "Noida"]
    grid_s, water_s, land_s, comp_s = [], [], [], []
    for cid in clusters:
        r = optimizer.evaluate_land_allocation(cid, 130, 200)["resource_strain_indices"]
        grid_s.append(0.40 * r["grid_strain_score"])
        water_s.append(0.35 * r["water_stress_score"])
        land_s.append(0.25 * r["land_scarcity_score"])
        comp_s.append(r["composite_strain_index"])

    xc = np.arange(len(clabels))
    grid_s, water_s, land_s = map(np.array, [grid_s, water_s, land_s])
    ax2.bar(xc, grid_s, width=0.52, label="Grid Strain (40%)", color=NAVY)
    ax2.bar(xc, water_s, width=0.52, bottom=grid_s, label="Aquifer Stress (35%)", color=TEAL)
    ax2.bar(xc, land_s, width=0.52, bottom=grid_s+water_s, label="Land Scarcity (25%)", color=CRIMSON)

    for i, cval in enumerate(comp_s):
        ax2.text(i, cval + 1.8, f"{cval:.1f}", ha="center", va="bottom", fontsize=7.0, fontweight="bold", color="#1E293B")

    ax2.set_xticks(xc)
    ax2.set_xticklabels(clabels)
    ax2.set_ylabel("Composite Resource Strain Index (0–100)", fontweight="bold")
    ax2.set_ylim(0, 112)
    ax2.grid(axis="y", linestyle="--")
    ax2.set_title("(b) Regional Resource Strain (200 MW Benchmark)", fontweight="bold", pad=6)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.6)

    plt.tight_layout(pad=0.8)
    out = os.path.join(FIG_DIR, "fig3_opportunity_clusters.png")
    plt.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()
    print("Saved", out)


def make_fig4_fiscal_dcf(sim):
    """Fig. 4: 15-Year Cumulative Discounted Fiscal NPV under Alternative Subsidy Regimes (Single-column 3.5 in)."""
    scenarios = [
        ("100% Waiver, 10 Yrs (Deficit)", 100.0, 10, "#7F1D1D", "--d"),
        ("100% Waiver, 5 Yrs (AP Policy)", 100.0, 5, CRIMSON, "-o"),
        ("50% Waiver, 5 Yrs (Moderate)", 50.0, 5, AMBER, "-s"),
        ("0% Power Waiver (Baseline)", 0.0, 5, TEAL, "-^"),
    ]

    fig, ax = plt.subplots(figsize=(3.5, 2.65))
    years = list(range(1, 16))
    for label, pct, dur, col, fmt in scenarios:
        res = sim.simulate_lifecycle_economic_value(
            it_capacity_mw=200, announced_capex_cr=14634,
            subsidy_power_waive_pct=pct, subsidy_duration_yrs=dur,
            discount_rate_pct=8.0, state_sgst_rate_pct=9.0, grid_tariff_inr_kwh=6.85
        )
        npvs = [row["cumulative_discounted_npv_cr"] for row in res["cashflow_timeline"]]
        ax.plot(years, npvs, fmt, color=col, linewidth=1.35, markersize=3.0, label=label)

    ax.axhline(0, color="#334155", linestyle=":", linewidth=0.9)
    ax.set_xlabel("Project Horizon (Years)", fontweight="bold")
    ax.set_ylabel("Cumulative Discounted NPV (INR Cr)", fontweight="bold")
    ax.set_xticks(range(1, 16, 2))
    ax.grid(True, linestyle="--")
    ax.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.92, fontsize=6.2)
    ax.set_title("15-Yr State Fiscal NPV (200 MW, INR 14,634 Cr)", fontweight="bold", fontsize=8.2, pad=5)

    plt.tight_layout(pad=0.4)
    out = os.path.join(FIG_DIR, "fig4_fiscal_dcf.png")
    plt.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()
    print("Saved", out)


def print_summary_tables(predictor, optimizer, sim):
    print("\n=== TABLE I: 8-CLUSTER DATA SUMMARY ===")
    with open(os.path.join(ROOT, "data", "clusters.json")) as f:
        clusters = json.load(f)
    with open(os.path.join(ROOT, "data", "regional_economic_baselines.json")) as f:
        baselines = json.load(f)["clusters"]
    total_mw = sum(c["total_capacity_mw"] for c in clusters)
    total_op = sum(c["operational_mw"] for c in clusters)
    total_pipe = sum(c["pipeline_mw"] for c in clusters)
    print(f"Total across 8 clusters: {total_mw} MW (Op: {total_op} MW, Pipeline: {total_pipe} MW)")
    for c in clusters:
        b = baselines.get(c["id"], {})
        print(f"{c['id']:10s} | {c['state']:15s} | Op:{c['operational_mw']:4d} | Pipe:{c['pipeline_mw']:4d} | Tot:{c['total_capacity_mw']:4d} | Land:{b.get('avg_industrial_land_rate_inr_cr_per_acre','-')} | Tariff:{b.get('base_ht_power_tariff_inr_kwh','-')} | CGWB:{b.get('cgwb_groundwater_stress_index','-')}")

    print("\n=== TABLE II: COOLING TOPOLOGY COMPARISON (200 MW, Tier IV, Vizag Coastal, 65% Green) ===")
    for ctype in ["evaporative", "air_cooled", "liquid_direct_chip", "immersion"]:
        r = predictor.predict(200, "Tier IV", ctype, "coastal_humid", green_power_pct=65.0, land_acres=130)
        print(f"{ctype:18s} | PUE:{r['power_metrics']['predicted_pue']:.3f} | PeakMW:{r['power_metrics']['facility_peak_mw']:.1f} | MVA:{r['power_metrics']['substation_mva_required']:.1f} | WUE:{r['water_metrics']['predicted_wue_l_per_kwh']:.3f} | WaterKL:{r['water_metrics']['daily_water_kl']:.1f} | HH:{r['water_metrics']['equivalent_households_water']} | OpEx:{r['opex_breakdown_annual_inr_cr']['total_annual_opex']:.1f} | CO2:{r['sustainability_metrics']['annual_carbon_tco2e']:.0f}")

    print("\n=== TABLE III: VIZAG 130-ACRE OPPORTUNITY COST (200 MW DC) ===")
    ores = optimizer.evaluate_land_allocation("vizag", 130, 200)
    for o in ores["options_comparison"]:
        print(f"{o['entity']:28s} | CapEx:{o['capex_cr']:8.1f} | Jobs:{o['total_jobs']:6d} | Jobs/Ac:{o['jobs_per_acre']:6.2f} | Payroll:{o['annual_payroll_cr']:7.2f} | PowerMW:{o['power_mw']:6.1f} | WaterKL:{o['water_kl_day']:7.1f}")
    print("Fiscal Incentives (Vizag):", ores["fiscal_incentives_analysis"])
    print("Resource Strain (Vizag):", ores["resource_strain_indices"])

    print("\n=== TABLE IV: 15-YR FISCAL DCF SENSITIVITY (200 MW, 14,634 Cr, Vizag Tariff 6.85) ===")
    for pct, dur in [(100.0, 5), (100.0, 10), (50.0, 5), (0.0, 5)]:
        fres = sim.simulate_lifecycle_economic_value(200, 14634, subsidy_power_waive_pct=pct, subsidy_duration_yrs=dur, grid_tariff_inr_kwh=6.85)
        fa = fres["state_fiscal_analysis"]
        sp = fres["spillover_multipliers"]
        print(f"Waive:{pct:5.1f}% {dur:2d}yr | NPV:{fa['lifecycle_15yr_npv_cr']:7.2f} | Sub:{fa['cumulative_subsidies_disbursed_cr']:7.2f} | Rev:{fa['cumulative_state_tax_revenues_cr']:7.2f} | BCR:{fa['benefit_cost_ratio_bcr']:4.2f} | BE:{fa['fiscal_breakeven_year']} | Verdict:{fa['incentive_rationality_verdict']}")
        if pct == 100.0 and dur == 5:
            print("  Spillovers:", sp)

    print("\n=== 5-CLUSTER BENCHMARK (200 MW, 130 Acres) ===")
    for cid in ["vizag", "mumbai", "chennai", "hyderabad", "noida"]:
        r = optimizer.evaluate_land_allocation(cid, 130, 200)
        print(f"{cid:10s} | Strain:{r['resource_strain_indices']['composite_strain_index']:5.1f} (G:{r['resource_strain_indices']['grid_strain_score']}, W:{r['resource_strain_indices']['water_stress_score']}, L:{r['resource_strain_indices']['land_scarcity_score']}) | 5yrSub:{r['fiscal_incentives_analysis']['cumulative_5yr_subsidy_cr']:6.2f} | Cost/Job:{r['fiscal_incentives_analysis']['cost_to_exchequer_per_permanent_job_cr']:.3f}")


if __name__ == "__main__":
    predictor = MLResourcePredictor()
    optimizer = OpportunityCostOptimizer()
    sim = MacroEconomicSimulator()

    make_fig1_architecture()
    make_fig2_cooling_and_capex(predictor)
    make_fig3_opportunity_and_clusters(optimizer)
    make_fig4_fiscal_dcf(sim)
    print_summary_tables(predictor, optimizer, sim)

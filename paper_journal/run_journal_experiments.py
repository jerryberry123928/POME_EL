"""
Journal-Grade Empirical Validation, Cross-Cluster Benchmarking,
Tornado Sensitivity, and 1,000-Trial Monte Carlo Analysis for GeoDC-EcoNet.
Generates all verified tables and 300-DPI publication figures in paper_journal/figures/.
"""

import json
import math
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from models.ml_resource_engine import MLResourcePredictor
from models.opportunity_cost_optimizer import OpportunityCostOptimizer
from models.macro_economic_simulator import MacroEconomicSimulator

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
FIG_DIR = os.path.join(OUT_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "DejaVu Serif"],
    "font.size": 8.5,
    "axes.titlesize": 9,
    "axes.labelsize": 8.5,
    "xtick.labelsize": 7.5,
    "ytick.labelsize": 7.5,
    "legend.fontsize": 7.2,
    "figure.dpi": 300,
    "savefig.dpi": 300,
    "axes.linewidth": 0.7,
    "grid.linewidth": 0.4,
    "grid.alpha": 0.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

NAVY = "#1B365D"
TEAL = "#007A87"
AMBER = "#D97706"
CRIMSON = "#B91C1C"
SLATE = "#475569"
GREEN = "#15803D"


def run_facility_validation(predictor):
    with open(os.path.join(ROOT, "data", "facilities.json"), "r", encoding="utf-8") as f:
        facilities = json.load(f)

    rows = []
    for fac in facilities:
        pred = predictor.predict(
            it_capacity_mw=fac["it_capacity_mw"],
            tier=fac["tier"],
            cooling_type=fac["cooling_code"],
            climate_zone=fac["climate_code"],
            green_power_pct=fac["green_power_pct"],
            land_acres=fac["land_acres"],
        )
        obs_pue = fac["designed_pue"]
        pred_pue = pred["power_metrics"]["predicted_pue"]
        pue_err = abs(pred_pue - obs_pue)
        pue_ape = 100.0 * pue_err / obs_pue

        obs_capex = fac["announced_investment_inr_cr"]
        pred_capex = pred["capex_breakdown_inr_cr"]["total_facility_infrastructure"]
        capex_ape = 100.0 * abs(pred_capex - obs_capex) / obs_capex

        obs_dir_jobs = fac["direct_jobs_target"]
        pred_dir_jobs = pred["employment_metrics"]["direct_technical_staff"]
        jobs_ape = 100.0 * abs(pred_dir_jobs - obs_dir_jobs) / obs_dir_jobs

        rows.append({
            "id": fac["id"],
            "name": fac["name"],
            "cluster": fac["cluster_id"],
            "mw": fac["it_capacity_mw"],
            "tier": fac["tier"],
            "cooling": fac["cooling_code"],
            "obs_pue": obs_pue,
            "pred_pue": pred_pue,
            "pue_ape": pue_ape,
            "obs_capex": obs_capex,
            "pred_capex": pred_capex,
            "capex_ape": capex_ape,
            "obs_jobs": obs_dir_jobs,
            "pred_jobs": pred_dir_jobs,
            "jobs_ape": jobs_ape,
        })

    pue_mae = float(np.mean([abs(r["pred_pue"] - r["obs_pue"]) for r in rows]))
    pue_rmse = float(np.sqrt(np.mean([(r["pred_pue"] - r["obs_pue"]) ** 2 for r in rows])))
    pue_mape = float(np.mean([r["pue_ape"] for r in rows]))

    capex_vals_obs = np.array([r["obs_capex"] for r in rows], dtype=float)
    capex_vals_pred = np.array([r["pred_capex"] for r in rows], dtype=float)
    capex_mape = float(np.mean([r["capex_ape"] for r in rows]))
    capex_r = float(np.corrcoef(capex_vals_obs, capex_vals_pred)[0, 1])
    capex_r2 = capex_r ** 2

    jobs_obs = np.array([r["obs_jobs"] for r in rows], dtype=float)
    jobs_pred = np.array([r["pred_jobs"] for r in rows], dtype=float)
    jobs_mape = float(np.mean([r["jobs_ape"] for r in rows]))
    jobs_r2 = float(np.corrcoef(jobs_obs, jobs_pred)[0, 1] ** 2)

    print("\n=== EMPIRICAL VALIDATION ACROSS 12 INDIAN HYPERSCALE FACILITIES ===")
    for r in rows:
        print(
            f"{r['id']:28s} | MW:{r['mw']:3d} | {r['tier']:8s} | {r['cooling']:18s} | "
            f"PUE Obs:{r['obs_pue']:.2f} Pred:{r['pred_pue']:.3f} ({r['pue_ape']:4.1f}%) | "
            f"CapEx Obs:{r['obs_capex']:6d} Pred:{r['pred_capex']:7.0f} ({r['capex_ape']:4.1f}%) | "
            f"Jobs Obs:{r['obs_jobs']:3d} Pred:{r['pred_jobs']:3d} ({r['jobs_ape']:4.1f}%)"
        )
    print(f"PUE   -> MAE: {pue_mae:.4f}, RMSE: {pue_rmse:.4f}, MAPE: {pue_mape:.2f}%")
    print(f"CapEx -> MAPE: {capex_mape:.2f}%, R^2: {capex_r2:.3f}, r: {capex_r:.3f}")
    print(f"Jobs  -> MAPE: {jobs_mape:.2f}%, R^2: {jobs_r2:.3f}")

    return rows, {
        "pue_mae": pue_mae, "pue_rmse": pue_rmse, "pue_mape": pue_mape,
        "capex_mape": capex_mape, "capex_r2": capex_r2,
        "jobs_mape": jobs_mape, "jobs_r2": jobs_r2,
    }


def run_sensitivity_and_montecarlo(sim):
    """Tornado OAT sensitivity + 1,000-trial Monte Carlo on Vizag 200 MW, 14,634 Cr, 5-yr 100% waiver."""
    base_params = dict(
        it_capacity_mw=200.0,
        announced_capex_cr=14634.0,
        subsidy_power_waive_pct=100.0,
        subsidy_duration_yrs=5,
        discount_rate_pct=8.0,
        state_sgst_rate_pct=9.0,
        grid_tariff_inr_kwh=6.85,
    )

    def eval_custom(dom_share=0.32, pue=1.35, discount_rate=8.0, tariff=6.85,
                    waive_pct=100.0, dur=5, sgst=9.0, capex=14634.0, mw=200.0):
        r = discount_rate / 100.0
        dom_spend = capex * dom_share
        con_sgst = dom_spend * (sgst / 100.0)
        annual_mwh = mw * pue * 8760 * 0.85
        annual_power_bill_cr = (annual_mwh * 1000 * tariff) / 1e7
        std_duty_cr = annual_power_bill_cr * 0.08
        sub_forgiven_cr = std_duty_cr * (waive_pct / 100.0)
        om_sgst_cr = (capex * 0.025) * (sgst / 100.0)
        prop_tax_cr = max(0.5, capex * 0.003)

        cum_npv = 0.0
        cum_sub = 0.0
        cum_rev = 0.0
        for yr in range(1, 16):
            if yr in (1, 2):
                rev = con_sgst / 2.0
                sub = capex * 0.015
            else:
                active = yr <= (2 + dur)
                sub = sub_forgiven_cr if active else 0.0
                rev = (std_duty_cr - sub) + om_sgst_cr + prop_tax_cr
            cum_npv += (rev - sub) / ((1.0 + r) ** yr)
            cum_sub += sub
            cum_rev += rev
        bcr = cum_rev / max(0.1, cum_sub)
        return cum_npv, bcr

    base_npv, base_bcr = eval_custom()
    print(f"\n=== BASELINE VERIFICATION: NPV={base_npv:.2f} Cr, BCR={base_bcr:.2f} ===")

    # Tornado OAT bounds
    oat_specs = [
        ("Waiver Duration (3–10 yrs)", lambda: eval_custom(dur=10)[0], lambda: eval_custom(dur=3)[0]),
        ("Domestic CapEx Capture (25%–45%)", lambda: eval_custom(dom_share=0.25)[0], lambda: eval_custom(dom_share=0.45)[0]),
        ("Power Duty Waiver (50%–100%)", lambda: eval_custom(waive_pct=100.0)[0], lambda: eval_custom(waive_pct=50.0)[0]),
        ("Social Discount Rate (6%–10%)", lambda: eval_custom(discount_rate=10.0)[0], lambda: eval_custom(discount_rate=6.0)[0]),
        ("HT Power Tariff (±15%)", lambda: eval_custom(tariff=6.85*0.85)[0], lambda: eval_custom(tariff=6.85*1.15)[0]),
        ("Effective PUE (1.15–1.50)", lambda: eval_custom(pue=1.15)[0], lambda: eval_custom(pue=1.50)[0]),
    ]
    oat_results = []
    print("\n=== TORNADO SENSITIVITY (15-Yr Fiscal NPV, INR Cr) ===")
    for label, fn_low, fn_high in oat_specs:
        v1, v2 = fn_low(), fn_high()
        lo, hi = min(v1, v2), max(v1, v2)
        oat_results.append((label, lo, hi, hi - lo))
        print(f"{label:35s} | Low:{lo:7.2f} | Base:{base_npv:7.2f} | High:{hi:7.2f} | Swing:{hi-lo:7.2f}")
    oat_results.sort(key=lambda x: x[3], reverse=True)

    # Monte Carlo (N = 2,000 trials) for two regimes: 5-yr AP Policy vs 10-yr Extended Waiver
    rng = np.random.default_rng(42)
    N = 2000
    dom_samples = rng.triangular(0.24, 0.32, 0.44, N)
    r_samples = rng.triangular(6.0, 8.0, 10.5, N)
    tariff_samples = rng.normal(6.85, 6.85 * 0.08, N).clip(5.2, 8.8)
    pue_samples = rng.triangular(1.15, 1.35, 1.50, N)

    npv_5yr, bcr_5yr = [], []
    npv_10yr, bcr_10yr = [], []
    for i in range(N):
        n5, b5 = eval_custom(dom_share=dom_samples[i], pue=pue_samples[i],
                             discount_rate=r_samples[i], tariff=tariff_samples[i], dur=5)
        n10, b10 = eval_custom(dom_share=dom_samples[i], pue=pue_samples[i],
                               discount_rate=r_samples[i], tariff=tariff_samples[i], dur=10)
        npv_5yr.append(n5); bcr_5yr.append(b5)
        npv_10yr.append(n10); bcr_10yr.append(b10)

    npv_5yr, npv_10yr = np.array(npv_5yr), np.array(npv_10yr)
    bcr_5yr, bcr_10yr = np.array(bcr_5yr), np.array(bcr_10yr)

    print("\n=== MONTE CARLO RESULTS (N=2,000 TRIALS) ===")
    print(f"5-Yr AP Policy  -> Mean NPV: {npv_5yr.mean():.2f} Cr (SD: {npv_5yr.std():.2f}), 95% CI: [{np.percentile(npv_5yr, 2.5):.2f}, {np.percentile(npv_5yr, 97.5):.2f}], P(NPV<0): {100*np.mean(npv_5yr<0):.2f}%, Mean BCR: {bcr_5yr.mean():.2f}")
    print(f"10-Yr Extended  -> Mean NPV: {npv_10yr.mean():.2f} Cr (SD: {npv_10yr.std():.2f}), 95% CI: [{np.percentile(npv_10yr, 2.5):.2f}, {np.percentile(npv_10yr, 97.5):.2f}], P(NPV<0): {100*np.mean(npv_10yr<0):.2f}%, Mean BCR: {bcr_10yr.mean():.2f}")

    return base_npv, oat_results, npv_5yr, npv_10yr


def run_cross_cluster_summary(optimizer, sim):
    with open(os.path.join(ROOT, "data", "regional_economic_baselines.json"), "r", encoding="utf-8") as f:
        baselines = json.load(f)["clusters"]

    print("\n=== FULL 5-CLUSTER COMPARATIVE BENCHMARK (200 MW, 130 Acres, INR 14,634 Cr) ===")
    cluster_rows = []
    for cid in ["vizag", "mumbai", "chennai", "hyderabad", "noida"]:
        b = baselines[cid]
        ores = optimizer.evaluate_land_allocation(
            cid, 130, 200,
            subsidy_power_waive_pct=b["state_power_duty_subsidy_pct"],
            stamp_duty_exemption_pct=100.0
        )
        fres = sim.simulate_lifecycle_economic_value(
            200, 14634,
            subsidy_power_waive_pct=b["state_power_duty_subsidy_pct"],
            subsidy_duration_yrs=b["state_power_duty_duration_yrs"],
            discount_rate_pct=8.0, state_sgst_rate_pct=9.0,
            grid_tariff_inr_kwh=b["base_ht_power_tariff_inr_kwh"]
        )
        it_jobs = next(o["total_jobs"] for o in ores["options_comparison"] if o["entity"] == "It Software Park")
        row = {
            "cid": cid,
            "state": b["state"],
            "land_rate": b["avg_industrial_land_rate_inr_cr_per_acre"],
            "tariff": b["base_ht_power_tariff_inr_kwh"],
            "waive_pct": b["state_power_duty_subsidy_pct"],
            "waive_yrs": b["state_power_duty_duration_yrs"],
            "strain": ores["resource_strain_indices"]["composite_strain_index"],
            "cej": ores["fiscal_incentives_analysis"]["cost_to_exchequer_per_permanent_job_cr"],
            "it_jobs": it_jobs,
            "npv": fres["state_fiscal_analysis"]["lifecycle_15yr_npv_cr"],
            "bcr": fres["state_fiscal_analysis"]["benefit_cost_ratio_bcr"],
            "be": fres["state_fiscal_analysis"]["fiscal_breakeven_year"],
        }
        cluster_rows.append(row)
        print(
            f"{cid:10s} | Land:{row['land_rate']:4.1f} | Tariff:{row['tariff']:.2f} | Policy:{row['waive_pct']:3.0f}%/{row['waive_yrs']}yr | "
            f"Strain:{row['strain']:4.1f} | CEJ:{row['cej']:.3f} | ITJobs:{row['it_jobs']:5d} | "
            f"NPV:{row['npv']:7.2f} | BCR:{row['bcr']:4.2f} | BE:{row['be']}"
        )
    return cluster_rows


def make_fig1_architecture():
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
        hdr_h = 0.42
        hdr = patches.FancyBboxPatch(
            (x, y + h - hdr_h), w, hdr_h,
            boxstyle="round,pad=0.04,rounding_size=0.08",
            facecolor=ec, edgecolor=ec, linewidth=0.8
        )
        ax.add_patch(hdr)
        ax.text(x + w / 2, y + h - hdr_h / 2 + 0.01, title,
                ha="center", va="center", fontsize=7.6, fontweight="bold", color=title_color)
        ax.text(x + w / 2, y + (h - hdr_h) / 2, body,
                ha="center", va="center", fontsize=6.8, color="#1E293B", linespacing=1.35)

    draw_box(0.12, 0.25, 2.25, 3.05, "1. Empirical Data Corpus",
             "8 National DC Clusters\n(3,670 MW Total)\n\n12 Hyperscale Facilities\n(MoEFCC / PARIVESH)\n\nCGWB Groundwater &\nState HT Tariff Baselines\n\nRegulatory News Radar",
             "#EFF6FF", NAVY)

    draw_box(2.85, 2.35, 3.15, 0.95, "2A. Parametric Resource Engine",
             "Scale-Adjusted PUE, WUE, MVA,\nTier CapEx, OpEx & Scope-2 CO2",
             "#F0FDFA", TEAL)

    draw_box(2.85, 1.30, 3.15, 0.95, "2B. Spatial Opportunity & MCDM",
             "DC vs. IT SEZ / Electronics / Pharma\nComposite Resource Strain Index (0-100)",
             "#FFFBEB", AMBER)

    draw_box(2.85, 0.25, 3.15, 0.95, "2C. Leontief I-O & Fiscal DCF",
             "Import Leakage (68%) & Multipliers\n15-Yr NPV, BCR & Monte Carlo CI",
             "#FEF2F2", CRIMSON)

    draw_box(6.50, 0.25, 3.35, 3.05, "3. Validation & Policy Outputs",
             "12-Facility Empirical Validation\n(PUE, CapEx & Jobs MAPE)\n\nEmployment Density Paradox\n(Jobs/Acre & Payroll Foregone)\n\nTornado & Monte Carlo\nFiscal Risk Envelopes\n\nResource-Conditioned Subsidy\n& Cooling Mandate Rules",
             "#F8FAFC", SLATE)

    arrow_kw = dict(arrowstyle="-|>", color="#334155", lw=1.0, mutation_scale=10)
    for y_t in [2.82, 1.77, 0.72]:
        ax.annotate("", xy=(2.82, y_t), xytext=(2.42, 1.77), arrowprops=arrow_kw)
        ax.annotate("", xy=(6.46, 1.77), xytext=(6.05, y_t), arrowprops=arrow_kw)

    plt.tight_layout(pad=0.2)
    plt.savefig(os.path.join(FIG_DIR, "fig1_architecture.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()


def make_fig2_validation(val_rows, metrics):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.65))

    # Panel (a): Predicted vs Reported PUE across 12 Indian facilities
    obs_pue = np.array([r["obs_pue"] for r in val_rows])
    pred_pue = np.array([r["pred_pue"] for r in val_rows])
    colors_map = {
        "evaporative": TEAL,
        "air_cooled": AMBER,
        "liquid_direct_chip": NAVY,
    }
    labels_map = {
        "evaporative": "Evaporative",
        "air_cooled": "Air-Cooled",
        "liquid_direct_chip": "Direct Liquid",
    }
    plotted = set()
    for r in val_rows:
        c = colors_map.get(r["cooling"], SLATE)
        lab = labels_map.get(r["cooling"], r["cooling"]) if r["cooling"] not in plotted else None
        plotted.add(r["cooling"])
        ax1.scatter(r["obs_pue"], r["pred_pue"], s=42, color=c, edgecolor="white", linewidth=0.6, label=lab, zorder=4)

    lims = [1.10, 1.50]
    ax1.plot(lims, lims, "--", color="#334155", lw=1.0, label="1:1 Parity")
    ax1.fill_between(lims, [x * 0.90 for x in lims], [x * 1.10 for x in lims], color="#CBD5E1", alpha=0.25, label="±10% Band")
    ax1.set_xlim(1.12, 1.48)
    ax1.set_ylim(1.12, 1.48)
    ax1.set_xlabel("Reported Designed PUE (EIA / Operator)", fontweight="bold")
    ax1.set_ylabel("Model-Predicted PUE", fontweight="bold")
    ax1.set_title(f"(a) PUE Validation (12 Campuses; MAPE={metrics['pue_mape']:.1f}%)", fontweight="bold", pad=6)
    ax1.grid(True, linestyle="--")
    ax1.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.3)

    # Panel (b): Predicted Infrastructure CapEx vs Announced Investment across 12 campuses
    obs_cap = np.array([r["obs_capex"] for r in val_rows]) / 1000.0
    pred_cap = np.array([r["pred_capex"] for r in val_rows]) / 1000.0
    ax2.scatter(obs_cap, pred_cap, s=44, color=NAVY, edgecolor="white", linewidth=0.6, zorder=4, label="12 Indian Campuses")
    # Linear trend
    m, b = np.polyfit(obs_cap, pred_cap, 1)
    xs = np.linspace(1.0, 15.5, 50)
    ax2.plot(xs, xs, "--", color="#64748B", lw=0.9, label="1:1 Parity")
    ax2.plot(xs, m * xs + b, "-", color=CRIMSON, lw=1.2, label=f"OLS Fit ($R^2={metrics['capex_r2']:.2f}$)")
    ax2.set_xlim(1.0, 16.0)
    ax2.set_ylim(1.0, 14.5)
    ax2.set_xlabel("Announced Campus Investment (INR '000 Cr)", fontweight="bold")
    ax2.set_ylabel("Predicted Non-IT Infra CapEx (INR '000 Cr)", fontweight="bold")
    ax2.set_title(f"(b) CapEx Scaling Validation ($R^2={metrics['capex_r2']:.2f}$)", fontweight="bold", pad=6)
    ax2.grid(True, linestyle="--")
    ax2.legend(loc="upper left", frameon=True, facecolor="white", fontsize=6.5)

    plt.tight_layout(pad=0.8)
    plt.savefig(os.path.join(FIG_DIR, "fig2_validation.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()


def make_fig3_cooling_capex(predictor):
    coolings = ["evaporative", "air_cooled", "liquid_direct_chip", "immersion"]
    labels = ["Evaporative\nChiller", "Dry Air-\nCooled", "Direct-to-Chip\nLiquid", "Immersion\nCooling"]
    pues, waters = [], []
    for c in coolings:
        res = predictor.predict(200, "Tier IV", c, "coastal_humid", green_power_pct=65.0, land_acres=130)
        pues.append(res["power_metrics"]["predicted_pue"])
        waters.append(res["water_metrics"]["daily_water_kl"])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.65), gridspec_kw={"width_ratios": [1.22, 1.0]})
    x = np.arange(len(labels))
    w = 0.36
    bars1 = ax1.bar(x - w/2, waters, width=w, color=TEAL, label="Daily Water (kL/day)", edgecolor="white")
    ax1.set_ylabel("Daily Water Withdrawal (kL/day)", color=TEAL, fontweight="bold")
    ax1.tick_params(axis="y", labelcolor=TEAL)
    ax1.set_xticks(x); ax1.set_xticklabels(labels)
    ax1.set_ylim(0, 10400); ax1.grid(axis="y", linestyle="--")
    ax1.set_title("(a) Water–Energy Trade-off (200 MW, Vizag Coastal)", fontweight="bold", pad=6)
    for b in bars1:
        h = b.get_height()
        ax1.text(b.get_x() + b.get_width()/2, h + 180, f"{int(round(h)):,}", ha="center", va="bottom", fontsize=6.6, color=TEAL, fontweight="bold")

    ax1b = ax1.twinx()
    ax1b.spines["top"].set_visible(False)
    ax1b.spines["right"].set_visible(True); ax1b.spines["right"].set_color(CRIMSON)
    bars2 = ax1b.bar(x + w/2, pues, width=w, color=CRIMSON, alpha=0.88, label="Effective PUE", edgecolor="white")
    ax1b.set_ylabel("Effective PUE", color=CRIMSON, fontweight="bold")
    ax1b.tick_params(axis="y", labelcolor=CRIMSON); ax1b.set_ylim(1.0, 1.50)
    for b in bars2:
        h = b.get_height()
        ax1b.text(b.get_x() + b.get_width()/2, h + 0.008, f"{h:.2f}", ha="center", va="bottom", fontsize=6.6, color=CRIMSON, fontweight="bold")
    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax1b.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper right", frameon=True, facecolor="white", fontsize=6.6)

    tiers = ["Tier I", "Tier II", "Tier III", "Tier IV"]
    elec, mech, civil, other = [], [], [], []
    for t in tiers:
        cb = predictor.predict(200, t, "air_cooled", "coastal_humid", green_power_pct=65.0, land_acres=130)["capex_breakdown_inr_cr"]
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
    for i, tot in enumerate(elec + civil + mech + other):
        ax2.text(i, tot + 250, f"INR {int(tot):,}", ha="center", va="bottom", fontsize=6.5, fontweight="bold", color="#1E293B")
    ax2.set_xticks(xt); ax2.set_xticklabels(tiers)
    ax2.set_ylabel("Non-IT Infra CapEx (INR Crores)", fontweight="bold")
    ax2.set_ylim(0, 16500); ax2.grid(axis="y", linestyle="--")
    ax2.set_title("(b) Non-IT CapEx by Uptime Tier (200 MW)", fontweight="bold", pad=6)
    ax2.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.95, fontsize=6.3, ncol=2)

    plt.tight_layout(pad=0.8)
    plt.savefig(os.path.join(FIG_DIR, "fig3_cooling_capex.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()


def make_fig4_opportunity_clusters(optimizer):
    vizag_res = optimizer.evaluate_land_allocation("vizag", 130, 200)
    opts = vizag_res["options_comparison"]
    names = ["Hyperscale\nData Centre", "IT Software\nSEZ Park", "Electronics\nMfg.", "Pharma\nFormulation"]
    jobs = [o["total_jobs"] for o in opts]
    powers = [o["power_mw"] for o in opts]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.65), gridspec_kw={"width_ratios": [1.15, 1.0]})
    x = np.arange(len(names)); w = 0.36
    b1 = ax1.bar(x - w/2, [j / 1000.0 for j in jobs], width=w, color=NAVY, label="Permanent Jobs (Thousands)")
    ax1.set_ylabel("Permanent Jobs (Thousands)", color=NAVY, fontweight="bold")
    ax1.tick_params(axis="y", labelcolor=NAVY)
    ax1.set_xticks(x); ax1.set_xticklabels(names)
    ax1.set_ylim(0, 44); ax1.grid(axis="y", linestyle="--")
    ax1.set_title("(a) Employment Density Paradox (130 Acres, Vizag)", fontweight="bold", pad=6)
    for b, j in zip(b1, jobs):
        ax1.text(b.get_x() + b.get_width()/2, b.get_height() + 0.8, f"{j:,}", ha="center", va="bottom", fontsize=6.6, color=NAVY, fontweight="bold")

    ax1b = ax1.twinx()
    ax1b.spines["top"].set_visible(False)
    ax1b.spines["right"].set_visible(True); ax1b.spines["right"].set_color(AMBER)
    b2 = ax1b.bar(x + w/2, powers, width=w, color=AMBER, alpha=0.9, label="Power Demand (MW)")
    ax1b.set_ylabel("Peak Power Demand (MW)", color=AMBER, fontweight="bold")
    ax1b.tick_params(axis="y", labelcolor=AMBER); ax1b.set_ylim(0, 240)
    for b, p in zip(b2, powers):
        ax1b.text(b.get_x() + b.get_width()/2, b.get_height() + 4, f"{p:.0f}", ha="center", va="bottom", fontsize=6.6, color="#B45309", fontweight="bold")
    l1, lb1 = ax1.get_legend_handles_labels()
    l2, lb2 = ax1b.get_legend_handles_labels()
    ax1.legend(l1 + l2, lb1 + lb2, loc="upper right", frameon=True, facecolor="white", fontsize=6.6)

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
        ax2.text(i, cval + 1.8, f"{cval:.1f}", ha="center", va="bottom", fontsize=6.9, fontweight="bold", color="#1E293B")
    ax2.set_xticks(xc); ax2.set_xticklabels(clabels)
    ax2.set_ylabel("Composite Resource Strain Index (0–100)", fontweight="bold")
    ax2.set_ylim(0, 112); ax2.grid(axis="y", linestyle="--")
    ax2.set_title("(b) Regional Resource Strain (200 MW Benchmark)", fontweight="bold", pad=6)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.5)

    plt.tight_layout(pad=0.8)
    plt.savefig(os.path.join(FIG_DIR, "fig4_opportunity_clusters.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()


def make_fig5_fiscal_and_clusters(sim, cluster_rows):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.65), gridspec_kw={"width_ratios": [1.15, 1.0]})

    scenarios = [
        ("100% Waiver, 10 Yrs (Deficit)", 100.0, 10, "#7F1D1D", "--d"),
        ("100% Waiver, 5 Yrs (AP Policy)", 100.0, 5, CRIMSON, "-o"),
        ("50% Waiver, 5 Yrs (Moderate)", 50.0, 5, AMBER, "-s"),
        ("0% Power Waiver (Baseline)", 0.0, 5, TEAL, "-^"),
    ]
    years = list(range(1, 16))
    for label, pct, dur, col, fmt in scenarios:
        res = sim.simulate_lifecycle_economic_value(
            200, 14634, subsidy_power_waive_pct=pct, subsidy_duration_yrs=dur,
            discount_rate_pct=8.0, state_sgst_rate_pct=9.0, grid_tariff_inr_kwh=6.85
        )
        npvs = [row["cumulative_discounted_npv_cr"] for row in res["cashflow_timeline"]]
        ax1.plot(years, npvs, fmt, color=col, linewidth=1.35, markersize=2.8, label=label)
    ax1.axhline(0, color="#334155", linestyle=":", linewidth=0.9)
    ax1.set_xlabel("Project Horizon (Years)", fontweight="bold")
    ax1.set_ylabel("Cumulative Discounted NPV (INR Cr)", fontweight="bold")
    ax1.set_xticks(range(1, 16, 2)); ax1.grid(True, linestyle="--")
    ax1.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.92, fontsize=6.2)
    ax1.set_title("(a) 15-Yr Fiscal NPV Trajectory (Vizag, 200 MW)", fontweight="bold", pad=6)

    # Panel (b): 5-Cluster State Policy Fiscal NPV vs BCR under actual state subsidy rules
    clabels = [r["cid"].capitalize() for r in cluster_rows]
    npvs_c = [r["npv"] for r in cluster_rows]
    bcrs_c = [r["bcr"] for r in cluster_rows]
    xc = np.arange(len(clabels)); w = 0.36
    b1 = ax2.bar(xc - w/2, npvs_c, width=w, color=NAVY, label="15-Yr Fiscal NPV (INR Cr)")
    ax2.set_ylabel("15-Yr Fiscal NPV (INR Cr)", color=NAVY, fontweight="bold")
    ax2.tick_params(axis="y", labelcolor=NAVY)
    ax2.set_xticks(xc); ax2.set_xticklabels(clabels)
    ax2.set_ylim(0, 1500); ax2.grid(axis="y", linestyle="--")
    ax2.set_title("(b) Cross-Cluster Fiscal ROI (State Policies)", fontweight="bold", pad=6)
    for b in b1:
        h = b.get_height()
        ax2.text(b.get_x() + b.get_width()/2, h + 24, f"{int(round(h))}", ha="center", va="bottom", fontsize=6.5, color=NAVY, fontweight="bold")

    ax2b = ax2.twinx()
    ax2b.spines["top"].set_visible(False)
    ax2b.spines["right"].set_visible(True); ax2b.spines["right"].set_color(TEAL)
    b2 = ax2b.bar(xc + w/2, bcrs_c, width=w, color=TEAL, alpha=0.9, label="Benefit-Cost Ratio (BCR)")
    ax2b.set_ylabel("Fiscal Benefit-Cost Ratio (BCR)", color=TEAL, fontweight="bold")
    ax2b.tick_params(axis="y", labelcolor=TEAL); ax2b.set_ylim(0, 6.4)
    for b in b2:
        h = b.get_height()
        ax2b.text(b.get_x() + b.get_width()/2, h + 0.08, f"{h:.2f}", ha="center", va="bottom", fontsize=6.5, color=TEAL, fontweight="bold")
    l1, lb1 = ax2.get_legend_handles_labels()
    l2, lb2 = ax2b.get_legend_handles_labels()
    ax2.legend(l1 + l2, lb1 + lb2, loc="upper left", frameon=True, facecolor="white", fontsize=6.2)

    plt.tight_layout(pad=0.8)
    plt.savefig(os.path.join(FIG_DIR, "fig5_fiscal_clusters.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()


def make_fig6_sensitivity_montecarlo(base_npv, oat_results, npv_5yr, npv_10yr):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.16, 2.75), gridspec_kw={"width_ratios": [1.18, 1.0]})

    # Panel (a): Tornado Sensitivity Diagram
    labels = [r[0] for r in oat_results][::-1]
    lows = [r[1] for r in oat_results][::-1]
    highs = [r[2] for r in oat_results][::-1]
    y = np.arange(len(labels))

    for i in range(len(labels)):
        # Downside bar from base to low
        if lows[i] < base_npv:
            ax1.barh(y[i], base_npv - lows[i], left=lows[i], height=0.55, color=CRIMSON, alpha=0.85,
                     label="Downside Risk" if i == 0 else None)
        # Upside bar from base to high
        if highs[i] > base_npv:
            ax1.barh(y[i], highs[i] - base_npv, left=base_npv, height=0.55, color=TEAL, alpha=0.88,
                     label="Upside Gain" if i == 0 else None)

    ax1.axvline(base_npv, color=NAVY, lw=1.2, linestyle="-", label=f"Base NPV ({base_npv:.0f} Cr)")
    ax1.axvline(0, color="#334155", lw=0.9, linestyle=":")
    ax1.set_yticks(y); ax1.set_yticklabels(labels, fontsize=7.0)
    ax1.set_xlabel("15-Year State Fiscal NPV (INR Crores)", fontweight="bold")
    ax1.set_title("(a) Tornado Sensitivity Analysis (Vizag Benchmark)", fontweight="bold", pad=6)
    ax1.grid(axis="x", linestyle="--")
    ax1.legend(loc="lower right", frameon=True, facecolor="white", fontsize=6.2)

    # Panel (b): Monte Carlo Distribution (N=2,000)
    ax2.hist(npv_5yr, bins=32, density=True, alpha=0.65, color=TEAL, edgecolor="white", linewidth=0.3,
             label=f"5-Yr Waiver (Mean: +{npv_5yr.mean():.0f} Cr)")
    ax2.hist(npv_10yr, bins=32, density=True, alpha=0.65, color=CRIMSON, edgecolor="white", linewidth=0.3,
             label=f"10-Yr Waiver (Mean: {npv_10yr.mean():+.0f} Cr)")
    ax2.axvline(0, color="#1E293B", lw=1.1, linestyle="--", label="Breakeven (NPV = 0)")
    ax2.set_xlabel("Simulated 15-Year Fiscal NPV (INR Crores)", fontweight="bold")
    ax2.set_ylabel("Probability Density", fontweight="bold")
    ax2.set_ylim(0, 0.0088)
    ax2.set_title("(b) Monte Carlo NPV Distribution (N = 2,000)", fontweight="bold", pad=6)
    ax2.grid(True, linestyle="--")
    ax2.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.95, fontsize=5.8)

    p_def_10 = 100.0 * np.mean(npv_10yr < 0)
    ax2.text(0.02, 0.83, f"P(Deficit|10-Yr): {p_def_10:.1f}%\nP(Deficit|5-Yr): {100*np.mean(npv_5yr<0):.1f}%",
             transform=ax2.transAxes, fontsize=5.8, fontweight="bold", color="#1E293B",
             bbox=dict(boxstyle="round,pad=0.25", facecolor="#FFFBEB", edgecolor=AMBER, lw=0.7))

    plt.tight_layout(pad=0.8)
    plt.savefig(os.path.join(FIG_DIR, "fig6_sensitivity_montecarlo.png"), dpi=300, bbox_inches="tight", facecolor="white")
    plt.close()


if __name__ == "__main__":
    predictor = MLResourcePredictor()
    optimizer = OpportunityCostOptimizer()
    sim = MacroEconomicSimulator()

    val_rows, val_metrics = run_facility_validation(predictor)
    cluster_rows = run_cross_cluster_summary(optimizer, sim)
    base_npv, oat_results, npv_5yr, npv_10yr = run_sensitivity_and_montecarlo(sim)

    make_fig1_architecture()
    make_fig2_validation(val_rows, val_metrics)
    make_fig3_cooling_capex(predictor)
    make_fig4_opportunity_clusters(optimizer)
    make_fig5_fiscal_and_clusters(sim, cluster_rows)
    make_fig6_sensitivity_montecarlo(base_npv, oat_results, npv_5yr, npv_10yr)
    print("\nAll 6 journal figures saved successfully to", FIG_DIR)

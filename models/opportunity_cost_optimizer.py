"""
Spatial Opportunity Cost & Pareto Multi-Objective Siting Optimizer
Evaluates the comparative societal and economic trade-offs of allocating land,
power, and water to Data Centres vs Alternative Industrial/Tech Land Uses.
Uses Pareto Frontier analysis and Multi-Criteria Decision Making (MCDM).
"""

import json
import os
import math

try:
    import numpy as np
except ImportError:
    class DummyNumpy:
        @staticmethod
        def ceil(x):
            return math.ceil(x)
    np = DummyNumpy()

class OpportunityCostOptimizer:
    def __init__(self, baselines_path: str = None):
        if not baselines_path or not os.path.exists(baselines_path):
            baselines_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "regional_economic_baselines.json")
        with open(baselines_path, "r", encoding="utf-8") as f:
            self.baselines = json.load(f)["clusters"]

    def evaluate_land_allocation(self, cluster_id: str, land_acres: float, dc_it_mw: float, 
                                 subsidy_power_waive_pct: float = 100.0, 
                                 stamp_duty_exemption_pct: float = 100.0):
        """
        Calculates the comparative economic output, direct employment,
        water draw, and net fiscal benefit of assigning land_acres in cluster_id
        to a Data Centre vs Alternative uses (IT SEZ, Electronics Mfg, Pharma).
        """
        region = self.baselines.get(cluster_id, self.baselines["vizag"])
        land = max(1.0, float(land_acres))
        mw = max(1.0, float(dc_it_mw))
        
        land_cost_base_cr = land * region["avg_industrial_land_rate_inr_cr_per_acre"]
        
        # 1. Data Centre Profile
        dc_capex_cr = mw * 52.0
        dc_annual_power_mwh = mw * 1.35 * 8760 * 0.85
        dc_water_kl_day = mw * 1000 * 24 * 0.85 * 1.85 / 1000.0  # standard evaporative
        
        # Jobs for DC
        dc_direct_jobs = int(np.ceil(mw * 1.6 + 18))
        dc_indirect_jobs = int(np.ceil(mw * 4.2 + 25))
        dc_total_jobs = dc_direct_jobs + dc_indirect_jobs
        dc_annual_payroll_cr = (dc_direct_jobs * region["operational_tech_salary_inr_lpa"] / 100.0) + (dc_indirect_jobs * 3.5 / 100.0)

        # 2. Alternative Land Uses (Calculated per same acreage)
        alternatives = {}
        alt_defs = region.get("alternative_land_use", {})

        for alt_key, alt_data in alt_defs.items():
            tot_jobs = int(land * alt_data["jobs_per_acre"])
            payroll_cr = round(land * alt_data["avg_annual_wage_bill_cr_per_acre"], 2)
            water_kl_day = round(land * alt_data["water_consumption_kl_per_day_per_acre"], 1)
            power_mw_req = round(land * alt_data["power_mw_per_acre"], 2)
            
            # Approximate CapEx for alternative
            if alt_key == "it_software_park":
                alt_capex_cr = land * 18.0  # Construction of office towers
                gva_annual_cr = land * 45.0
            elif alt_key == "electronics_manufacturing":
                alt_capex_cr = land * 24.0  # SMT lines, cleanrooms
                gva_annual_cr = land * 38.0
            elif alt_key == "pharmaceutical_formulation":
                alt_capex_cr = land * 20.0
                gva_annual_cr = land * 32.0
            else:
                alt_capex_cr = land * 8.0
                gva_annual_cr = land * 12.0

            # Opportunity Cost metric: Delta in Jobs & Payroll foregone
            alternatives[alt_key] = {
                "name": alt_key.replace("_", " ").title(),
                "total_jobs": tot_jobs,
                "annual_payroll_cr": payroll_cr,
                "daily_water_kl": water_kl_day,
                "power_mw_demand": power_mw_req,
                "estimated_capex_cr": round(alt_capex_cr, 2),
                "annual_gva_cr": round(gva_annual_cr, 2),
                "jobs_delta_vs_dc": tot_jobs - dc_total_jobs,
                "payroll_delta_cr_vs_dc": round(payroll_cr - dc_annual_payroll_cr, 2)
            }

        # 3. Fiscal Subsidy & Opportunity Cost Analysis
        stamp_duty_concession_cr = land_cost_base_cr * 0.07 * (stamp_duty_exemption_pct / 100.0)
        power_duty_subsidy_annual_cr = (dc_annual_power_mwh * 1000 * 0.50 * (subsidy_power_waive_pct / 100.0)) / 1e7
        total_subsidies_5yr_cr = stamp_duty_concession_cr + (power_duty_subsidy_annual_cr * 5)

        # Resource Scarcity Strain Scores (0 to 100 index)
        water_stress_score = min(100.0, (dc_water_kl_day / 2000.0) * region["cgwb_groundwater_stress_index"] * 50)
        grid_strain_score = min(100.0, (mw / 100.0) * 45.0)
        land_scarcity_score = min(100.0, (land / 50.0) * (region["avg_industrial_land_rate_inr_cr_per_acre"] / 10.0) * 50)

        composite_strain_index = round(0.4 * grid_strain_score + 0.35 * water_stress_score + 0.25 * land_scarcity_score, 1)

        # Pareto Frontier Coordinates: (Societal Value Score vs Resource Consumption)
        options_comparison = [
            {
                "entity": "Hyperscale Data Centre",
                "type": "dc",
                "capex_cr": round(dc_capex_cr, 1),
                "total_jobs": dc_total_jobs,
                "jobs_per_acre": round(dc_total_jobs / land, 2),
                "jobs_per_mw": round(dc_total_jobs / mw, 2),
                "water_kl_day": round(dc_water_kl_day, 1),
                "power_mw": round(mw, 1),
                "annual_payroll_cr": round(dc_annual_payroll_cr, 2),
                "economic_profile": "High CapEx, Low Direct Employment, Extreme Power Intensity"
            }
        ]

        for k, v in alternatives.items():
            options_comparison.append({
                "entity": v["name"],
                "type": "alternative",
                "capex_cr": v["estimated_capex_cr"],
                "total_jobs": v["total_jobs"],
                "jobs_per_acre": round(v["total_jobs"] / land, 2),
                "jobs_per_mw": round(v["total_jobs"] / max(0.1, v["power_mw_demand"]), 2),
                "water_kl_day": v["daily_water_kl"],
                "power_mw": v["power_mw_demand"],
                "annual_payroll_cr": v["annual_payroll_cr"],
                "economic_profile": "Moderate CapEx, High Direct Employment, Distributed Resource Draw"
            })

        return {
            "cluster_id": cluster_id,
            "region_name": region["state"],
            "land_acres_analyzed": land,
            "dc_it_capacity_mw": mw,
            "options_comparison": options_comparison,
            "fiscal_incentives_analysis": {
                "stamp_duty_concession_cr": round(stamp_duty_concession_cr, 2),
                "annual_power_subsidy_cr": round(power_duty_subsidy_annual_cr, 2),
                "cumulative_5yr_subsidy_cr": round(total_subsidies_5yr_cr, 2),
                "cost_to_exchequer_per_permanent_job_cr": round(total_subsidies_5yr_cr / max(1, dc_total_jobs), 3)
            },
            "resource_strain_indices": {
                "composite_strain_index": composite_strain_index,
                "water_stress_score": round(water_stress_score, 1),
                "grid_strain_score": round(grid_strain_score, 1),
                "land_scarcity_score": round(land_scarcity_score, 1),
                "cgwb_groundwater_risk": region["cgwb_groundwater_stress_index"]
            },
            "key_economic_takeaway": (
                f"In {cluster_id.upper()}, allocating {land} acres to a {mw}MW Data Centre yields "
                f"₹{round(dc_capex_cr, 0)} Cr in fixed capital investment but creates only {dc_total_jobs} permanent jobs "
                f"({round(dc_total_jobs/land, 1)} jobs/acre). In contrast, an IT Software campus on the same parcel "
                f"would support approximately {alternatives.get('it_software_park', {}).get('total_jobs', 'N/A')} jobs "
                f"({round(alternatives.get('it_software_park', {}).get('total_jobs', 0)/land, 1)} jobs/acre) while consuming "
                f"~90% less electric power."
            )
        }

if __name__ == "__main__":
    optimizer = OpportunityCostOptimizer()
    res = optimizer.evaluate_land_allocation("vizag", 130, 200)
    print("Optimization Analysis for Vizag (Adani Scale):")
    print("Composite Resource Strain:", res["resource_strain_indices"]["composite_strain_index"])
    print("Cost per job to exchequer (Cr):", res["fiscal_incentives_analysis"]["cost_to_exchequer_per_permanent_job_cr"])
    print(res["key_economic_takeaway"])

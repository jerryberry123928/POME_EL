"""
Macro-Economic Multiplier & Net Economic Value (NEV) Simulator
Applies Leontief Input-Output Multipliers & Cost-Benefit Analysis (CBA)
to measure state fiscal returns, deadweight loss, and regional spillovers.
"""

import numpy as np

class MacroEconomicSimulator:
    def __init__(self):
        # Indian Input-Output Leontief coefficients for heavy capital infra
        self.multipliers = {
            "construction_phase": {
                "output_multiplier": 2.15,      # Every ₹1 spent on civil generates ₹2.15 in regional economy
                "employment_multiplier": 3.40,  # Indirect + induced jobs per direct construction worker
                "income_multiplier": 1.75
            },
            "operational_phase": {
                "output_multiplier": 1.38,      # Lower local operational capture (servers are imported)
                "employment_multiplier": 2.20,
                "income_multiplier": 1.45
            }
        }

    def simulate_lifecycle_economic_value(self, it_capacity_mw: float, 
                                          announced_capex_cr: float, 
                                          subsidy_power_waive_pct: float = 100.0,
                                          subsidy_duration_yrs: int = 5,
                                          discount_rate_pct: float = 8.0,
                                          state_sgst_rate_pct: float = 9.0,
                                          grid_tariff_inr_kwh: float = 7.0):
        """
        Calculates a 15-year discounted cash flow of state fiscal revenues vs subsidies,
        measuring Fiscal Net Present Value (NPV), Benefit-Cost Ratio (BCR), and Regional Value Added.
        """
        mw = max(1.0, float(it_capacity_mw))
        capex_cr = max(10.0, float(announced_capex_cr))
        r = discount_rate_pct / 100.0
        
        # 1. Construction Phase Spillovers (Years 1-2)
        # Typically 30% of total CapEx is domestic civil, structural, HVAC & electrical labor
        domestic_construction_spend_cr = capex_cr * 0.32
        imported_equipment_spend_cr = capex_cr * 0.68  # Imported server blades, GPUs, proprietary chillers
        
        construction_regional_output_boost_cr = domestic_construction_spend_cr * self.multipliers["construction_phase"]["output_multiplier"]
        construction_phase_sgst_revenue_cr = domestic_construction_spend_cr * (state_sgst_rate_pct / 100.0)

        # 2. Operational Phase Annual Flows (Years 3-15)
        # Power consumption per year
        annual_energy_mwh = mw * 1.35 * 8760 * 0.85
        annual_base_power_bill_cr = (annual_energy_mwh * 1000 * grid_tariff_inr_kwh) / 1e7
        
        # State power duty is typically 6% to 9% of power bill
        standard_state_power_duty_cr = annual_base_power_bill_cr * 0.08
        
        # Subsidies given by state
        annual_power_subsidy_forgiven_cr = standard_state_power_duty_cr * (subsidy_power_waive_pct / 100.0)
        
        # Local operations & maintenance spend (recycled into regional economy)
        annual_local_om_spend_cr = capex_cr * 0.025
        annual_om_sgst_revenue_cr = annual_local_om_spend_cr * (state_sgst_rate_pct / 100.0)
        
        # Property tax & municipal cess
        annual_municipal_property_tax_cr = max(0.5, capex_cr * 0.003)

        # 3. 15-Year Discounted Cash Flow Simulation
        timeline = []
        cumulative_discounted_net_benefit_cr = 0.0
        cumulative_subsidies_given_cr = 0.0
        cumulative_revenues_accrued_cr = 0.0
        breakeven_year = None

        for yr in range(1, 16):
            if yr in [1, 2]:
                # Construction stage
                state_revenue_yr = construction_phase_sgst_revenue_cr / 2.0
                state_subsidies_yr = (capex_cr * 0.015)  # Initial stamp duty rebate & capital facilitation
                net_fiscal_yr = state_revenue_yr - state_subsidies_yr
            else:
                # Operational stage
                # Power subsidy active only up to subsidy_duration_yrs + 2 construction years
                is_subsidy_active = yr <= (2 + subsidy_duration_yrs)
                sub_yr = annual_power_subsidy_forgiven_cr if is_subsidy_active else 0.0
                
                # State revenue: SGST on power (if not waived), O&M SGST, property tax
                collected_power_duty = standard_state_power_duty_cr - sub_yr
                rev_yr = collected_power_duty + annual_om_sgst_revenue_cr + annual_municipal_property_tax_cr
                
                state_revenue_yr = rev_yr
                state_subsidies_yr = sub_yr
                net_fiscal_yr = state_revenue_yr - state_subsidies_yr

            discount_factor = 1.0 / ((1.0 + r) ** yr)
            discounted_net = net_fiscal_yr * discount_factor
            
            cumulative_discounted_net_benefit_cr += discounted_net
            cumulative_subsidies_given_cr += state_subsidies_yr
            cumulative_revenues_accrued_cr += state_revenue_yr

            if cumulative_discounted_net_benefit_cr > 0 and breakeven_year is None and yr > 2:
                breakeven_year = yr

            timeline.append({
                "year": yr,
                "state_revenue_cr": round(state_revenue_yr, 2),
                "state_subsidy_outflow_cr": round(state_subsidies_yr, 2),
                "net_fiscal_flow_cr": round(net_fiscal_yr, 2),
                "cumulative_discounted_npv_cr": round(cumulative_discounted_net_benefit_cr, 2)
            })

        # Benefit-Cost Ratio (BCR) = Discounted Gross Revenues / Discounted Subsidies
        bcr = max(0.1, cumulative_revenues_accrued_cr / max(0.1, cumulative_subsidies_given_cr))

        return {
            "parameters": {
                "it_capacity_mw": mw,
                "announced_capex_cr": capex_cr,
                "subsidy_power_waive_pct": subsidy_power_waive_pct,
                "subsidy_duration_yrs": subsidy_duration_yrs,
                "discount_rate_pct": discount_rate_pct
            },
            "spillover_multipliers": {
                "construction_total_economic_output_cr": round(construction_regional_output_boost_cr, 2),
                "domestic_construction_share_cr": round(domestic_construction_spend_cr, 2),
                "imported_machinery_leakage_cr": round(imported_equipment_spend_cr, 2),
                "annual_operational_regional_injection_cr": round(annual_local_om_spend_cr * 1.38, 2)
            },
            "state_fiscal_analysis": {
                "lifecycle_15yr_npv_cr": round(cumulative_discounted_net_benefit_cr, 2),
                "cumulative_subsidies_disbursed_cr": round(cumulative_subsidies_given_cr, 2),
                "cumulative_state_tax_revenues_cr": round(cumulative_revenues_accrued_cr, 2),
                "benefit_cost_ratio_bcr": round(bcr, 2),
                "fiscal_breakeven_year": breakeven_year if breakeven_year else "Exceeds 15 Years (Net Subsidy Deficit)",
                "incentive_rationality_verdict": (
                    "Fiscally Sustainable & Economically Accretive" if bcr >= 1.5 else
                    "Marginal / High Subsidization Risk" if bcr >= 1.0 else
                    "Deadweight Loss / Over-Subsidized Allocation"
                )
            },
            "cashflow_timeline": timeline
        }

if __name__ == "__main__":
    sim = MacroEconomicSimulator()
    res = sim.simulate_lifecycle_economic_value(200, 14634, subsidy_power_waive_pct=100.0, subsidy_duration_yrs=5)
    print("15-Yr Fiscal Simulation for 200MW DC:")
    print("Lifecycle NPV (Cr):", res["state_fiscal_analysis"]["lifecycle_15yr_npv_cr"])
    print("BCR:", res["state_fiscal_analysis"]["benefit_cost_ratio_bcr"])
    print("Breakeven Year:", res["state_fiscal_analysis"]["fiscal_breakeven_year"])
    print("Verdict:", res["state_fiscal_analysis"]["incentive_rationality_verdict"])

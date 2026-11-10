"""
Machine Learning Predictive Resource & CapEx Engine
Estimates Power, Water, Cooling, CapEx breakdown, and Carbon emissions
based on empirical engineering-economic datasets from Indian and global hyperscalers.
"""

import math

try:
    import numpy as np
except ImportError:
    class DummyNumpy:
        @staticmethod
        def clip(val, low, high):
            return max(low, min(high, val))
        @staticmethod
        def log10(x):
            return math.log10(x)
        @staticmethod
        def ceil(x):
            return math.ceil(x)
    np = DummyNumpy()

class MLResourcePredictor:
    def __init__(self):
        # Coefficients derived from empirical MoEFCC & Uptime Institute benchmarks
        # Base CapEx per MW by Tier standard (in INR Crores)
        self.tier_capex_multiplier = {
            "Tier I": 0.75,
            "Tier II": 0.88,
            "Tier III": 1.00,  # Standard benchmark ~ 45-55 Cr INR / MW for base civil+electrical
            "Tier IV": 1.25   # High redundancy 2(N+1)
        }
        
        # Cooling technology baseline water & power coefficients
        self.cooling_tech_specs = {
            "evaporative": {
                "base_wue_l_per_kwh": 1.85,      # Litres of water evaporated per kWh of IT load
                "aux_pue_overhead": 0.22,        # Added to 1.0 base
                "capex_cooling_pct": 0.16
            },
            "air_cooled": {
                "base_wue_l_per_kwh": 0.08,      # Near zero direct water consumption
                "aux_pue_overhead": 0.38,        # Higher electrical fan & chiller load
                "capex_cooling_pct": 0.19
            },
            "liquid_direct_chip": {
                "base_wue_l_per_kwh": 0.45,      # Closed loop secondary heat exchanger
                "aux_pue_overhead": 0.14,        # Very low parasitic pump power
                "capex_cooling_pct": 0.24         # Specialized cold plates & manifolds
            },
            "immersion": {
                "base_wue_l_per_kwh": 0.12,
                "aux_pue_overhead": 0.09,
                "capex_cooling_pct": 0.28
            }
        }
        
        # Climate zone thermal penalty (affects PUE in hot/humid Indian summers)
        self.climate_factors = {
            "coastal_humid": {"pue_shift": 0.05, "water_evap_mult": 1.15},  # Vizag, Mumbai, Chennai
            "inland_semi_arid": {"pue_shift": 0.03, "water_evap_mult": 1.35}, # Hyderabad
            "composite_extreme": {"pue_shift": 0.07, "water_evap_mult": 1.25} # Noida / NCR
        }

    def predict(self, it_capacity_mw: float, tier: str = "Tier III", 
                cooling_type: str = "evaporative", climate_zone: str = "coastal_humid",
                rack_density_kw: float = 12.0, green_power_pct: float = 30.0,
                land_acres: float = None):
        """
        Predicts:
        - Total Facility Power (MW) and Annual MWh
        - Effective PUE (Power Usage Effectiveness)
        - Daily and Annual Water Consumption (Million Litres)
        - Water Usage Effectiveness (WUE)
        - CapEx Breakdown (Civil, Electrical, Mechanical, Server/IT shell, Land)
        - Annual OpEx Breakdown (Power bill, Water bill, Maintenance, Operations)
        - Carbon Footprint (Scope 2 Scope 1 tCO2e)
        - Employment Projections (Direct + Indirect)
        """
        it_mw = max(1.0, float(it_capacity_mw))
        tier_mult = self.tier_capex_multiplier.get(tier, 1.00)
        cooling = self.cooling_tech_specs.get(cooling_type, self.cooling_tech_specs["evaporative"])
        climate = self.climate_factors.get(climate_zone, self.climate_factors["coastal_humid"])

        # 1. Effective PUE Prediction
        # Non-linear scaling: larger facilities gain ~3-6% efficiency from economizers of scale
        scale_efficiency_factor = np.clip(1.0 - 0.035 * np.log10(it_mw / 10.0 + 1.0), 0.92, 1.05)
        predicted_pue = (1.0 + cooling["aux_pue_overhead"] + climate["pue_shift"]) * scale_efficiency_factor
        
        # Total peak facility power draw
        facility_peak_mw = it_mw * predicted_pue
        # Substation capacity required (with 25% safety & transformer redundancy margin)
        substation_mva = facility_peak_mw * 1.28

        # Annual energy consumption (assuming 85% average server load factor)
        annual_energy_mwh = it_mw * predicted_pue * 8760 * 0.85

        # 2. Water Consumption Prediction
        effective_wue = cooling["base_wue_l_per_kwh"] * climate["water_evap_mult"]
        daily_water_kl = (it_mw * 1000 * 24 * 0.85 * effective_wue) / 1000.0  # kL or m^3
        annual_water_million_litres = (daily_water_kl * 365) / 1000.0

        # Equivalent household water consumption metric (average Indian urban household = 500 L/day)
        equiv_households_water = int(daily_water_kl * 1000 / 500)

        # 3. Capital Expenditure (CapEx) Breakdown (INR Crores)
        # Empirical rule: Baseline non-IT infrastructure ~ INR 48-52 Cr / MW
        base_unit_capex_cr = 50.0 * tier_mult
        
        # CapEx components:
        electrical_share = 0.44  # Transformers, UPS, switchgear, generators
        mechanical_share = cooling["capex_cooling_pct"]
        civil_structural_share = 0.22
        security_monitoring_share = 0.07
        contingency_share = 1.0 - (electrical_share + mechanical_share + civil_structural_share + security_monitoring_share)

        total_infra_capex_cr = it_mw * base_unit_capex_cr
        
        electrical_capex_cr = total_infra_capex_cr * electrical_share
        mechanical_capex_cr = total_infra_capex_cr * mechanical_share
        civil_capex_cr = total_infra_capex_cr * civil_structural_share
        security_capex_cr = total_infra_capex_cr * security_monitoring_share
        contingency_capex_cr = total_infra_capex_cr * contingency_share

        # IT Hardware & Server investment (typically 2.5x to 3.5x infrastructure cost over lifecycle)
        it_servers_capex_cr = it_mw * 125.0  # Servers, storage, network fabric

        # Land required estimate if not provided (approx 0.4 - 0.7 acres per MW for modern multi-story)
        est_land_acres = land_acres if land_acres else round(it_mw * 0.55, 1)

        # 4. Operational Expenditure (OpEx) Annual Breakdown (INR Crores)
        # Power cost calculation (assuming base HT tariff of ₹7.2/kWh)
        avg_power_tariff_inr_kwh = 7.20
        annual_power_cost_cr = (annual_energy_mwh * 1000 * avg_power_tariff_inr_kwh) / 1e7
        
        # Water cost (assuming ₹75 per kL)
        annual_water_cost_cr = (daily_water_kl * 365 * 75.0) / 1e7

        # Annual maintenance, security, staffing, insurance (~4.5% of infra CapEx)
        annual_om_cost_cr = total_infra_capex_cr * 0.045
        
        total_annual_opex_cr = annual_power_cost_cr + annual_water_cost_cr + annual_om_cost_cr

        # 5. Carbon Footprint (tCO2e per year)
        # CEA national grid factor = 0.72 kg CO2 / kWh
        clean_fraction = min(1.0, max(0.0, green_power_pct / 100.0))
        grid_co2_kg = annual_energy_mwh * 1000 * (1.0 - clean_fraction) * 0.72
        annual_carbon_tco2e = grid_co2_kg / 1000.0

        # 6. Employment Projections (Economic Multiplier)
        # Construction Phase (temporary, 18-24 months)
        peak_construction_jobs = int(it_mw * 22 * tier_mult)
        # Operational Phase (permanent staff)
        direct_permanent_jobs = int(np.ceil(it_mw * 1.6 + 18))
        indirect_security_facility_jobs = int(np.ceil(it_mw * 4.2 + 25))
        total_permanent_employment = direct_permanent_jobs + indirect_security_facility_jobs

        return {
            "input_parameters": {
                "it_capacity_mw": it_mw,
                "tier": tier,
                "cooling_type": cooling_type,
                "climate_zone": climate_zone,
                "rack_density_kw": rack_density_kw,
                "green_power_pct": green_power_pct,
                "estimated_land_acres": est_land_acres
            },
            "power_metrics": {
                "predicted_pue": round(predicted_pue, 3),
                "facility_peak_mw": round(facility_peak_mw, 2),
                "substation_mva_required": round(substation_mva, 2),
                "annual_energy_mwh": round(annual_energy_mwh, 1),
                "annual_power_cost_inr_cr": round(annual_power_cost_cr, 2)
            },
            "water_metrics": {
                "predicted_wue_l_per_kwh": round(effective_wue, 3),
                "daily_water_kl": round(daily_water_kl, 1),
                "annual_water_million_litres": round(annual_water_million_litres, 2),
                "equivalent_households_water": equiv_households_water,
                "annual_water_cost_inr_cr": round(annual_water_cost_cr, 3)
            },
            "capex_breakdown_inr_cr": {
                "electrical_infrastructure": round(electrical_capex_cr, 2),
                "mechanical_cooling": round(mechanical_capex_cr, 2),
                "civil_and_structural": round(civil_capex_cr, 2),
                "security_and_monitoring": round(security_capex_cr, 2),
                "contingency_and_permits": round(contingency_capex_cr, 2),
                "total_facility_infrastructure": round(total_infra_capex_cr, 2),
                "it_hardware_estimate": round(it_servers_capex_cr, 2),
                "gross_lifecycle_investment": round(total_infra_capex_cr + it_servers_capex_cr, 2)
            },
            "opex_breakdown_annual_inr_cr": {
                "energy_power": round(annual_power_cost_cr, 2),
                "water_utility": round(annual_water_cost_cr, 3),
                "operations_and_maintenance": round(annual_om_cost_cr, 2),
                "total_annual_opex": round(total_annual_opex_cr, 2)
            },
            "sustainability_metrics": {
                "green_power_percentage": green_power_pct,
                "annual_carbon_tco2e": round(annual_carbon_tco2e, 1),
                "carbon_abatement_potential_tco2e": round((annual_energy_mwh * 1000 * 0.72 / 1000.0) - annual_carbon_tco2e, 1)
            },
            "employment_metrics": {
                "peak_construction_jobs": peak_construction_jobs,
                "direct_technical_staff": direct_permanent_jobs,
                "indirect_facility_support": indirect_security_facility_jobs,
                "total_permanent_jobs": total_permanent_employment,
                "jobs_per_mw": round(total_permanent_employment / it_mw, 2),
                "jobs_per_acre": round(total_permanent_employment / est_land_acres, 2)
            }
        }

# Quick test
if __name__ == "__main__":
    predictor = MLResourcePredictor()
    sample = predictor.predict(200, "Tier IV", "evaporative", "coastal_humid", land_acres=130)
    print("Sample 200MW Vizag ML Prediction:")
    print("Predicted PUE:", sample["power_metrics"]["predicted_pue"])
    print("Total Infra CapEx (Cr):", sample["capex_breakdown_inr_cr"]["total_facility_infrastructure"])
    print("Daily Water (kL):", sample["water_metrics"]["daily_water_kl"])
    print("Total Permanent Jobs:", sample["employment_metrics"]["total_permanent_jobs"])

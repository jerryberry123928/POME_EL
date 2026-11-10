/**
 * Client-Side Analytical & ML Engine
 * Provides instant zero-latency computation and 100% offline/static Vercel resilience.
 */

window.ClientEngine = {
  tierMultipliers: {
    'Tier I': 0.75,
    'Tier II': 0.88,
    'Tier III': 1.00,
    'Tier IV': 1.25
  },

  coolingSpecs: {
    'evaporative': { base_wue: 1.85, aux_pue: 0.22, capex_cooling_pct: 0.16 },
    'air_cooled': { base_wue: 0.08, aux_pue: 0.38, capex_cooling_pct: 0.19 },
    'liquid_direct_chip': { base_wue: 0.45, aux_pue: 0.14, capex_cooling_pct: 0.24 },
    'immersion': { base_wue: 0.12, aux_pue: 0.09, capex_cooling_pct: 0.28 }
  },

  climateFactors: {
    'coastal_humid': { pue_shift: 0.05, water_evap_mult: 1.15 },
    'inland_semi_arid': { pue_shift: 0.03, water_evap_mult: 1.35 },
    'composite_extreme': { pue_shift: 0.07, water_evap_mult: 1.25 }
  },

  predict(params) {
    const it_mw = Math.max(1.0, parseFloat(params.it_capacity_mw || 50));
    const tier = params.tier || 'Tier III';
    const cooling_type = params.cooling_type || 'air_cooled';
    const climate_zone = params.climate_zone || 'coastal_humid';
    const green_power_pct = Math.max(0, Math.min(100, parseFloat(params.green_power_pct || 50)));

    const tier_mult = this.tierMultipliers[tier] || 1.00;
    const cooling = this.coolingSpecs[cooling_type] || this.coolingSpecs.air_cooled;
    const climate = this.climateFactors[climate_zone] || this.climateFactors.coastal_humid;

    // Scale efficiency
    let scale_factor = 1.0 - 0.035 * Math.log10(it_mw / 10.0 + 1.0);
    scale_factor = Math.max(0.92, Math.min(1.05, scale_factor));

    const predicted_pue = (1.0 + cooling.aux_pue + climate.pue_shift) * scale_factor;
    const facility_peak_mw = it_mw * predicted_pue;
    const substation_mva = facility_peak_mw * 1.28;
    const annual_energy_mwh = it_mw * predicted_pue * 8760 * 0.85;

    // Water
    const effective_wue = cooling.base_wue * climate.water_evap_mult;
    const daily_water_kl = (it_mw * 1000 * 24 * 0.85 * effective_wue) / 1000.0;
    const annual_water_million_litres = (daily_water_kl * 365) / 1000.0;
    const equiv_households_water = Math.round((daily_water_kl * 1000) / 500);

    // CapEx
    const base_unit_capex_cr = 50.0 * tier_mult;
    const total_infra_capex_cr = it_mw * base_unit_capex_cr;

    const electrical_capex_cr = total_infra_capex_cr * 0.44;
    const mechanical_capex_cr = total_infra_capex_cr * cooling.capex_cooling_pct;
    const civil_capex_cr = total_infra_capex_cr * 0.22;
    const security_capex_cr = total_infra_capex_cr * 0.07;
    const contingency_capex_cr = total_infra_capex_cr * (1.0 - (0.44 + cooling.capex_cooling_pct + 0.22 + 0.07));
    const it_servers_capex_cr = it_mw * 125.0;

    const est_land_acres = params.land_acres ? parseFloat(params.land_acres) : Math.round(it_mw * 0.55 * 10) / 10;

    // OpEx
    const annual_power_cost_cr = (annual_energy_mwh * 1000 * 7.20) / 1e7;
    const annual_water_cost_cr = (daily_water_kl * 365 * 75.0) / 1e7;
    const annual_om_cost_cr = total_infra_capex_cr * 0.045;
    const total_annual_opex_cr = annual_power_cost_cr + annual_water_cost_cr + annual_om_cost_cr;

    // Carbon
    const clean_fraction = green_power_pct / 100.0;
    const annual_carbon_tco2e = (annual_energy_mwh * 1000 * (1.0 - clean_fraction) * 0.72) / 1000.0;
    const carbon_abatement_potential = (annual_energy_mwh * 1000 * 0.72 / 1000.0) - annual_carbon_tco2e;

    // Jobs
    const peak_construction_jobs = Math.round(it_mw * 22 * tier_mult);
    const direct_permanent_jobs = Math.ceil(it_mw * 1.6 + 18);
    const indirect_security_facility_jobs = Math.ceil(it_mw * 4.2 + 25);
    const total_permanent_employment = direct_permanent_jobs + indirect_security_facility_jobs;

    return {
      input_parameters: {
        it_capacity_mw: it_mw,
        tier: tier,
        cooling_type: cooling_type,
        climate_zone: climate_zone,
        green_power_pct: green_power_pct,
        estimated_land_acres: est_land_acres
      },
      power_metrics: {
        predicted_pue: Math.round(predicted_pue * 1000) / 1000,
        facility_peak_mw: Math.round(facility_peak_mw * 10) / 10,
        substation_mva_required: Math.round(substation_mva * 10) / 10,
        annual_energy_mwh: Math.round(annual_energy_mwh * 10) / 10,
        annual_power_cost_inr_cr: Math.round(annual_power_cost_cr * 10) / 10
      },
      water_metrics: {
        predicted_wue_l_per_kwh: Math.round(effective_wue * 1000) / 1000,
        daily_water_kl: Math.round(daily_water_kl * 10) / 10,
        annual_water_million_litres: Math.round(annual_water_million_litres * 10) / 10,
        equivalent_households_water: equiv_households_water,
        annual_water_cost_inr_cr: Math.round(annual_water_cost_cr * 100) / 100
      },
      capex_breakdown_inr_cr: {
        electrical_infrastructure: Math.round(electrical_capex_cr * 10) / 10,
        mechanical_cooling: Math.round(mechanical_capex_cr * 10) / 10,
        civil_and_structural: Math.round(civil_capex_cr * 10) / 10,
        security_and_monitoring: Math.round(security_capex_cr * 10) / 10,
        contingency_and_permits: Math.round(contingency_capex_cr * 10) / 10,
        total_facility_infrastructure: Math.round(total_infra_capex_cr * 10) / 10,
        it_hardware_estimate: Math.round(it_servers_capex_cr * 10) / 10,
        gross_lifecycle_investment: Math.round((total_infra_capex_cr + it_servers_capex_cr) * 10) / 10
      },
      opex_breakdown_annual_inr_cr: {
        energy_power: Math.round(annual_power_cost_cr * 10) / 10,
        water_utility: Math.round(annual_water_cost_cr * 100) / 100,
        operations_and_maintenance: Math.round(annual_om_cost_cr * 10) / 10,
        total_annual_opex: Math.round(total_annual_opex_cr * 10) / 10
      },
      sustainability_metrics: {
        green_power_percentage: green_power_pct,
        annual_carbon_tco2e: Math.round(annual_carbon_tco2e * 10) / 10,
        carbon_abatement_potential_tco2e: Math.round(carbon_abatement_potential * 10) / 10
      },
      employment_metrics: {
        peak_construction_jobs: peak_construction_jobs,
        direct_technical_staff: direct_permanent_jobs,
        indirect_facility_support: indirect_security_facility_jobs,
        total_permanent_jobs: total_permanent_employment,
        jobs_per_mw: Math.round((total_permanent_employment / it_mw) * 100) / 100,
        jobs_per_acre: Math.round((total_permanent_employment / est_land_acres) * 100) / 100
      }
    };
  },

  optimize(params) {
    const baselines = (window.EMBEDDED_DATA && window.EMBEDDED_DATA.baselines && window.EMBEDDED_DATA.baselines.clusters) || {};
    const cluster_id = params.cluster_id || 'vizag';
    const region = baselines[cluster_id] || baselines['vizag'] || {
      state: 'Andhra Pradesh',
      avg_industrial_land_rate_inr_cr_per_acre: 3.8,
      cgwb_groundwater_stress_index: 0.62,
      operational_tech_salary_inr_lpa: 8.5,
      alternative_land_use: {
        it_software_park: { jobs_per_acre: 280, avg_annual_wage_bill_cr_per_acre: 22.4, water_consumption_kl_per_day_per_acre: 18.0, power_mw_per_acre: 0.25 },
        electronics_manufacturing: { jobs_per_acre: 160, avg_annual_wage_bill_cr_per_acre: 7.2, water_consumption_kl_per_day_per_acre: 25.0, power_mw_per_acre: 0.60 }
      }
    };

    const land = Math.max(1.0, parseFloat(params.land_acres || 50));
    const mw = Math.max(1.0, parseFloat(params.it_capacity_mw || 100));
    const powerSub = parseFloat(params.subsidy_power_waive_pct !== undefined ? params.subsidy_power_waive_pct : 100);
    const stampSub = parseFloat(params.stamp_duty_exemption_pct !== undefined ? params.stamp_duty_exemption_pct : 100);

    const land_cost_base_cr = land * region.avg_industrial_land_rate_inr_cr_per_acre;
    const dc_capex_cr = mw * 52.0;
    const dc_annual_power_mwh = mw * 1.35 * 8760 * 0.85;
    const dc_water_kl_day = (mw * 1000 * 24 * 0.85 * 1.85) / 1000.0;

    const dc_direct_jobs = Math.ceil(mw * 1.6 + 18);
    const dc_indirect_jobs = Math.ceil(mw * 4.2 + 25);
    const dc_total_jobs = dc_direct_jobs + dc_indirect_jobs;
    const dc_annual_payroll_cr = (dc_direct_jobs * region.operational_tech_salary_inr_lpa / 100.0) + (dc_indirect_jobs * 3.5 / 100.0);

    const options_comparison = [
      {
        entity: 'Hyperscale Data Centre',
        type: 'dc',
        capex_cr: Math.round(dc_capex_cr),
        total_jobs: dc_total_jobs,
        jobs_per_acre: Math.round((dc_total_jobs / land) * 10) / 10,
        jobs_per_mw: Math.round((dc_total_jobs / mw) * 100) / 100,
        water_kl_day: Math.round(dc_water_kl_day),
        power_mw: Math.round(mw),
        annual_payroll_cr: Math.round(dc_annual_payroll_cr * 10) / 10,
        economic_profile: 'High CapEx, Low Direct Employment, Extreme Grid Electricity Demand'
      }
    ];

    const alts = region.alternative_land_use || {};
    for (const [key, v] of Object.entries(alts)) {
      const tot_jobs = Math.round(land * v.jobs_per_acre);
      const payroll = Math.round(land * v.avg_annual_wage_bill_cr_per_acre * 10) / 10;
      const water = Math.round(land * v.water_consumption_kl_per_day_per_acre * 10) / 10;
      const power = Math.round(land * v.power_mw_per_acre * 10) / 10;
      const alt_capex = Math.round(land * (key === 'it_software_park' ? 18.0 : 24.0));

      options_comparison.push({
        entity: key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
        type: 'alternative',
        capex_cr: alt_capex,
        total_jobs: tot_jobs,
        jobs_per_acre: v.jobs_per_acre,
        jobs_per_mw: Math.round((tot_jobs / Math.max(0.1, power)) * 10) / 10,
        water_kl_day: water,
        power_mw: power,
        annual_payroll_cr: payroll,
        economic_profile: 'Moderate CapEx, High Direct Employment, Distributed Resource Draw'
      });
    }

    const stamp_concession_cr = land_cost_base_cr * 0.07 * (stampSub / 100.0);
    const power_subsidy_annual_cr = (dc_annual_power_mwh * 1000 * 0.50 * (powerSub / 100.0)) / 1e7;
    const total_subsidies_5yr_cr = stamp_concession_cr + (power_subsidy_annual_cr * 5);

    const water_stress_score = Math.min(100.0, (dc_water_kl_day / 2000.0) * region.cgwb_groundwater_stress_index * 50);
    const grid_strain_score = Math.min(100.0, (mw / 100.0) * 45.0);
    const land_scarcity_score = Math.min(100.0, (land / 50.0) * (region.avg_industrial_land_rate_inr_cr_per_acre / 10.0) * 50);
    const composite_strain = Math.round(0.4 * grid_strain_score + 0.35 * water_stress_score + 0.25 * land_scarcity_score);

    const itAltJobs = (alts.it_software_park && Math.round(land * alts.it_software_park.jobs_per_acre)) || 0;

    return {
      cluster_id: cluster_id,
      land_acres_analyzed: land,
      dc_it_capacity_mw: mw,
      options_comparison: options_comparison,
      fiscal_incentives_analysis: {
        stamp_duty_concession_cr: Math.round(stamp_concession_cr * 100) / 100,
        annual_power_subsidy_cr: Math.round(power_subsidy_annual_cr * 100) / 100,
        cumulative_5yr_subsidy_cr: Math.round(total_subsidies_5yr_cr * 100) / 100,
        cost_to_exchequer_per_permanent_job_cr: Math.round((total_subsidies_5yr_cr / Math.max(1, dc_total_jobs)) * 1000) / 1000
      },
      resource_strain_indices: {
        composite_strain_index: composite_strain,
        water_stress_score: Math.round(water_stress_score * 10) / 10,
        grid_strain_score: Math.round(grid_strain_score * 10) / 10,
        land_scarcity_score: Math.round(land_scarcity_score * 10) / 10
      },
      key_economic_takeaway: `In ${cluster_id.toUpperCase()}, allocating ${land} acres to a ${mw}MW Data Centre yields ₹${dc_capex_cr.toLocaleString()} Cr in capital investment but creates only ${dc_total_jobs.toLocaleString()} permanent jobs (${(dc_total_jobs/land).toFixed(1)} jobs/acre). In contrast, an IT Software campus on the same parcel would sustain approximately ${itAltJobs.toLocaleString()} engineering seats (${(itAltJobs/land).toFixed(1)} jobs/acre) while consuming ~90% less electric power.`
    };
  },

  simulateMacro(params) {
    const mw = Math.max(1.0, parseFloat(params.it_capacity_mw || 100));
    const capex_cr = Math.max(10.0, parseFloat(params.announced_capex_cr || 6500));
    const sub_power = parseFloat(params.subsidy_power_waive_pct !== undefined ? params.subsidy_power_waive_pct : 100);
    const sub_years = parseInt(params.subsidy_duration_yrs || 5);
    const r = parseFloat(params.discount_rate_pct || 8) / 100.0;

    const domestic_spend_cr = capex_cr * 0.32;
    const imported_spend_cr = capex_cr * 0.68;
    const construction_output_boost = domestic_spend_cr * 2.15;
    const construction_sgst = domestic_spend_cr * 0.09;

    const annual_energy_mwh = mw * 1.35 * 8760 * 0.85;
    const annual_power_bill = (annual_energy_mwh * 1000 * 7.0) / 1e7;
    const standard_duty = annual_power_bill * 0.08;
    const power_subsidy_yr = standard_duty * (sub_power / 100.0);

    const local_om_spend = capex_cr * 0.025;
    const om_sgst = local_om_spend * 0.09;
    const property_tax = Math.max(0.5, capex_cr * 0.003);

    const timeline = [];
    let cum_npv = 0.0;
    let cum_sub = 0.0;
    let cum_rev = 0.0;
    let breakeven = null;

    for (let yr = 1; yr <= 15; yr++) {
      let rev_yr, sub_yr;
      if (yr <= 2) {
        rev_yr = construction_sgst / 2.0;
        sub_yr = capex_cr * 0.015;
      } else {
        const is_sub_active = yr <= (2 + sub_years);
        sub_yr = is_sub_active ? power_subsidy_yr : 0.0;
        rev_yr = (standard_duty - sub_yr) + om_sgst + property_tax;
      }

      const net_yr = rev_yr - sub_yr;
      const discount_factor = 1.0 / Math.pow(1.0 + r, yr);
      const discounted_net = net_yr * discount_factor;

      cum_npv += discounted_net;
      cum_sub += sub_yr;
      cum_rev += rev_yr;

      if (cum_npv > 0 && breakeven === null && yr > 2) {
        breakeven = yr;
      }

      timeline.append ? null : timeline.push({
        year: yr,
        state_revenue_cr: Math.round(rev_yr * 100) / 100,
        state_subsidy_outflow_cr: Math.round(sub_yr * 100) / 100,
        net_fiscal_flow_cr: Math.round(net_yr * 100) / 100,
        cumulative_discounted_npv_cr: Math.round(cum_npv * 100) / 100
      });
    }

    const bcr = Math.max(0.1, cum_rev / Math.max(0.1, cum_sub));

    return {
      parameters: {
        it_capacity_mw: mw,
        announced_capex_cr: capex_cr,
        subsidy_duration_yrs: sub_years,
        discount_rate_pct: params.discount_rate_pct || 8
      },
      spillover_multipliers: {
        construction_total_economic_output_cr: Math.round(construction_output_boost * 10) / 10,
        domestic_construction_share_cr: Math.round(domestic_spend_cr * 10) / 10,
        imported_machinery_leakage_cr: Math.round(imported_spend_cr * 10) / 10,
        annual_operational_regional_injection_cr: Math.round(local_om_spend * 1.38 * 10) / 10
      },
      state_fiscal_analysis: {
        lifecycle_15yr_npv_cr: Math.round(cum_npv * 10) / 10,
        cumulative_subsidies_disbursed_cr: Math.round(cum_sub * 10) / 10,
        cumulative_state_tax_revenues_cr: Math.round(cum_rev * 10) / 10,
        benefit_cost_ratio_bcr: Math.round(bcr * 100) / 100,
        fiscal_breakeven_year: breakeven !== null ? breakeven : 'Exceeds 15 Years (Net Subsidy Deficit)',
        incentive_rationality_verdict: bcr >= 1.5 ? 'Fiscally Sustainable & Economically Accretive' :
                                      (bcr >= 1.0 ? 'Marginal / High Subsidization Risk' : 'Deadweight Loss / Over-Subsidized Allocation')
      },
      cashflow_timeline: timeline
    };
  }
};

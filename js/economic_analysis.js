/**
 * Land Opportunity Cost & Government Subsidy / Taxpayer ROI Controller
 * Designed for crystal-clear interpretation by citizens, policymakers, and economists
 */

window.EconomicController = {
  async init() {
    this.populateProjectDropdowns();
    this.setupListeners();
    await this.runOpportunityCost();
    await this.runMacroSimulation();
  },

  populateProjectDropdowns() {
    const oppSelect = document.getElementById('opp-project-preset-select');
    const macroSelect = document.getElementById('macro-project-preset-select');

    const optionsHtml = AppState.facilities.map(f => `
      <option value="${f.id}">${f.name} (${f.it_capacity_mw} MW | ${f.land_acres} Acres | ₹${f.announced_investment_inr_cr.toLocaleString()} Cr)</option>
    `).join('');

    if (oppSelect) {
      oppSelect.innerHTML = optionsHtml;
      oppSelect.addEventListener('change', (e) => {
        this.selectOpportunityPreset(e.target.value);
      });
    }

    if (macroSelect) {
      macroSelect.innerHTML = optionsHtml;
      macroSelect.addEventListener('change', (e) => {
        this.selectMacroPreset(e.target.value);
      });
    }
  },

  selectOpportunityPreset(facilityId) {
    const f = AppState.facilities.find(item => item.id === facilityId);
    if (!f) return;

    const oppSelect = document.getElementById('opp-project-preset-select');
    if (oppSelect) oppSelect.value = facilityId;

    // Map cluster to available baseline cluster key
    const validClusters = ['vizag', 'mumbai', 'chennai', 'hyderabad', 'noida'];
    const cId = validClusters.includes(f.cluster_id) ? f.cluster_id : 'vizag';

    document.getElementById('opp-cluster-select').value = cId;
    document.getElementById('opp-land-acres').value = f.land_acres;
    document.getElementById('opp-it-mw').value = f.it_capacity_mw;

    this.updateOppLabels();
    this.runOpportunityCost();
  },

  selectMacroPreset(facilityId) {
    const f = AppState.facilities.find(item => item.id === facilityId);
    if (!f) return;

    const macroSelect = document.getElementById('macro-project-preset-select');
    if (macroSelect) macroSelect.value = facilityId;

    document.getElementById('macro-it-mw').value = f.it_capacity_mw;
    document.getElementById('macro-capex').value = f.announced_investment_inr_cr;

    this.updateMacroLabels();
    this.runMacroSimulation();
  },

  setupListeners() {
    const oppIds = ['opp-cluster-select', 'opp-land-acres', 'opp-it-mw', 'opp-subsidy-power', 'opp-stamp-duty'];
    oppIds.forEach(id => {
      const el = document.getElementById(id);
      if (!el) return;
      const evt = el.tagName === 'SELECT' ? 'change' : 'input';
      el.addEventListener(evt, () => {
        this.updateOppLabels();
        this.runOpportunityCost();
      });
    });

    const macroIds = ['macro-it-mw', 'macro-capex', 'macro-subsidy-power', 'macro-subsidy-years', 'macro-discount-rate'];
    macroIds.forEach(id => {
      const el = document.getElementById(id);
      if (!el) return;
      const evt = el.tagName === 'SELECT' ? 'change' : 'input';
      el.addEventListener(evt, () => {
        this.updateMacroLabels();
        this.runMacroSimulation();
      });
    });
  },

  updateOppLabels() {
    const land = document.getElementById('opp-land-acres')?.value;
    const mw = document.getElementById('opp-it-mw')?.value;
    const pSub = document.getElementById('opp-subsidy-power')?.value;
    const sSub = document.getElementById('opp-stamp-duty')?.value;

    if (document.getElementById('opp-land-val')) document.getElementById('opp-land-val').innerText = `${land} Acres`;
    if (document.getElementById('opp-mw-val')) document.getElementById('opp-mw-val').innerText = `${mw} MW`;
    if (document.getElementById('opp-power-val')) document.getElementById('opp-power-val').innerText = `${pSub}% Waiver`;
    if (document.getElementById('opp-stamp-val')) document.getElementById('opp-stamp-val').innerText = `${sSub}% Rebate`;
  },

  updateMacroLabels() {
    const mw = document.getElementById('macro-it-mw')?.value;
    const capex = document.getElementById('macro-capex')?.value;
    const pSub = document.getElementById('macro-subsidy-power')?.value;
    const yrs = document.getElementById('macro-subsidy-years')?.value;
    const disc = document.getElementById('macro-discount-rate')?.value;

    if (document.getElementById('macro-mw-val')) document.getElementById('macro-mw-val').innerText = `${mw} MW`;
    if (document.getElementById('macro-capex-val')) document.getElementById('macro-capex-val').innerText = `₹${Number(capex).toLocaleString()} Cr`;
    if (document.getElementById('macro-power-val')) document.getElementById('macro-power-val').innerText = `${pSub}%`;
    if (document.getElementById('macro-years-val')) document.getElementById('macro-years-val').innerText = `${yrs} Years`;
    if (document.getElementById('macro-discount-val')) document.getElementById('macro-discount-val').innerText = `${disc}%`;
  },

  async runOpportunityCost() {
    const clusterId = document.getElementById('opp-cluster-select')?.value || 'vizag';
    const land = parseFloat(document.getElementById('opp-land-acres')?.value || 130);
    const mw = parseFloat(document.getElementById('opp-it-mw')?.value || 200);
    const pSub = parseFloat(document.getElementById('opp-subsidy-power')?.value || 100);
    const sSub = parseFloat(document.getElementById('opp-stamp-duty')?.value || 100);

    let d = null;
    const payload = {
      cluster_id: clusterId,
      land_acres: land,
      it_capacity_mw: mw,
      subsidy_power_waive_pct: pSub,
      stamp_duty_exemption_pct: sSub
    };

    try {
      const res = await fetch('/api/optimize', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      if (res.ok) d = await res.json();
    } catch (e) {
      console.log('Using client opportunity optimizer fallback:', e);
    }

    if (!d && window.ClientEngine) {
      d = window.ClientEngine.optimize(payload);
    }

    if (d) {
      this.renderOpportunityCost(d);
    }
  },

  renderOpportunityCost(d) {
    document.getElementById('opp-takeaway-banner').innerText = d.key_economic_takeaway;

    const costPerJobLakhs = (d.fiscal_incentives_analysis.cost_to_exchequer_per_permanent_job_cr * 100).toFixed(1);
    document.getElementById('res-opp-cost-per-job').innerText = `₹${costPerJobLakhs} Lakhs/job`;
    document.getElementById('res-opp-total-subsidies').innerText = `₹${d.fiscal_incentives_analysis.cumulative_5yr_subsidy_cr.toLocaleString()} Cr`;
    document.getElementById('res-opp-strain').innerText = `${d.resource_strain_indices.composite_strain_index} / 100`;
    document.getElementById('res-opp-water-strain').innerText = `${d.resource_strain_indices.water_stress_score} / 100`;

    // Render Intuitive Side-by-Side Visual Bars
    const maxJobs = Math.max(...d.options_comparison.map(o => o.total_jobs), 1);
    const maxPower = Math.max(...d.options_comparison.map(o => o.power_mw), 1);

    const visualContainer = document.getElementById('opp-visual-bars-container');
    if (visualContainer) {
      visualContainer.innerHTML = `
        <div style="border: 1px solid var(--border-light); padding: 1rem; background: var(--bg-page);">
          <strong style="font-family: var(--font-serif); font-size: 0.96rem; display: block; margin-bottom: 0.3rem;">
            1. Permanent Jobs Created on ${d.land_acres_analyzed} Acres
          </strong>
          <p style="font-size: 0.76rem; color: var(--ink-muted); margin-bottom: 0.75rem;">
            Notice how an IT Office Park or Factory creates 15x to 30x more permanent jobs on the exact same land parcel.
          </p>
          ${d.options_comparison.map(o => {
            const pct = Math.max(2, ((o.total_jobs / maxJobs) * 100)).toFixed(1);
            const color = o.type === 'dc' ? '#B45309' : '#166534';
            return `
              <div class="comp-bar-row">
                <div class="comp-bar-header">
                  <strong>${o.entity}</strong>
                  <span style="font-family: var(--font-mono); font-weight: 700; color: ${color};">${o.total_jobs.toLocaleString()} Jobs (${o.jobs_per_acre}/acre)</span>
                </div>
                <div class="comp-bar-track">
                  <div class="comp-bar-fill" style="width: ${pct}%; background: ${color};"></div>
                </div>
              </div>
            `;
          }).join('')}
        </div>

        <div style="border: 1px solid var(--border-light); padding: 1rem; background: var(--bg-page);">
          <strong style="font-family: var(--font-serif); font-size: 0.96rem; display: block; margin-bottom: 0.3rem;">
            2. Electricity Grid Demand on ${d.land_acres_analyzed} Acres
          </strong>
          <p style="font-size: 0.76rem; color: var(--ink-muted); margin-bottom: 0.75rem;">
            Notice how the Data Centre consumes massive grid electricity compared to high-employment alternatives.
          </p>
          ${d.options_comparison.map(o => {
            const pct = Math.max(2, ((o.power_mw / maxPower) * 100)).toFixed(1);
            const color = o.type === 'dc' ? '#991B1B' : '#0F3D68';
            return `
              <div class="comp-bar-row">
                <div class="comp-bar-header">
                  <strong>${o.entity}</strong>
                  <span style="font-family: var(--font-mono); font-weight: 700; color: ${color};">${o.power_mw} MW Power</span>
                </div>
                <div class="comp-bar-track">
                  <div class="comp-bar-fill" style="width: ${pct}%; background: ${color};"></div>
                </div>
              </div>
            `;
          }).join('')}
        </div>
      `;
    }

    // Populate Comparative Table
    const tbody = document.getElementById('opp-table-body');
    if (tbody) {
      tbody.innerHTML = d.options_comparison.map(o => {
        const isDc = o.type === 'dc';
        return `
          <tr class="${isDc ? 'active-row' : ''}">
            <td>
              <strong>${o.entity}</strong>
              <div style="font-size: 0.72rem; color: var(--ink-muted);">${o.economic_profile}</div>
            </td>
            <td style="font-family: var(--font-mono);">₹${o.capex_cr.toLocaleString()} Cr</td>
            <td style="font-family: var(--font-mono); font-weight: 700; color: ${isDc ? 'var(--accent-ochre)' : 'var(--accent-forest)'};">
              ${o.total_jobs.toLocaleString()} Jobs
            </td>
            <td style="font-family: var(--font-mono);">${o.jobs_per_acre} jobs/acre</td>
            <td style="font-family: var(--font-mono);">₹${o.annual_payroll_cr.toLocaleString()} Cr/yr</td>
            <td style="font-family: var(--font-mono);">${o.power_mw} MW</td>
            <td style="font-family: var(--font-mono);">${o.water_kl_day.toLocaleString()} kL/day</td>
          </tr>
        `;
      }).join('');
    }
  },

  async runMacroSimulation() {
    const mw = parseFloat(document.getElementById('macro-it-mw')?.value || 200);
    const capex = parseFloat(document.getElementById('macro-capex')?.value || 14634);
    const pSub = parseFloat(document.getElementById('macro-subsidy-power')?.value || 100);
    const yrs = parseInt(document.getElementById('macro-subsidy-years')?.value || 5);
    const disc = parseFloat(document.getElementById('macro-discount-rate')?.value || 8);

    let d = null;
    const payload = {
      it_capacity_mw: mw,
      announced_capex_cr: capex,
      subsidy_power_waive_pct: pSub,
      subsidy_duration_yrs: yrs,
      discount_rate_pct: disc
    };

    try {
      const res = await fetch('/api/simulate-macro', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      if (res.ok) d = await res.json();
    } catch (e) {
      console.log('Using client macro simulator fallback:', e);
    }

    if (!d && window.ClientEngine) {
      d = window.ClientEngine.simulateMacro(payload);
    }

    if (d) {
      this.renderMacroResults(d);
    }
  },

  renderMacroResults(d) {
    const f = d.state_fiscal_analysis;
    const m = d.spillover_multipliers;

    document.getElementById('res-macro-subsidies').innerText = `₹${f.cumulative_subsidies_disbursed_cr.toLocaleString()} Cr`;
    document.getElementById('res-macro-revenues').innerText = `₹${f.cumulative_state_tax_revenues_cr.toLocaleString()} Cr`;
    document.getElementById('res-macro-npv').innerText = `${f.lifecycle_15yr_npv_cr >= 0 ? '+' : ''}₹${f.lifecycle_15yr_npv_cr.toLocaleString()} Cr`;
    document.getElementById('res-macro-bcr').innerText = `${f.benefit_cost_ratio_bcr}x`;
    document.getElementById('res-macro-breakeven').innerText = typeof f.fiscal_breakeven_year === 'number'
      ? `Year ${f.fiscal_breakeven_year}`
      : 'Never (>15 Yrs)';

    // Plain-English Verdict Box
    const vHeading = document.getElementById('macro-verdict-heading');
    const vText = document.getElementById('macro-verdict-text');
    const vBox = document.getElementById('macro-verdict-box');

    if (vHeading && vText && vBox) {
      const isPositive = f.lifecycle_15yr_npv_cr >= 0;
      vBox.style.backgroundColor = isPositive ? 'var(--bg-tint-green)' : 'var(--bg-tint-red)';
      vBox.style.borderColor = isPositive ? 'var(--accent-forest)' : 'var(--accent-crimson)';

      vHeading.innerText = `Policy Verdict: ${f.incentive_rationality_verdict} (Benefit-Cost Ratio: ${f.benefit_cost_ratio_bcr}x)`;
      vText.innerHTML = isPositive
        ? `Over 15 years, the state government gives away <strong>₹${f.cumulative_subsidies_disbursed_cr.toLocaleString()} Crore</strong> in stamp duty and electricity tax waivers, but collects back <strong>₹${f.cumulative_state_tax_revenues_cr.toLocaleString()} Crore</strong> in construction GST and post-holiday electricity taxes. After accounting for inflation (${d.parameters.discount_rate_pct}% discount rate), taxpayers earn a net present profit of <strong>+₹${f.lifecycle_15yr_npv_cr.toLocaleString()} Crore</strong>, breaking even in <strong>Year ${f.fiscal_breakeven_year}</strong>.`
        : `Warning: Under a ${d.parameters.subsidy_duration_yrs}-year tax holiday at ${d.parameters.subsidy_power_waive_pct}% power waiver, the state gives away <strong>₹${f.cumulative_subsidies_disbursed_cr.toLocaleString()} Crore</strong> in public subsidies and fails to recover the cost within 15 years (Net Taxpayer Loss: <strong>₹${f.lifecycle_15yr_npv_cr.toLocaleString()} Crore</strong>). Reduce the subsidy duration to protect public finances.`;
    }

    // Leakage vs Local Capture Visual Bar
    const leakEl = document.getElementById('macro-leakage-bar-container');
    if (leakEl) {
      leakEl.innerHTML = `
        <div style="display: flex; width: 100%; height: 26px; border: 1px solid var(--border-strong); overflow: hidden; font-family: var(--font-mono); font-size: 0.74rem; font-weight: 700;">
          <div style="width: 32%; background: #166534; color: #fff; display: flex; align-items: center; justify-content: center;">
            32% Local Civil &amp; Electrical (₹${m.domestic_construction_share_cr.toLocaleString()} Cr)
          </div>
          <div style="width: 68%; background: #B45309; color: #fff; display: flex; align-items: center; justify-content: center;">
            68% Imported Servers, GPUs &amp; Chiller Equipment (₹${m.imported_machinery_leakage_cr.toLocaleString()} Cr Leaks Outside Region)
          </div>
        </div>
        <div style="display: flex; justify-content: space-between; font-size: 0.76rem; color: var(--ink-secondary); margin-top: 0.45rem;">
          <span><strong>Local Construction Multiplier Boost (2.15x):</strong> Generates ₹${m.construction_total_economic_output_cr.toLocaleString()} Cr in regional cement, steel, and labor activity.</span>
          <span><strong>Annual Local O&amp;M Spend:</strong> ₹${m.annual_operational_regional_injection_cr.toLocaleString()} Cr/yr</span>
        </div>
      `;
    }

    // 15-Year Cashflow Table
    const tbody = document.getElementById('macro-cashflow-body');
    if (tbody) {
      tbody.innerHTML = d.cashflow_timeline.map(r => {
        const isBuild = r.year <= 2;
        const isSubActive = r.year > 2 && r.state_subsidy_outflow_cr > 0;
        const phaseText = isBuild
          ? '<span class="tag tag-navy">Construction Phase</span>'
          : (isSubActive ? '<span class="tag tag-upcoming">Operational (Subsidy Holiday)</span>' : '<span class="tag tag-operational">Operational (Full Tax Paying)</span>');

        return `
          <tr>
            <td style="font-family: var(--font-mono); font-weight: 700;">Year ${r.year}</td>
            <td>${phaseText}</td>
            <td style="font-family: var(--font-mono); color: var(--accent-forest);">+₹${r.state_revenue_cr.toFixed(2)} Cr</td>
            <td style="font-family: var(--font-mono); color: var(--accent-crimson);">-₹${r.state_subsidy_outflow_cr.toFixed(2)} Cr</td>
            <td style="font-family: var(--font-mono); font-weight: 700; color: ${r.net_fiscal_flow_cr >= 0 ? 'var(--accent-forest)' : 'var(--accent-crimson)'};">
              ${r.net_fiscal_flow_cr >= 0 ? '+' : ''}₹${r.net_fiscal_flow_cr.toFixed(2)} Cr
            </td>
            <td style="font-family: var(--font-mono); font-weight: 700; color: ${r.cumulative_discounted_npv_cr >= 0 ? 'var(--brand-navy)' : 'var(--accent-ochre)'};">
              ${r.cumulative_discounted_npv_cr >= 0 ? '+' : ''}₹${r.cumulative_discounted_npv_cr.toFixed(2)} Cr
            </td>
          </tr>
        `;
      }).join('');
    }
  }
};

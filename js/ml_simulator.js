/**
 * ML Resource & CapEx Predictor Controller
 * Supports 1-Click Auto-Computation for Upcoming Proposals & Operational Facilities
 */

window.MLController = {
  selectedFacilityId: 'vizag-adani-connex',

  async init() {
    this.populateProjectPresets();
    this.setupManualListeners();
    // Default select AdaniConneX + Google Vizag 200MW proposal
    this.selectProjectPreset('vizag-adani-connex');
  },

  populateProjectPresets() {
    const selectEl = document.getElementById('ml-project-preset-select');
    const quickBtnsEl = document.getElementById('ml-quick-preset-btns');
    if (!selectEl) return;

    const upcoming = AppState.facilities.filter(f => f.category_type === 'upcoming');
    const operational = AppState.facilities.filter(f => f.category_type === 'operational');

    let html = `
      <optgroup label="UPCOMING PROJECT PROPOSALS (Public Filings Available)">
        ${upcoming.map(f => `
          <option value="${f.id}">[UPCOMING] ${f.name} — ${f.it_capacity_mw} MW | ${f.land_acres} Acres | ₹${f.announced_investment_inr_cr.toLocaleString()} Cr</option>
        `).join('')}
      </optgroup>
      <optgroup label="OPERATIONAL DATA CENTRES (Existing Verified Baselines)">
        ${operational.map(f => `
          <option value="${f.id}">[OPERATIONAL] ${f.name} — ${f.it_capacity_mw} MW | ${f.land_acres} Acres | ₹${f.announced_investment_inr_cr.toLocaleString()} Cr</option>
        `).join('')}
      </optgroup>
    `;
    selectEl.innerHTML = html;

    selectEl.addEventListener('change', (e) => {
      this.selectProjectPreset(e.target.value);
    });

    if (quickBtnsEl) {
      quickBtnsEl.innerHTML = AppState.facilities.map(f => {
        const shortTag = f.category_type === 'upcoming' ? 'Proposal' : 'Live';
        const shortName = f.name.split(' (')[0].replace('Hyperscale', '').replace('Data Center Park', '').replace('Facility', '').trim();
        return `
          <button class="preset-pill-btn" data-preset-id="${f.id}" onclick="window.MLController.selectProjectPreset('${f.id}')">
            ${shortName} (${f.it_capacity_mw}MW &bull; ${shortTag})
          </button>
        `;
      }).join('');
    }
  },

  selectProjectPreset(facilityId) {
    const f = AppState.facilities.find(item => item.id === facilityId);
    if (!f) return;

    this.selectedFacilityId = facilityId;

    // Sync dropdown and quick buttons
    const selectEl = document.getElementById('ml-project-preset-select');
    if (selectEl) selectEl.value = facilityId;

    document.querySelectorAll('#ml-quick-preset-btns .preset-pill-btn').forEach(btn => {
      btn.classList.toggle('active', btn.getAttribute('data-preset-id') === facilityId);
    });

    // Populate Engineering Controls
    document.getElementById('ml-it-mw').value = f.it_capacity_mw;
    document.getElementById('ml-tier-select').value = f.tier || 'Tier III';
    document.getElementById('ml-cooling-select').value = f.cooling_code || 'air_cooled';
    document.getElementById('ml-climate-select').value = f.climate_code || 'coastal_humid';
    document.getElementById('ml-green-power').value = f.green_power_pct || 50;
    document.getElementById('ml-land-acres').value = f.land_acres || 20;

    this.updateControlLabels();
    this.renderSelectedProjectBanner(f);
    this.runPrediction();
  },

  renderSelectedProjectBanner(f) {
    const metaBox = document.getElementById('ml-selected-project-meta');
    if (!metaBox) return;

    const isOp = f.category_type === 'operational';
    metaBox.innerHTML = `
      <div>
        <span class="tag ${isOp ? 'tag-operational' : 'tag-upcoming'}">${f.status}</span>
        <strong style="margin-left: 8px; color: var(--ink-primary); font-size: 0.92rem;">${f.name}</strong>
        <span style="color: var(--ink-muted); margin-left: 6px;">(${f.location})</span>
        <div style="margin-top: 4px; color: var(--ink-secondary); font-size: 0.79rem;">
          <strong>Public Filing Specs:</strong> Announced CapEx: ₹${f.announced_investment_inr_cr.toLocaleString()} Cr &nbsp;|&nbsp;
          Cooling: ${f.cooling_type} &nbsp;|&nbsp;
          Grid: ${f.substation_kv} &nbsp;|&nbsp;
          Clearance: ${f.eia_clearance_status}
        </div>
      </div>
      <div style="display: flex; gap: 0.5rem; align-items: center;">
        <a href="${f.source_url}" target="_blank" rel="noopener noreferrer" class="source-link-btn">
          Verify Official Project Source (${f.source_label}) ↗
        </a>
      </div>
    `;
  },

  setupManualListeners() {
    const ids = [
      'ml-it-mw', 'ml-tier-select', 'ml-cooling-select',
      'ml-climate-select', 'ml-green-power', 'ml-land-acres'
    ];

    ids.forEach(id => {
      const el = document.getElementById(id);
      if (!el) return;
      const evt = el.tagName === 'SELECT' ? 'change' : 'input';
      el.addEventListener(evt, () => {
        this.updateControlLabels();
        this.runPrediction();
      });
    });
  },

  updateControlLabels() {
    const mw = document.getElementById('ml-it-mw')?.value;
    const green = document.getElementById('ml-green-power')?.value;
    const land = document.getElementById('ml-land-acres')?.value;

    if (document.getElementById('ml-it-mw-val')) document.getElementById('ml-it-mw-val').innerText = `${mw} MW`;
    if (document.getElementById('ml-green-power-val')) document.getElementById('ml-green-power-val').innerText = `${green}%`;
    if (document.getElementById('ml-land-acres-val')) document.getElementById('ml-land-acres-val').innerText = `${land} Acres`;
  },

  async runPrediction() {
    const itMw = parseFloat(document.getElementById('ml-it-mw')?.value || 100);
    const tier = document.getElementById('ml-tier-select')?.value || 'Tier III';
    const cooling = document.getElementById('ml-cooling-select')?.value || 'air_cooled';
    const climate = document.getElementById('ml-climate-select')?.value || 'coastal_humid';
    const green = parseFloat(document.getElementById('ml-green-power')?.value || 50);
    const land = parseFloat(document.getElementById('ml-land-acres')?.value || 50);

    let d = null;
    const payload = {
      it_capacity_mw: itMw,
      tier: tier,
      cooling_type: cooling,
      climate_zone: climate,
      green_power_pct: green,
      land_acres: land
    };

    try {
      const res = await fetch('/api/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      if (res.ok) d = await res.json();
    } catch (err) {
      console.log('Using client ML engine fallback:', err);
    }

    if (!d && window.ClientEngine) {
      d = window.ClientEngine.predict(payload);
    }

    if (d) {
      this.renderPredictionOutput(d);
    }
  },

  renderPredictionOutput(d) {
    const annualGwh = (d.power_metrics.annual_energy_mwh / 1000).toFixed(1);
    // Average Indian household uses ~1,800 kWh (1.8 MWh) per year
    const equivHomesPowered = Math.round(d.power_metrics.annual_energy_mwh / 1.8);

    document.getElementById('res-annual-energy').innerText = `${Number(annualGwh).toLocaleString()} GWh/yr`;
    document.getElementById('res-homes-powered').innerText = `Powers ~${equivHomesPowered.toLocaleString()} Indian homes/yr`;

    document.getElementById('res-facility-peak').innerText = `${d.power_metrics.facility_peak_mw} MW`;
    document.getElementById('res-substation-mva').innerHTML = `Substation: ${d.power_metrics.substation_mva_required} MVA (PUE: <strong>${d.power_metrics.predicted_pue.toFixed(2)}</strong>)`;

    document.getElementById('res-daily-water').innerText = `${d.water_metrics.daily_water_kl.toLocaleString()} kL/day`;
    document.getElementById('res-annual-water').innerHTML = `${d.water_metrics.annual_water_million_litres.toLocaleString()} Million L/yr (<strong>${d.water_metrics.equivalent_households_water.toLocaleString()}</strong> families)`;

    document.getElementById('res-permanent-jobs').innerText = `${d.employment_metrics.total_permanent_jobs.toLocaleString()} Jobs`;
    document.getElementById('res-jobs-per-mw').innerHTML = `${d.employment_metrics.jobs_per_mw} Jobs/MW (<strong>${d.employment_metrics.peak_construction_jobs.toLocaleString()}</strong> temp build jobs)`;

    document.getElementById('res-infra-capex').innerText = `₹${d.capex_breakdown_inr_cr.total_facility_infrastructure.toLocaleString()} Cr`;
    document.getElementById('res-annual-opex').innerText = `₹${d.opex_breakdown_annual_inr_cr.total_annual_opex.toLocaleString()} Cr/yr`;

    // CapEx Bars
    const c = d.capex_breakdown_inr_cr;
    const capexEl = document.getElementById('ml-capex-breakdown');
    if (capexEl) {
      capexEl.innerHTML = `
        ${renderEditorialBar('Electrical (HT Substation, UPS, DG Sets)', c.electrical_infrastructure, c.total_facility_infrastructure, '#0F3D68')}
        ${renderEditorialBar('Civil & Core Building Shell', c.civil_and_structural, c.total_facility_infrastructure, '#3F3F3C')}
        ${renderEditorialBar('Mechanical & Thermal Cooling Plant', c.mechanical_cooling, c.total_facility_infrastructure, '#166534')}
        ${renderEditorialBar('Security, BMS & Statutory Permits', +(c.security_and_monitoring + c.contingency_and_permits).toFixed(1), c.total_facility_infrastructure, '#B45309')}
        <div style="margin-top: 0.65rem; padding-top: 0.65rem; border-top: 1px dashed var(--border-medium); font-size: 0.76rem; color: var(--ink-secondary);">
          <strong>+ Imported IT Servers &amp; AI GPUs (Lifecycle):</strong> ₹${c.it_hardware_estimate.toLocaleString()} Cr<br/>
          <strong>Total Gross Capital Outlay:</strong> ₹${c.gross_lifecycle_investment.toLocaleString()} Cr
        </div>
      `;
    }

    // OpEx Bars
    const o = d.opex_breakdown_annual_inr_cr;
    const opexEl = document.getElementById('ml-opex-breakdown');
    if (opexEl) {
      opexEl.innerHTML = `
        ${renderEditorialBar('Annual Electricity Grid Bill (@ ₹7.2/kWh)', o.energy_power, o.total_annual_opex, '#B45309')}
        ${renderEditorialBar('Facility Staffing, Maintenance & Security', o.operations_and_maintenance, o.total_annual_opex, '#0F3D68')}
        ${renderEditorialBar('Industrial Water Utility Bill', o.water_utility, o.total_annual_opex, '#166534')}
        <div style="margin-top: 0.65rem; padding-top: 0.65rem; border-top: 1px dashed var(--border-medium); font-size: 0.76rem; color: var(--ink-secondary);">
          <strong>Annual CO₂ Emissions:</strong> ${d.sustainability_metrics.annual_carbon_tco2e.toLocaleString()} tCO₂e/yr<br/>
          <strong>Clean Energy Abatement:</strong> ${d.sustainability_metrics.carbon_abatement_potential_tco2e.toLocaleString()} tCO₂e/yr avoided
        </div>
      `;
    }

    const oppBtn = document.getElementById('ml-transfer-opp-btn');
    if (oppBtn) {
      oppBtn.onclick = () => {
        window.jumpToProjectOpportunityCost(this.selectedFacilityId);
      };
    }
  }
};

function renderEditorialBar(label, val, total, color) {
  const pct = Math.min(100, Math.max(1, ((val / total) * 100))).toFixed(1);
  return `
    <div class="comp-bar-row">
      <div class="comp-bar-header">
        <span>${label}</span>
        <span style="font-family: var(--font-mono); font-weight: 700;">₹${val.toLocaleString()} Cr (${pct}%)</span>
      </div>
      <div class="comp-bar-track">
        <div class="comp-bar-fill" style="width: ${pct}%; background-color: ${color};"></div>
      </div>
    </div>
  `;
}

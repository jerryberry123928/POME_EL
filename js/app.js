/**
 * Main Application State & Coordinator
 * India Data Centre Economic & Resource Observatory
 */

const AppState = {
  currentView: 'atlas',
  clusters: [],
  facilities: [],
  news: [],
  baselines: {},
  selectedClusterId: 'vizag' // Default to Visakhapatnam spotlight on load
};

document.addEventListener('DOMContentLoaded', async () => {
  initNavigationTabs();
  await loadSummaryStats();
  await loadCoreDatasets();

  renderClusterSelectorBar();

  if (window.MapController) window.MapController.init();
  if (window.NewsController) await window.NewsController.init();
  if (window.MLController) await window.MLController.init();
  if (window.EconomicController) await window.EconomicController.init();

  // Select Visakhapatnam by default so user immediately sees Vizag operational count, projects, and news
  selectClusterGlobal('vizag');
});

function initNavigationTabs() {
  const tabs = document.querySelectorAll('.nav-tab');
  tabs.forEach(tab => {
    tab.addEventListener('click', () => {
      const targetView = tab.getAttribute('data-view');
      switchView(targetView);
    });
  });
}

function switchView(viewId) {
  AppState.currentView = viewId;

  document.querySelectorAll('.nav-tab').forEach(tab => {
    tab.classList.toggle('active', tab.getAttribute('data-view') === viewId);
  });

  document.querySelectorAll('.view-section').forEach(sec => {
    sec.classList.toggle('active', sec.id === `view-${viewId}`);
  });

  if (viewId === 'atlas' && window.MapController && window.MapController.map) {
    setTimeout(() => window.MapController.map.invalidateSize(), 120);
  }
}

async function loadSummaryStats() {
  try {
    const res = await fetch('/api/summary-stats');
    if (!res.ok) return;
    const s = await res.json();

    document.getElementById('stat-op-dcs').innerText = `${s.total_operational_dcs} Facilities`;
    document.getElementById('stat-op-mw').innerText = `${s.operational_capacity_mw.toLocaleString()} MW Active Load`;
    document.getElementById('stat-up-dcs').innerText = `${s.total_upcoming_dcs} Projects`;
    document.getElementById('stat-up-mw').innerText = `${s.pipeline_capacity_mw.toLocaleString()} MW Pipeline`;
    document.getElementById('stat-tot-mw').innerText = `${s.total_national_capacity_mw.toLocaleString()} MW`;
    document.getElementById('stat-tot-capex').innerText = `₹${s.total_tracked_investment_cr.toLocaleString()} Cr`;
  } catch (e) {
    console.error('Summary stats load error:', e);
  }
}

async function loadCoreDatasets() {
  // 1. Immediately hydrate from embedded data bundle so the page NEVER renders blank
  if (window.EMBEDDED_DATA) {
    AppState.clusters = window.EMBEDDED_DATA.clusters || [];
    AppState.facilities = window.EMBEDDED_DATA.facilities || [];
    AppState.news = window.EMBEDDED_DATA.news || [];
    AppState.baselines = window.EMBEDDED_DATA.baselines || {};
    updateMastheadStats();
  }

  // 2. Try fetching dynamic API in background
  try {
    const [cRes, fRes, bRes] = await Promise.all([
      fetch('/api/clusters'),
      fetch('/api/facilities'),
      fetch('/api/baselines')
    ]);
    if (cRes.ok && fRes.ok && bRes.ok) {
      AppState.clusters = await cRes.json();
      AppState.facilities = await fRes.json();
      AppState.baselines = await bRes.json();
      updateMastheadStats();
    }
  } catch (e) {
    console.log('Using resilient embedded data bundle:', e);
  }
}

function updateMastheadStats() {
  const totOpDcs = AppState.clusters.reduce((a, c) => a + (c.operational_dc_count || 0), 0);
  const totUpDcs = AppState.clusters.reduce((a, c) => a + (c.upcoming_dc_count || 0), 0);
  const totOpMw = AppState.clusters.reduce((a, c) => a + (c.operational_mw || 0), 0);
  const totPipeMw = AppState.clusters.reduce((a, c) => a + (c.pipeline_mw || 0), 0);
  const totCapMw = AppState.clusters.reduce((a, c) => a + (c.total_capacity_mw || 0), 0);
  const totCapex = AppState.facilities.reduce((a, f) => a + (f.announced_investment_inr_cr || 0), 0);

  if (document.getElementById('stat-op-dcs')) document.getElementById('stat-op-dcs').innerText = `${totOpDcs} Facilities`;
  if (document.getElementById('stat-op-mw')) document.getElementById('stat-op-mw').innerText = `${totOpMw.toLocaleString()} MW Active Load`;
  if (document.getElementById('stat-up-dcs')) document.getElementById('stat-up-dcs').innerText = `${totUpDcs} Projects`;
  if (document.getElementById('stat-up-mw')) document.getElementById('stat-up-mw').innerText = `${totPipeMw.toLocaleString()} MW Pipeline`;
  if (document.getElementById('stat-tot-mw')) document.getElementById('stat-tot-mw').innerText = `${totCapMw.toLocaleString()} MW`;
  if (document.getElementById('stat-tot-capex')) document.getElementById('stat-tot-capex').innerText = `₹${totCapex.toLocaleString()} Cr`;
}

function renderClusterSelectorBar() {
  const container = document.getElementById('cluster-chip-container');
  if (!container) return;

  const totalOpDcs = AppState.clusters.reduce((acc, c) => acc + (c.operational_dc_count || 0), 0);
  const totalUpDcs = AppState.clusters.reduce((acc, c) => acc + (c.upcoming_dc_count || 0), 0);

  let html = `
    <button class="cluster-chip ${AppState.selectedClusterId === 'all' ? 'active' : ''}" 
            onclick="window.selectClusterGlobal('all')">
      All India <span class="chip-count">[${totalOpDcs} Live / ${totalUpDcs} Upcoming]</span>
    </button>
  `;

  AppState.clusters.forEach(c => {
    const shortName = c.name.split(' (')[0].split(' Mega')[0].split(' Subsea')[0].split(' Hyperscale')[0].split(' Cloud')[0].split(' Disaster')[0].split(' Eastern')[0];
    html += `
      <button class="cluster-chip ${AppState.selectedClusterId === c.id ? 'active' : ''}" 
              onclick="window.selectClusterGlobal('${c.id}')">
        ${shortName} <span class="chip-count">[${c.operational_dc_count} Live / ${c.upcoming_dc_count} Up]</span>
      </button>
    `;
  });

  container.innerHTML = html;
}

window.selectClusterGlobal = function(clusterId) {
  AppState.selectedClusterId = clusterId;
  renderClusterSelectorBar();

  // 1. Update Cluster Dossier Box
  renderClusterDossier(clusterId);

  // 2. Update Facilities Table for Cluster
  renderFacilitiesTable(clusterId);

  // 3. Update Integrated News Feed for Cluster
  if (window.NewsController) {
    window.NewsController.filterByCluster(clusterId);
  }

  // 4. Pan Map if specific cluster selected
  if (window.MapController && window.MapController.map) {
    if (clusterId === 'all') {
      window.MapController.map.flyTo([20.2, 79.0], 5, { duration: 0.8 });
    } else {
      const c = AppState.clusters.find(item => item.id === clusterId);
      if (c) {
        window.MapController.map.flyTo([c.lat, c.lng], 9, { duration: 0.8 });
      }
    }
  }
};

function renderClusterDossier(clusterId) {
  const box = document.getElementById('cluster-dossier-box');
  if (!box) return;

  if (clusterId === 'all') {
    const totOpDcs = AppState.clusters.reduce((a, c) => a + c.operational_dc_count, 0);
    const totUpDcs = AppState.clusters.reduce((a, c) => a + c.upcoming_dc_count, 0);
    const totOpMw = AppState.clusters.reduce((a, c) => a + c.operational_mw, 0);
    const totPipeMw = AppState.clusters.reduce((a, c) => a + c.pipeline_mw, 0);

    box.innerHTML = `
      <div class="sheet-header">
        <div>
          <span class="tag tag-navy">National Overview &bull; 8 Hubs</span>
          <div class="sheet-title" style="margin-top: 4px; font-size: 1.2rem;">All-India Data Centre Infrastructure Census</div>
        </div>
      </div>
      <div class="dossier-body">
        <p style="font-size: 0.85rem; color: var(--ink-secondary);">
          India currently operates <strong>${totOpDcs} commercial colocation and hyperscale data centres</strong> (${totOpMw.toLocaleString()} MW active IT capacity), with <strong>${totUpDcs} major projects under construction or land allotment</strong> adding ${totPipeMw.toLocaleString()} MW of pipeline capacity across coastal subsea gateways and inland cloud regions.
        </p>

        <div class="kpi-row-4">
          <div class="kpi-cell">
            <div class="kpi-cell-label">Operational DCs</div>
            <div class="kpi-cell-val" style="color: var(--accent-forest);">${totOpDcs}</div>
            <div class="kpi-cell-note">${totOpMw.toLocaleString()} MW Active</div>
          </div>
          <div class="kpi-cell">
            <div class="kpi-cell-label">Upcoming Projects</div>
            <div class="kpi-cell-val" style="color: var(--accent-ochre);">${totUpDcs}</div>
            <div class="kpi-cell-note">${totPipeMw.toLocaleString()} MW Pipeline</div>
          </div>
          <div class="kpi-cell">
            <div class="kpi-cell-label">Total Capacity</div>
            <div class="kpi-cell-val">${(totOpMw + totPipeMw).toLocaleString()} MW</div>
            <div class="kpi-cell-note">Operational + Planned</div>
          </div>
          <div class="kpi-cell">
            <div class="kpi-cell-label">Subsea Gateways</div>
            <div class="kpi-cell-val">4 Cities</div>
            <div class="kpi-cell-note">Mumbai, Chennai, Vizag, Kol</div>
          </div>
        </div>

        <div class="source-strip">
          <span style="font-size: 0.72rem; font-weight: 700; text-transform: uppercase; color: var(--ink-muted);">Official Government Portals:</span>
          <a href="https://parivesh.nic.in/" target="_blank" rel="noopener" class="source-link-btn">MoEFCC Parivesh Clearances ↗</a>
          <a href="https://cea.nic.in/" target="_blank" rel="noopener" class="source-link-btn">CEA Power Grid Reports ↗</a>
          <a href="https://cgwb.gov.in/" target="_blank" rel="noopener" class="source-link-btn">CGWB Groundwater Data ↗</a>
          <a href="https://www.meity.gov.in/" target="_blank" rel="noopener" class="source-link-btn">MeitY National Policy ↗</a>
        </div>
      </div>
    `;
    return;
  }

  const c = AppState.clusters.find(item => item.id === clusterId);
  if (!c) return;

  box.innerHTML = `
    <div class="sheet-header">
      <div>
        <div style="display: flex; gap: 6px; align-items: center;">
          <span class="tag tag-navy">${c.state}</span>
          ${c.cable_landing ? '<span class="tag tag-operational">Subsea Cable Landing Gateway</span>' : '<span class="tag">Inland Cloud Corridor</span>'}
        </div>
        <div class="sheet-title" style="margin-top: 4px; font-size: 1.22rem;">${c.name}</div>
      </div>
      <button class="btn-outline" onclick="window.jumpToClusterOpportunityCost('${c.id}')">
        Compare Land Opportunity Cost &rarr;
      </button>
    </div>
    <div class="dossier-body">
      <p style="font-size: 0.85rem; color: var(--ink-secondary);">${c.highlights}</p>

      <div class="kpi-row-4">
        <div class="kpi-cell">
          <div class="kpi-cell-label">Operational DCs</div>
          <div class="kpi-cell-val" style="color: var(--accent-forest);">${c.operational_dc_count} DCs</div>
          <div class="kpi-cell-note">${c.operational_mw} MW Live Load</div>
        </div>
        <div class="kpi-cell">
          <div class="kpi-cell-label">Upcoming / Planned</div>
          <div class="kpi-cell-val" style="color: var(--accent-ochre);">${c.upcoming_dc_count} DCs</div>
          <div class="kpi-cell-note">${c.pipeline_mw} MW Pipeline</div>
        </div>
        <div class="kpi-cell">
          <div class="kpi-cell-label">Total Cluster Load</div>
          <div class="kpi-cell-val">${c.total_capacity_mw} MW</div>
          <div class="kpi-cell-note">Combined IT Capacity</div>
        </div>
        <div class="kpi-cell">
          <div class="kpi-cell-label">Primary Industrial Zones</div>
          <div class="kpi-cell-val" style="font-size: 0.78rem; font-family: var(--font-sans); line-height: 1.25;">${c.primary_zones.join(', ')}</div>
        </div>
      </div>

      <div style="background: var(--bg-page); border: 1px solid var(--border-light); padding: 0.75rem 0.9rem; font-size: 0.8rem; display: grid; grid-template-columns: 1fr 1fr; gap: 0.5rem;">
        <div><strong>Water &amp; Ecological Status:</strong><br/><span style="color: var(--ink-secondary);">${c.cooling_water_risk}</span></div>
        <div><strong>Power Transmission Grid:</strong><br/><span style="color: var(--ink-secondary);">${c.power_grid_status}</span></div>
      </div>

      <div class="source-strip">
        <span style="font-size: 0.72rem; font-weight: 700; text-transform: uppercase; color: var(--ink-muted);">Verified Government Sources for ${c.state}:</span>
        ${(c.verified_sources || []).map(src => `
          <a href="${src.url}" target="_blank" rel="noopener noreferrer" class="source-link-btn">${src.label} ↗</a>
        `).join('')}
      </div>
    </div>
  `;
}

function renderFacilitiesTable(clusterId) {
  const tbody = document.getElementById('atlas-facilities-tbody');
  const titleEl = document.getElementById('facilities-table-title');
  if (!tbody) return;

  const list = clusterId === 'all'
    ? AppState.facilities
    : AppState.facilities.filter(f => f.cluster_id === clusterId);

  if (titleEl) {
    const clusterObj = AppState.clusters.find(c => c.id === clusterId);
    titleEl.innerText = clusterObj
      ? `Facilities & Proposals in ${clusterObj.name} (${list.length} Tracked)`
      : `All Tracked Flagship Facilities & Proposals Across India (${list.length})`;
  }

  tbody.innerHTML = list.map(f => {
    const isOp = f.category_type === 'operational';
    return `
      <tr>
        <td>
          <strong style="color: var(--ink-primary); font-size: 0.86rem;">${f.name}</strong>
          <div style="font-size: 0.74rem; color: var(--ink-muted);">${f.operator} &bull; ${f.location}</div>
        </td>
        <td>
          <span class="tag ${isOp ? 'tag-operational' : 'tag-upcoming'}">${f.status}</span>
          <div style="font-family: var(--font-mono); font-size: 0.7rem; color: var(--ink-muted); margin-top: 3px;">${f.tier}</div>
        </td>
        <td style="font-family: var(--font-mono);">
          <strong>${f.it_capacity_mw} MW</strong><br/>
          <span style="font-size: 0.74rem; color: var(--ink-muted);">${f.land_acres} Acres</span>
        </td>
        <td>
          <strong style="font-family: var(--font-mono);">₹${f.announced_investment_inr_cr.toLocaleString()} Cr</strong>
          <div style="font-size: 0.73rem; color: var(--ink-muted);">${f.cooling_type}</div>
        </td>
        <td>
          <div style="display: flex; flex-direction: column; gap: 5px; align-items: flex-start;">
            <button class="btn-action" style="padding: 0.3rem 0.6rem; font-size: 0.73rem;" 
                    onclick="window.loadProjectIntoML('${f.id}')">
              1-Click Resource Model &rarr;
            </button>
            <a href="${f.source_url}" target="_blank" rel="noopener noreferrer" style="font-family: var(--font-mono); font-size: 0.7rem;">
              Source: ${f.source_label} ↗
            </a>
          </div>
        </td>
      </tr>
    `;
  }).join('');
}

// Global 1-click helpers across tabs
window.loadProjectIntoML = function(facilityId) {
  switchView('ml');
  if (window.MLController) {
    window.MLController.selectProjectPreset(facilityId);
  }
};

window.jumpToClusterOpportunityCost = function(clusterId) {
  switchView('opportunity');
  if (window.EconomicController) {
    const firstFacility = AppState.facilities.find(f => f.cluster_id === clusterId);
    if (firstFacility) {
      window.EconomicController.selectOpportunityPreset(firstFacility.id);
    }
  }
};

window.jumpToProjectOpportunityCost = function(facilityId) {
  switchView('opportunity');
  if (window.EconomicController) {
    window.EconomicController.selectOpportunityPreset(facilityId);
  }
};

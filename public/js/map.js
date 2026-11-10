/**
 * Geospatial Map Controller (Zero API Key Required)
 * Uses Esri World Street Map, OpenStreetMap, and Built-In India Vector Outline
 */

window.MapController = {
  map: null,
  currentBaseLayer: null,
  baseLayers: {},
  clusterLayer: null,
  facilityLayer: null,

  init() {
    this.initLeaflet();
    this.drawIndiaReferenceOutline();
    this.renderMarkers();
    this.setupToolbarControls();
  },

  initLeaflet() {
    this.map = L.map('map-canvas', {
      center: [20.2, 79.0],
      zoom: 5,
      minZoom: 4,
      maxZoom: 16
    });

    // 1. Esri World Street Map (Public REST Server - Never requires API key)
    this.baseLayers.esri = L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x}',
      {
        attribution: 'Tiles &copy; Esri &mdash; National Geographic, Esri, DeLorme, NAVTEQ',
        maxZoom: 18
      }
    );

    // 2. Standard OpenStreetMap (Never requires API key)
    this.baseLayers.osm = L.tileLayer(
      'https://tile.openstreetmap.org/{z}/{x}/{y}.png',
      {
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
        maxZoom: 19
      }
    );

    // 3. Esri World Topographic Map (Never requires API key)
    this.baseLayers.topo = L.tileLayer(
      'https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}',
      {
        attribution: 'Tiles &copy; Esri &mdash; USGS, NOAA',
        maxZoom: 18
      }
    );

    // Add default Esri layer
    this.currentBaseLayer = this.baseLayers.esri.addTo(this.map);

    this.clusterLayer = L.layerGroup().addTo(this.map);
    this.facilityLayer = L.layerGroup().addTo(this.map);
  },

  drawIndiaReferenceOutline() {
    // Simplified mainland reference boundary so map remains clear even behind strict firewalls
    const indiaCoords = [
      [35.5, 74.0], [34.5, 78.0], [32.0, 78.5], [30.0, 81.0],
      [27.5, 88.5], [28.0, 97.0], [24.0, 94.5], [22.0, 92.5],
      [22.5, 89.0], [21.5, 87.5], [19.8, 85.8], [17.7, 83.3],
      [16.0, 81.2], [13.0, 80.3], [10.0, 79.8], [8.1, 77.5],
      [10.0, 76.2], [13.0, 74.8], [15.5, 73.8], [19.0, 72.8],
      [21.0, 72.6], [20.8, 70.4], [22.5, 69.0], [24.0, 68.8],
      [26.5, 70.0], [29.5, 73.0], [32.5, 74.8], [35.5, 74.0]
    ];

    L.polyline(indiaCoords, {
      color: '#0F3D68',
      weight: 1.5,
      opacity: 0.4,
      dashArray: '4,4'
    }).addTo(this.map);
  },

  renderMarkers() {
    this.clusterLayer.clearLayers();
    this.facilityLayer.clearLayers();

    // 1. Render Regional Cluster Hubs
    AppState.clusters.forEach(c => {
      const radius = Math.max(14, Math.sqrt(c.total_capacity_mw) * 1.15);

      const circle = L.circleMarker([c.lat, c.lng], {
        radius: radius,
        fillColor: '#0F3D68',
        color: '#141413',
        weight: 2,
        opacity: 0.95,
        fillOpacity: 0.28
      });

      circle.bindTooltip(`
        <div style="font-family: var(--font-sans); padding: 4px 6px;">
          <strong style="font-size: 13px; color: #141413;">${c.name}</strong><br/>
          <span style="color: #166534; font-weight: 700;">${c.operational_dc_count} Operational DCs (${c.operational_mw} MW)</span><br/>
          <span style="color: #B45309; font-weight: 600;">${c.upcoming_dc_count} Upcoming Projects (${c.pipeline_mw} MW)</span><br/>
          <em style="font-size: 11px; color: #4B5563;">Click to view cluster news &amp; verified links</em>
        </div>
      `, { direction: 'top' });

      circle.on('click', () => {
        window.selectClusterGlobal(c.id);
      });

      this.clusterLayer.addLayer(circle);
    });

    // 2. Render Individual Hyperscale Campuses
    AppState.facilities.forEach(f => {
      const isOp = f.category_type === 'operational';
      const fill = isOp ? '#166534' : '#B45309';

      const marker = L.circleMarker([f.lat, f.lng], {
        radius: 6.5,
        fillColor: fill,
        color: '#FFFFFF',
        weight: 1.5,
        opacity: 1,
        fillOpacity: 0.95
      });

      marker.bindPopup(`
        <div style="font-family: var(--font-sans); min-width: 240px; line-height: 1.4;">
          <div style="font-size: 11px; font-weight: 700; text-transform: uppercase; color: ${fill};">
            ${f.status} &bull; ${f.tier}
          </div>
          <div style="font-size: 14px; font-weight: 700; color: #141413; margin: 3px 0;">
            ${f.name}
          </div>
          <div style="font-size: 12px; color: #3F3F3C; margin-bottom: 6px;">
            <strong>Operator:</strong> ${f.operator}<br/>
            <strong>IT Capacity:</strong> ${f.it_capacity_mw} MW &nbsp;|&nbsp; <strong>Land:</strong> ${f.land_acres} Acres<br/>
            <strong>Investment:</strong> ₹${f.announced_investment_inr_cr.toLocaleString()} Cr<br/>
            <strong>Cooling:</strong> ${f.cooling_type}
          </div>
          <div style="display: flex; gap: 6px; flex-wrap: wrap; margin-top: 8px;">
            <button onclick="window.loadProjectIntoML('${f.id}')" 
                    style="background: #0F3D68; color: #fff; border: none; padding: 5px 8px; font-size: 11px; font-weight: 600; cursor: pointer;">
              1-Click ML Resource Model &rarr;
            </button>
            <a href="${f.source_url}" target="_blank" rel="noopener noreferrer" 
               style="font-size: 11px; font-weight: 600; color: #0F3D68; padding: 4px 4px;">
              Verify Source ↗
            </a>
          </div>
        </div>
      `);

      marker.on('click', () => {
        window.selectClusterGlobal(f.cluster_id);
      });

      this.facilityLayer.addLayer(marker);
    });
  },

  setupToolbarControls() {
    // Layer visibility toggles
    document.querySelectorAll('[data-map-layer]').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('[data-map-layer]').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        const mode = btn.getAttribute('data-map-layer');

        if (mode === 'all') {
          this.clusterLayer.addTo(this.map);
          this.facilityLayer.addTo(this.map);
        } else if (mode === 'clusters') {
          this.clusterLayer.addTo(this.map);
          this.map.removeLayer(this.facilityLayer);
        } else if (mode === 'facilities') {
          this.facilityLayer.addTo(this.map);
          this.map.removeLayer(this.clusterLayer);
        }
      });
    });

    // Basemap tile switcher
    document.querySelectorAll('[data-basemap]').forEach(btn => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('[data-basemap]').forEach(b => b.classList.remove('active'));
        btn.classList.add('active');
        const key = btn.getAttribute('data-basemap');

        if (this.currentBaseLayer) {
          this.map.removeLayer(this.currentBaseLayer);
        }
        if (this.baseLayers[key]) {
          this.currentBaseLayer = this.baseLayers[key].addTo(this.map);
        }
      });
    });
  }
};

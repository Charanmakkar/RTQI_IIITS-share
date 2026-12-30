/**
 * map.js — Interactive Leaflet GIS Map, Clustering, Heatmap & Unlocated Potholes Manager
 *
 * Critical guarantees:
 * 1. Potholes with null/NaN latitude or longitude are NEVER passed to Leaflet
 *    markers, clusters, or heat layers; they are routed exclusively to the
 *    dedicated "Unlocated Potholes" drawer/panel.
 * 2. Graceful offline fallback if Leaflet (window.L) or plugins fail to load.
 * 3. Popup thumbnails are fetched via `api.fetchEvidenceBlobUrl()` (Bearer header
 *    -> URL.createObjectURL) and revoked cleanly when the popup closes.
 */

import { api, escapeHtml, formatLocalTime } from './api.js';

const STATUS_COLORS = {
  new: '#2563eb',
  open: '#dc2626',
  in_progress: '#d97706',
  resolved: '#16a34a',
  reopened: '#ea580c',
  rejected: '#64748b',
};

export function isValidCoordinate(lat, lon) {
  if (lat === null || lat === undefined || lon === null || lon === undefined) {
    return false;
  }
  const nLat = Number(lat);
  const nLon = Number(lon);
  if (!Number.isFinite(nLat) || !Number.isFinite(nLon)) {
    return false;
  }
  return nLat >= -90 && nLat <= 90 && nLon >= -180 && nLon <= 180;
}

export function parseCoordinateSearch(query) {
  if (!query) return null;
  const match = String(query)
    .trim()
    .match(/^(-?\d+(?:\.\d+)?)\s*[,;\s]\s*(-?\d+(?:\.\d+)?)$/);
  if (!match) return null;
  const lat = Number(match[1]);
  const lon = Number(match[2]);
  if (!isValidCoordinate(lat, lon)) return null;
  return { lat, lon };
}

export function splitLocatedAndUnlocated(potholes) {
  const located = [];
  const unlocated = [];
  for (const p of potholes || []) {
    if (isValidCoordinate(p.latitude, p.longitude)) {
      located.push(p);
    } else {
      unlocated.push(p);
    }
  }
  return { located, unlocated };
}

export class PotholeMapController {
  constructor(options) {
    this.mapElementId = options.mapElementId || 'pothole-map';
    this.onInspectPothole = options.onInspectPothole || (() => {});
    this.onBoundsChanged = options.onBoundsChanged || (() => {});
    this.onNotify = options.onNotify || (() => {});

    this.map = null;
    this.markerLayer = null;
    this.heatLayer = null;
    this.searchMarker = null;

    this.useClustering = true;
    this.showHeatmap = false;
    this.filterByBounds = false;

    this._locatedPotholes = [];
    this._unlocatedPotholes = [];
    this._geoPoints = [];
    this._activePopupBlobUrls = new Set();
    this._boundsDebounce = null;
    this._hasAutoFitted = false;
  }

  isLeafletAvailable() {
    return typeof window !== 'undefined' && typeof window.L !== 'undefined';
  }

  init() {
    const container = document.getElementById(this.mapElementId);
    if (!container) return;

    if (!this.isLeafletAvailable()) {
      this._renderOfflineFallback(container, []);
      return;
    }

    if (this.map) {
      return;
    }

    const L = window.L;
    this.map = L.map(this.mapElementId, {
      center: [20.5937, 78.9629],
      zoom: 5,
      preferCanvas: true,
    });

    const osmLayer = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; OpenStreetMap contributors',
    });
    osmLayer.on('tileerror', () => {
      // Non-fatal in offline/airgapped deployments
    });
    osmLayer.addTo(this.map);

    this.map.on('moveend', () => {
      if (!this.filterByBounds) return;
      clearTimeout(this._boundsDebounce);
      this._boundsDebounce = setTimeout(() => {
        this.onBoundsChanged(this.getBoundsString());
      }, 300);
    });
  }

  invalidateSize() {
    if (this.map) {
      setTimeout(() => this.map.invalidateSize(), 120);
    }
  }

  getBoundsString() {
    if (!this.map) return '';
    const b = this.map.getBounds();
    return [
      b.getWest().toFixed(6),
      b.getSouth().toFixed(6),
      b.getEast().toFixed(6),
      b.getNorth().toFixed(6),
    ].join(',');
  }

  focusCoordinates(lat, lon, zoom = 16) {
    if (!isValidCoordinate(lat, lon)) return;
    if (!this.map || !this.isLeafletAvailable()) return;
    const L = window.L;
    this.map.setView([lat, lon], zoom);
    if (this.searchMarker) {
      this.map.removeLayer(this.searchMarker);
    }
    this.searchMarker = L.circleMarker([lat, lon], {
      radius: 10,
      color: '#1d4ed8',
      weight: 3,
      fillColor: '#60a5fa',
      fillOpacity: 0.35,
    })
      .bindPopup(`<strong>Search Location</strong><br>${lat.toFixed(6)}, ${lon.toFixed(6)}`)
      .addTo(this.map)
      .openPopup();
  }

  setOptions({ useClustering, showHeatmap, filterByBounds }) {
    if (typeof useClustering === 'boolean') this.useClustering = useClustering;
    if (typeof showHeatmap === 'boolean') this.showHeatmap = showHeatmap;
    if (typeof filterByBounds === 'boolean') this.filterByBounds = filterByBounds;
    this._renderLayers();
  }

  updateData(potholes, geoPoints = []) {
    const { located, unlocated } = splitLocatedAndUnlocated(potholes);
    this._locatedPotholes = located;
    this._unlocatedPotholes = unlocated;
    this._geoPoints = (geoPoints || []).filter((pt) =>
      isValidCoordinate(pt.latitude, pt.longitude)
    );

    this._renderLayers();
    this.renderDrawers();
    return { located, unlocated };
  }

  _clearPopupBlobUrls() {
    for (const url of this._activePopupBlobUrls) {
      try {
        URL.revokeObjectURL(url);
      } catch (_) {
        // Ignore
      }
    }
    this._activePopupBlobUrls.clear();
  }

  _renderLayers() {
    const container = document.getElementById(this.mapElementId);
    if (!container) return;

    if (!this.isLeafletAvailable() || !this.map) {
      this._renderOfflineFallback(container, this._locatedPotholes);
      return;
    }

    const L = window.L;
    this._clearPopupBlobUrls();

    if (this.markerLayer) {
      this.map.removeLayer(this.markerLayer);
      this.markerLayer = null;
    }
    if (this.heatLayer) {
      this.map.removeLayer(this.heatLayer);
      this.heatLayer = null;
    }

    const canCluster = this.useClustering && typeof L.markerClusterGroup === 'function';
    this.markerLayer = canCluster
      ? L.markerClusterGroup({ chunkedLoading: true, maxClusterRadius: 45 })
      : L.layerGroup();

    const boundsCoords = [];

    for (const p of this._locatedPotholes) {
      const lat = Number(p.latitude);
      const lon = Number(p.longitude);
      if (!isValidCoordinate(lat, lon)) continue;

      boundsCoords.push([lat, lon]);
      const color = STATUS_COLORS[p.status] || '#2563eb';
      const icon = L.divIcon({
        className: '',
        html: `<div class="rtqi-pin" style="background:${color};" title="${escapeHtml(p.pothole_code || p.id)}"></div>`,
        iconSize: [18, 18],
        iconAnchor: [9, 9],
      });

      const marker = L.marker([lat, lon], { icon });
      marker.bindPopup(this._buildPopupHtml(p), { maxWidth: 320 });

      marker.on('popupopen', async (ev) => {
        const popupEl = ev.popup.getElement();
        if (!popupEl) return;

        const inspectBtn = popupEl.querySelector('[data-action="inspect-pothole"]');
        if (inspectBtn) {
          inspectBtn.addEventListener('click', () => {
            this.onInspectPothole(p.id);
          });
        }

        const imgEl = popupEl.querySelector('.popup-thumb[data-evidence-id]');
        if (imgEl) {
          const evId = imgEl.getAttribute('data-evidence-id');
          if (evId) {
            try {
              const blobUrl = await api.fetchEvidenceBlobUrl(evId);
              this._activePopupBlobUrls.add(blobUrl);
              imgEl.src = blobUrl;
              imgEl.classList.remove('hidden');
            } catch (_) {
              imgEl.alt = 'Evidence preview unavailable';
            }
          }
        }
      });

      marker.on('popupclose', () => {
        this._clearPopupBlobUrls();
      });

      this.markerLayer.addLayer(marker);
    }

    this.markerLayer.addTo(this.map);

    if (this.showHeatmap) {
      if (typeof L.heatLayer === 'function') {
        const source = this._geoPoints.length
          ? this._geoPoints
          : this._locatedPotholes.map((p) => ({
              latitude: p.latitude,
              longitude: p.longitude,
              weight: Math.max(0.3, Math.min(1.0, (p.observation_count || 1) / 5)),
            }));
        const heatData = source
          .filter((pt) => isValidCoordinate(pt.latitude, pt.longitude))
          .map((pt) => [Number(pt.latitude), Number(pt.longitude), Number(pt.weight || 0.6)]);

        if (heatData.length > 0) {
          this.heatLayer = L.heatLayer(heatData, {
            radius: 26,
            blur: 18,
            maxZoom: 17,
          }).addTo(this.map);
        }
      } else {
        this.onNotify('Heatmap plugin unavailable offline — showing markers.', 'info');
      }
    }

    if (!this._hasAutoFitted && !this.filterByBounds && boundsCoords.length > 0) {
      this._hasAutoFitted = true;
      if (boundsCoords.length === 1) {
        this.map.setView(boundsCoords[0], 15);
      } else {
        this.map.fitBounds(boundsCoords, { padding: [32, 32], maxZoom: 16 });
      }
    }
  }

  _buildPopupHtml(p) {
    const severity =
      p.verified_physical_severity && p.verified_physical_severity !== 'unknown'
        ? p.verified_physical_severity
        : p.estimated_visual_severity || 'unknown';
    const confPct =
      p.max_confidence !== null && p.max_confidence !== undefined
        ? `${(Number(p.max_confidence) * 100).toFixed(1)}%`
        : '—';

    const evidenceBlock = p.primary_evidence_id
      ? `<img class="popup-thumb hidden" data-evidence-id="${escapeHtml(p.primary_evidence_id)}" alt="Pothole evidence thumbnail" />`
      : `<div style="font-size:11px;color:#64748b;margin:4px 0;">No evidence image linked yet</div>`;

    return `
      <div>
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;margin-bottom:4px;">
          <strong>${escapeHtml(p.pothole_code || p.id)}</strong>
          <span class="badge badge-status-${escapeHtml(p.status)}">${escapeHtml(p.status)}</span>
        </div>
        ${evidenceBlock}
        <div class="popup-grid">
          <span style="color:#64748b;">Coordinates:</span><span>${Number(p.latitude).toFixed(6)}, ${Number(p.longitude).toFixed(6)}</span>
          <span style="color:#64748b;">First Seen:</span><span>${escapeHtml(formatLocalTime(p.first_observed_at))}</span>
          <span style="color:#64748b;">Last Observed:</span><span>${escapeHtml(formatLocalTime(p.last_observed_at))}</span>
          <span style="color:#64748b;">Confidence:</span><span>${confPct}</span>
          <span style="color:#64748b;">Device ID:</span><span>${escapeHtml(p.primary_device_id || '—')}</span>
          <span style="color:#64748b;">Verification:</span><span>${escapeHtml(p.verification_status)}</span>
          <span style="color:#64748b;">Severity:</span><span>${escapeHtml(severity)} (${escapeHtml(p.severity_basis || 'uncalibrated_visual')})</span>
          <span style="color:#64748b;">Observations:</span><span>${escapeHtml(p.observation_count)}</span>
        </div>
        <button type="button" class="btn btn-primary btn-sm" style="width:100%;" data-action="inspect-pothole">
          Inspect Detail
        </button>
      </div>
    `;
  }

  _renderOfflineFallback(container, locatedPotholes) {
    const rows = (locatedPotholes || [])
      .map(
        (p) => `
        <tr>
          <td><strong>${escapeHtml(p.pothole_code || p.id)}</strong></td>
          <td>${Number(p.latitude).toFixed(6)}, ${Number(p.longitude).toFixed(6)}</td>
          <td><span class="badge badge-status-${escapeHtml(p.status)}">${escapeHtml(p.status)}</span></td>
          <td><span class="badge badge-verif-${escapeHtml(p.verification_status)}">${escapeHtml(p.verification_status)}</span></td>
          <td>${escapeHtml(p.primary_device_id || '—')}</td>
          <td>${p.max_confidence != null ? (Number(p.max_confidence) * 100).toFixed(1) + '%' : '—'}</td>
          <td><button type="button" class="btn btn-primary btn-sm" data-offline-inspect="${escapeHtml(p.id)}">Inspect Detail</button></td>
        </tr>
      `
      )
      .join('');

    container.innerHTML = `
      <div class="map-offline-fallback">
        <div class="alert-info">
          <strong>Map Fallback Mode:</strong> Leaflet tile/map library is unavailable (offline or CDN blocked).
          Displaying located potholes in tabular GIS mode.
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                <th>Pothole Code</th>
                <th>Coordinates (Lat, Lon)</th>
                <th>Status</th>
                <th>Verification</th>
                <th>Device</th>
                <th>Confidence</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              ${rows || '<tr><td colspan="7">No geo-located potholes match active filters.</td></tr>'}
            </tbody>
          </table>
        </div>
      </div>
    `;

    container.querySelectorAll('[data-offline-inspect]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.onInspectPothole(btn.getAttribute('data-offline-inspect'));
      });
    });
  }

  renderDrawers() {
    const unlocatedCountEl = document.getElementById('unlocated-count');
    const locatedCountEl = document.getElementById('located-count');
    const unlocatedListEl = document.getElementById('unlocated-potholes-list');
    const locatedListEl = document.getElementById('located-potholes-list');

    if (unlocatedCountEl) {
      unlocatedCountEl.textContent = String(this._unlocatedPotholes.length);
    }
    if (locatedCountEl) {
      locatedCountEl.textContent = String(this._locatedPotholes.length);
    }

    if (unlocatedListEl) {
      if (this._unlocatedPotholes.length === 0) {
        unlocatedListEl.innerHTML =
          '<p style="color:#64748b;font-size:13px;">No unlocated potholes (all records have valid GPS coordinates).</p>';
      } else {
        unlocatedListEl.innerHTML = this._unlocatedPotholes
          .map((p) => this._renderDrawerCard(p, false))
          .join('');
        unlocatedListEl.querySelectorAll('[data-drawer-inspect]').forEach((el) => {
          el.addEventListener('click', () => {
            this.onInspectPothole(el.getAttribute('data-drawer-inspect'));
          });
        });
      }
    }

    if (locatedListEl) {
      if (this._locatedPotholes.length === 0) {
        locatedListEl.innerHTML =
          '<p style="color:#64748b;font-size:13px;">No geo-located potholes match the active filters.</p>';
      } else {
        locatedListEl.innerHTML = this._locatedPotholes
          .map((p) => this._renderDrawerCard(p, true))
          .join('');
        locatedListEl.querySelectorAll('[data-drawer-inspect]').forEach((el) => {
          el.addEventListener('click', () => {
            this.onInspectPothole(el.getAttribute('data-drawer-inspect'));
          });
        });
      }
    }
  }

  _renderDrawerCard(p, hasCoords) {
    const severity =
      p.verified_physical_severity && p.verified_physical_severity !== 'unknown'
        ? p.verified_physical_severity
        : p.estimated_visual_severity || 'unknown';
    const coordText = hasCoords
      ? `${Number(p.latitude).toFixed(5)}, ${Number(p.longitude).toFixed(5)}`
      : 'GPS Unavailable';

    return `
      <div class="pothole-list-item" data-drawer-inspect="${escapeHtml(p.id)}">
        <div class="pothole-item-top">
          <strong>${escapeHtml(p.pothole_code || p.id)}</strong>
          <div>
            <span class="badge badge-status-${escapeHtml(p.status)}">${escapeHtml(p.status)}</span>
            <span class="badge badge-verif-${escapeHtml(p.verification_status)}">${escapeHtml(p.verification_status)}</span>
          </div>
        </div>
        <div class="pothole-item-meta">
          <span>${escapeHtml(coordText)}</span>
          <span>Device: ${escapeHtml(p.primary_device_id || '—')}</span>
          <span>Obs: ${escapeHtml(p.observation_count)}</span>
          <span>Sev: ${escapeHtml(severity)}</span>
        </div>
        <div style="font-size:11px;color:#64748b;margin-top:4px;">
          Last: ${escapeHtml(formatLocalTime(p.last_observed_at))}
        </div>
      </div>
    `;
  }
}

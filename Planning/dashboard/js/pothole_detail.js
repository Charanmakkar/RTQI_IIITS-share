/**
 * pothole_detail.js — Pothole Detail Modal, Bearer-Blob Evidence Gallery,
 * Mini GIS Map, History/Audit Trail & Role-Gated Management Controls.
 */

import { api, escapeHtml, formatLocalTime, hasMinRole } from './api.js';
import { isValidCoordinate } from './map.js';

export class PotholeDetailModal {
  constructor(options) {
    this.modalEl = document.getElementById(options.modalId || 'pothole-detail-modal');
    this.onDataChanged = options.onDataChanged || (() => {});
    this.onNotify = options.onNotify || (() => {});

    this.currentUser = null;
    this.currentDetail = null;
    this.allPotholes = [];
    this.selectedVariant = 'annotated';
    this.selectedEventId = null;
    this.miniMap = null;
    this._activeBlobUrls = new Set();

    this._bindCloseHandlers();
  }

  setUser(user) {
    this.currentUser = user;
  }

  setKnownPotholes(potholes) {
    this.allPotholes = potholes || [];
  }

  _bindCloseHandlers() {
    if (!this.modalEl) return;
    const closeBtn = this.modalEl.querySelector('[data-action="close-detail-modal"]');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => this.close());
    }
    this.modalEl.addEventListener('click', (ev) => {
      if (ev.target === this.modalEl) {
        this.close();
      }
    });
  }

  revokeBlobUrls() {
    for (const url of this._activeBlobUrls) {
      try {
        URL.revokeObjectURL(url);
      } catch (_) {
        // Ignore
      }
    }
    this._activeBlobUrls.clear();
  }

  close() {
    this.revokeBlobUrls();
    if (this.miniMap) {
      try {
        this.miniMap.remove();
      } catch (_) {
        // Ignore
      }
      this.miniMap = null;
    }
    if (this.modalEl) {
      this.modalEl.classList.add('hidden');
    }
    this.currentDetail = null;
  }

  async open(potholeId) {
    if (!this.modalEl) return;
    this.revokeBlobUrls();
    if (this.miniMap) {
      try {
        this.miniMap.remove();
      } catch (_) {
        // Ignore
      }
      this.miniMap = null;
    }
    this.modalEl.classList.remove('hidden');

    const bodyEl = document.getElementById('detail-modal-body');
    const titleEl = document.getElementById('detail-modal-title');
    if (titleEl) titleEl.textContent = `Loading Pothole ${potholeId}...`;
    if (bodyEl) bodyEl.innerHTML = '<p>Loading pothole details...</p>';

    try {
      const detail = await api.getPotholeDetail(potholeId);
      this.currentDetail = detail;
      this.selectedVariant = 'annotated';
      const firstEv = (detail.events && detail.events[0]) || null;
      this.selectedEventId = firstEv ? firstEv.id : null;
      await this._renderDetail(detail);
    } catch (err) {
      if (bodyEl) {
        bodyEl.innerHTML = `<div class="alert-error">Failed to load pothole detail: ${escapeHtml(err.message)}</div>`;
      }
    }
  }

  async _renderDetail(detail) {
    const p = detail.pothole;
    const events = detail.events || [];
    const evidence = detail.evidence || [];
    const history = detail.status_history || [];
    const audits = detail.audit_logs || [];
    const device = detail.device || null;
    const models = detail.model_versions || [];

    const role = (this.currentUser && this.currentUser.role) || 'viewer';
    const canViewOriginal = hasMinRole(role, 'reviewer');
    const canOperate = hasMinRole(role, 'operator');
    const canReview = hasMinRole(role, 'reviewer');

    const titleEl = document.getElementById('detail-modal-title');
    if (titleEl) {
      titleEl.textContent = `${p.pothole_code || p.id} — Pothole Detail & Management`;
    }

    const latestEvent = events[0] || {};
    const severity =
      p.verified_physical_severity && p.verified_physical_severity !== 'unknown'
        ? p.verified_physical_severity
        : p.estimated_visual_severity || 'unknown';

    const hasCoords = isValidCoordinate(p.latitude, p.longitude);
    const coordStr = hasCoords
      ? `${Number(p.latitude).toFixed(6)}, ${Number(p.longitude).toFixed(6)}`
      : 'Unavailable (Unlocated)';

    const bodyEl = document.getElementById('detail-modal-body');
    if (!bodyEl) return;

    bodyEl.innerHTML = `
      <div class="detail-layout">
        <!-- Left: Evidence Gallery -->
        <div class="evidence-viewer">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
            <h3 style="margin:0;font-size:15px;">Evidence Gallery</h3>
            <span style="font-size:12px;color:#64748b;">${evidence.length} image(s)</span>
          </div>
          <div class="evidence-variant-tabs" id="detail-variant-tabs">
            <button type="button" class="btn btn-sm ${this.selectedVariant === 'annotated' ? 'btn-primary' : ''}" data-variant="annotated">Annotated</button>
            <button type="button" class="btn btn-sm ${this.selectedVariant === 'thumbnail' ? 'btn-primary' : ''}" data-variant="thumbnail">Thumbnail</button>
            ${
              canViewOriginal
                ? `<button type="button" class="btn btn-sm ${this.selectedVariant === 'original' ? 'btn-primary' : ''}" data-variant="original">Original (Reviewer/Admin)</button>`
                : ''
            }
          </div>
          <div id="detail-main-image-wrap">
            <img id="detail-main-img" class="evidence-main-img hidden" alt="Selected pothole evidence" />
            <div id="detail-img-placeholder" style="padding:36px;text-align:center;color:#64748b;background:#e2e8f0;border-radius:6px;">
              Loading evidence image...
            </div>
          </div>
          <div id="detail-img-meta" style="font-size:12px;color:#475569;margin-top:8px;"></div>
          <div id="detail-evidence-thumbs" class="evidence-thumbs"></div>
        </div>

        <!-- Right: Mini Map, GPS Accuracy, Device & Model Info -->
        <div>
          <div id="detail-mini-map" class="mini-map-box"></div>
          <div class="panel" style="margin-bottom:10px;padding:10px 12px;">
            <div style="display:flex;flex-wrap:wrap;gap:6px;margin-bottom:8px;">
              <span class="badge badge-status-${escapeHtml(p.status)}">Status: ${escapeHtml(p.status)}</span>
              <span class="badge badge-verif-${escapeHtml(p.verification_status)}">Verification: ${escapeHtml(p.verification_status)}</span>
              <span class="badge badge-sev-${escapeHtml(severity)}">Severity: ${escapeHtml(severity)}</span>
            </div>
            <div class="popup-grid" style="font-size:12.5px;">
              <span style="color:#64748b;">Entity UUID:</span><span><code>${escapeHtml(p.id)}</code></span>
              <span style="color:#64748b;">Coordinates:</span><span>${escapeHtml(coordStr)}</span>
              <span style="color:#64748b;">Area / Road:</span><span>${escapeHtml(p.area_zone || '—')} / ${escapeHtml(p.road_segment || '—')}</span>
              <span style="color:#64748b;">Max Confidence:</span><span>${p.max_confidence != null ? (Number(p.max_confidence) * 100).toFixed(1) + '%' : '—'}</span>
              <span style="color:#64748b;">Observations:</span><span>${escapeHtml(p.observation_count)}</span>
              <span style="color:#64748b;">Severity Basis:</span><span>${escapeHtml(p.severity_basis)}</span>
              <span style="color:#64748b;">First Observed:</span><span>${escapeHtml(formatLocalTime(p.first_observed_at))}</span>
              <span style="color:#64748b;">Latest Observed:</span><span>${escapeHtml(formatLocalTime(p.last_observed_at))}</span>
            </div>
          </div>

          <div class="panel" style="margin-bottom:0;padding:10px 12px;">
            <h4 style="margin:0 0 6px;font-size:13px;">GPS Quality & Device / Model Context</h4>
            <div class="popup-grid" style="font-size:12px;">
              <span style="color:#64748b;">GPS Fix Status:</span><span>${escapeHtml(latestEvent.gps_fix_status || 'unavailable')}</span>
              <span style="color:#64748b;">HDOP / Satellites:</span><span>${latestEvent.hdop ?? '—'} / ${latestEvent.satellites_used ?? '—'}</span>
              <span style="color:#64748b;">Location Accuracy:</span><span>${p.location_accuracy_m != null ? p.location_accuracy_m + ' m' : (latestEvent.location_accuracy_m != null ? latestEvent.location_accuracy_m + ' m' : '—')}</span>
              <span style="color:#64748b;">Assignment Method:</span><span>${escapeHtml(latestEvent.location_assignment_method || 'unavailable')}</span>
              <span style="color:#64748b;">Primary Device:</span><span>${escapeHtml(device ? `${device.device_id} (${device.name})` : p.primary_device_id)}</span>
              <span style="color:#64748b;">Model Version(s):</span><span>${escapeHtml(models.map((m) => m.version_tag).join(', ') || latestEvent.model_version_tag || '—')}</span>
            </div>
          </div>
        </div>
      </div>

      ${this._renderManagementSection(p, canOperate, canReview)}

      <!-- Detection History (with Split selection for reviewer/admin) -->
      <div class="panel">
        <div class="panel-header">
          <h3>Detection History (${events.length})</h3>
          ${
            canReview && events.length > 1
              ? `<button type="button" class="btn btn-warning btn-sm" id="btn-split-events">Split Selected Events into New Pothole</button>`
              : ''
          }
        </div>
        <div class="table-wrap">
          <table class="data-table">
            <thead>
              <tr>
                ${canReview && events.length > 1 ? '<th>Split</th>' : ''}
                <th>Captured At</th>
                <th>Device / Camera</th>
                <th>Track / Frame</th>
                <th>Confidence</th>
                <th>Visual Severity</th>
                <th>GPS Fix / Method</th>
                <th>Coordinates</th>
                <th>Model</th>
              </tr>
            </thead>
            <tbody>
              ${
                events
                  .map(
                    (ev) => `
                  <tr>
                    ${
                      canReview && events.length > 1
                        ? `<td><input type="checkbox" class="split-event-checkbox" value="${escapeHtml(ev.id)}" /></td>`
                        : ''
                    }
                    <td>${escapeHtml(formatLocalTime(ev.captured_at))}</td>
                    <td>${escapeHtml(ev.device_id)} / ${escapeHtml(ev.camera_id)}</td>
                    <td>T#${escapeHtml(ev.track_id)} / F#${escapeHtml(ev.frame_id)}</td>
                    <td>${ev.confidence != null ? (Number(ev.confidence) * 100).toFixed(1) + '%' : '—'}</td>
                    <td>${escapeHtml(ev.estimated_visual_severity)}</td>
                    <td>${escapeHtml(ev.gps_fix_status)} (${escapeHtml(ev.location_assignment_method)})</td>
                    <td>${isValidCoordinate(ev.latitude, ev.longitude) ? `${Number(ev.latitude).toFixed(5)}, ${Number(ev.longitude).toFixed(5)}` : 'Unavailable'}</td>
                    <td>${escapeHtml(ev.model_version_tag)}</td>
                  </tr>
                `
                  )
                  .join('') || '<tr><td colspan="9">No detection events found.</td></tr>'
              }
            </tbody>
          </table>
        </div>
      </div>

      <!-- Status & Verification History -->
      <div class="two-col-forms">
        <div class="panel">
          <div class="panel-header"><h3>Status & Verification History</h3></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Changed At</th>
                  <th>Status</th>
                  <th>Verification</th>
                  <th>Notes</th>
                </tr>
              </thead>
              <tbody>
                ${
                  history
                    .map(
                      (h) => `
                    <tr>
                      <td>${escapeHtml(formatLocalTime(h.changed_at))}</td>
                      <td>${escapeHtml(h.previous_status || '—')} &rarr; <strong>${escapeHtml(h.new_status)}</strong></td>
                      <td>${escapeHtml(h.previous_verification || '—')} &rarr; <strong>${escapeHtml(h.new_verification)}</strong></td>
                      <td>${escapeHtml(h.remarks || h.maintenance_notes || '—')}</td>
                    </tr>
                  `
                    )
                    .join('') || '<tr><td colspan="4">No status transitions recorded yet.</td></tr>'
                }
              </tbody>
            </table>
          </div>
        </div>

        <div class="panel">
          <div class="panel-header"><h3>Audit Trail</h3></div>
          <div class="table-wrap">
            <table class="data-table">
              <thead>
                <tr>
                  <th>Timestamp</th>
                  <th>Actor</th>
                  <th>Action</th>
                  <th>Details</th>
                </tr>
              </thead>
              <tbody>
                ${
                  audits
                    .map(
                      (a) => `
                    <tr>
                      <td>${escapeHtml(formatLocalTime(a.created_at))}</td>
                      <td>${escapeHtml(a.actor_type)}: ${escapeHtml(a.actor_id)}</td>
                      <td><code>${escapeHtml(a.action)}</code></td>
                      <td style="max-width:220px;word-break:break-word;font-size:11.5px;">${escapeHtml(a.details_json)}</td>
                    </tr>
                  `
                    )
                    .join('') || '<tr><td colspan="4">No audit entries for this pothole.</td></tr>'
                }
              </tbody>
            </table>
          </div>
        </div>
      </div>
    `;

    this._initMiniMap(p);
    this._bindManagementHandlers(p, canOperate, canReview);
    await this._renderEvidenceGallery(evidence, canViewOriginal);
  }

  _renderManagementSection(p, canOperate, canReview) {
    if (!canOperate) {
      return `
        <div class="management-box">
          <strong>Read-Only Access:</strong> Your role (<code>viewer</code>) cannot modify pothole verification or maintenance status.
        </div>
      `;
    }

    const otherPotholes = (this.allPotholes || []).filter((item) => item.id !== p.id);
    const mergeSuggestions = otherPotholes
      .slice(0, 50)
      .map(
        (item) =>
          `<option value="${escapeHtml(item.id)}">${escapeHtml(item.pothole_code)} (${escapeHtml(item.status)})</option>`
      )
      .join('');

    return `
      <div class="management-box" id="pothole-management-box">
        <h3 style="margin:0 0 10px;font-size:15px;">Pothole Management Controls</h3>
        <div class="two-col-forms">
          <div>
            <div class="form-group">
              <label for="mgmt-status-select">Maintenance Workflow Status</label>
              <select id="mgmt-status-select" class="form-control">
                <option value="open" ${p.status === 'open' ? 'selected' : ''}>open</option>
                <option value="in_progress" ${p.status === 'in_progress' ? 'selected' : ''}>in_progress</option>
                <option value="resolved" ${p.status === 'resolved' ? 'selected' : ''}>resolved</option>
                <option value="reopened" ${p.status === 'reopened' ? 'selected' : ''}>reopened</option>
                ${
                  canReview
                    ? `<option value="rejected" ${p.status === 'rejected' ? 'selected' : ''}>rejected</option>`
                    : ''
                }
              </select>
            </div>
            <div class="form-group">
              <label for="mgmt-remarks">Remarks</label>
              <input id="mgmt-remarks" type="text" class="form-control" value="${escapeHtml(p.remarks || '')}" placeholder="Inspector / operator remarks..." />
            </div>
            <div class="form-group">
              <label for="mgmt-maint-notes">Maintenance Notes</label>
              <textarea id="mgmt-maint-notes" rows="2" class="form-control" placeholder="Crew dispatched, patch material, repair log...">${escapeHtml(p.maintenance_notes || '')}</textarea>
            </div>
            <div class="action-row">
              <button type="button" class="btn btn-primary btn-sm" id="btn-save-maintenance">Save Maintenance Update</button>
              <button type="button" class="btn btn-success btn-sm" id="btn-mark-resolved">Mark Resolved</button>
              <button type="button" class="btn btn-warning btn-sm" id="btn-reopen">Reopen</button>
            </div>
          </div>

          ${
            canReview
              ? `
            <div>
              <div class="form-group">
                <label for="mgmt-verif-select">Verification Status (Reviewer / Admin)</label>
                <select id="mgmt-verif-select" class="form-control">
                  <option value="unverified" ${p.verification_status === 'unverified' ? 'selected' : ''}>unverified</option>
                  <option value="verified" ${p.verification_status === 'verified' ? 'selected' : ''}>verified</option>
                  <option value="rejected" ${p.verification_status === 'rejected' ? 'selected' : ''}>rejected</option>
                  <option value="disputed" ${p.verification_status === 'disputed' ? 'selected' : ''}>disputed</option>
                </select>
              </div>
              <div class="form-group">
                <label for="mgmt-phys-severity">Verified Physical Severity (Reviewer / Admin)</label>
                <select id="mgmt-phys-severity" class="form-control">
                  <option value="unknown" ${p.verified_physical_severity === 'unknown' ? 'selected' : ''}>unknown</option>
                  <option value="low" ${p.verified_physical_severity === 'low' ? 'selected' : ''}>low</option>
                  <option value="medium" ${p.verified_physical_severity === 'medium' ? 'selected' : ''}>medium</option>
                  <option value="high" ${p.verified_physical_severity === 'high' ? 'selected' : ''}>high</option>
                  <option value="critical" ${p.verified_physical_severity === 'critical' ? 'selected' : ''}>critical</option>
                </select>
              </div>
              <div class="action-row" style="margin-bottom:12px;">
                <button type="button" class="btn btn-success btn-sm" id="btn-verify-pothole">Verify Detection</button>
                <button type="button" class="btn btn-danger btn-sm" id="btn-reject-pothole">Reject False Positive</button>
                <button type="button" class="btn btn-primary btn-sm" id="btn-save-review">Save Review Fields</button>
              </div>

              <div class="form-group" style="border-top:1px solid #cbd5e1;padding-top:10px;">
                <label for="mgmt-merge-sources">Merge Duplicate Source Pothole ID(s) into This Record</label>
                <div style="display:flex;gap:6px;">
                  <select id="mgmt-merge-picker" class="form-control" style="max-width:190px;">
                    <option value="">+ Pick pothole...</option>
                    ${mergeSuggestions}
                  </select>
                  <input id="mgmt-merge-sources" type="text" class="form-control" placeholder="Comma-separated UUIDs" />
                  <button type="button" class="btn btn-warning btn-sm" id="btn-merge-potholes">Merge</button>
                </div>
              </div>
            </div>
          `
              : `
            <div class="alert-info" style="align-self:start;">
              <strong>Operator Scope:</strong> Maintenance workflow updates enabled. Verification, false-positive rejection, merge, and split actions require <code>reviewer</code> or <code>admin</code> privileges.
            </div>
          `
          }
        </div>
      </div>
    `;
  }

  _initMiniMap(p) {
    const miniEl = document.getElementById('detail-mini-map');
    if (!miniEl) return;

    if (!isValidCoordinate(p.latitude, p.longitude)) {
      miniEl.innerHTML =
        '<div style="height:100%;display:grid;place-items:center;color:#475569;padding:12px;text-align:center;">No GPS coordinates recorded for this pothole (Unlocated).</div>';
      return;
    }

    if (typeof window.L === 'undefined') {
      miniEl.innerHTML = `<div style="height:100%;display:grid;place-items:center;color:#475569;padding:12px;text-align:center;">Coordinates: ${Number(p.latitude).toFixed(6)}, ${Number(p.longitude).toFixed(6)} (Leaflet offline)</div>`;
      return;
    }

    const L = window.L;
    this.miniMap = L.map(miniEl, {
      center: [Number(p.latitude), Number(p.longitude)],
      zoom: 16,
      attributionControl: false,
    });
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19 }).addTo(
      this.miniMap
    );
    L.circleMarker([Number(p.latitude), Number(p.longitude)], {
      radius: 8,
      color: '#1d4ed8',
      fillColor: '#2563eb',
      fillOpacity: 0.75,
    }).addTo(this.miniMap);
    setTimeout(() => this.miniMap && this.miniMap.invalidateSize(), 150);
  }

  async _renderEvidenceGallery(evidence, canViewOriginal) {
    const tabsWrap = document.getElementById('detail-variant-tabs');
    const thumbsWrap = document.getElementById('detail-evidence-thumbs');
    const mainImg = document.getElementById('detail-main-img');
    const placeholder = document.getElementById('detail-img-placeholder');
    const metaEl = document.getElementById('detail-img-meta');

    if (!evidence || evidence.length === 0) {
      if (placeholder) placeholder.textContent = 'No evidence images uploaded for this pothole yet.';
      if (mainImg) mainImg.classList.add('hidden');
      if (thumbsWrap) thumbsWrap.innerHTML = '';
      return;
    }

    const visibleEvidence = canViewOriginal
      ? evidence
      : evidence.filter((e) => e.variant !== 'original');

    if (!canViewOriginal && this.selectedVariant === 'original') {
      this.selectedVariant = 'annotated';
    }

    const loadActive = async () => {
      this.revokeBlobUrls();
      let candidate = visibleEvidence.find(
        (e) =>
          e.variant === this.selectedVariant &&
          (!this.selectedEventId || e.event_id === this.selectedEventId)
      );
      if (!candidate) {
        candidate = visibleEvidence.find((e) => e.variant === this.selectedVariant);
      }
      if (!candidate) {
        candidate = visibleEvidence[0];
      }

      if (!candidate) {
        if (mainImg) mainImg.classList.add('hidden');
        if (placeholder) {
          placeholder.classList.remove('hidden');
          placeholder.textContent = 'No accessible evidence variant for your role.';
        }
        return;
      }

      if (placeholder) {
        placeholder.classList.remove('hidden');
        placeholder.textContent = 'Fetching authenticated evidence image...';
      }
      if (mainImg) mainImg.classList.add('hidden');

      try {
        const blobUrl = await api.fetchEvidenceBlobUrl(candidate.id);
        this._activeBlobUrls.add(blobUrl);
        if (mainImg) {
          mainImg.src = blobUrl;
          mainImg.classList.remove('hidden');
        }
        if (placeholder) placeholder.classList.add('hidden');
        if (metaEl) {
          metaEl.innerHTML = `
            <strong>${escapeHtml(candidate.file_name)}</strong> |
            Variant: <code>${escapeHtml(candidate.variant)}</code> |
            ${escapeHtml(candidate.width_px)}x${escapeHtml(candidate.height_px)} |
            ${escapeHtml(candidate.file_size_bytes)} B |
            SHA-256: <code style="font-size:11px;">${escapeHtml((candidate.sha256_checksum || '').slice(0, 16))}...</code>
          `;
        }
      } catch (err) {
        if (placeholder) {
          placeholder.classList.remove('hidden');
          placeholder.textContent = `Unable to load image: ${err.message}`;
        }
      }
    };

    if (tabsWrap) {
      tabsWrap.querySelectorAll('[data-variant]').forEach((btn) => {
        btn.addEventListener('click', async () => {
          const v = btn.getAttribute('data-variant');
          if (v === 'original' && !canViewOriginal) return;
          this.selectedVariant = v;
          tabsWrap.querySelectorAll('[data-variant]').forEach((b) => {
            b.classList.toggle('btn-primary', b === btn);
          });
          await loadActive();
        });
      });
    }

    if (thumbsWrap) {
      const thumbCandidates = visibleEvidence.filter(
        (e) => e.variant === 'thumbnail' || e.variant === 'annotated'
      );
      const listToShow = thumbCandidates.length > 0 ? thumbCandidates : visibleEvidence;
      thumbsWrap.innerHTML = '';
      for (const item of listToShow.slice(0, 12)) {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'evidence-thumb-btn';
        btn.title = `${item.variant} (${item.file_name})`;
        btn.innerHTML = `<span style="font-size:10px;display:block;">${escapeHtml(item.variant)}</span>`;
        btn.addEventListener('click', async () => {
          this.selectedEventId = item.event_id;
          if (item.variant !== 'original' || canViewOriginal) {
            this.selectedVariant = item.variant;
          }
          await loadActive();
        });
        thumbsWrap.appendChild(btn);
      }
    }

    await loadActive();
  }

  _bindManagementHandlers(p, canOperate, canReview) {
    if (!canOperate) return;

    const getMaintPayload = (overrideStatus) => ({
      status: overrideStatus || document.getElementById('mgmt-status-select')?.value,
      remarks: document.getElementById('mgmt-remarks')?.value || '',
      maintenance_notes: document.getElementById('mgmt-maint-notes')?.value || '',
    });

    const runStatusUpdate = async (payload, msg) => {
      try {
        await api.updatePotholeStatus(p.id, payload);
        this.onNotify(msg, 'success');
        await this.open(p.id);
        this.onDataChanged();
      } catch (err) {
        this.onNotify(`Update failed: ${err.message}`, 'error');
      }
    };

    document.getElementById('btn-save-maintenance')?.addEventListener('click', () => {
      runStatusUpdate(getMaintPayload(), 'Maintenance notes & status saved.');
    });

    document.getElementById('btn-mark-resolved')?.addEventListener('click', () => {
      runStatusUpdate(getMaintPayload('resolved'), 'Pothole marked as resolved.');
    });

    document.getElementById('btn-reopen')?.addEventListener('click', () => {
      runStatusUpdate(getMaintPayload('reopened'), 'Pothole reopened.');
    });

    if (canReview) {
      document.getElementById('btn-verify-pothole')?.addEventListener('click', () => {
        runStatusUpdate(
          {
            ...getMaintPayload(),
            verification_status: 'verified',
            verified_physical_severity: document.getElementById('mgmt-phys-severity')?.value,
          },
          'Pothole verified.'
        );
      });

      document.getElementById('btn-reject-pothole')?.addEventListener('click', () => {
        runStatusUpdate(
          {
            ...getMaintPayload('rejected'),
            verification_status: 'rejected',
            verified_physical_severity: document.getElementById('mgmt-phys-severity')?.value,
          },
          'Pothole rejected as false positive.'
        );
      });

      document.getElementById('btn-save-review')?.addEventListener('click', () => {
        runStatusUpdate(
          {
            ...getMaintPayload(),
            verification_status: document.getElementById('mgmt-verif-select')?.value,
            verified_physical_severity: document.getElementById('mgmt-phys-severity')?.value,
          },
          'Review & status changes saved.'
        );
      });

      const picker = document.getElementById('mgmt-merge-picker');
      const sourceInput = document.getElementById('mgmt-merge-sources');
      if (picker && sourceInput) {
        picker.addEventListener('change', () => {
          if (!picker.value) return;
          const existing = sourceInput.value
            .split(',')
            .map((s) => s.trim())
            .filter(Boolean);
          if (!existing.includes(picker.value)) {
            existing.push(picker.value);
          }
          sourceInput.value = existing.join(', ');
          picker.value = '';
        });
      }

      document.getElementById('btn-merge-potholes')?.addEventListener('click', async () => {
        const raw = document.getElementById('mgmt-merge-sources')?.value || '';
        const sourceIds = raw
          .split(',')
          .map((s) => s.trim())
          .filter((s) => s && s !== p.id);
        if (sourceIds.length === 0) {
          this.onNotify('Enter or pick at least one source pothole UUID to merge.', 'error');
          return;
        }
        try {
          const res = await api.mergePotholes({
            source_pothole_ids: sourceIds,
            target_pothole_id: p.id,
            remarks: document.getElementById('mgmt-remarks')?.value || 'Merged duplicate records',
          });
          this.onNotify(
            `Merged ${res.merged_source_ids?.length || sourceIds.length} source record(s).`,
            'success'
          );
          await this.open(p.id);
          this.onDataChanged();
        } catch (err) {
          this.onNotify(`Merge failed: ${err.message}`, 'error');
        }
      });

      document.getElementById('btn-split-events')?.addEventListener('click', async () => {
        const checked = Array.from(
          document.querySelectorAll('.split-event-checkbox:checked')
        ).map((cb) => cb.value);
        if (checked.length === 0) {
          this.onNotify('Select at least one detection event to split into a new pothole.', 'error');
          return;
        }
        try {
          const res = await api.splitPothole(p.id, {
            event_ids: checked,
            remarks: 'Split selected events from detail view',
          });
          const newCode = res.new_pothole?.pothole_code || res.new_pothole?.id || 'new record';
          this.onNotify(`Split ${checked.length} event(s) into ${newCode}.`, 'success');
          await this.open(p.id);
          this.onDataChanged();
        } catch (err) {
          this.onNotify(`Split failed: ${err.message}`, 'error');
        }
      });
    }
  }
}

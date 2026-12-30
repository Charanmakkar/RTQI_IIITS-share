/**
 * devices.js — Edge Fleet Health Monitoring (Section 22) & Admin Device Registration.
 */

import { api, escapeHtml, formatLocalTime, hasMinRole, unwrapList } from './api.js';

export class DevicesController {
  constructor(options = {}) {
    this.onNotify = options.onNotify || (() => {});
    this.onDeviceRegistered = options.onDeviceRegistered || (() => {});
    this.currentUser = null;
    this.devices = [];

    this._bindModal();
  }

  setUser(user) {
    this.currentUser = user;
    const regBtn = document.getElementById('btn-open-register-device');
    if (regBtn) {
      regBtn.classList.toggle('hidden', !hasMinRole(user?.role, 'admin'));
    }
  }

  _bindModal() {
    const modal = document.getElementById('register-device-modal');
    const openBtn = document.getElementById('btn-open-register-device');
    const closeBtns = document.querySelectorAll('[data-action="close-register-device"]');
    const form = document.getElementById('register-device-form');

    if (openBtn && modal) {
      openBtn.addEventListener('click', () => {
        const resultBox = document.getElementById('register-device-result');
        if (resultBox) {
          resultBox.classList.add('hidden');
          resultBox.innerHTML = '';
        }
        modal.classList.remove('hidden');
      });
    }

    closeBtns.forEach((btn) => {
      btn.addEventListener('click', () => {
        if (modal) modal.classList.add('hidden');
      });
    });

    if (form) {
      form.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const payload = {
          device_id: document.getElementById('reg-device-id').value.trim(),
          name: document.getElementById('reg-device-name').value.trim(),
          hardware_model: document.getElementById('reg-hardware-model').value.trim() || undefined,
          vehicle_id: document.getElementById('reg-vehicle-id').value.trim() || undefined,
          camera_id: document.getElementById('reg-camera-id').value.trim() || undefined,
          software_version: document.getElementById('reg-sw-version').value.trim() || undefined,
          active_model_version: document.getElementById('reg-model-version').value.trim() || undefined,
        };

        try {
          const res = await api.registerDevice(payload);
          const resultBox = document.getElementById('register-device-result');
          if (resultBox) {
            resultBox.classList.remove('hidden');
            resultBox.innerHTML = `
              <div class="alert-success">
                <strong>Device Registered:</strong> <code>${escapeHtml(res.device_id)}</code><br />
                <strong>One-Time API Key (copy now — stored hashed on server):</strong><br />
                <code style="word-break:break-all;font-size:12px;">${escapeHtml(res.api_key)}</code>
              </div>
            `;
          }
          this.onNotify(`Device ${res.device_id} registered.`, 'success');
          this.onDeviceRegistered();
        } catch (err) {
          this.onNotify(`Device registration failed: ${err.message}`, 'error');
        }
      });
    }
  }

  render(devicesResp) {
    const devices = unwrapList(devicesResp, 'items');
    this.devices = devices;

    const thresholdEl = document.getElementById('devices-offline-threshold');
    if (thresholdEl && devicesResp && devicesResp.offline_threshold_sec) {
      thresholdEl.textContent = `Offline threshold: ${devicesResp.offline_threshold_sec}s`;
    }

    const cardsEl = document.getElementById('devices-cards-grid');
    const tbody = document.getElementById('devices-table-tbody');

    if (cardsEl) {
      if (devices.length === 0) {
        cardsEl.innerHTML = '<div class="panel">No Jetson edge devices registered yet.</div>';
      } else {
        cardsEl.innerHTML = devices.map((d) => this._renderDeviceCard(d)).join('');
      }
    }

    if (tbody) {
      tbody.innerHTML =
        devices.map((d) => this._renderDeviceRow(d)).join('') ||
        '<tr><td colspan="12">No devices registered.</td></tr>';
    }

    return devices;
  }

  _effectiveStatus(d) {
    if (d.is_offline) return 'offline';
    return d.status || 'unregistered';
  }

  _formatStorage(h) {
    if (!h || h.storage_free_mb == null) return '—';
    const freeGb = (Number(h.storage_free_mb) / 1024).toFixed(1);
    const totalGb =
      h.storage_total_mb != null ? ` / ${(Number(h.storage_total_mb) / 1024).toFixed(1)} GB` : '';
    return `${freeGb} GB free${totalGb}`;
  }

  _renderDeviceCard(d) {
    const effStatus = this._effectiveStatus(d);
    const h = d.latest_health || {};
    const gpsQuality = h.gps_fix_status
      ? `${h.gps_fix_status} (${h.gps_satellites ?? '—'} sats, HDOP ${h.gps_hdop ?? '—'})`
      : '—';

    return `
      <div class="device-card">
        <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:8px;">
          <div>
            <strong style="font-size:15px;">${escapeHtml(d.name || d.device_id)}</strong>
            <div style="font-size:12px;color:#64748b;">
              ID: <code>${escapeHtml(d.device_id)}</code> | Vehicle: ${escapeHtml(d.vehicle_id || '—')}
            </div>
          </div>
          <span class="badge badge-dev-${escapeHtml(effStatus)}">${escapeHtml(effStatus)}</span>
        </div>

        <div class="device-metrics-grid">
          <div class="metric-row"><span>CPU / GPU</span><strong>${h.cpu_usage_pct != null ? h.cpu_usage_pct.toFixed(0) + '%' : '—'} / ${h.gpu_usage_pct != null ? h.gpu_usage_pct.toFixed(0) + '%' : '—'}</strong></div>
          <div class="metric-row"><span>RAM / Temp</span><strong>${h.ram_usage_pct != null ? h.ram_usage_pct.toFixed(0) + '%' : '—'} / ${h.temperature_c != null ? h.temperature_c.toFixed(1) + ' °C' : '—'}</strong></div>
          <div class="metric-row"><span>Storage</span><strong>${escapeHtml(this._formatStorage(h))}</strong></div>
          <div class="metric-row"><span>Upload Queue</span><strong>${escapeHtml(h.upload_queue_size ?? 0)}</strong></div>
          <div class="metric-row"><span>Camera / GPS</span><strong>${escapeHtml(h.camera_status || '—')} / ${escapeHtml(h.gps_status || '—')}</strong></div>
          <div class="metric-row"><span>GPS Quality</span><strong>${escapeHtml(gpsQuality)}</strong></div>
          <div class="metric-row"><span>Inference FPS</span><strong>${h.inference_fps != null ? h.inference_fps.toFixed(1) : '—'} (${h.inference_latency_ms != null ? h.inference_latency_ms.toFixed(1) + ' ms' : '—'})</strong></div>
          <div class="metric-row"><span>Total Detections</span><strong>${escapeHtml(h.detection_count_total ?? 0)}</strong></div>
          <div class="metric-row"><span>Software</span><strong>${escapeHtml(d.software_version || '—')}</strong></div>
          <div class="metric-row"><span>Model</span><strong>${escapeHtml(d.active_model_version || '—')}</strong></div>
        </div>

        <div style="font-size:11.5px;color:#64748b;margin-top:8px;">
          Last Heartbeat: ${escapeHtml(formatLocalTime(d.last_heartbeat_at))}<br />
          Last Sync: ${escapeHtml(formatLocalTime(d.last_sync_at))}
        </div>
      </div>
    `;
  }

  _renderDeviceRow(d) {
    const effStatus = this._effectiveStatus(d);
    const h = d.latest_health || {};
    return `
      <tr>
        <td><strong>${escapeHtml(d.device_id)}</strong><br /><small>${escapeHtml(d.name)}</small></td>
        <td><span class="badge badge-dev-${escapeHtml(effStatus)}">${escapeHtml(effStatus)}</span></td>
        <td>${h.cpu_usage_pct != null ? h.cpu_usage_pct.toFixed(0) + '%' : '—'}</td>
        <td>${h.gpu_usage_pct != null ? h.gpu_usage_pct.toFixed(0) + '%' : '—'}</td>
        <td>${h.ram_usage_pct != null ? h.ram_usage_pct.toFixed(0) + '%' : '—'}</td>
        <td>${h.temperature_c != null ? h.temperature_c.toFixed(1) + '°C' : '—'}</td>
        <td>${escapeHtml(this._formatStorage(h))}</td>
        <td>${escapeHtml(h.camera_status || '—')} / ${escapeHtml(h.gps_status || '—')}</td>
        <td>${h.inference_fps != null ? h.inference_fps.toFixed(1) : '—'} / ${h.inference_latency_ms != null ? h.inference_latency_ms.toFixed(1) + 'ms' : '—'}</td>
        <td>${escapeHtml(h.upload_queue_size ?? 0)}</td>
        <td>${escapeHtml(d.software_version || '—')}<br /><small>${escapeHtml(d.active_model_version || '—')}</small></td>
        <td>${escapeHtml(formatLocalTime(d.last_sync_at || d.last_heartbeat_at))}</td>
      </tr>
    `;
  }
}

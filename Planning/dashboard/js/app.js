/**
 * app.js — Main Application Bootstrapper, Auth Session, Navigation,
 * 10 KPI Cards, Filters, Audit Logs & Admin User Management.
 */

import { api, escapeHtml, formatLocalTime, hasMinRole, unwrapList } from './api.js';
import { PotholeMapController, parseCoordinateSearch } from './map.js';
import { PotholeDetailModal } from './pothole_detail.js';
import { AnalyticsController } from './analytics.js';
import { DevicesController } from './devices.js';

class DashboardApp {
  constructor() {
    this.user = null;
    this.activeTab = 'map';
    this.activeFilters = {};
    this.lastSummary = null;
    this.lastGeo = null;
    this.healthTimer = null;

    this.mapCtrl = new PotholeMapController({
      mapElementId: 'pothole-map',
      onInspectPothole: (id) => this.detailModal.open(id),
      onBoundsChanged: () => this.refreshPotholes(),
      onNotify: (msg, type) => this.showToast(msg, type),
    });

    this.detailModal = new PotholeDetailModal({
      modalId: 'pothole-detail-modal',
      onDataChanged: () => this.refreshAll(),
      onNotify: (msg, type) => this.showToast(msg, type),
    });

    this.analyticsCtrl = new AnalyticsController({
      onNotify: (msg, type) => this.showToast(msg, type),
      onInspectPothole: (id) => this.detailModal.open(id),
    });

    this.devicesCtrl = new DevicesController({
      onNotify: (msg, type) => this.showToast(msg, type),
      onDeviceRegistered: () => this.refreshDevicesAndKpis(),
    });

    api.onUnauthorized = () => {
      this.handleLogout('Your session expired. Please sign in again.');
    };
  }

  async init() {
    this._bindAuthEvents();
    this._bindNavEvents();
    this._bindFilterEvents();
    this._bindDrawerEvents();
    this._bindExportEvents();
    this._bindUserAdminEvents();

    await this.refreshHealth();
    this.healthTimer = setInterval(() => this.refreshHealth(), 30000);

    const token = api.getToken();
    if (token) {
      try {
        const me = await api.getMe();
        this.onAuthenticated(me);
        return;
      } catch (_) {
        api.clearSession();
      }
    }

    this.showLoginOverlay();
  }

  showToast(message, variant = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = `toast ${variant}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
      toast.remove();
    }, 3600);
  }

  showLoginOverlay(errorMsg = '') {
    document.getElementById('login-overlay')?.classList.remove('hidden');
    document.getElementById('app-shell')?.classList.add('hidden');
    const errEl = document.getElementById('login-error');
    if (errEl) {
      errEl.textContent = errorMsg;
      errEl.classList.toggle('hidden', !errorMsg);
    }
  }

  handleLogout(notice = '') {
    api.clearSession();
    this.user = null;
    this.detailModal.close();
    this.analyticsCtrl.destroyCharts();
    this.showLoginOverlay(notice);
  }

  _bindAuthEvents() {
    const form = document.getElementById('login-form');
    if (form) {
      form.addEventListener('submit', async (ev) => {
        ev.preventDefault();
        const username = document.getElementById('login-username')?.value.trim() || '';
        const password = document.getElementById('login-password')?.value || '';
        const errEl = document.getElementById('login-error');
        if (errEl) errEl.classList.add('hidden');

        try {
          const resp = await api.login(username, password);
          const user = resp.user || (await api.getMe());
          this.onAuthenticated(user);
        } catch (err) {
          if (errEl) {
            errEl.textContent = err.message || 'Invalid credentials.';
            errEl.classList.remove('hidden');
          }
        }
      });
    }

    document.getElementById('logout-btn')?.addEventListener('click', () => {
      this.handleLogout('');
    });

    document.getElementById('refresh-all-btn')?.addEventListener('click', () => {
      this.refreshAll();
    });
  }

  async onAuthenticated(user) {
    this.user = user;
    this.detailModal.setUser(user);
    this.devicesCtrl.setUser(user);

    document.getElementById('login-overlay')?.classList.add('hidden');
    document.getElementById('app-shell')?.classList.remove('hidden');

    const userBadge = document.getElementById('user-badge');
    const roleBadge = document.getElementById('role-badge');
    if (userBadge) userBadge.textContent = user.full_name || user.username;
    if (roleBadge) {
      roleBadge.textContent = user.role;
      roleBadge.className = `badge badge-role-${user.role}`;
    }

    // RBAC tab gating
    const auditUsersTab = document.getElementById('tab-btn-audit-users');
    if (auditUsersTab) {
      auditUsersTab.classList.toggle('hidden', !hasMinRole(user.role, 'reviewer'));
    }

    const usersPanel = document.getElementById('admin-users-panel');
    if (usersPanel) {
      usersPanel.classList.toggle('hidden', !hasMinRole(user.role, 'admin'));
    }

    this.mapCtrl.init();
    this.switchTab('map');
    await this.refreshAll();
  }

  _bindNavEvents() {
    document.querySelectorAll('.nav-tab[data-tab]').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.switchTab(btn.getAttribute('data-tab'));
      });
    });
  }

  switchTab(tabName) {
    this.activeTab = tabName;
    document.querySelectorAll('.nav-tab[data-tab]').forEach((btn) => {
      btn.classList.toggle('active', btn.getAttribute('data-tab') === tabName);
    });
    document.querySelectorAll('.tab-view[data-view]').forEach((view) => {
      view.classList.toggle('hidden', view.getAttribute('data-view') !== tabName);
    });

    if (tabName === 'map') {
      this.mapCtrl.invalidateSize();
    } else if (tabName === 'analytics' && this.lastSummary) {
      this.analyticsCtrl.render(this.lastSummary, this.lastGeo);
    } else if (tabName === 'audit-users') {
      this.refreshAuditAndUsers();
    }
  }

  _bindDrawerEvents() {
    const toggleBtn = document.getElementById('toggle-unlocated-btn');
    const workspace = document.getElementById('map-workspace');
    const drawer = document.getElementById('pothole-side-drawer');

    if (toggleBtn && workspace && drawer) {
      toggleBtn.addEventListener('click', () => {
        const isHidden = drawer.classList.toggle('hidden');
        workspace.classList.toggle('no-drawer', isHidden);
        this.mapCtrl.invalidateSize();
      });
    }

    document.querySelectorAll('.drawer-tab[data-drawer-tab]').forEach((tab) => {
      tab.addEventListener('click', () => {
        const target = tab.getAttribute('data-drawer-tab');
        document.querySelectorAll('.drawer-tab[data-drawer-tab]').forEach((t) => {
          t.classList.toggle('active', t === tab);
        });
        document
          .getElementById('unlocated-potholes-list')
          ?.classList.toggle('hidden', target !== 'unlocated');
        document
          .getElementById('located-potholes-list')
          ?.classList.toggle('hidden', target !== 'located');
      });
    });
  }

  _bindFilterEvents() {
    const confSlider = document.getElementById('filter-min-confidence');
    const confOut = document.getElementById('filter-confidence-val');
    if (confSlider && confOut) {
      confSlider.addEventListener('input', () => {
        confOut.textContent = `${Math.round(Number(confSlider.value) * 100)}%`;
      });
    }

    document.getElementById('filter-form')?.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      await this.applySearchAndRefresh();
    });

    document.getElementById('filter-reset-btn')?.addEventListener('click', async () => {
      document.getElementById('filter-form')?.reset();
      if (confOut) confOut.textContent = '0%';
      const boundsEl = document.getElementById('filter-bounds-toggle');
      if (boundsEl) boundsEl.checked = false;
      this.mapCtrl.setOptions({ filterByBounds: false });
      await this.refreshAll();
    });

    document.getElementById('filter-cluster-toggle')?.addEventListener('change', (ev) => {
      this.mapCtrl.setOptions({ useClustering: ev.target.checked });
    });

    document.getElementById('filter-heatmap-toggle')?.addEventListener('change', (ev) => {
      this.mapCtrl.setOptions({ showHeatmap: ev.target.checked });
    });

    document.getElementById('filter-bounds-toggle')?.addEventListener('change', async (ev) => {
      this.mapCtrl.setOptions({ filterByBounds: ev.target.checked });
      await this.refreshPotholes();
    });
  }

  _bindExportEvents() {
    document.querySelectorAll('[data-export]').forEach((btn) => {
      btn.addEventListener('click', () => {
        const kind = btn.getAttribute('data-export');
        const filters = this.collectFilters({ includeBounds: false });
        this.analyticsCtrl.triggerExport(kind, filters);
      });
    });
  }

  collectFilters(options = { includeBounds: true }) {
    const dateFrom = document.getElementById('filter-date-from')?.value || '';
    const dateTo = document.getElementById('filter-date-to')?.value || '';
    const areaZone = document.getElementById('filter-area-zone')?.value.trim() || '';
    const deviceId = document.getElementById('filter-device-id')?.value || '';
    const status = document.getElementById('filter-status')?.value || '';
    const verificationStatus = document.getElementById('filter-verification')?.value || '';
    const severity = document.getElementById('filter-severity')?.value || '';
    const minConfVal = Number(document.getElementById('filter-min-confidence')?.value || 0);
    const rawSearch = document.getElementById('filter-search')?.value.trim() || '';

    const coords = parseCoordinateSearch(rawSearch);
    const filters = {
      date_from: dateFrom ? `${dateFrom}T00:00:00Z` : undefined,
      date_to: dateTo ? `${dateTo}T23:59:59Z` : undefined,
      area_zone: areaZone || undefined,
      device_id: deviceId || undefined,
      status: status || undefined,
      verification_status: verificationStatus || undefined,
      severity: severity || undefined,
      min_confidence: minConfVal > 0 ? minConfVal.toFixed(2) : undefined,
      q: coords ? undefined : rawSearch || undefined,
      include_unlocated: true,
      limit: 500,
    };

    if (options.includeBounds && this.mapCtrl.filterByBounds) {
      const bbox = this.mapCtrl.getBoundsString();
      if (bbox) filters.bbox = bbox;
    }

    this.activeFilters = filters;
    return filters;
  }

  async applySearchAndRefresh() {
    const rawSearch = document.getElementById('filter-search')?.value.trim() || '';
    const coords = parseCoordinateSearch(rawSearch);
    if (coords) {
      this.mapCtrl.focusCoordinates(coords.lat, coords.lon, 16);
      this.showToast(`Focused map at ${coords.lat.toFixed(5)}, ${coords.lon.toFixed(5)}`, 'info');
    }
    await this.refreshAll();
  }

  async refreshHealth() {
    const badge = document.getElementById('system-health-badge');
    if (!badge) return;
    try {
      const health = await api.getSystemHealth();
      const status = health.status || 'ok';
      badge.textContent = `System: ${status.toUpperCase()} (${health.devices?.active ?? 0}/${health.devices?.total ?? 0} online)`;
      badge.className = `health-badge ${status === 'ok' ? 'ok' : 'degraded'}`;
    } catch (_) {
      badge.textContent = 'System: UNREACHABLE';
      badge.className = 'health-badge degraded';
    }
  }

  async refreshAll() {
    if (!this.user) return;
    await Promise.all([
      this.refreshPotholes(),
      this.refreshDevicesAndKpis(),
      this.refreshAnalytics(),
    ]);
    if (this.activeTab === 'audit-users') {
      await this.refreshAuditAndUsers();
    }
  }

  async refreshPotholes() {
    const filters = this.collectFilters({ includeBounds: true });
    try {
      const [potholesResp, geoResp] = await Promise.all([
        api.getPotholes(filters),
        api.getGeoDistribution({
          date_from: filters.date_from,
          date_to: filters.date_to,
          area_zone: filters.area_zone,
          device_id: filters.device_id,
          status: filters.status,
          verification_status: filters.verification_status,
          severity: filters.severity,
        }).catch(() => ({ points: [], areas: [] })),
      ]);

      const potholes = unwrapList(potholesResp, 'items');
      this.detailModal.setKnownPotholes(potholes);
      this.lastGeo = geoResp;

      const { located, unlocated } = this.mapCtrl.updateData(potholes, geoResp.points || []);
      const countLabel = document.getElementById('map-result-summary');
      if (countLabel) {
        countLabel.textContent = `${potholes.length} total (${located.length} geo-located, ${unlocated.length} unlocated)`;
      }
    } catch (err) {
      this.showToast(`Failed to load potholes: ${err.message}`, 'error');
    }
  }

  async refreshDevicesAndKpis() {
    try {
      const devicesResp = await api.getDevices();
      const devices = this.devicesCtrl.render(devicesResp);
      this._populateDeviceFilter(devices);
    } catch (err) {
      this.showToast(`Failed to load devices: ${err.message}`, 'error');
    }
  }

  _populateDeviceFilter(devices) {
    const select = document.getElementById('filter-device-id');
    if (!select) return;
    const prev = select.value;
    select.innerHTML = '<option value="">All Devices</option>';
    for (const d of devices) {
      const opt = document.createElement('option');
      opt.value = d.device_id;
      opt.textContent = `${d.device_id} (${d.name})`;
      select.appendChild(opt);
    }
    if (prev) select.value = prev;
  }

  async refreshAnalytics() {
    const filters = this.collectFilters({ includeBounds: false });
    try {
      const summary = await api.getAnalyticsSummary({
        date_from: filters.date_from,
        date_to: filters.date_to,
        area_zone: filters.area_zone,
        device_id: filters.device_id,
      });
      this.lastSummary = summary;
      this._renderKpis(summary);
      if (this.activeTab === 'analytics') {
        this.analyticsCtrl.render(summary, this.lastGeo);
      }
    } catch (err) {
      this.showToast(`Failed to load analytics: ${err.message}`, 'error');
    }
  }

  _renderKpis(s) {
    const setKpi = (id, val) => {
      const el = document.getElementById(id);
      if (el) el.textContent = val ?? 0;
    };
    setKpi('kpi-total-potholes', s.total_unique_potholes);
    setKpi('kpi-total-events', s.total_detection_events);
    setKpi('kpi-verified-potholes', s.verified_potholes);
    setKpi('kpi-unverified-potholes', s.unverified_potholes);
    setKpi('kpi-resolved-potholes', s.resolved_potholes);
    setKpi('kpi-new-detections', s.new_detections);
    setKpi('kpi-active-devices', s.active_devices);
    setKpi('kpi-offline-devices', s.offline_devices);
    setKpi('kpi-pending-uploads', s.pending_uploads);
    setKpi('kpi-evidence-count', s.evidence_count);
  }

  // ---- Audit Logs & Admin Users ----
  async refreshAuditAndUsers() {
    if (!this.user || !hasMinRole(this.user.role, 'reviewer')) return;

    try {
      const actionFilter = document.getElementById('audit-action-filter')?.value.trim() || '';
      const resTypeFilter = document.getElementById('audit-resource-filter')?.value.trim() || '';
      const auditResp = await api.getAuditLogs({
        action: actionFilter || undefined,
        resource_type: resTypeFilter || undefined,
        limit: 100,
      });
      const logs = unwrapList(auditResp, 'items');
      const tbody = document.getElementById('audit-logs-tbody');
      if (tbody) {
        tbody.innerHTML =
          logs
            .map(
              (l) => `
            <tr>
              <td>${escapeHtml(formatLocalTime(l.created_at))}</td>
              <td>${escapeHtml(l.actor_type)}: <strong>${escapeHtml(l.actor_id)}</strong></td>
              <td><code>${escapeHtml(l.action)}</code></td>
              <td>${escapeHtml(l.resource_type)} / <code>${escapeHtml(l.resource_id)}</code></td>
              <td>${escapeHtml(l.ip_address || '—')}</td>
              <td style="max-width:280px;word-break:break-word;font-size:12px;">${escapeHtml(l.details_json)}</td>
            </tr>
          `
            )
            .join('') || '<tr><td colspan="6">No audit logs found.</td></tr>';
      }
    } catch (err) {
      this.showToast(`Failed to load audit logs: ${err.message}`, 'error');
    }

    if (hasMinRole(this.user.role, 'admin')) {
      try {
        const usersResp = await api.getUsers();
        const users = unwrapList(usersResp, 'items');
        this._renderUsersTable(users);
      } catch (err) {
        this.showToast(`Failed to load users: ${err.message}`, 'error');
      }
    }
  }

  _renderUsersTable(users) {
    const tbody = document.getElementById('users-table-tbody');
    if (!tbody) return;
    tbody.innerHTML =
      users
        .map(
          (u) => `
        <tr>
          <td><strong>${escapeHtml(u.username)}</strong></td>
          <td>${escapeHtml(u.full_name)}</td>
          <td>${escapeHtml(u.email)}</td>
          <td>
            <select class="form-control user-role-select" data-user-id="${escapeHtml(u.id)}" style="width:auto;">
              <option value="viewer" ${u.role === 'viewer' ? 'selected' : ''}>viewer</option>
              <option value="operator" ${u.role === 'operator' ? 'selected' : ''}>operator</option>
              <option value="reviewer" ${u.role === 'reviewer' ? 'selected' : ''}>reviewer</option>
              <option value="admin" ${u.role === 'admin' ? 'selected' : ''}>admin</option>
            </select>
          </td>
          <td>
            <span class="badge ${u.is_active ? 'badge-dev-online' : 'badge-dev-offline'}">
              ${u.is_active ? 'Active' : 'Disabled'}
            </span>
          </td>
          <td>${escapeHtml(formatLocalTime(u.last_login_at))}</td>
          <td>
            <button type="button" class="btn btn-sm ${u.is_active ? 'btn-danger' : 'btn-success'} user-toggle-active" data-user-id="${escapeHtml(u.id)}" data-next-active="${u.is_active ? 'false' : 'true'}">
              ${u.is_active ? 'Disable' : 'Enable'}
            </button>
          </td>
        </tr>
      `
        )
        .join('') || '<tr><td colspan="7">No users found.</td></tr>';

    tbody.querySelectorAll('.user-role-select').forEach((sel) => {
      sel.addEventListener('change', async () => {
        const userId = sel.getAttribute('data-user-id');
        try {
          await api.updateUser(userId, { role: sel.value });
          this.showToast('User role updated.', 'success');
        } catch (err) {
          this.showToast(`Role update failed: ${err.message}`, 'error');
          await this.refreshAuditAndUsers();
        }
      });
    });

    tbody.querySelectorAll('.user-toggle-active').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const userId = btn.getAttribute('data-user-id');
        const nextActive = btn.getAttribute('data-next-active') === 'true';
        try {
          await api.updateUser(userId, { is_active: nextActive });
          this.showToast(`User ${nextActive ? 'enabled' : 'disabled'}.`, 'success');
          await this.refreshAuditAndUsers();
        } catch (err) {
          this.showToast(`User update failed: ${err.message}`, 'error');
        }
      });
    });
  }

  _bindUserAdminEvents() {
    document.getElementById('audit-filter-btn')?.addEventListener('click', () => {
      this.refreshAuditAndUsers();
    });

    document.getElementById('create-user-form')?.addEventListener('submit', async (ev) => {
      ev.preventDefault();
      const payload = {
        username: document.getElementById('new-user-username').value.trim(),
        email: document.getElementById('new-user-email').value.trim(),
        full_name: document.getElementById('new-user-fullname').value.trim(),
        password: document.getElementById('new-user-password').value,
        role: document.getElementById('new-user-role').value,
      };
      try {
        await api.createUser(payload);
        ev.target.reset();
        this.showToast(`User ${payload.username} created.`, 'success');
        await this.refreshAuditAndUsers();
      } catch (err) {
        this.showToast(`Create user failed: ${err.message}`, 'error');
      }
    });
  }
}

window.addEventListener('DOMContentLoaded', () => {
  const app = new DashboardApp();
  window.__rtqiDashboard = app;
  app.init();
});

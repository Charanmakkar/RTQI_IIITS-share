/**
 * api.js — Centralized REST API client for RTQI Pothole Monitoring Dashboard.
 *
 * Security invariants:
 * - JWT access token is stored in localStorage and sent ONLY via
 *   `Authorization: Bearer <token>` headers.
 * - Evidence images and file exports are ALWAYS fetched via authenticated
 *   `fetch()` calls and converted to `URL.createObjectURL(blob)` — never
 *   embedded with JWT query parameters.
 */

const TOKEN_STORAGE_KEY = 'rtqi_access_token';
const USER_STORAGE_KEY = 'rtqi_current_user';

export const ROLE_LEVEL = {
  viewer: 1,
  operator: 2,
  reviewer: 3,
  admin: 4,
};

export function hasMinRole(userRole, requiredRole) {
  const current = ROLE_LEVEL[String(userRole || '').toLowerCase()] || 0;
  const needed = ROLE_LEVEL[String(requiredRole || '').toLowerCase()] || 99;
  return current >= needed;
}

class ApiClient {
  constructor(baseUrl = '/api/v1') {
    this.baseUrl = baseUrl;
    this.onUnauthorized = null;
  }

  getToken() {
    try {
      return localStorage.getItem(TOKEN_STORAGE_KEY) || '';
    } catch (_) {
      return '';
    }
  }

  setSession(token, user) {
    try {
      if (token) {
        localStorage.setItem(TOKEN_STORAGE_KEY, token);
      }
      if (user) {
        localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
      }
    } catch (_) {
      // Ignore storage quota errors in restricted browser modes
    }
  }

  getStoredUser() {
    try {
      const raw = localStorage.getItem(USER_STORAGE_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch (_) {
      return null;
    }
  }

  clearSession() {
    try {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      localStorage.removeItem(USER_STORAGE_KEY);
    } catch (_) {
      // Ignore
    }
  }

  buildQuery(params = {}) {
    const search = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== '') {
        search.append(key, String(value));
      }
    });
    const qs = search.toString();
    return qs ? `?${qs}` : '';
  }

  async request(path, options = {}) {
    const {
      method = 'GET',
      body = undefined,
      headers = {},
      auth = true,
      responseType = 'json',
    } = options;

    const reqHeaders = { ...headers };
    if (auth) {
      const token = this.getToken();
      if (token) {
        reqHeaders.Authorization = `Bearer ${token}`;
      }
    }

    let reqBody = body;
    if (body !== undefined && !(body instanceof FormData) && typeof body !== 'string') {
      reqHeaders['Content-Type'] = 'application/json';
      reqBody = JSON.stringify(body);
    }

    const res = await fetch(`${this.baseUrl}${path}`, {
      method,
      headers: reqHeaders,
      body: reqBody,
    });

    if (res.status === 401 && auth) {
      this.clearSession();
      if (typeof this.onUnauthorized === 'function') {
        this.onUnauthorized();
      }
    }

    if (!res.ok) {
      let detail = `HTTP ${res.status} ${res.statusText}`;
      try {
        const errData = await res.json();
        if (errData && errData.detail) {
          detail = typeof errData.detail === 'string'
            ? errData.detail
            : JSON.stringify(errData.detail);
        }
      } catch (_) {
        // Keep status text
      }
      const err = new Error(detail);
      err.status = res.status;
      throw err;
    }

    if (responseType === 'blob') {
      return {
        blob: await res.blob(),
        headers: res.headers,
      };
    }
    if (res.status === 204) {
      return null;
    }
    return res.json();
  }

  // ---- Authentication & Users ----
  async login(username, password) {
    const data = await this.request('/auth/login', {
      method: 'POST',
      auth: false,
      body: { username, password },
    });
    if (data && data.access_token) {
      this.setSession(data.access_token, data.user || null);
    }
    return data;
  }

  async getMe() {
    const user = await this.request('/auth/me');
    if (user) {
      this.setSession(this.getToken(), user);
    }
    return user;
  }

  getUsers(params = {}) {
    return this.request(`/users${this.buildQuery(params)}`);
  }

  createUser(payload) {
    return this.request('/users', { method: 'POST', body: payload });
  }

  updateUser(userId, payload) {
    return this.request(`/users/${encodeURIComponent(userId)}`, {
      method: 'PATCH',
      body: payload,
    });
  }

  // ---- System Health ----
  getSystemHealth() {
    return this.request('/system/health', { auth: false });
  }

  // ---- Potholes & Detection Events ----
  getPotholes(params = {}) {
    return this.request(`/potholes${this.buildQuery(params)}`);
  }

  getPotholeDetail(potholeId) {
    return this.request(`/potholes/${encodeURIComponent(potholeId)}`);
  }

  updatePotholeStatus(potholeId, payload) {
    return this.request(`/potholes/${encodeURIComponent(potholeId)}/status`, {
      method: 'PATCH',
      body: payload,
    });
  }

  mergePotholes(payload) {
    return this.request('/potholes/merge', {
      method: 'POST',
      body: payload,
    });
  }

  splitPothole(potholeId, payload) {
    return this.request(`/potholes/${encodeURIComponent(potholeId)}/split`, {
      method: 'POST',
      body: payload,
    });
  }

  getDetectionEvents(params = {}) {
    return this.request(`/detection-events${this.buildQuery(params)}`);
  }

  // ---- Evidence (Bearer-Blob ONLY, never query-string JWT) ----
  async fetchEvidenceBlobUrl(evidenceId) {
    const token = this.getToken();
    const res = await fetch(
      `${this.baseUrl}/evidence/${encodeURIComponent(evidenceId)}/file`,
      {
        method: 'GET',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      }
    );

    if (res.status === 401) {
      this.clearSession();
      if (typeof this.onUnauthorized === 'function') {
        this.onUnauthorized();
      }
    }

    if (!res.ok) {
      const err = new Error(`Evidence load failed (HTTP ${res.status})`);
      err.status = res.status;
      throw err;
    }

    const blob = await res.blob();
    return URL.createObjectURL(blob);
  }

  // ---- Devices ----
  getDevices() {
    return this.request('/devices');
  }

  registerDevice(payload) {
    return this.request('/devices/register', {
      method: 'POST',
      body: payload,
    });
  }

  // ---- Analytics ----
  getAnalyticsSummary(params = {}) {
    return this.request(`/analytics/summary${this.buildQuery(params)}`);
  }

  getGeoDistribution(params = {}) {
    return this.request(`/analytics/geo-distribution${this.buildQuery(params)}`);
  }

  // ---- Exports ----
  async downloadExport(kind, filters = {}) {
    const allowed = new Set(['csv', 'xlsx', 'pdf', 'images']);
    if (!allowed.has(kind)) {
      throw new Error(`Unsupported export type: ${kind}`);
    }
    const qs = this.buildQuery({
      date_from: filters.date_from,
      date_to: filters.date_to,
      area_zone: filters.area_zone,
      device_id: filters.device_id,
      status: filters.status,
      verification_status: filters.verification_status,
      severity: filters.severity,
    });

    const { blob, headers } = await this.request(`/exports/${kind}${qs}`, {
      method: 'GET',
      responseType: 'blob',
    });

    const extMap = { csv: 'csv', xlsx: 'xlsx', pdf: 'pdf', images: 'zip' };
    let filename = `rtqi_potholes_export.${extMap[kind]}`;
    const disp = headers.get('content-disposition') || '';
    const match = disp.match(/filename="?([^"]+)"?/i);
    if (match && match[1]) {
      filename = match[1];
    }

    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1500);
    return filename;
  }

  // ---- Audit Logs ----
  getAuditLogs(params = {}) {
    return this.request(`/audit-logs${this.buildQuery(params)}`);
  }
}

export const api = new ApiClient('/api/v1');

/**
 * Helper to extract an array from either a raw array or `{ items: [...] }` / `{ results: [...] }`
 */
export function unwrapList(payload, fallbackKey = 'items') {
  if (Array.isArray(payload)) return payload;
  if (payload && Array.isArray(payload[fallbackKey])) return payload[fallbackKey];
  if (payload && Array.isArray(payload.items)) return payload.items;
  if (payload && Array.isArray(payload.results)) return payload.results;
  if (payload && Array.isArray(payload.data)) return payload.data;
  return [];
}

/**
 * Format UTC ISO-8601 string into clean local display string.
 */
export function formatLocalTime(isoString) {
  if (!isoString) return '—';
  const d = new Date(isoString);
  if (Number.isNaN(d.getTime())) return String(isoString);
  return d.toLocaleString();
}

export function escapeHtml(str) {
  if (str === null || str === undefined) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

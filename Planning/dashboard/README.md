# RTQI Pothole Detection & Municipal GIS Dashboard (`dashboard/`)

Zero-build-step Vanilla HTML5 + CSS3 + ES6 Modules web application served statically by the FastAPI central server at `/`.

## File Structure

- `index.html` — Responsive dashboard shell, login overlay, 10 KPI cards, Map & Potholes workspace, Analytics charts & export buttons, Devices & Health view, Audit & Users view, and Pothole Detail / Device Registration modals.
- `css/styles.css` — Responsive CSS3 layout, high-contrast status/verification/severity badges, drawer, and modal styles.
- `js/api.js` — Centralized `/api/v1` REST client, `Authorization: Bearer` header handling, `URL.createObjectURL(blob)` evidence fetching, and authenticated blob downloads for CSV/XLSX/PDF/ZIP exports.
- `js/map.js` — Interactive Leaflet 1.9.4 GIS map with MarkerCluster 1.5.3, Heat 0.2.0 overlay, status-colored markers, coordinate/ID search, map-bounds filtering, graceful offline table fallback, and strict separation of `latitude === null || longitude === null` records into the dedicated **Unlocated Potholes** drawer.
- `js/pothole_detail.js` — Detail modal with Bearer-blob evidence gallery (revoking object URLs on close), mini-map & GNSS accuracy context (`hdop`, `satellites_used`, `location_accuracy_m`, `location_assignment_method`), detection history, status/audit trail, and RBAC-gated management actions (`operator` maintenance vs `reviewer`/`admin` verify/reject/merge/split).
- `js/analytics.js` — Chart.js 4.4.4 analytics charts with automatic tabular fallback when offline, plus authenticated report/ZIP export triggers.
- `js/devices.js` — Fleet telemetry health cards & table (CPU/GPU/RAM/temp, storage, camera/GPS status, inference FPS/latency, upload queue, software/model versions) and Admin device registration modal.
- `js/app.js` — Application lifecycle, authentication session management, 10 KPI updates, filter state, audit log viewer, and admin user management.

## Security & Privacy Guarantees

1. **No Query-String JWTs:** Evidence images (`GET /api/v1/evidence/{evidence_id}/file`) are always requested via `fetch()` with `Authorization: Bearer <token>` and rendered via `URL.createObjectURL(blob)`, revoked when popups/modals close.
2. **Role-Based UI Gating:**
   - `viewer`: Read-only access; `original` evidence variant hidden.
   - `operator`: Maintenance workflow updates (`open`, `in_progress`, `resolved`, `reopened`, `remarks`, `maintenance_notes`); `original` evidence hidden.
   - `reviewer`: Verification (`verified`/`rejected`/`disputed`), `verified_physical_severity`, merge/split operations, audit logs, and `original` evidence access.
   - `admin`: Full reviewer capabilities plus device registration and user management.
3. **Unlocated Potholes:** Records without valid GPS fixes (`latitude === null || longitude === null`) are never passed to Leaflet marker/heat layers and remain inspectable and verifiable in the **Unlocated Potholes** drawer.

## Running

Start the FastAPI backend from `server/` (which mounts `../dashboard` at `/`):

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

Then open `http://localhost:8000/` in your browser.

/**
 * analytics.js — Chart.js Analytics Visualizations, Tabular Fallbacks & Export Controls.
 */

import { api, escapeHtml, formatLocalTime } from './api.js';

export class AnalyticsController {
  constructor(options = {}) {
    this.onNotify = options.onNotify || (() => {});
    this.onInspectPothole = options.onInspectPothole || (() => {});
    this._charts = new Map();
  }

  isChartAvailable() {
    return typeof window !== 'undefined' && typeof window.Chart !== 'undefined';
  }

  destroyCharts() {
    for (const chart of this._charts.values()) {
      try {
        chart.destroy();
      } catch (_) {
        // Ignore
      }
    }
    this._charts.clear();
  }

  _upsertChart(canvasId, config, fallbackHtml) {
    const canvas = document.getElementById(canvasId);
    if (!canvas) return;
    const parent = canvas.parentElement;

    if (!this.isChartAvailable()) {
      canvas.classList.add('hidden');
      let fb = parent.querySelector('.chart-fallback');
      if (!fb) {
        fb = document.createElement('div');
        fb.className = 'chart-fallback';
        fb.style.overflow = 'auto';
        fb.style.maxHeight = '250px';
        parent.appendChild(fb);
      }
      fb.innerHTML = fallbackHtml;
      return;
    }

    canvas.classList.remove('hidden');
    const oldFb = parent.querySelector('.chart-fallback');
    if (oldFb) oldFb.remove();

    if (this._charts.has(canvasId)) {
      this._charts.get(canvasId).destroy();
    }

    const ChartCtor = window.Chart;
    const chart = new ChartCtor(canvas.getContext('2d'), config);
    this._charts.set(canvasId, chart);
  }

  render(summary, geoData) {
    if (!summary) return;

    const statusBanner = document.getElementById('analytics-offline-notice');
    if (statusBanner) {
      statusBanner.classList.toggle('hidden', this.isChartAvailable());
    }

    // 1. Daily detection counts
    const daily = summary.daily_counts || [];
    this._upsertChart(
      'chart-daily-counts',
      {
        type: 'bar',
        data: {
          labels: daily.map((d) => d.date),
          datasets: [
            { label: 'Events', data: daily.map((d) => d.events), backgroundColor: '#2563eb' },
            { label: 'Unique Potholes', data: daily.map((d) => d.potholes), backgroundColor: '#0284c7' },
          ],
        },
        options: { responsive: true, maintainAspectRatio: false },
      },
      this._simpleTable(['Date', 'Events', 'Potholes'], daily.map((d) => [d.date, d.events, d.potholes]))
    );

    // 2. Monthly trends
    const monthly = summary.monthly_trends || [];
    this._upsertChart(
      'chart-monthly-trends',
      {
        type: 'line',
        data: {
          labels: monthly.map((m) => m.month),
          datasets: [
            {
              label: 'Detection Events',
              data: monthly.map((m) => m.events),
              borderColor: '#2563eb',
              tension: 0.25,
            },
            {
              label: 'Unique Potholes',
              data: monthly.map((m) => m.potholes),
              borderColor: '#16a34a',
              tension: 0.25,
            },
          ],
        },
        options: { responsive: true, maintainAspectRatio: false },
      },
      this._simpleTable(['Month', 'Events', 'Potholes'], monthly.map((m) => [m.month, m.events, m.potholes]))
    );

    // 3. Verified vs Unverified
    const vvu = summary.verified_vs_unverified || {};
    const vLabels = ['Verified', 'Unverified', 'Rejected', 'Disputed'];
    const vVals = [
      vvu.verified || 0,
      vvu.unverified || 0,
      vvu.rejected || 0,
      vvu.disputed || 0,
    ];
    this._upsertChart(
      'chart-verified-status',
      {
        type: 'doughnut',
        data: {
          labels: vLabels,
          datasets: [
            {
              data: vVals,
              backgroundColor: ['#16a34a', '#d97706', '#64748b', '#7c3aed'],
            },
          ],
        },
        options: { responsive: true, maintainAspectRatio: false },
      },
      this._simpleTable(['Verification', 'Count'], vLabels.map((l, i) => [l, vVals[i]]))
    );

    // 4. Resolved vs Unresolved
    const rvr = summary.resolved_vs_unresolved || {};
    const rLabels = ['Resolved', 'Unresolved'];
    const rVals = [rvr.resolved || 0, rvr.unresolved || 0];
    this._upsertChart(
      'chart-resolved-status',
      {
        type: 'doughnut',
        data: {
          labels: rLabels,
          datasets: [{ data: rVals, backgroundColor: ['#16a34a', '#dc2626'] }],
        },
        options: { responsive: true, maintainAspectRatio: false },
      },
      this._simpleTable(['Resolution', 'Count'], rLabels.map((l, i) => [l, rVals[i]]))
    );

    // 5. Confidence Distribution
    const hist = summary.confidence_histogram || [];
    this._upsertChart(
      'chart-confidence-dist',
      {
        type: 'bar',
        data: {
          labels: hist.map((b) => b.bucket),
          datasets: [
            {
              label: 'Detections',
              data: hist.map((b) => b.count),
              backgroundColor: '#7c3aed',
            },
          ],
        },
        options: { responsive: true, maintainAspectRatio: false },
      },
      this._simpleTable(['Confidence Bucket', 'Count'], hist.map((b) => [b.bucket, b.count]))
    );

    // 6. Device Performance
    const devPerf = summary.device_performance || [];
    this._upsertChart(
      'chart-device-perf',
      {
        type: 'bar',
        data: {
          labels: devPerf.map((d) => d.device_id),
          datasets: [
            {
              label: 'Detection Events',
              data: devPerf.map((d) => d.event_count),
              backgroundColor: '#0284c7',
            },
            {
              label: 'Upload Queue',
              data: devPerf.map((d) => d.upload_queue_size || 0),
              backgroundColor: '#ea580c',
            },
          ],
        },
        options: { responsive: true, maintainAspectRatio: false },
      },
      this._simpleTable(
        ['Device', 'Events', 'Avg Conf', 'Queue'],
        devPerf.map((d) => [
          d.device_id,
          d.event_count,
          d.avg_confidence != null ? (d.avg_confidence * 100).toFixed(1) + '%' : '—',
          d.upload_queue_size || 0,
        ])
      )
    );

    // 7. Area-wise statistics table & Geo-density summary
    this._renderAreaAndRepeatTables(summary, geoData);
  }

  _renderAreaAndRepeatTables(summary, geoData) {
    const areaTbody = document.getElementById('analytics-area-tbody');
    if (areaTbody) {
      const areas = summary.area_stats || [];
      const geoAreas = new Map(((geoData && geoData.areas) || []).map((a) => [a.area_zone, a]));
      areaTbody.innerHTML =
        areas
          .map((a) => {
            const g = geoAreas.get(a.area_zone);
            const center =
              g && g.center_lat != null && g.center_lon != null
                ? `${Number(g.center_lat).toFixed(4)}, ${Number(g.center_lon).toFixed(4)}`
                : '—';
            return `
              <tr>
                <td><strong>${escapeHtml(a.area_zone || 'Unspecified')}</strong></td>
                <td>${escapeHtml(a.total_potholes)}</td>
                <td>${escapeHtml(a.verified)}</td>
                <td>${escapeHtml(a.resolved)}</td>
                <td>${escapeHtml(a.high_critical)}</td>
                <td>${escapeHtml(center)}</td>
              </tr>
            `;
          })
          .join('') || '<tr><td colspan="6">No area statistics available yet.</td></tr>';
    }

    const repeatTbody = document.getElementById('analytics-repeat-tbody');
    if (repeatTbody) {
      const repeats = summary.repeat_observations || [];
      repeatTbody.innerHTML =
        repeats
          .map(
            (r) => `
          <tr>
            <td><strong>${escapeHtml(r.pothole_code)}</strong></td>
            <td>${escapeHtml(r.observation_count)}</td>
            <td><span class="badge badge-status-${escapeHtml(r.status)}">${escapeHtml(r.status)}</span></td>
            <td>${escapeHtml(r.area_zone || '—')}</td>
            <td><button type="button" class="btn btn-sm btn-primary" data-repeat-inspect="${escapeHtml(r.pothole_id)}">Inspect</button></td>
          </tr>
        `
          )
          .join('') || '<tr><td colspan="5">No repeat pothole observations recorded yet.</td></tr>';

      repeatTbody.querySelectorAll('[data-repeat-inspect]').forEach((btn) => {
        btn.addEventListener('click', () => {
          this.onInspectPothole(btn.getAttribute('data-repeat-inspect'));
        });
      });
    }

    const devPerfTbody = document.getElementById('analytics-device-tbody');
    if (devPerfTbody) {
      const perf = summary.device_performance || [];
      devPerfTbody.innerHTML =
        perf
          .map(
            (d) => `
          <tr>
            <td><strong>${escapeHtml(d.device_id)}</strong> (${escapeHtml(d.name)})</td>
            <td><span class="badge badge-dev-${escapeHtml(d.is_offline ? 'offline' : d.status)}">${escapeHtml(d.is_offline ? 'offline' : d.status)}</span></td>
            <td>${escapeHtml(d.event_count)}</td>
            <td>${d.avg_confidence != null ? (Number(d.avg_confidence) * 100).toFixed(1) + '%' : '—'}</td>
            <td>${escapeHtml(d.upload_queue_size || 0)}</td>
            <td>${escapeHtml(formatLocalTime(d.last_heartbeat_at))}</td>
          </tr>
        `
          )
          .join('') || '<tr><td colspan="6">No device telemetry recorded.</td></tr>';
    }
  }

  _simpleTable(headers, rows) {
    const ths = headers.map((h) => `<th>${escapeHtml(h)}</th>`).join('');
    const trs =
      rows
        .map((r) => `<tr>${r.map((c) => `<td>${escapeHtml(c)}</td>`).join('')}</tr>`)
        .join('') || `<tr><td colspan="${headers.length}">No data</td></tr>`;
    return `<table class="data-table"><thead><tr>${ths}</tr></thead><tbody>${trs}</tbody></table>`;
  }

  async triggerExport(kind, filters) {
    try {
      this.onNotify(`Preparing ${kind.toUpperCase()} export...`, 'info');
      const filename = await api.downloadExport(kind, filters);
      this.onNotify(`Downloaded ${filename}`, 'success');
    } catch (err) {
      this.onNotify(`Export failed: ${err.message}`, 'error');
    }
  }
}

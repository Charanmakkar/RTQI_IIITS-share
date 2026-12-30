#!/usr/bin/env python3
"""Unified upgrade script for RTQI_IIITS offline HTML portal (62 pages).
Preserves 100% of original data while unifying theme, navigation, accessibility,
search, alerts, structured JSON dashboards, and workbook links/values.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(r"c:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS\RTQI_WEBSITE")

# Monochrome stroke SVG icons (16x16, aria-hidden)
ICONS = {
    "home": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z"/></svg>',
    "hw": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 1v3M15 1v3M9 20v3M15 20v3M20 9h3M20 14h3M1 9h3M1 14h3"/></svg>',
    "sw": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>',
    "eval": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/><path d="M7 21h10M12 3v18M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/></svg>',
    "plan": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><circle cx="12" cy="12" r="6"/><circle cx="12" cy="12" r="2"/></svg>',
    "pcb": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2 2 7l10 5 10-5-10-5Z"/><path d="m2 17 10 5 10-5"/><path d="m2 12 10 5 10-5"/></svg>',
    "code": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/></svg>',
    "road": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21"/><path d="M9 3v15M15 6v15"/></svg>',
    "docs": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 19.5v-15A2.5 2.5 0 0 1 6.5 2H20v20H6.5a2.5 2.5 0 0 1 0-5H20"/></svg>',
    "search": '<svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>',
    "menu": '<svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="4" x2="20" y1="6" y2="6"/><line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="18" y2="18"/></svg>',
    "print": '<svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><path d="M6 9V3h12v6"/><rect x="6" y="14" width="12" height="8"/></svg>',
    "moon": '<svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>',
    "arrow_left": '<svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m12 19-7-7 7-7"/><path d="M19 12H5"/></svg>',
}

ALERT_ICONS = {
    "IMPORTANT": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/></svg>',
    "WARNING": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4M12 17h.01"/></svg>',
    "CAUTION": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"/><path d="M12 8v4M12 16h.01"/></svg>',
    "TIP": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6M10 22h4"/></svg>',
    "NOTE": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>',
}


def build_sidebar(prefix: str, active_key: str, footer_html: str) -> str:
    def link(key: str, href: str, icon: str, label: str, extra_cls: str = "") -> str:
        cls_parts = []
        if extra_cls:
            cls_parts.append(extra_cls)
        if key == active_key:
            cls_parts.append("active")
        cls_attr = f' class="{" ".join(cls_parts)}"' if cls_parts else ""
        curr = ' aria-current="page"' if key == active_key else ""
        return f'      <a href="{prefix}{href}"{cls_attr}{curr}><span class="nav-icon">{icon}</span>{label}</a>'

    rupee = '<span class="nav-icon-rupee" aria-hidden="true">₹</span>'
    return f"""  <aside class="sidebar" id="sidebar" aria-label="Portal navigation">
    <div class="brand">
      <a class="brand-link" href="{prefix}index.html">
        <div class="brand-badge">Dec 2026 • v2.0 Unified</div>
        <div class="brand-title">RTQI_IIITS</div>
        <p>Real-Time Quality Inspection<br>Master Engineering Portal</p>
      </a>
    </div>
    <nav class="nav" aria-label="Primary navigation">
      <div class="nav-label">Overview</div>
{link("home", "index.html", ICONS["home"], "Project Home")}
      <div class="nav-label">Full Portals (Complete)</div>
{link("hw-portal", "hw-portal/index.html", ICONS["hw"], "HW Engineering Portal", "nav-portal-hw")}
{link("sw-portal", "sw-portal/index.html", ICONS["sw"], "SW Engineering Portal", "nav-portal-sw")}
      <div class="nav-label">Platform Decisions</div>
{link("evaluation", "pages/evaluation.html", ICONS["eval"], "RPi 5 vs Jetson Nano")}
{link("rpi5-plan", "pages/rpi5-4gb-plan.html", ICONS["plan"], "RPi 5 (4 GB) Only Plan")}
      <div class="nav-label">Engineering Summaries</div>
{link("hardware", "pages/hardware.html", ICONS["pcb"], "Hardware (RPi5_HAT)")}
{link("software", "pages/software.html", ICONS["code"], "Software (RTQI_SW)")}
{link("planning", "pages/planning.html", ICONS["road"], "Planning &amp; Roadmap")}
      <div class="nav-label">Finance &amp; Library</div>
{link("budget", "pages/budget.html", rupee, "Budget &amp; Costing (INR)")}
{link("reports", "pages/reports.html", ICONS["docs"], "All Web Docs (38+14)")}
    </nav>
    <div class="sidebar-footer">{footer_html}</div>
  </aside>"""


def build_mobile_bar(prefix: str) -> str:
    return f"""<div class="mobile-bar">
  <a class="mobile-bar-title" href="{prefix}index.html">RTQI_IIITS</a>
  <div class="mobile-bar-actions">
    <button type="button" class="mobile-icon-btn" data-search-trigger aria-label="Search documentation">{ICONS["search"]}</button>
    <button type="button" class="mobile-icon-btn" data-theme-toggle data-icon-only aria-label="Toggle dark mode">{ICONS["moon"]}</button>
    <button type="button" class="menu-btn" aria-controls="sidebar" aria-expanded="false">{ICONS["menu"]}<span>Menu</span></button>
  </div>
</div>"""


def build_topbar(context_label: str) -> str:
    return f"""    <div class="topbar" role="region" aria-label="Portal controls">
      <div class="topbar-left">
        <span class="topbar-context">{context_label}</span>
      </div>
      <div class="topbar-actions">
        <button type="button" class="tb-btn tb-search" data-search-trigger aria-label="Search all 62 pages">
          <span class="tb-search-label">{ICONS["search"]}<span>Search all docs…</span></span>
          <span class="kbd">Ctrl+K</span>
        </button>
        <button type="button" class="tb-btn" data-theme-toggle aria-label="Switch to dark mode">{ICONS["moon"]}<span>Dark Mode</span></button>
        <button type="button" class="tb-btn" onclick="window.print()" aria-label="Print or save as PDF">{ICONS["print"]}<span>Print</span></button>
      </div>
    </div>"""


def detect_active_key(html_txt: str, rel: str) -> str:
    m = re.search(r'<aside class="sidebar">[\s\S]*?<a[^>]*href="([^"]+)"[^>]*class="[^"]*\bactive\b[^"]*"', html_txt)
    if not m:
        m = re.search(r'<aside class="sidebar">[\s\S]*?<a[^>]*class="[^"]*\bactive\b[^"]*"[^>]*href="([^"]+)"', html_txt)
    if m:
        href = m.group(1)
        if href.endswith("index.html") and "hw-portal" not in href and "sw-portal" not in href:
            return "home"
        if "evaluation.html" in href:
            return "evaluation"
        if "rpi5-4gb-plan.html" in href:
            return "rpi5-plan"
        if "hardware.html" in href:
            return "hardware"
        if "software.html" in href:
            return "software"
        if "planning.html" in href:
            return "planning"
        if "budget.html" in href:
            return "budget"
        if "reports.html" in href:
            return "reports"
    if rel == "index.html":
        return "home"
    if "/evaluation/" in rel:
        return "evaluation"
    if "/hardware/" in rel:
        return "hardware"
    if "/software/" in rel:
        return "software"
    if "/planning/" in rel:
        return "planning"
    if "/budget/" in rel:
        return "budget"
    return "reports"


def convert_markdown_alerts(txt: str) -> tuple[str, int]:
    count = 0

    def repl(m: re.Match) -> str:
        nonlocal count
        kind = m.group(1).upper()
        body = m.group(2).strip()
        count += 1
        cls_map = {
            "IMPORTANT": "rtqi-alert-important",
            "WARNING": "rtqi-alert-warning",
            "CAUTION": "rtqi-alert-caution",
            "TIP": "rtqi-alert-tip",
            "NOTE": "rtqi-alert-note",
        }
        icon = ALERT_ICONS.get(kind, ALERT_ICONS["NOTE"])
        return (
            f'<div class="rtqi-alert {cls_map.get(kind, "rtqi-alert-note")}" role="note">'
            f'{icon}'
            f'<div class="callout-content"><span class="callout-label">{kind}</span>{body}</div>'
            f'</div>'
        )

    pat = re.compile(r'<blockquote>\s*<p>\s*\[!(IMPORTANT|WARNING|CAUTION|TIP|NOTE)\]\s*([\s\S]*?)</p>\s*</blockquote>', re.IGNORECASE)
    return pat.sub(repl, txt), count


def status_pill(status: str) -> str:
    s = status.strip().upper()
    if s in ("PASS", "PASSED", "OK", "TRUE"):
        cls = "pill-green"
    elif s.startswith("WARN"):
        cls = "pill-amber"
    elif s.startswith("FAIL"):
        cls = "pill-red"
    else:
        cls = "pill-slate"
    return f'<span class="status-pill {cls}">{html.escape(status)}</span>'


def enhance_json_report(rel: str, txt: str) -> str:
    m = re.search(r'<code id="json-full">([\s\S]*?)</code>', txt)
    if not m:
        return txt
    raw_json_str = html.unescape(m.group(1))
    data = json.loads(raw_json_str)

    new_cards = []
    if rel.endswith("circuit-test-results.html"):
        sm = data.get("summary", {})
        tests = data.get("tests", [])
        total = sm.get("total", len(tests))
        passed = sm.get("passed", 0)
        warnings = sm.get("warnings", 0)
        failed = sm.get("failed", 0)
        overall = sm.get("overall", "PASS")
        pass_pct = (passed / total * 100) if total else 0
        warn_pct = (warnings / total * 100) if total else 0
        fail_pct = (failed / total * 100) if total else 0

        note_html = ""
        if total != 18:
            note_html = (
                f'<div class="rtqi-alert rtqi-alert-note" role="note">{ALERT_ICONS["NOTE"]}'
                f'<div class="callout-content"><span class="callout-label">Data Count Note</span>'
                f'This embedded verification JSON contains <strong>{total} test records</strong> '
                f'({passed} passed, {warnings} warnings, {failed} failed; overall {overall}). '
                f'The document title retains the historical “(18/18)” label; all {total} records are shown below unchanged.</div></div>'
            )

        rows_html = []
        for t in tests:
            tid = html.escape(str(t.get("id", "")))
            name = html.escape(str(t.get("name", "")))
            st = str(t.get("status", ""))
            measured = html.escape(str(t.get("measured", "")))
            spec = html.escape(str(t.get("spec", "")))
            notes = html.escape(str(t.get("notes", "")))
            rows_html.append(
                f'<tr><td><code>{tid}</code></td><td><strong>{name}</strong></td>'
                f'<td>{html.escape(st)}</td><td>{measured}</td><td>{spec}</td><td>{notes}</td></tr>'
            )

        new_cards.append(f"""<div class="card">
  <div class="section-head"><h2><span class="section-num">01</span>Verification Summary &amp; Board Context</h2><span class="section-sub">{html.escape(str(data.get("board", "")))} • {data.get("layers", "")}-Layer</span></div>
  <div class="grid-4" style="margin-bottom:14px;">
    <div class="kpi"><div class="val">{total}</div><div class="lbl">Total Tests</div><div class="sub">Embedded JSON records</div></div>
    <div class="kpi kpi-green"><div class="val">{passed}</div><div class="lbl">Passed</div><div class="sub">{pass_pct:.1f}% pass rate</div></div>
    <div class="kpi kpi-amber"><div class="val">{warnings}</div><div class="lbl">Warnings</div><div class="sub">Review notes below</div></div>
    <div class="kpi kpi-blue"><div class="val">{html.escape(overall)}</div><div class="lbl">Overall Status</div><div class="sub">{failed} failed</div></div>
  </div>
  <div class="status-bar-track" role="img" aria-label="{passed} passed, {warnings} warnings, {failed} failed out of {total} tests">
    <div class="status-bar-pass" style="width:{pass_pct:.2f}%"></div>
    <div class="status-bar-warn" style="width:{warn_pct:.2f}%"></div>
    <div class="status-bar-fail" style="width:{fail_pct:.2f}%"></div>
  </div>
  <p style="font-size:12.5px;color:var(--muted);margin-top:8px;"><strong>Stackup:</strong> {html.escape(str(data.get("stackup", "")))}</p>
  {note_html}
</div>
<div class="card">
  <div class="section-head"><h2><span class="section-num">02</span>Complete Test Matrix ({total} checks)</h2><span class="section-sub">Filterable &amp; sortable</span></div>
  <input type="search" class="search-box" data-table-search="#ctr-matrix" aria-label="Filter circuit test results" placeholder="Filter by test ID, subsystem, measured value, spec, or notes…">
  <div class="row-count-note" data-count-for="#ctr-matrix"></div>
  <div class="table-wrap"><table id="ctr-matrix"><thead><tr><th>ID</th><th>Test Name</th><th>Status</th><th>Measured</th><th>Specification</th><th>Notes</th></tr></thead><tbody>{"".join(rows_html)}</tbody></table></div>
</div>""")

    elif rel.endswith("final-integrity-report.html"):
        sm = data.get("summary", {})
        checks = data.get("checks", [])
        stats = data.get("stats", {})
        poc = data.get("poc", {})
        total = sm.get("total", len(checks))
        passed = sm.get("passed", 0)
        failed = sm.get("failed", 0)
        overall = poc.get("overall", "PASS")

        note_html = ""
        if total != 11:
            note_html = (
                f'<div class="rtqi-alert rtqi-alert-note" role="note">{ALERT_ICONS["NOTE"]}'
                f'<div class="callout-content"><span class="callout-label">Data Count Note</span>'
                f'This embedded integrity JSON records <strong>{total} board checks</strong> ({passed} passed, {failed} failed) plus POC subsystem checks. '
                f'The document title retains the historical “(11/11)” label; all records are displayed verbatim below.</div></div>'
            )

        check_rows = []
        for idx, c in enumerate(checks, 1):
            check_rows.append(
                f'<tr><td>{idx}</td><td><strong>{html.escape(str(c.get("check", "")))}</strong></td>'
                f'<td>{html.escape(str(c.get("status", "")))}</td><td>{html.escape(str(c.get("detail", "")))}</td></tr>'
            )

        stat_items = "".join(
            f'<div class="card-lite"><div style="font-size:11px;font-weight:700;text-transform:uppercase;color:var(--subtle);">{html.escape(str(k).replace("_", " "))}</div>'
            f'<div style="font-size:18px;font-weight:800;color:var(--teal);margin-top:3px;font-variant-numeric:tabular-nums;">{html.escape(str(v))}</div></div>'
            for k, v in stats.items()
        )

        poc_rows = []
        for key, val in poc.items():
            if key == "overall":
                continue
            if isinstance(val, list):
                for item in val:
                    if isinstance(item, dict):
                        sub = html.escape(str(item.get("subsystem", key)))
                        bus = html.escape(str(item.get("bus", item.get("detail", ""))))
                        st = str(item.get("status", ""))
                        extra = ", ".join(
                            f"{k}: {v}" for k, v in item.items()
                            if k not in ("subsystem", "bus", "status", "detail")
                        )
                        poc_rows.append(f'<tr><td><strong>{sub}</strong></td><td>{bus}</td><td>{html.escape(st)}</td><td><code>{html.escape(extra)}</code></td></tr>')
            elif isinstance(val, dict):
                sub = html.escape(str(val.get("subsystem", key)))
                st = str(val.get("status", ""))
                extra = html.escape(json.dumps(val))
                poc_rows.append(f'<tr><td><strong>{sub}</strong></td><td>POC</td><td>{html.escape(st)}</td><td><code>{extra}</code></td></tr>')

        new_cards.append(f"""<div class="card">
  <div class="section-head"><h2><span class="section-num">01</span>Integrity Audit Summary</h2><span class="section-sub">{html.escape(str(data.get("revision", "")))}</span></div>
  <div class="grid-4" style="margin-bottom:14px;">
    <div class="kpi"><div class="val">{total}</div><div class="lbl">Board Checks</div><div class="sub">Embedded JSON records</div></div>
    <div class="kpi kpi-green"><div class="val">{passed}</div><div class="lbl">Passed</div><div class="sub">100% passing</div></div>
    <div class="kpi kpi-blue"><div class="val">{failed}</div><div class="lbl">Failed</div><div class="sub">Zero critical defects</div></div>
    <div class="kpi kpi-purple"><div class="val">{html.escape(str(overall))}</div><div class="lbl">POC Overall</div><div class="sub">Driver &amp; sensor bring-up</div></div>
  </div>
  {f'<div class="grid-3" style="margin-bottom:12px;">{stat_items}</div>' if stat_items else ''}
  {note_html}
</div>
<div class="card">
  <div class="section-head"><h2><span class="section-num">02</span>Board Integrity Checks ({len(checks)})</h2><span class="section-sub">Filterable &amp; sortable</span></div>
  <input type="search" class="search-box" data-table-search="#fir-checks" aria-label="Filter integrity checks" placeholder="Filter checks or details…">
  <div class="row-count-note" data-count-for="#fir-checks"></div>
  <div class="table-wrap"><table id="fir-checks"><thead><tr><th>#</th><th>Check</th><th>Status</th><th>Detail</th></tr></thead><tbody>{"".join(check_rows)}</tbody></table></div>
</div>""")
        if poc_rows:
            new_cards.append(f"""<div class="card">
  <div class="section-head"><h2><span class="section-num">03</span>POC Subsystem Verification</h2><span class="section-sub">Simulated &amp; bring-up checks</span></div>
  <div class="table-wrap"><table><thead><tr><th>Subsystem</th><th>Bus / Interface</th><th>Status</th><th>Recorded Metrics</th></tr></thead><tbody>{"".join(poc_rows)}</tbody></table></div>
</div>""")

    elif rel.endswith("build-2layer-report.html") or rel.endswith("upgrade-v2-report.html"):
        def kv_rows(obj: dict, prefix_lbl: str = "") -> list[str]:
            out = []
            for k, v in obj.items():
                label = f"{prefix_lbl}{k}".replace("_", " ")
                if isinstance(v, dict):
                    out.extend(kv_rows(v, f"{k} → "))
                elif isinstance(v, list):
                    disp = ", ".join(f"<code>{html.escape(str(x))}</code>" for x in v) if v else "<em>None (0)</em>"
                    out.append(f'<tr><td><strong>{html.escape(label)}</strong></td><td>{disp}</td></tr>')
                else:
                    out.append(f'<tr><td><strong>{html.escape(label)}</strong></td><td><code>{html.escape(str(v))}</code></td></tr>')
            return out

        rev = data.get("revision", "Rev1_2Layer")
        sch_rows = kv_rows(data.get("schematic", {}))
        pcb_rows = kv_rows(data.get("pcb", {}))
        new_cards.append(f"""<div class="grid-2">
  <div class="card" style="margin-bottom:0;">
    <div class="section-head"><h2><span class="section-num">01</span>Schematic Updates</h2><span class="section-sub">{html.escape(str(rev))}</span></div>
    <div class="table-wrap"><table><thead><tr><th>Metric / Change</th><th>Value</th></tr></thead><tbody>{"".join(sch_rows)}</tbody></table></div>
  </div>
  <div class="card" style="margin-bottom:0;">
    <div class="section-head"><h2><span class="section-num">02</span>PCB Layout Updates</h2><span class="section-sub">Strict 2-Layer F.Cu / B.Cu</span></div>
    <div class="table-wrap"><table><thead><tr><th>Metric / Change</th><th>Value</th></tr></thead><tbody>{"".join(pcb_rows)}</tbody></table></div>
  </div>
</div>""")

    if not new_cards:
        return txt

    raw_section_num = f"{len(new_cards) + 1:02d}"
    raw_block = f"""<div class="card">
  <div class="section-head"><h2><span class="section-num">{raw_section_num}</span>Raw Verification JSON (Unmodified Source)</h2><span class="section-sub">Full verbatim record</span></div>
  <details class="raw-json-collapse">
    <summary>Complete JSON Record</summary>
    <div class="code-toolbar"><span>STRUCTURED JSON</span><button class="copy-btn" data-copy-target="#json-full">Copy All</button></div>
    <pre><code id="json-full">{m.group(1)}</code></pre>
  </details>
</div>"""

    # Replace the old Overview + Complete Verification Record cards cleanly
    pat = re.compile(
        r'<div class="card">\s*<div class="section-head"><h2><span class="section-num">01</span>Structured Overview</h2>[\s\S]*?<pre><code id="json-full">[\s\S]*?</code></pre>\s*</div>',
        re.MULTILINE,
    )
    if pat.search(txt):
        return pat.sub("\n".join(new_cards) + "\n" + raw_block, txt, count=1)
    return txt


def upgrade_reports_library(txt: str) -> str:
    # Add category filter chips bar & tag each section card / item
    if "data-doc-filter-bar" in txt:
        return txt

    cat_map = {
        "00": ("portals", "Full Portals"),
        "01": ("evaluation", "Evaluation"),
        "02": ("rpi5-hw", "RPi5_HAT HW"),
        "03": ("jetson-archive", "Jetson Archive"),
        "04": ("software", "Software"),
        "05": ("planning-budget", "Budget & Planning"),
    }

    filter_bar = """    <div class="filter-bar" data-doc-filter-bar role="group" aria-label="Filter documentation by category">
      <button type="button" class="filter-chip active" data-cat="all">All (40)</button>
      <button type="button" class="filter-chip" data-cat="portals">Portals (2)</button>
      <button type="button" class="filter-chip" data-cat="evaluation">Evaluation (2)</button>
      <button type="button" class="filter-chip" data-cat="rpi5-hw">RPi5_HAT HW (13)</button>
      <button type="button" class="filter-chip" data-cat="jetson-archive">Jetson Archive (8)</button>
      <button type="button" class="filter-chip" data-cat="software">Software (9)</button>
      <button type="button" class="filter-chip" data-cat="planning-budget">Budget &amp; Planning (6)</button>
      <span class="filter-count" data-doc-filter-count></span>
    </div>"""

    txt = re.sub(
        r'<input[^>]*id="doc-search"[^>]*>',
        '<input type="search" id="doc-search" class="search-box" aria-label="Search documentation library" placeholder="Search documentation, HW portal, SW portal, BOM, CPL, DRC, Jetson, EEPROM, YOLO, workbook, budget...">\n' + filter_bar,
        txt,
        count=1,
    )

    for num, (cat, _label) in cat_map.items():
        pat = re.compile(rf'<div class="card">(\s*<div class="section-head"><h2><span class="section-num">{num}</span>[\s\S]*?)(?=\n\s*<div class="card">|\n\s*<footer>)', re.MULTILINE)
        m = pat.search(txt)
        if m:
            inner = m.group(1).replace("data-filter-item ", f'data-filter-item data-category="{cat}" ')
            txt = txt[:m.start()] + f'<div class="card" data-filter-group="{cat}">' + inner + txt[m.end():]

    return txt


def upgrade_hub_and_docs() -> dict:
    stats = {"pages": 0, "alerts": 0, "json_enhanced": 0, "dict_fixed": 0}
    files = [ROOT / "index.html"]
    files.extend(sorted((ROOT / "pages").glob("*.html")))
    files.extend(sorted((ROOT / "pages" / "docs").rglob("*.html")))

    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        depth = len(path.relative_to(ROOT).parts) - 1
        prefix = "../" * depth
        txt = path.read_text(encoding="utf-8")

        active_key = detect_active_key(txt, rel)

        # Preserve original sidebar footer (meaningful page-specific note!)
        m_footer = re.search(r'<div class="sidebar-footer">([\s\S]*?)</div>', txt)
        footer_html = m_footer.group(1).strip() if m_footer else "<strong>Target:</strong> RPi 5 (4 / 8 GB) + RPi5_HAT<br><strong>Offline Ready:</strong> Zero Raw Files"

        # 1. Head stylesheets & theme-init (prevents flash of wrong theme)
        head_assets = (
            f'  <meta name="color-scheme" content="light dark">\n'
            f'  <link rel="stylesheet" href="{prefix}assets/css/tokens.css">\n'
            f'  <link rel="stylesheet" href="{prefix}assets/css/style.css">\n'
            f'  <script src="{prefix}assets/js/theme-init.js"></script>'
        )
        txt = re.sub(r'[ \t]*<link rel="stylesheet" href="[^"]*tokens\.css">\s*', '', txt)
        txt = re.sub(r'[ \t]*<script src="[^"]*theme-init\.js"></script>\s*', '', txt)
        txt = re.sub(r'[ \t]*<meta name="color-scheme" content="light dark">\s*', '', txt)
        txt = re.sub(r'[ \t]*<link rel="stylesheet" href="[^"]*assets/css/style\.css">', head_assets, txt, count=1)

        # 2. Skip link + Mobile bar
        txt = re.sub(r'<a class="skip-link"[^>]*>.*?</a>\s*', '', txt)
        skip_and_mobile = f'<a class="skip-link" href="#main-content">Skip to main content</a>\n{build_mobile_bar(prefix)}'
        txt = re.sub(r'<div class="mobile-bar">[\s\S]*?</div>\s*(?=<div class="app">)', skip_and_mobile + '\n', txt, count=1)

        # 3. Unified sidebar
        txt = re.sub(r'[ \t]*<aside class="sidebar"[\s\S]*?</aside>', build_sidebar(prefix, active_key, footer_html), txt, count=1)

        # 4. Topbar & accessible <main id="main-content" tabindex="-1">
        m_title = re.search(r'<title>([\s\S]*?)</title>', txt)
        page_label = html.unescape(m_title.group(1)).replace(" — RTQI_IIITS", "").strip() if m_title else "RTQI_IIITS Portal"
        context_label = html.escape(page_label)
        txt = re.sub(r'[ \t]*<div class="topbar" role="region" aria-label="Portal controls">[\s\S]*?<span>Print</span></button>\s*</div>\s*</div>\s*', '', txt)
        txt = re.sub(
            r'<main class="main"[^>]*>\s*',
            f'<main class="main" id="main-content" tabindex="-1">\n{build_topbar(context_label)}\n    ',
            txt,
            count=1,
        )

        # 5. Heading hierarchy: hero <h2> -> <h1> and demote .doc-body headings if it contains <h1>
        def hero_h1(match: re.Match) -> str:
            block = match.group(0)
            return re.sub(r'<h2>([\s\S]*?)</h2>', r'<h1>\1</h1>', block, count=1)
        txt = re.sub(r'<header class="hero[^"]*">[\s\S]*?</header>', hero_h1, txt, count=1)

        def demote_doc_body(match: re.Match) -> str:
            body = match.group(2)
            if "<h1" not in body:
                return match.group(0)
            for lvl in (5, 4, 3, 2, 1):
                body = re.sub(rf'<h{lvl}(\b[^>]*)>', rf'<h{lvl+1}\1>', body)
                body = re.sub(rf'</h{lvl}>', rf'</h{lvl+1}>', body)
            return match.group(1) + body + match.group(3)
        txt = re.sub(r'(<div class="card doc-body">)([\s\S]*?)(</div>\s*<footer>)', demote_doc_body, txt, count=1)

        # 6. Aria labels on search inputs & table filters
        txt = re.sub(
            r'(<input[^>]*class="search-box"[^>]*)(?<!aria-label=")>',
            lambda mm: mm.group(0) if 'aria-label=' in mm.group(1) else (
                mm.group(1) + f' aria-label="{html.escape(re.search(r"placeholder=\"([^\"]+)\"", mm.group(1)).group(1) if re.search(r"placeholder=\"([^\"]+)\"", mm.group(1)) else "Filter table rows")}">'
            ),
            txt,
        )

        # 7. Convert unconverted markdown alerts
        txt, n_alerts = convert_markdown_alerts(txt)
        stats["alerts"] += n_alerts

        # 8. Fix raw Python dict manufacturer strings in BOMs
        if "{&#x27;manufacturer&#x27;: u&#x27;GCT&#x27;}" in txt:
            txt = txt.replace(
                "<td>{&#x27;manufacturer&#x27;: u&#x27;GCT&#x27;}</td>",
                '<td><span title="Raw source: {&#x27;manufacturer&#x27;: u&#x27;GCT&#x27;}">GCT</span></td>',
            )
            stats["dict_fixed"] += 1

        # 9. Enhance JSON verification reports
        if rel in (
            "pages/docs/hardware/circuit-test-results.html",
            "pages/docs/hardware/final-integrity-report.html",
            "pages/docs/hardware/build-2layer-report.html",
            "pages/docs/hardware/upgrade-v2-report.html",
        ):
            before = txt
            txt = enhance_json_report(rel, txt)
            if txt != before:
                stats["json_enhanced"] += 1

        # 10. Enhance reports library with category filter chips
        if rel == "pages/reports.html":
            txt = upgrade_reports_library(txt)

        # 11. Inject shared search-index.js + portal-core.js before app.js
        scripts = (
            f'<script src="{prefix}assets/js/search-index.js"></script>\n'
            f'<script src="{prefix}assets/js/portal-core.js"></script>\n'
            f'<script src="{prefix}assets/js/app.js"></script>'
        )
        txt = re.sub(r'<script src="[^"]*search-index\.js"></script>\s*', '', txt)
        txt = re.sub(r'<script src="[^"]*portal-core\.js"></script>\s*', '', txt)
        txt = re.sub(r'<script src="[^"]*assets/js/app\.js"></script>', scripts, txt, count=1)

        path.write_text(txt, encoding="utf-8")
        stats["pages"] += 1

    return stats


def build_formula_eval_map() -> tuple[dict[tuple[str, str], str], dict[str, str]]:
    """Extract evaluated formula values & sheet-id map from the formula-evaluated workbook."""
    wb_path = ROOT / "pages" / "docs" / "planning" / "pothole-detection-system-technical-workbook.html"
    txt = wb_path.read_text(encoding="utf-8")
    eval_map: dict[tuple[str, str], str] = {}
    sheet_sections = re.findall(
        r'<div class="card sheet-section" id="([^"]+)">\s*<div class="section-head">\s*<h2><span class="section-num">\d+</span>([^<]+)</h2>([\s\S]*?)(?=<div class="card sheet-section"|<footer>)',
        txt,
    )
    for _sid, sname, body in sheet_sections:
        sname_clean = html.unescape(sname).strip()
        for m in re.finditer(r'<td[^>]*data-formula="([^"]+)"[^>]*>([\s\S]*?)</td>', body):
            f_raw = html.unescape(m.group(1)).strip()
            val_html = m.group(2).strip()
            val_text = re.sub(r'<[^>]+>', '', val_html).strip()
            if not f_raw.startswith("=HYPERLINK("):
                eval_map[(sname_clean, f_raw)] = val_text
    return eval_map, {}


def upgrade_hw_workbook(txt: str) -> tuple[str, int, int]:
    eval_map, _ = build_formula_eval_map()

    # Build sheet name -> hw-portal tab id map
    tab_map: dict[str, str] = {}
    for m in re.finditer(r'<button class="wb-tab[^"]*" type="button" data-sheet="([^"]+)">([^<]+)</button>', txt):
        tab_map[html.unescape(m.group(2)).strip()] = m.group(1)

    hyperlinks_fixed = 0
    formulas_fixed = 0

    def fix_panel(pm: re.Match) -> str:
        nonlocal hyperlinks_fixed, formulas_fixed
        pid = pm.group(1)
        title = html.unescape(pm.group(2)).strip()
        body = pm.group(3)

        def cell_repl(cm: re.Match) -> str:
            nonlocal hyperlinks_fixed, formulas_fixed
            raw = html.unescape(cm.group(1)).strip()
            # 1. Hyperlink formulas -> clickable sheet tab links
            hm = re.match(r'^=HYPERLINK\("#\'?([^\'!"]+)\'?!A\d+"\s*,\s*"([^"]+)"\)$', raw)
            if hm:
                target_name = hm.group(1).strip()
                label = hm.group(2).strip()
                target_id = tab_map.get(target_name)
                if target_id:
                    hyperlinks_fixed += 1
                    return f'<td><a href="#{target_id}" class="wb-jump" data-sheet-target="{target_id}" title="Jump to {html.escape(target_name)} sheet">{html.escape(label)} →</a></td>'
            # 2. Skip Python version pins like ==3.6
            if raw.startswith("=="):
                return cm.group(0)
            # 3. Real Excel formulas -> evaluated value from formula-evaluated workbook
            if raw.startswith("="):
                val = eval_map.get((title, raw))
                if val is not None:
                    formulas_fixed += 1
                    return f'<td data-formula="{html.escape(raw)}" title="Formula: {html.escape(raw)}"><strong>{html.escape(val)}</strong></td>'
            return cm.group(0)

        new_body = re.sub(r'<td>(=[^<]+)</td>', cell_repl, body)
        return f'<section class="wb-panel{pm.group(0).split("wb-panel", 1)[1].split(">", 1)[0]}><h2>{pm.group(2)}</h2>{new_body}</section>'

    txt = re.sub(
        r'<section class="wb-panel([^"]*)" id="([^"]+)"><h2>([^<]+)</h2>([\s\S]*?)</section>',
        lambda m: fix_panel_with_cls(m, eval_map, tab_map, counter := {"h": 0, "f": 0}) or _apply_cnt(counter, None),
        txt,
    )
    return txt, hyperlinks_fixed, formulas_fixed


def fix_panel_with_cls(m: re.Match, eval_map: dict, tab_map: dict, counter: dict) -> str:
    cls_extra = m.group(1)
    pid = m.group(2)
    title = html.unescape(m.group(3)).strip()
    body = m.group(4)

    def cell_repl(cm: re.Match) -> str:
        raw = html.unescape(cm.group(1)).strip()
        hm = re.match(r'^=HYPERLINK\("#\'?([^\'!"]+)\'?!A\d+"\s*,\s*"([^"]+)"\)$', raw)
        if hm:
            target_name = hm.group(1).strip()
            label = hm.group(2).strip()
            target_id = tab_map.get(target_name)
            if target_id:
                counter["h"] += 1
                clean_label = label.replace("<- ", "← ")
                return f'<td><a href="#{target_id}" class="wb-jump" data-sheet-target="{target_id}" title="Jump to {html.escape(target_name)} sheet">{html.escape(clean_label)}</a></td>'
        if raw.startswith("=="):
            return cm.group(0)
        if raw.startswith("="):
            val = eval_map.get((title, raw))
            if val is not None:
                counter["f"] += 1
                return f'<td data-formula="{html.escape(raw)}" title="Formula: {html.escape(raw)}"><strong>{html.escape(val)}</strong></td>'
        return cm.group(0)

    new_body = re.sub(r'<td>(=[^<]+)</td>', cell_repl, body)
    return f'<section class="wb-panel{cls_extra}" id="{pid}"><h2>{m.group(3)}</h2>{new_body}</section>'


def upgrade_hw_portal() -> dict:
    eval_map, _ = build_formula_eval_map()
    stats = {"pages": 0, "wb_links": 0, "wb_formulas": 0}
    files = [ROOT / "hw-portal" / "index.html"]
    files.extend(sorted((ROOT / "hw-portal" / "pages").glob("*.html")))

    for path in files:
        is_root = path.parent.name == "hw-portal"
        hw_prefix = "" if is_root else "../"
        root_prefix = "../" if is_root else "../../"
        txt = path.read_text(encoding="utf-8")

        # 1. Head tokens + theme-init
        head_assets = (
            f'  <meta name="color-scheme" content="light dark">\n'
            f'  <link rel="stylesheet" href="{root_prefix}assets/css/tokens.css">\n'
            f'  <link rel="stylesheet" href="{hw_prefix}css/styles.css">\n'
            f'  <script src="{root_prefix}assets/js/theme-init.js"></script>'
        )
        txt = re.sub(r'[ \t]*<link rel="stylesheet" href="[^"]*tokens\.css">\s*', '', txt)
        txt = re.sub(r'[ \t]*<script src="[^"]*theme-init\.js"></script>\s*', '', txt)
        txt = re.sub(r'[ \t]*<meta name="color-scheme" content="light dark">\s*', '', txt)
        txt = re.sub(r'[ \t]*<link rel="stylesheet" href="(?:\.\./)?css/styles\.css">', head_assets, txt, count=1)

        # 2. Skip link + ARIA on bridge bar
        txt = re.sub(r'<a class="skip-link"[^>]*>.*?</a>\s*', '', txt)
        if '<nav class="rtqi-master-bridge"' in txt:
            txt = txt.replace(
                '<nav class="rtqi-master-bridge"',
                '<a class="skip-link" href="#main-content">Skip to main content</a>\n<nav class="rtqi-master-bridge"',
                1,
            )
        else:
            txt = re.sub(
                r'<div class="rtqi-master-bridge">',
                '<a class="skip-link" href="#main-content">Skip to main content</a>\n<nav class="rtqi-master-bridge" aria-label="RTQI Master Hub navigation">',
                txt,
                count=1,
            )
            txt = re.sub(
                r'(<nav class="rtqi-master-bridge"[\s\S]*?Docs Library</a>\s*</div>\s*</div>\s*)</div>',
                r'\1</nav>',
                txt,
                count=1,
            )

        # 3. Consistent Hardware dropdown menu on ALL 13 HW portal pages
        cur_name = path.name
        def dlink(href_name: str, label: str) -> str:
            act = ' class="active" aria-current="page"' if cur_name == href_name else ""
            return f'          <a href="{hw_prefix}pages/{href_name}"{act}>{label}</a>'

        hw_menu = "\n".join([
            dlink("hardware-discovery.html", "Phase 0 Hardware Discovery"),
            dlink("hardware-review.html", "Rev2_Prod Hardware Review"),
            dlink("schematic-circuit-analysis.html", "Schematic &amp; DNP Impact Analysis"),
            dlink("pcb-mechanical-fit.html", "PCB Dimensions &amp; Jetson Fit"),
            dlink("jetson-bringup.html", "Jetson Nano B01 Bring-up"),
            dlink("migration.html", "Pi to Jetson Migration"),
        ])
        txt = re.sub(
            r'(<button class="nav-dropdown-btn[^"]*" type="button">Hardware ▾</button>\s*<div class="nav-dropdown-menu">)[\s\S]*?(</div>)',
            rf'\1\n{hw_menu}\n        \2',
            txt,
            count=1,
        )

        # 4. Ensure <main id="main-content" tabindex="-1"> exists on every page
        if '<main ' in txt:
            txt = re.sub(r'<main ([^>]*?)>', lambda m: f'<main {re.sub(r"id=\"[^\"]*\"|tabindex=\"[^\"]*\"", "", m.group(1)).strip()} id="main-content" tabindex="-1">', txt, count=1)
        elif cur_name in ("diagrams.html", "workbook.html"):
            txt = re.sub(r'<div class="container">', '<main class="container" id="main-content" tabindex="-1">', txt, count=1)
            txt = re.sub(r'</div>\s*(?=\s*<footer class="site-footer">)', '</main>\n  ', txt, count=1)

        # 5. Add clean theme-aware classes for schematic-circuit-analysis inline figures
        if cur_name == "schematic-circuit-analysis.html":
            txt = txt.replace(
                'style="margin:0;border:1px solid rgba(148,163,184,0.28);border-radius:10px;overflow:hidden;background:#f8fafc;"',
                'class="render-fig"',
            )
            txt = txt.replace(
                ' style="padding:0.45rem 0.7rem;font-size:0.8rem;color:#0f172a;font-weight:600;"',
                '',
            )

        # 6. Upgrade workbook raw =HYPERLINK and Excel formulas with real links + evaluated values
        if cur_name == "workbook.html":
            tab_map: dict[str, str] = {}
            for m in re.finditer(r'<button class="wb-tab[^"]*" type="button" data-sheet="([^"]+)">([^<]+)</button>', txt):
                tab_map[html.unescape(m.group(2)).strip()] = m.group(1)
            counter = {"h": 0, "f": 0}
            txt = re.sub(
                r'<section class="wb-panel([^"]*)" id="([^"]+)"><h2>([^<]+)</h2>([\s\S]*?)</section>',
                lambda m: fix_panel_with_cls(m, eval_map, tab_map, counter),
                txt,
            )
            stats["wb_links"] += counter["h"]
            stats["wb_formulas"] += counter["f"]
            # Update explanatory subtitle if desired (keep factual!)
            if "Hover over dotted" not in txt:
                txt = txt.replace(
                    '<div class="wb-controls">',
                    '<p style="font-size:0.88rem;color:var(--muted);margin:0 0 12px;">Click any <strong>Open Sheet</strong> link to jump straight between tabs, or hover over any dotted calculated cell to inspect the underlying Excel formula.</p>\n  <div class="wb-controls">',
                    1,
                )

        # 7. Ensure theme button uses unified core handler attributes
        txt = re.sub(
            r'<button class="theme-toggle" id="theme-toggle" type="button">[^<]*</button>',
            '<button class="theme-toggle" id="theme-toggle" data-theme-toggle type="button" aria-label="Switch to dark mode">Dark Mode</button>',
            txt,
            count=1,
        )

        # 8. Replace hw-portal search-index.js with master unified search-index.js + portal-core.js
        scripts = (
            f'<script src="{root_prefix}assets/js/search-index.js"></script>\n'
            f'  <script src="{root_prefix}assets/js/portal-core.js"></script>\n'
            f'  <script src="{hw_prefix}js/main.js"></script>'
        )
        txt = re.sub(r'[ \t]*<script src="[^"]*assets/js/search-index\.js"></script>\s*', '', txt)
        txt = re.sub(r'[ \t]*<script src="[^"]*assets/js/portal-core\.js"></script>\s*', '', txt)
        txt = re.sub(r'[ \t]*<script src="(?:\.\./)?js/search-index\.js"></script>\s*', '', txt)
        txt = re.sub(r'[ \t]*<script src="(?:\.\./)?js/main\.js"></script>', scripts, txt, count=1)

        path.write_text(txt, encoding="utf-8")
        stats["pages"] += 1

    return stats


def upgrade_sw_portal() -> None:
    path = ROOT / "sw-portal" / "index.html"
    txt = path.read_text(encoding="utf-8")

    # 1. Head assets: tokens + styles + theme-init
    head_assets = (
        '  <meta name="color-scheme" content="light dark" />\n'
        '  <link rel="stylesheet" href="../assets/css/tokens.css" />\n'
        '  <link rel="stylesheet" href="styles.css" />\n'
        '  <script src="../assets/js/theme-init.js"></script>'
    )
    txt = re.sub(r'[ \t]*<link rel="stylesheet" href="\.\./assets/css/tokens\.css" />\s*', '', txt)
    txt = re.sub(r'[ \t]*<script src="\.\./assets/js/theme-init\.js"></script>\s*', '', txt)
    txt = re.sub(r'[ \t]*<meta name="color-scheme" content="light dark" />\s*', '', txt)
    txt = re.sub(r'[ \t]*<link rel="stylesheet" href="styles\.css" />', head_assets, txt, count=1)

    # 2. Skip link + Mobile bar
    skip_and_mobile = f"""<a class="skip-link" href="#main-content">Skip to main content</a>
  <div class="sw-mobile-bar">
    <strong>RTQI_SW Docs</strong>
    <div style="display:flex;gap:6px;">
      <button type="button" class="sw-mobile-btn" data-search-trigger aria-label="Search all docs">{ICONS["search"]}</button>
      <button type="button" class="sw-mobile-btn" data-theme-toggle data-icon-only aria-label="Toggle dark mode">{ICONS["moon"]}</button>
      <button type="button" class="sw-mobile-btn" id="swMenuToggle" aria-controls="swSidebar" aria-expanded="false">{ICONS["menu"]}<span>Menu</span></button>
    </div>
  </div>"""
    txt = re.sub(r'<body>\s*', f'<body>\n  {skip_and_mobile}\n  ', txt, count=1)

    # 3. Sidebar: id, div brand (not h1), crisp SVG icons in master nav, Search + Theme buttons
    txt = txt.replace('<aside class="sidebar">', '<aside class="sidebar" id="swSidebar" aria-label="Software documentation navigation">', 1)
    txt = txt.replace('<h1>RTQI_SW</h1>', '<div class="brand-title">RTQI_SW</div>', 1)

    master_nav = f"""<div class="rtqi-master-nav">
      <div class="mn-title">RTQI_IIITS Master Hub</div>
      <a class="mn-primary" href="../index.html">{ICONS["arrow_left"]}<span>Master Home</span></a>
      <a href="../hw-portal/index.html">{ICONS["hw"]}<span>HW Engineering Portal</span></a>
      <a href="../pages/evaluation.html">{ICONS["eval"]}<span>RPi 5 vs Jetson</span></a>
      <a href="../pages/rpi5-4gb-plan.html">{ICONS["plan"]}<span>RPi 5 (4 GB) Plan</span></a>
      <a href="../pages/reports.html">{ICONS["docs"]}<span>Full Docs Library</span></a>
    </div>"""
    txt = re.sub(r'<div class="rtqi-master-nav">[\s\S]*?</div>(?=\s*<input id="docSearch")', master_nav, txt, count=1)
    txt = txt.replace(
        '<input id="docSearch" class="search-box" type="search" placeholder="Filter documentation..." />',
        '<input id="docSearch" class="search-box" type="search" aria-label="Filter software documentation sections" placeholder="Filter SW sections..." />',
    )

    sidebar_actions = f"""<div class="sidebar-actions">
      <button type="button" class="theme-btn" data-search-trigger aria-label="Search all 62 pages">{ICONS["search"]}<span>Global Search (Ctrl+K)</span></button>
      <button id="themeToggle" data-theme-toggle type="button" class="theme-btn" aria-label="Switch to dark mode">{ICONS["moon"]}<span>Dark Mode</span></button>
    </div>"""
    txt = re.sub(r'<button id="themeToggle"[^>]*>[^<]*</button>', sidebar_actions, txt, count=1)

    # 4. Main landmark + inner wrapper + hero h1
    txt = txt.replace('<main class="main">', '<main class="main" id="main-content" tabindex="-1">\n    <div class="main-inner">', 1)
    txt = txt.replace(
        '<h2>Real-Time Pothole Detection &amp; Road Quality Index</h2>',
        '<h1>Real-Time Pothole Detection &amp; Road Quality Index</h1>',
        1,
    )

    # 5. Severity calculator risk tier badge + accessible slider labels
    txt = txt.replace(
        '<label>Confidence: <strong id="calcConfVal">0.85</strong></label><br/>\n          <input id="calcConf" type="range" min="0.1" max="1.0" step="0.05" value="0.85" style="width:100%" />',
        '<label for="calcConf">Confidence: <strong id="calcConfVal">0.85</strong></label>\n          <input id="calcConf" type="range" min="0.1" max="1.0" step="0.05" value="0.85" />',
    )
    txt = txt.replace(
        '<label>IMU Peak Z-Axis Impact: <strong id="calcGVal">1.35 G</strong></label><br/>\n          <input id="calcG" type="range" min="0.8" max="3.0" step="0.05" value="1.35" style="width:100%" />',
        '<label for="calcG">IMU Peak Z-Axis Impact: <strong id="calcGVal">1.35 G</strong></label>\n          <input id="calcG" type="range" min="0.8" max="3.0" step="0.05" value="1.35" />',
    )
    txt = re.sub(
        r'(<div class="calc-result" id="calcSevOut">[^<]*</div>)',
        r'<div class="calc-result-wrap">\1<span id="calcSevTier" class="status-pill pill-red calc-tier">High Severity</span></div>',
        txt,
        count=1,
    )

    # 6. Wrap any bare <table> elements in <div class="table-wrap"> for horizontal mobile scrolling
    def wrap_tbl(m: re.Match) -> str:
        return f'<div class="table-wrap">{m.group(0)}</div>'
    # Avoid double wrapping
    parts = re.split(r'(<div class="table-wrap">[\s\S]*?</div>)', txt)
    for i in range(0, len(parts), 2):
        parts[i] = re.sub(r'<table>[\s\S]*?</table>', wrap_tbl, parts[i])
    txt = "".join(parts)

    # 7. Empty-search state + footer + unified scripts
    closing = """    <div id="swEmptySearch" class="sw-empty-search" role="status">No matching sections in RTQI_SW docs. Clear the filter or press <code>Ctrl+K</code> to search all 62 portal pages.</div>
    <footer>RTQI_IIITS Unified Portal • RTQI_SW Engineering Documentation • <a href="../index.html">Master Home</a> • <a href="../pages/reports.html">All Web Docs</a></footer>
    </div>
  </main>
  <script src="../assets/js/search-index.js"></script>
  <script src="../assets/js/portal-core.js"></script>
  <script src="app.js"></script>"""
    txt = re.sub(r'[ \t]*</main>\s*<script src="app\.js"></script>', closing, txt, count=1)

    path.write_text(txt, encoding="utf-8")


def upgrade_3d_viewers() -> int:
    count = 0
    for name in ("RTQI_RPi5_HAT_3D_Viewer.html", "RTQI_RPi5_HAT_Zoned_3D_Viewer.html"):
        p = ROOT / "hw-portal" / "3d-viewers" / name
        txt = p.read_text(encoding="utf-8")
        # Sync darkBg with shared rtqi-theme when ?bg= param is absent
        txt = txt.replace(
            "let darkBg = params.get('bg') === 'dark';",
            "let darkBg = params.has('bg') ? params.get('bg') === 'dark' : (() => { try { return localStorage.getItem('rtqi-theme') === 'dark'; } catch (e) { return false; } })();",
        )
        # Add clean back link inside HUD
        if 'href="../index.html"' not in txt:
            back_css = "  .hud-back { display:inline-block; text-decoration:none; font-size:11px; font-weight:700; color:#0f766e; margin-bottom:4px; }\n  body.dark .hud-back { color:#5eead4; }\n  .hud-back:hover { text-decoration:underline; }\n"
            txt = txt.replace("  body.hide-hud #hud", back_css + "  body.hide-hud #hud", 1)
            txt = txt.replace(
                '<div id="hud">\n',
                '<div id="hud">\n  <a class="hud-back" href="../index.html">← Back to HW Portal</a>\n',
                1,
            )
        p.write_text(txt, encoding="utf-8")
        count += 1
    return count


def build_master_search_index() -> int:
    items = []
    seen = set()

    def add(kind: str, title: str, page_title: str, url: str, category: str, keywords: str = "") -> None:
        key = (kind, url)
        if key in seen or not title.strip():
            return
        seen.add(key)
        items.append({
            "kind": kind,
            "title": re.sub(r'\s+', ' ', title).strip(),
            "pageTitle": re.sub(r'\s+', ' ', page_title).strip(),
            "url": url,
            "category": category,
            **({"keywords": keywords} if keywords else {}),
        })

    for path in sorted(ROOT.rglob("*.html")):
        rel = path.relative_to(ROOT).as_posix()
        txt = path.read_text(encoding="utf-8")
        tm = re.search(r'<title>([\s\S]*?)</title>', txt)
        raw_title = html.unescape(tm.group(1)).strip() if tm else path.stem
        clean_title = re.sub(r'\s*[—·]\s*(RTQI_IIITS|RTQI Docs).*$', '', raw_title).strip()

        if rel == "index.html" or re.match(r'^pages/[^/]+\.html$', rel):
            cat = "Hub"
        elif rel.startswith("pages/docs/"):
            cat = "Docs"
        elif rel.startswith("hw-portal/3d-viewers/"):
            cat = "3D Viewer"
        elif rel.startswith("hw-portal/"):
            cat = "HW Portal"
        elif rel.startswith("sw-portal/"):
            cat = "SW Portal"
        else:
            cat = "Docs"

        add("page", clean_title, f"{cat} · {rel}", rel, cat, rel.replace("/", " ").replace("-", " ").replace(".html", ""))

        # Index major sections (skip giant JSON/code dumps and 3D viewers)
        if cat == "3D Viewer":
            continue
        heading_tag = r'(?:h2|h3|h1)' if "engineering-documentation" in rel else r'(?:h2|h1)'
        for hm in re.finditer(rf'<{heading_tag}[^>]*id="([^"]+)"[^>]*>([\s\S]*?)</{heading_tag}>', txt):
            sid = hm.group(1)
            stext = html.unescape(re.sub(r'<[^>]+>', '', hm.group(2))).strip()
            if len(stext) > 2 and len(stext) < 110:
                add("section", stext, clean_title, f"{rel}#{sid}", cat)
        if cat == "SW Portal":
            for sm in re.finditer(r'<section class="doc-section" id="([^"]+)">\s*<h2>([\s\S]*?)</h2>', txt):
                sid = sm.group(1)
                stext = html.unescape(re.sub(r'<[^>]+>', '', sm.group(2))).strip()
                add("section", stext, clean_title, f"{rel}#{sid}", cat)

    out_path = ROOT / "assets" / "js" / "search-index.js"
    payload = "window.RTQI_MASTER_SEARCH_INDEX = " + json.dumps(items, ensure_ascii=False, indent=2) + ";\n"
    out_path.write_text(payload, encoding="utf-8")
    return len(items)


def main() -> None:
    print("Upgrading Master Hub & 38 Web Docs...")
    hub_stats = upgrade_hub_and_docs()
    print("  ->", hub_stats)

    print("Upgrading HW Portal (13 pages + workbook)...")
    hw_stats = upgrade_hw_portal()
    print("  ->", hw_stats)

    print("Upgrading SW Portal...")
    upgrade_sw_portal()
    print("  -> done")

    print("Upgrading 3D Viewers (2 pages)...")
    v_cnt = upgrade_3d_viewers()
    print("  ->", v_cnt)

    print("Building unified master search index...")
    idx_cnt = build_master_search_index()
    print("  -> indexed entries:", idx_cnt)


if __name__ == "__main__":
    main()

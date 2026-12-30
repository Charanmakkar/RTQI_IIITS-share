#!/usr/bin/env python3
"""Add complete bidirectional navigation to HW Engineering Portal, SW Engineering Portal,
3D viewers, and every doc page linked to either portal.
Idempotent · Zero data loss · Zero raw-file links.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(r"c:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS\RTQI_WEBSITE")

# --- Page Registries ---
HW_RPI5_DOCS = [
    ("pages/docs/hardware/rpi5-hardware-review.html", "RPi 5 Hardware Design Review", "HW Review"),
    ("pages/docs/hardware/rpi5-bringup.html", "RPi 5 HAT Bring-Up Guide", "Guide"),
    ("pages/docs/hardware/jetson-to-rpi5-migration.html", "Jetson → RPi 5 Migration Matrix", "Matrix"),
    ("pages/docs/hardware/schematic-circuit-analysis.html", "Schematic Circuit Analysis & DNP", "Analysis"),
    ("pages/docs/hardware/test-report-and-poc.html", "Hardware Test Report & POC", "Test Report"),
    ("pages/docs/hardware/circuit-test-results.html", "Circuit Test Results (23/25 · 2 Warn)", "Verification"),
    ("pages/docs/hardware/final-integrity-report.html", "Final Board Integrity (10/10)", "Verification"),
    ("pages/docs/hardware/build-2layer-report.html", "2-Layer PCB Build Report", "Verification"),
    ("pages/docs/hardware/upgrade-v2-report.html", "HAT Design Upgrade v2 Report", "Verification"),
    ("pages/docs/hardware/rtqi-rpi5-hat-rev1-2layer-bom.html", "RPi5_HAT Rev1 BOM (98 Rows)", "BOM"),
    ("pages/docs/hardware/rtqi-rpi5-hat-rev1-2layer-cpl.html", "RPi5_HAT Pick & Place (CPL)", "CPL"),
    ("pages/docs/hardware/rtqi-rpi5-hat-poc.html", "RPi5_HAT Driver POC (Python)", "Python POC"),
    ("pages/docs/hardware/rtqi-rpi5-hat-dts.html", "RPi5_HAT Device Tree Overlay", "Device Tree"),
    ("pages/docs/hardware/eeprom-settings.html", "CAT24C32 EEPROM Settings", "EEPROM"),
]

HW_JETSON_ARCHIVE = [
    ("pages/docs/hardware/rtqi-jetson-hat-bom-xlsx.html", "Production BOM (Rev2 XLSX)", "BOM Sheet"),
    ("pages/docs/hardware/rtqi-jetson-hat-kicad-bom.html", "KiCad BOM (Rev2_Prod)", "KiCad BOM"),
    ("pages/docs/hardware/rtqi-jetson-hat-pick-place.html", "Pick & Place (Rev2 CPL)", "CPL"),
    ("pages/docs/hardware/rtqi-jetson-hat-schematic-pdf.html", "A3 Schematic Data", "Schematic"),
    ("pages/docs/hardware/rtqi-jetson-hat-drc-report.html", "Altium DRC Report", "DRC"),
    ("pages/docs/hardware/rtqi-jetson-hat-kicad-drc.html", "KiCad DRC Evidence", "KiCad DRC"),
    ("pages/docs/hardware/rtqi-jetson-hat-npth-drill.html", "NPTH Mounting Holes (Drill)", "Drill"),
    ("pages/docs/hardware/rtqi-jetson-hat-fidelity-audit.html", "Net Fidelity Audit", "Audit"),
]

HW_PLANNING_DOCS = [
    ("pages/docs/planning/pothole-detection-system-engineering-documentation.html", "Full Engineering Spec (Web)", "Full Spec"),
    ("pages/docs/planning/pothole-detection-system-technical-workbook.html", "29-Sheet Workbook (Formula-Eval)", "29 Sheets"),
]

SW_DOCS = [
    ("pages/docs/software/pipeline-and-db.html", "Pipeline & SQLite Database Spec", "Architecture", "4-worker threads, dedup cache & SQLite WAL schema"),
    ("pages/docs/software/module-reference.html", "Software Module Reference", "API", "Module-by-module developer & API reference"),
    ("pages/docs/software/rpi5-setup-and-tuning.html", "RPi 5 Setup & Tuning Guide", "RPi 5", "OS dependencies, NCNN export, watchdog & systemd"),
    ("pages/docs/software/gps-imu-wiring.html", "GPS & IMU Wiring Guide", "Sensors", "GPS & 6/9-axis IMU wiring and bus mapping"),
    ("pages/docs/software/usage-and-config.html", "Usage & Configuration Guide", "User Guide", "GUI, CLI flags, dashboard & report workflows"),
    ("pages/docs/software/deployment-and-testing.html", "Deployment & Testing Guide", "Deploy", "Launchers (rtqi.bat / rtqi.sh), logs & smoke tests"),
    ("pages/docs/software/testing-and-verification.html", "Testing & Verification Guide", "QA", "Automated pytest suite & verification checklist"),
    ("pages/docs/software/settings-yaml.html", "Master Config (settings.yaml)", "Config", "Complete RTQI_SW YAML configuration snapshot"),
    ("pages/docs/software/sw-docs-index.html", "Software Docs Index", "Index", "Original RTQI_SW documentation index"),
]

SW_RELATED = [
    ("pages/docs/planning/architecture.html", "SW Architecture Overview", "Architecture", "High-level RTQI_SW parallel architecture"),
    ("pages/docs/planning/roadmap.html", "Phased SW Roadmap", "Roadmap", "Execution phases and milestones for RTQI_SW"),
    ("pages/docs/evaluation/rpi5-4gb-execution-plan.html", "RPi 5 (4 GB) Execution Plan", "Execution", "Headless RPi 5 (4 GB) + YOLO11n NCNN blueprint"),
    ("pages/docs/evaluation/rpi5-vs-jetson-nano-evaluation.html", "RPi 5 vs Jetson Evaluation", "Decision", "Platform comparison across HW, OS, AI & INR cost"),
]

HW_PORTAL_SEQUENCE = [
    ("index.html", "HW Portal Overview"),
    ("pages/hardware-discovery.html", "Phase 0 Hardware Discovery"),
    ("pages/hardware-review.html", "Rev2_Prod Hardware Review"),
    ("pages/schematic-circuit-analysis.html", "Schematic & DNP Analysis"),
    ("pages/pcb-mechanical-fit.html", "PCB Dimensions & Jetson Fit"),
    ("pages/jetson-bringup.html", "Jetson Nano B01 Bring-up"),
    ("pages/migration.html", "Pi to Jetson Migration"),
    ("pages/architecture.html", "System Architecture"),
    ("pages/srs-hrs.html", "SRS & HRS Specification"),
    ("pages/diagrams.html", "Diagrams & Studio Renders"),
    ("pages/roadmap.html", "14-Stage Roadmap & Status"),
    ("pages/execution-guide.html", "Project Execution Guide"),
    ("pages/workbook.html", "Technical Workbook (29 Sheets)"),
]


def build_hw_bridge(root_prefix: str) -> str:
    return f"""<nav class="rtqi-master-bridge" aria-label="RTQI Master Hub navigation">
  <div class="rtqi-master-bridge-inner">
    <div class="rtqi-bridge-links">
      <span class="rtqi-bridge-label">RTQI_IIITS Hub</span>
      <a class="bridge-home" href="{root_prefix}index.html">← Master Home</a>
    </div>
    <div class="rtqi-bridge-links">
      <a href="{root_prefix}sw-portal/index.html">SW Portal</a>
      <a href="{root_prefix}pages/evaluation.html">RPi 5 vs Jetson</a>
      <a href="{root_prefix}pages/rpi5-4gb-plan.html">RPi 5 (4 GB)</a>
      <a href="{root_prefix}pages/hardware.html">RPi5_HAT Gallery</a>
      <a href="{root_prefix}pages/budget.html">Budget (INR)</a>
      <a href="{root_prefix}pages/reports.html">All Docs</a>
    </div>
  </div>
</nav>"""


def build_hw_header(hw_prefix: str, root_prefix: str, cur_rel_hw: str) -> str:
    def item_link(rel_hw: str, label: str) -> str:
        act = ' class="active" aria-current="page"' if cur_rel_hw == rel_hw else ""
        return f'          <a href="{hw_prefix}{rel_hw}"{act}>{html.escape(label)}</a>'

    def root_link(rel_root: str, label: str) -> str:
        return f'          <a href="{root_prefix}{rel_root}">{html.escape(label)}</a>'

    hw_active = "active" if cur_rel_hw in {
        "pages/hardware-discovery.html", "pages/hardware-review.html",
        "pages/schematic-circuit-analysis.html", "pages/pcb-mechanical-fit.html",
        "pages/jetson-bringup.html", "pages/migration.html",
    } else ""
    arch_active = "active" if cur_rel_hw in {
        "pages/architecture.html", "pages/srs-hrs.html", "pages/diagrams.html",
    } else ""
    del_active = "active" if cur_rel_hw in {
        "pages/roadmap.html", "pages/execution-guide.html", "pages/workbook.html",
    } else ""
    ov_active = ' active' if cur_rel_hw == "index.html" else ""
    ov_curr = ' aria-current="page"' if cur_rel_hw == "index.html" else ""

    rpi5_links = "\n".join(root_link(u, lbl) for u, lbl, _ in HW_RPI5_DOCS)
    jetson_links = "\n".join(root_link(u, lbl) for u, lbl, _ in HW_JETSON_ARCHIVE)
    plan_links = "\n".join(root_link(u, lbl) for u, lbl, _ in HW_PLANNING_DOCS)

    return f"""<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="{hw_prefix}index.html">
      <span class="brand-badge">RTQI HW</span>
      <span>Hardware Portal</span>
    </a>
    <ul class="nav-links" id="nav-links">
      <li class="nav-item"><a class="nav-link{ov_active}" href="{hw_prefix}index.html"{ov_curr}>Overview</a></li>
      <li class="nav-item">
        <button class="nav-dropdown-btn {hw_active}" type="button">Hardware ▾</button>
        <div class="nav-dropdown-menu">
          <div class="nav-dropdown-group">HW Portal Core (6)</div>
{item_link("pages/hardware-discovery.html", "Phase 0 Hardware Discovery")}
{item_link("pages/hardware-review.html", "Rev2_Prod Hardware Review")}
{item_link("pages/schematic-circuit-analysis.html", "Schematic & DNP Analysis")}
{item_link("pages/pcb-mechanical-fit.html", "PCB Dimensions & Jetson Fit")}
{item_link("pages/jetson-bringup.html", "Jetson Nano B01 Bring-up")}
{item_link("pages/migration.html", "Pi to Jetson Migration")}
        </div>
      </li>
      <li class="nav-item">
        <button class="nav-dropdown-btn {arch_active}" type="button">Architecture ▾</button>
        <div class="nav-dropdown-menu">
          <div class="nav-dropdown-group">Portal Architecture (3)</div>
{item_link("pages/architecture.html", "System Architecture")}
{item_link("pages/srs-hrs.html", "SRS & HRS Specification")}
{item_link("pages/diagrams.html", "Diagrams & Studio Renders")}
          <div class="nav-dropdown-group">Full Web Editions (2)</div>
{plan_links}
        </div>
      </li>
      <li class="nav-item">
        <button class="nav-dropdown-btn {del_active}" type="button">Delivery ▾</button>
        <div class="nav-dropdown-menu">
          <div class="nav-dropdown-group">Execution & Data (3)</div>
{item_link("pages/roadmap.html", "14-Stage Roadmap & Status")}
{item_link("pages/execution-guide.html", "Project Execution Guide")}
{item_link("pages/workbook.html", "Technical Workbook (29 Sheets)")}
          <div class="nav-dropdown-group">Costing & Planning</div>
{root_link("pages/budget.html", "Budget & Costing (INR)")}
{root_link("pages/planning.html", "Planning & Roadmap Summary")}
        </div>
      </li>
      <li class="nav-item nav-align-right">
        <button class="nav-dropdown-btn" type="button">RPi5 Docs ▾</button>
        <div class="nav-dropdown-menu">
          <div class="nav-dropdown-group">RPi5_HAT Engineering (14)</div>
{rpi5_links}
        </div>
      </li>
      <li class="nav-item nav-align-right">
        <button class="nav-dropdown-btn" type="button">3D &amp; Archive ▾</button>
        <div class="nav-dropdown-menu">
          <div class="nav-dropdown-group">Interactive 3D Viewers (2)</div>
{item_link("3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html", "Standard 3D PCB Viewer")}
{item_link("3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html", "Zoned 3D PCB Viewer")}
          <div class="nav-dropdown-group">Jetson HAT Archive (8)</div>
{jetson_links}
        </div>
      </li>
    </ul>
    <div class="header-actions">
      <button class="search-trigger" id="search-trigger" type="button">Search <span class="kbd-hint">Ctrl+K</span></button>
      <button class="theme-toggle" id="theme-toggle" data-theme-toggle type="button" aria-label="Switch to dark mode">Dark Mode</button>
      <button class="menu-toggle" id="menu-toggle" type="button">Menu</button>
    </div>
  </div>
</header>"""


def build_hw_pager(cur_rel_hw: str) -> str:
    idx = next((i for i, (r, _) in enumerate(HW_PORTAL_SEQUENCE) if r == cur_rel_hw), -1)
    if idx == -1:
        return ""
    parts = []
    if idx > 0:
        pr, pt = HW_PORTAL_SEQUENCE[idx - 1]
        href = f"../{pr}" if pr == "index.html" else Path(pr).name
        parts.append(f'<a class="pager-link" href="{href}"><span class="pager-dir">← Previous</span><span class="pager-title">{html.escape(pt)}</span></a>')
    else:
        parts.append('<span></span>')
    if idx < len(HW_PORTAL_SEQUENCE) - 1:
        nr, nt = HW_PORTAL_SEQUENCE[idx + 1]
        parts.append(f'<a class="pager-link" style="text-align:right;margin-left:auto;" href="{Path(nr).name}"><span class="pager-dir">Next →</span><span class="pager-title">{html.escape(nt)}</span></a>')
    return f'\n  <nav class="page-pager" aria-label="HW Portal page navigation">{"".join(parts)}</nav>\n'


def update_hw_portal() -> int:
    files = [ROOT / "hw-portal" / "index.html"]
    files.extend(sorted((ROOT / "hw-portal" / "pages").glob("*.html")))
    cnt = 0
    for p in files:
        is_root = p.parent.name == "hw-portal"
        hw_prefix = "" if is_root else "../"
        root_prefix = "../" if is_root else "../../"
        cur_rel_hw = p.relative_to(ROOT / "hw-portal").as_posix()
        txt = p.read_text(encoding="utf-8")

        txt = re.sub(r'<nav class="rtqi-master-bridge"[\s\S]*?</nav>', build_hw_bridge(root_prefix), txt, count=1)
        txt = re.sub(r'<header class="site-header">[\s\S]*?</header>', build_hw_header(hw_prefix, root_prefix, cur_rel_hw), txt, count=1)

        # Ensure every HW portal page has Prev/Next pager (skip index; add to schematic, diagrams, workbook)
        if not is_root and 'class="page-pager"' not in txt:
            pager = build_hw_pager(cur_rel_hw)
            txt = re.sub(r'(\s*</main>)', pager + r'\1', txt, count=1)

        p.write_text(txt, encoding="utf-8")
        cnt += 1
    return cnt


def update_3d_viewers() -> int:
    viewers = [
        ("RTQI_RPi5_HAT_3D_Viewer.html", "std"),
        ("RTQI_RPi5_HAT_Zoned_3D_Viewer.html", "zoned"),
    ]
    nav_css = (
        "  .hud-nav { display:flex; flex-wrap:wrap; gap:5px; align-items:center; margin-bottom:7px; padding-bottom:6px; border-bottom:1px solid rgba(15,23,42,0.12); }\n"
        "  body.dark .hud-nav { border-bottom-color:rgba(148,163,184,0.22); }\n"
        "  .hud-nav a { text-decoration:none; font-size:10.8px; font-weight:700; color:#0f766e; background:rgba(15,118,110,0.08); border:1px solid rgba(15,118,110,0.28); border-radius:999px; padding:2px 8px; }\n"
        "  .hud-nav a:hover, .hud-nav a.active { background:#0f766e; color:#fff; border-color:#0f766e; }\n"
        "  body.dark .hud-nav a { color:#5eead4; background:rgba(20,184,166,0.14); border-color:rgba(94,234,212,0.34); }\n"
        "  body.dark .hud-nav a:hover, body.dark .hud-nav a.active { background:#14b8a6; color:#042f2e; border-color:#14b8a6; }\n"
    )
    cnt = 0
    for name, mode in viewers:
        p = ROOT / "hw-portal" / "3d-viewers" / name
        txt = p.read_text(encoding="utf-8")
        std_cls = ' class="active" aria-current="page"' if mode == "std" else ""
        zon_cls = ' class="active" aria-current="page"' if mode == "zoned" else ""
        hud_nav = (
            '  <nav class="hud-nav" aria-label="3D viewer navigation">\n'
            '    <a href="../index.html">← HW Portal</a>\n'
            '    <a href="../../index.html">Master Home</a>\n'
            '    <a href="../pages/diagrams.html">Diagrams</a>\n'
            f'    <a href="RTQI_RPi5_HAT_3D_Viewer.html"{std_cls}>Standard 3D</a>\n'
            f'    <a href="RTQI_RPi5_HAT_Zoned_3D_Viewer.html"{zon_cls}>Zoned 3D</a>\n'
            '    <a href="../../pages/hardware.html">RPi5_HAT</a>\n'
            '  </nav>'
        )
        # Replace old .hud-back css/link idempotently
        txt = re.sub(r'[ \t]*\.hud-back[^\n]*\n(?:[ \t]*body\.dark \.hud-back[^\n]*\n)?(?:[ \t]*\.hud-back:hover[^\n]*\n)?', '', txt)
        txt = re.sub(r'[ \t]*\.hud-nav[^\n]*\n(?:[ \t]*body\.dark \.hud-nav[^\n]*\n)?(?:[ \t]*\.hud-nav a[^\n]*\n)?(?:[ \t]*\.hud-nav a:hover[^\n]*\n)?(?:[ \t]*body\.dark \.hud-nav a[^\n]*\n)?(?:[ \t]*body\.dark \.hud-nav a:hover[^\n]*\n)?', '', txt)
        txt = txt.replace("  body.hide-hud #hud", nav_css + "  body.hide-hud #hud", 1)
        txt = re.sub(r'[ \t]*<a class="hud-back"[^>]*>.*?</a>\s*', '', txt)
        txt = re.sub(r'[ \t]*<nav class="hud-nav"[\s\S]*?</nav>\s*', '', txt)
        txt = txt.replace('<div id="hud">\n', '<div id="hud">\n' + hud_nav + '\n', 1)
        p.write_text(txt, encoding="utf-8")
        cnt += 1
    return cnt


def update_sw_portal() -> None:
    p = ROOT / "sw-portal" / "index.html"
    txt = p.read_text(encoding="utf-8")

    # 1. Expand sidebar master hub links to include SW Summary & Budget
    m_nav = re.search(r'<div class="rtqi-master-nav">([\s\S]*?)</div>(?=\s*<input id="docSearch")', txt)
    if m_nav and '../pages/software.html' not in m_nav.group(1):
        new_inner = m_nav.group(1).replace(
            '<a href="../pages/reports.html">',
            '<a href="../pages/software.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="3" width="20" height="14" rx="2"/><path d="M8 21h8M12 17v4"/></svg><span>SW Summary Hub</span></a>\n      <a href="../pages/budget.html"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12M6 8h12M6 13l8.5 8M6 13h3a4.5 4.5 0 0 0 0-9"/></svg><span>Budget (INR)</span></a>\n      <a href="../pages/reports.html">',
        )
        txt = txt[:m_nav.start(1)] + new_inner + txt[m_nav.end(1):]

    # 2. Remove previous injected sidebar folds & companion card section if re-running
    txt = re.sub(r'\s*<details class="sw-nav-fold"[\s\S]*?</details>', '', txt)
    txt = re.sub(r'\s*<section class="doc-section" id="companion-docs">[\s\S]*?</section>', '', txt)

    # 3. Add sidebar collapsible groups for ALL 9 SW web docs + 4 related architecture/plan docs
    sw_links = "\n".join(
        f'      <a class="nav-ext-link" href="../{u}"><span>{html.escape(lbl)}</span><span class="nav-ext-arrow" aria-hidden="true">↗</span></a>'
        for u, lbl, _, _ in SW_DOCS
    )
    rel_links = "\n".join(
        f'      <a class="nav-ext-link" href="../{u}"><span>{html.escape(lbl)}</span><span class="nav-ext-arrow" aria-hidden="true">↗</span></a>'
        for u, lbl, _, _ in SW_RELATED
    )
    folds = f"""
    <details class="sw-nav-fold" open>
      <summary>SW Web Docs (9)</summary>
{sw_links}
    </details>
    <details class="sw-nav-fold">
      <summary>Related Plans &amp; Arch (4)</summary>
{rel_links}
    </details>"""
    txt = re.sub(r'(\s*<div class="sidebar-actions">)', folds + r'\1', txt, count=1)

    # 4. Add "Companion Software Docs & Related Plans" nav link & section card grid before footer
    if 'href="#companion-docs"' not in txt:
        txt = txt.replace(
            '<a class="nav-link" href="#deployment">Deployment &amp; Testing</a>',
            '<a class="nav-link" href="#deployment">Deployment &amp; Testing</a>\n    <a class="nav-link" href="#companion-docs">All Companion Docs (13)</a>',
            1,
        )

    def make_cards(rows, pill_cls):
        return "\n".join(
            f'        <a class="sw-doc-card" href="../{u}">'
            f'<span class="status-pill {pill_cls}">{html.escape(tag)}</span>'
            f'<strong>{html.escape(lbl)} →</strong>'
            f'<span>{html.escape(desc)}</span></a>'
            for u, lbl, tag, desc in rows
        )

    companion_sec = f"""
    <section class="doc-section" id="companion-docs">
      <h2>11. Companion Software Docs &amp; Related Plans</h2>
      <p>Direct links to all <strong>9 full-content software web editions</strong> plus <strong>4 related architecture, roadmap, and platform plans</strong> — every page cross-links back to this portal.</p>
      <h3>Software Documentation Library (9 Pages)</h3>
      <div class="sw-docs-grid">
{make_cards(SW_DOCS, "pill-blue")}
      </div>
      <h3>Related Architecture, Roadmap &amp; Platform Plans (4 Pages)</h3>
      <div class="sw-docs-grid">
{make_cards(SW_RELATED, "pill-teal")}
      </div>
    </section>"""
    txt = re.sub(r'(\s*<div id="swEmptySearch")', companion_sec + r'\1', txt, count=1)

    p.write_text(txt, encoding="utf-8")


def inject_context_nav_on_group(group_items: list[tuple], portal_kind: str, group_label: str) -> int:
    """Inject contextual portal return strip + sibling Prev/Next pager on linked doc pages."""
    cnt = 0
    for idx, item in enumerate(group_items):
        rel = item[0]
        p = ROOT / rel
        if not p.exists():
            continue
        txt = p.read_text(encoding="utf-8")
        # Remove previous injected strip/pager for idempotency
        txt = re.sub(r'\s*<nav class="portal-context-nav[^"]*"[\s\S]*?</nav>', '', txt)
        txt = re.sub(r'\s*<nav class="pcn-pager"[\s\S]*?</nav>', '', txt)

        if portal_kind == "hw":
            cls = "portal-context-nav"
            pills = (
                '<span class="pcn-label">HW Portal</span>'
                '<a class="pcn-pill pcn-primary" href="../../../hw-portal/index.html">← HW Engineering Portal</a>'
                '<a class="pcn-pill" href="../../../hw-portal/pages/diagrams.html">Diagrams &amp; Renders</a>'
                '<a class="pcn-pill" href="../../../hw-portal/3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html">3D Viewer</a>'
                '<a class="pcn-pill" href="../../../hw-portal/3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html">Zoned 3D</a>'
                '<a class="pcn-pill" href="../../../hw-portal/pages/workbook.html">29-Sheet Workbook</a>'
                '<a class="pcn-pill" href="../../../pages/hardware.html">RPi5_HAT Gallery</a>'
            )
            aria = "HW Portal cross-navigation"
        else:
            cls = "portal-context-nav pcn-sw"
            pills = (
                '<span class="pcn-label">SW Portal</span>'
                '<a class="pcn-pill pcn-primary" href="../../../sw-portal/index.html">← SW Engineering Portal</a>'
                '<a class="pcn-pill" href="../../../sw-portal/index.html#pipeline">Pipeline SVG</a>'
                '<a class="pcn-pill" href="../../../sw-portal/index.html#dedup">YOLO11n &amp; Dedup</a>'
                '<a class="pcn-pill" href="../../../sw-portal/index.html#database">SQLite Schema</a>'
                '<a class="pcn-pill" href="../../../sw-portal/index.html#rpi5">RPi 5 Tuning</a>'
                '<a class="pcn-pill" href="../../../pages/software.html">SW Summary</a>'
            )
            aria = "SW Portal cross-navigation"

        bar = f'\n    <nav class="{cls}" aria-label="{aria}"><div class="pcn-links">{pills}</div><span style="font-size:11.5px;color:var(--muted);font-weight:600;">{html.escape(group_label)} ({idx+1}/{len(group_items)})</span></nav>'

        # Insert right after </header> inside .content-wrap
        txt = re.sub(r'(</header>)', r'\1' + bar, txt, count=1)

        # Sibling Prev / Next pager right before <footer>
        pager_parts = []
        if idx > 0:
            prev_rel, prev_lbl = group_items[idx - 1][0], group_items[idx - 1][1]
            prev_href = Path(prev_rel).name if Path(prev_rel).parent == Path(rel).parent else f"../../../{prev_rel}"
            pager_parts.append(
                f'<a class="pcn-pager-link" href="{prev_href}">'
                f'<span class="pcn-pager-dir">← Previous in {html.escape(group_label)}</span>'
                f'<span class="pcn-pager-title">{html.escape(prev_lbl)}</span></a>'
            )
        if idx < len(group_items) - 1:
            next_rel, next_lbl = group_items[idx + 1][0], group_items[idx + 1][1]
            next_href = Path(next_rel).name if Path(next_rel).parent == Path(rel).parent else f"../../../{next_rel}"
            pager_parts.append(
                f'<a class="pcn-pager-link pcn-next" href="{next_href}">'
                f'<span class="pcn-pager-dir">Next in {html.escape(group_label)} →</span>'
                f'<span class="pcn-pager-title">{html.escape(next_lbl)}</span></a>'
            )
        if pager_parts:
            pager = f'\n    <nav class="pcn-pager" aria-label="Sibling document navigation">{"".join(pager_parts)}</nav>\n    '
            txt = re.sub(r'(\s*<footer>)', pager + r'\1', txt, count=1)

        p.write_text(txt, encoding="utf-8")
        cnt += 1
    return cnt


def rebuild_search_index() -> int:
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
        if cat == "3D Viewer":
            continue
        heading_tag = r'(?:h2|h3|h1)' if "engineering-documentation" in rel else r'(?:h2|h1)'
        for hm in re.finditer(rf'<{heading_tag}[^>]*id="([^"]+)"[^>]*>([\s\S]*?)</{heading_tag}>', txt):
            sid = hm.group(1)
            stext = html.unescape(re.sub(r'<[^>]+>', '', hm.group(2))).strip()
            if 2 < len(stext) < 110:
                add("section", stext, clean_title, f"{rel}#{sid}", cat)
        if cat == "SW Portal":
            for sm in re.finditer(r'<section class="doc-section" id="([^"]+)">\s*<h2>([\s\S]*?)</h2>', txt):
                sid = sm.group(1)
                stext = html.unescape(re.sub(r'<[^>]+>', '', sm.group(2))).strip()
                add("section", stext, clean_title, f"{rel}#{sid}", cat)

    out_path = ROOT / "assets" / "js" / "search-index.js"
    out_path.write_text("window.RTQI_MASTER_SEARCH_INDEX = " + json.dumps(items, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8")
    return len(items)


def main() -> None:
    print("HW portal pages updated:", update_hw_portal())
    print("3D viewers updated:", update_3d_viewers())
    update_sw_portal()
    print("SW portal updated: 1")
    print("HW RPi5 docs context nav:", inject_context_nav_on_group(HW_RPI5_DOCS, "hw", "RPi5_HAT Docs"))
    print("HW Jetson archive context nav:", inject_context_nav_on_group(HW_JETSON_ARCHIVE, "hw", "Jetson HAT Archive"))
    print("HW Planning web editions context nav:", inject_context_nav_on_group(HW_PLANNING_DOCS, "hw", "HW Web Editions"))
    print("SW docs context nav:", inject_context_nav_on_group(SW_DOCS, "sw", "Software Docs"))
    print("SW related plans context nav:", inject_context_nav_on_group(SW_RELATED, "sw", "SW Related Plans"))
    print("Search index rebuilt:", rebuild_search_index(), "entries")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Inject rich SVG data charts, flowcharts, block diagrams, and embedded PNG figures into rtqi/."""

import re
from pathlib import Path

RTQI_DIR = Path(__file__).resolve().parent.parent / "rtqi"
PAGES_DIR = RTQI_DIR / "pages"

START_MARK = "<!-- RTQI_VISUAL_ENHANCEMENT_START -->"
END_MARK = "<!-- RTQI_VISUAL_ENHANCEMENT_END -->"


def strip_existing(html_text: str) -> str:
    pattern = re.compile(
        re.escape(START_MARK) + r".*?" + re.escape(END_MARK),
        flags=re.DOTALL,
    )
    return pattern.sub("", html_text)


def figure_html(img_rel: str, title: str, caption: str) -> str:
    return f"""<figure class="figure-embed">
  <img src="{img_rel}" alt="{title}">
  <figcaption class="figure-caption">
    <span><strong>{title}</strong> — {caption}</span>
    <span>Click image to zoom</span>
  </figcaption>
</figure>"""


# === Reusable SVG Data Charts ===

POWER_BUDGET_SVG = """<svg viewBox="0 0 420 215" role="img" aria-label="Power Budget Chart">
  <rect x="0" y="0" width="420" height="215" fill="transparent"/>
  <!-- Gridlines -->
  <line x1="150" y1="20" x2="150" y2="178" stroke="currentColor" stroke-opacity="0.2"/>
  <line x1="212" y1="20" x2="212" y2="178" stroke="currentColor" stroke-opacity="0.1" stroke-dasharray="3,3"/>
  <line x1="275" y1="20" x2="275" y2="178" stroke="currentColor" stroke-opacity="0.1" stroke-dasharray="3,3"/>
  <line x1="337" y1="20" x2="337" y2="178" stroke="currentColor" stroke-opacity="0.1" stroke-dasharray="3,3"/>
  <line x1="400" y1="20" x2="400" y2="178" stroke="currentColor" stroke-opacity="0.1" stroke-dasharray="3,3"/>
  <!-- Bars (Scale: 10000 mW = 250px) -->
  <text x="142" y="38" text-anchor="end" font-size="11" fill="currentColor">Jetson Nano (MAXN)</text>
  <rect x="150" y="25" width="230" height="18" rx="4" fill="#0d9488"/>
  <text x="385" y="38" font-size="10.5" font-weight="700" fill="#0d9488">10,000 mW</text>

  <text x="142" y="70" text-anchor="end" font-size="11" fill="currentColor">Road Camera (UVC/CSI)</text>
  <rect x="150" y="57" width="62" height="18" rx="4" fill="#0284c7"/>
  <text x="218" y="70" font-size="10.5" font-weight="700" fill="#0284c7">2,500 mW</text>

  <text x="142" y="102" text-anchor="end" font-size="11" fill="currentColor">NEO-F10N GNSS</text>
  <rect x="150" y="89" width="12" height="18" rx="3" fill="#6366f1"/>
  <text x="168" y="102" font-size="10.5" font-weight="700" fill="#6366f1">148.5 mW</text>

  <text x="142" y="134" text-anchor="end" font-size="11" fill="currentColor">IMU + Magnetometer</text>
  <rect x="150" y="121" width="6" height="18" rx="2" fill="#8b5cf6"/>
  <text x="162" y="134" font-size="10.5" font-weight="700" fill="#8b5cf6">~15 mW</text>

  <text x="142" y="166" text-anchor="end" font-size="11" fill="currentColor">RV-3028-C7 RTC</text>
  <rect x="150" y="153" width="3" height="18" rx="2" fill="#10b981"/>
  <text x="159" y="166" font-size="10.5" font-weight="700" fill="#10b981">&lt; 1 mW</text>

  <text x="150" y="198" font-size="10" fill="currentColor" opacity="0.7">0 mW</text>
  <text x="275" y="198" text-anchor="middle" font-size="10" fill="currentColor" opacity="0.7">5,000 mW</text>
  <text x="400" y="198" text-anchor="end" font-size="10" fill="currentColor" opacity="0.7">10,000+ mW</text>
</svg>"""

TEST_DONUT_SVG = """<svg viewBox="0 0 360 190" role="img" aria-label="Test Verification Donut Chart">
  <!-- Ring centered at (95, 95), r=62, circumference=389.56 -->
  <circle cx="95" cy="95" r="62" fill="none" stroke="#e2e8f0" stroke-width="22"/>
  <circle cx="95" cy="95" r="62" fill="none" stroke="#0d9488" stroke-width="22"
          stroke-dasharray="361.7 27.9" stroke-dashoffset="97.4" transform="rotate(-90 95 95)"/>
  <circle cx="95" cy="95" r="62" fill="none" stroke="#f59e0b" stroke-width="22"
          stroke-dasharray="27.9 361.7" stroke-dashoffset="-264.3" transform="rotate(-90 95 95)"/>
  <text x="95" y="91" text-anchor="middle" font-size="22" font-weight="800" fill="currentColor">92.9%</text>
  <text x="95" y="110" text-anchor="middle" font-size="10.5" fill="currentColor" opacity="0.75">78 / 84 Tests</text>

  <!-- Legend -->
  <rect x="190" y="45" width="14" height="14" rx="3" fill="#0d9488"/>
  <text x="212" y="56" font-size="12" font-weight="700" fill="currentColor">78 Passed (Software)</text>
  <text x="212" y="72" font-size="10.5" fill="currentColor" opacity="0.75">Edge, Server, UI, Docs, DB</text>

  <rect x="190" y="98" width="14" height="14" rx="3" fill="#f59e0b"/>
  <text x="212" y="109" font-size="12" font-weight="700" fill="currentColor">6 Skipped (Hardware)</text>
  <text x="212" y="125" font-size="10.5" fill="currentColor" opacity="0.75">Requires physical B01 + HAT</text>

  <rect x="190" y="148" width="14" height="14" rx="3" fill="#ef4444"/>
  <text x="212" y="159" font-size="12" font-weight="700" fill="currentColor">0 Failed</text>
</svg>"""

REQ_BAR_SVG = """<svg viewBox="0 0 380 190" role="img" aria-label="Requirements Breakdown Chart">
  <line x1="40" y1="150" x2="355" y2="150" stroke="currentColor" stroke-opacity="0.25"/>
  <!-- FR: 38 -> h=110 -->
  <rect x="65" y="40" width="52" height="110" rx="5" fill="#0d9488"/>
  <text x="91" y="33" text-anchor="middle" font-size="12" font-weight="800" fill="#0d9488">38</text>
  <text x="91" y="168" text-anchor="middle" font-size="11" fill="currentColor">Functional</text>

  <!-- NFR: 25 -> h=72 -->
  <rect x="164" y="78" width="52" height="72" rx="5" fill="#0284c7"/>
  <text x="190" y="71" text-anchor="middle" font-size="12" font-weight="800" fill="#0284c7">25</text>
  <text x="190" y="168" text-anchor="middle" font-size="11" fill="currentColor">Non-Func</text>

  <!-- HR: 13 -> h=38 -->
  <rect x="263" y="112" width="52" height="38" rx="5" fill="#6366f1"/>
  <text x="289" y="105" text-anchor="middle" font-size="12" font-weight="800" fill="#6366f1">13</text>
  <text x="289" y="168" text-anchor="middle" font-size="11" fill="currentColor">Hardware</text>
</svg>"""

POWER_FLOW_SVG = """<svg viewBox="0 0 820 185" role="img" aria-label="RTQI HAT Power Path Block Diagram">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#0d9488"/>
    </marker>
  </defs>
  <!-- USB-C PD -->
  <rect x="12" y="18" width="145" height="58" rx="8" fill="#0f766e" fill-opacity="0.12" stroke="#0d9488" stroke-width="1.5"/>
  <text x="84" y="42" text-anchor="middle" font-size="12" font-weight="700" fill="currentColor">J4 USB-C PD</text>
  <text x="84" y="60" text-anchor="middle" font-size="10.5" fill="currentColor" opacity="0.8">CH224K -> 15 V</text>

  <!-- XT30 3S -->
  <rect x="12" y="104" width="145" height="58" rx="8" fill="#0284c7" fill-opacity="0.12" stroke="#0284c7" stroke-width="1.5"/>
  <text x="84" y="128" text-anchor="middle" font-size="12" font-weight="700" fill="currentColor">J3 XT30 (3S / DC)</text>
  <text x="84" y="146" text-anchor="middle" font-size="10.5" fill="currentColor" opacity="0.8">11.4 V - 16.8 V</text>

  <!-- Arrows to Ideal Diode -->
  <line x1="157" y1="47" x2="208" y2="75" stroke="#0d9488" stroke-width="2" marker-end="url(#arr)"/>
  <line x1="157" y1="133" x2="208" y2="105" stroke="#0d9488" stroke-width="2" marker-end="url(#arr)"/>

  <!-- Ideal Diode ORing -->
  <rect x="212" y="56" width="145" height="68" rx="8" fill="#6366f1" fill-opacity="0.12" stroke="#6366f1" stroke-width="1.5"/>
  <text x="284" y="82" text-anchor="middle" font-size="12" font-weight="700" fill="currentColor">Ideal Diode ORing</text>
  <text x="284" y="100" text-anchor="middle" font-size="10.5" fill="currentColor" opacity="0.8">Shared V_BUS (67 uF)</text>

  <line x1="357" y1="90" x2="404" y2="90" stroke="#0d9488" stroke-width="2" marker-end="url(#arr)"/>

  <!-- Buck Regulator -->
  <rect x="408" y="56" width="160" height="68" rx="8" fill="#d97706" fill-opacity="0.14" stroke="#d97706" stroke-width="1.5"/>
  <text x="488" y="82" text-anchor="middle" font-size="12" font-weight="700" fill="currentColor">5 V Buck (LM76005)</text>
  <text x="488" y="100" text-anchor="middle" font-size="10.5" fill="currentColor" opacity="0.8">UVLO Start ~11.38 V</text>

  <line x1="568" y1="90" x2="615" y2="90" stroke="#0d9488" stroke-width="2" marker-end="url(#arr)"/>

  <!-- 5V_SYS & J5 -->
  <rect x="619" y="24" width="185" height="58" rx="8" fill="#10b981" fill-opacity="0.14" stroke="#10b981" stroke-width="1.5"/>
  <text x="711" y="48" text-anchor="middle" font-size="12" font-weight="700" fill="currentColor">HAT 3.3 V LDOs</text>
  <text x="711" y="66" text-anchor="middle" font-size="10.5" fill="currentColor" opacity="0.8">IMU, Mag, RTC, GNSS</text>

  <rect x="619" y="100" width="185" height="62" rx="8" fill="#ef4444" fill-opacity="0.12" stroke="#ef4444" stroke-width="1.5"/>
  <text x="711" y="124" text-anchor="middle" font-size="12" font-weight="700" fill="currentColor">J5 Shunts -> J6 Pins 2/4</text>
  <text x="711" y="142" text-anchor="middle" font-size="10.5" fill="currentColor" opacity="0.8">OPEN for Dual-Supply Bench</text>
</svg>"""

BOM_DONUT_SVG = """<svg viewBox="0 0 360 180" role="img" aria-label="Rev2_Prod BOM Placement Chart">
  <circle cx="90" cy="90" r="58" fill="none" stroke="#e2e8f0" stroke-width="20"/>
  <circle cx="90" cy="90" r="58" fill="none" stroke="#0d9488" stroke-width="20"
          stroke-dasharray="325.4 39.0" stroke-dashoffset="91.1" transform="rotate(-90 90 90)"/>
  <circle cx="90" cy="90" r="58" fill="none" stroke="#94a3b8" stroke-width="20"
          stroke-dasharray="39.0 325.4" stroke-dashoffset="-234.3" transform="rotate(-90 90 90)"/>
  <text x="90" y="86" text-anchor="middle" font-size="20" font-weight="800" fill="currentColor">92 / 103</text>
  <text x="90" y="104" text-anchor="middle" font-size="10" fill="currentColor" opacity="0.75">Placed in Prod</text>

  <rect x="180" y="48" width="14" height="14" rx="3" fill="#0d9488"/>
  <text x="202" y="59" font-size="12" font-weight="700" fill="currentColor">92 Placed (Rev2_Prod)</text>
  <text x="202" y="75" font-size="10.5" fill="currentColor" opacity="0.75">Verified across BOM &amp; PnP</text>

  <rect x="180" y="100" width="14" height="14" rx="3" fill="#94a3b8"/>
  <text x="202" y="111" font-size="12" font-weight="700" fill="currentColor">11 Omitted (DNP)</text>
  <text x="202" y="127" font-size="10.5" fill="currentColor" opacity="0.75">R26, R28, TP1-TP9 pads only</text>
</svg>"""


def inject_after_first_h1_or_breadcrumbs(html_text: str, block: str) -> str:
    # Insert right after the first </h1> in <main class="doc-main">
    clean = strip_existing(html_text)
    wrapped = f"\n{START_MARK}\n{block}\n{END_MARK}\n"
    idx = clean.find("</h1>")
    if idx != -1:
        pos = idx + len("</h1>")
        return clean[:pos] + wrapped + clean[pos:]
    return clean


def enhance_index():
    path = RTQI_DIR / "index.html"
    txt = strip_existing(path.read_text(encoding="utf-8"))

    visual_block = f"""{START_MARK}
  <section class="visual-section">
    <h2 class="section-title">End-to-End System Flow</h2>
    <div class="flow-pipeline">
      <div class="flow-step">
        <div class="flow-step-num">1</div>
        <h4>Vehicle Sensors &amp; RTQI HAT</h4>
        <p>Road camera + ISM330DHCX 6-axis IMU, IIS2MDC magnetometer, RV-3028 RTC, and NEO-F10N dual-band GNSS with 1PPS.</p>
      </div>
      <div class="flow-step">
        <div class="flow-step-num">2</div>
        <h4>Jetson Nano Edge &amp; Outbox</h4>
        <p>TensorRT/YOLOv8 pothole inference, GPS/IMU geo-tagging, privacy blur, and crash-safe SQLite WAL outbox buffering.</p>
      </div>
      <div class="flow-step">
        <div class="flow-step-num">3</div>
        <h4>FastAPI &amp; PostGIS Server</h4>
        <p>Idempotent batch ingestion, spatial clustering into pothole entities, 4-role RBAC, and CSV/XLSX/PDF/ZIP exports.</p>
      </div>
      <div class="flow-step">
        <div class="flow-step-num">4</div>
        <h4>Municipal GIS Dashboard</h4>
        <p>Interactive Leaflet severity map, device health telemetry, analytics charts, and maintenance workflow tracking.</p>
      </div>
    </div>

    <h2 class="section-title">Engineering Metrics &amp; Data Charts</h2>
    <div class="chart-grid">
      <div class="chart-card">
        <h3>System Power Budget (Estimated)</h3>
        <p class="chart-subtitle">Subsystem power draw across 5V_SYS and 3V3 rails (mW)</p>
        {POWER_BUDGET_SVG}
      </div>
      <div class="chart-card">
        <h3>Automated Test Verification</h3>
        <p class="chart-subtitle">84 total cases: 78 software passed, 6 hardware-dependent skipped</p>
        {TEST_DONUT_SVG}
      </div>
      <div class="chart-card">
        <h3>Specification Requirements</h3>
        <p class="chart-subtitle">76 formal requirements traced in SRS/HRS and Workbook RTM</p>
        {REQ_BAR_SVG}
      </div>
    </div>

    {figure_html("assets/diagrams/01_overall_system_architecture.png", "Overall System Architecture", "Complete 5-layer architecture connecting RTQI HAT sensors, Jetson Nano B01 edge pipeline, FastAPI + PostGIS backend, and GIS dashboard.")}
  </section>
{END_MARK}"""

    marker = '<h2 class="section-title">Documentation &amp; Engineering Deliverables</h2>'
    if marker in txt:
        txt = txt.replace(marker, visual_block + "\n\n  " + marker, 1)
    path.write_text(txt, encoding="utf-8")


def enhance_architecture():
    path = PAGES_DIR / "architecture.html"
    txt = strip_existing(path.read_text(encoding="utf-8"))

    top_block = f"""<div class="visual-section">
  <h2>Architecture Visual Overview</h2>
  <div class="layer-stack">
    <div class="layer-row"><div class="layer-name">Layer 1 · Edge Hardware</div><div class="layer-desc">Jetson Nano 4 GB (B01) + RTQI HAT Rev2_Prod (ISM330DHCX IMU, IIS2MDC Mag, RV-3028 RTC, NEO-F10N GNSS, 15V PD / 3S Buck) + Road Camera.</div></div>
    <div class="layer-row"><div class="layer-name">Layer 2 · Edge Software</div><div class="layer-desc">Python 3.6.9 pipeline: CameraManager, TensorRT/ONNX inference, ByteTrack/IoU tracker, NMEA+1PPS time sync, SQLite WAL outbox.</div></div>
    <div class="layer-row"><div class="layer-name">Layer 3 · Transport &amp; Sync</div><div class="layer-desc">HTTPS + Bearer Device Key, idempotent batch upload, exponential backoff retry, SHA-256 evidence integrity verification.</div></div>
    <div class="layer-row"><div class="layer-name">Layer 4 · Server &amp; PostGIS</div><div class="layer-desc">FastAPI REST API (/api/v1/*), 11-table PostgreSQL + PostGIS spatial database, Alembic migrations, 4-role RBAC &amp; audit logs.</div></div>
    <div class="layer-row"><div class="layer-name">Layer 5 · GIS Dashboard</div><div class="layer-desc">Leaflet interactive pothole map, Chart.js severity/trend analytics, device fleet monitor, and multi-format export center.</div></div>
  </div>
  {figure_html("../assets/diagrams/01_overall_system_architecture.png", "Figure 1 · Overall System Architecture", "5-layer end-to-end architecture from vehicle edge to municipal server.")}
  <div class="chart-grid">
    <div class="chart-card">
      {figure_html("../assets/diagrams/04_software_module_diagram.png", "Figure 4 · Software Module Diagram", "Edge, Server, and Dashboard module boundaries.")}
    </div>
    <div class="chart-card">
      {figure_html("../assets/diagrams/05_data_flow_diagram.png", "Figure 5 · Data Flow Diagram", "Frame capture to PostGIS spatial clustering.")}
    </div>
    <div class="chart-card">
      {figure_html("../assets/diagrams/06_database_er_diagram.png", "Figure 6 · Database ER Diagram", "11 server tables + 4 edge SQLite tables.")}
    </div>
    <div class="chart-card">
      {figure_html("../assets/diagrams/07_deployment_architecture.png", "Figure 7 · Deployment Architecture", "Vehicle systemd units & server topology.")}
    </div>
  </div>
  {figure_html("../assets/diagrams/08_sequence_diagram.png", "Figure 8 · End-to-End Runtime Sequence", "Detection, offline buffering, idempotent sync, and dashboard query.")}
</div>"""

    txt = inject_after_first_h1_or_breadcrumbs(txt, top_block)
    path.write_text(txt, encoding="utf-8")


def enhance_hardware_pages():
    # hardware-discovery.html
    p1 = PAGES_DIR / "hardware-discovery.html"
    t1 = f"""<div class="visual-section">
  <h2>Hardware Block &amp; Pinout Visuals</h2>
  <div class="chart-grid">
    <div class="chart-card">
      <h3>Rev2_Prod BOM Placement</h3>
      <p class="chart-subtitle">103 PCB designators: 92 assembled, 11 DNP (R26, R28, TP1-TP9)</p>
      {BOM_DONUT_SVG}
    </div>
    <div class="chart-card">
      <h3>Power Budget Distribution</h3>
      <p class="chart-subtitle">Estimated rail loads across 5V_SYS and 3V3_GNSS</p>
      {POWER_BUDGET_SVG}
    </div>
  </div>
  {figure_html("../assets/diagrams/02_physical_hardware_block.png", "Figure 2 · Physical Hardware Block Diagram", "RTQI HAT Rev2_Prod power rails, ideal-diode ORing, buck converter, and sensor buses.")}
  {figure_html("../assets/diagrams/03_pin_connection_diagram.png", "Figure 3 · J6 to Jetson J41 Pin Connection Diagram", "40-pin physical header mapping and bus assignments.")}
</div>"""
    p1.write_text(inject_after_first_h1_or_breadcrumbs(p1.read_text(encoding="utf-8"), t1), encoding="utf-8")

    # hardware-review.html
    p2 = PAGES_DIR / "hardware-review.html"
    t2 = f"""<div class="visual-section">
  <h2>Power Path &amp; 3D PCB Visuals</h2>
  <div class="chart-card">
    <h3>Rev2_Prod Power Path &amp; UVLO Flow</h3>
    <p class="chart-subtitle">USB-C PD (15 V) + XT30 (3S) -> Ideal Diode ORing (V_BUS) -> LM76005 Buck (~11.38 V UVLO) -> J5 Shunts</p>
    {POWER_FLOW_SVG}
  </div>
  <div class="chart-grid">
    {figure_html("../assets/previews/RTQI_Jetson_HAT_Top.png", "RTQI HAT Top 3D View", "J4 USB-C, J3 XT30, J5 shunts, U1 GNSS, U2 IMU, U4 RTC.")}
    {figure_html("../assets/previews/RTQI_Jetson_HAT_Bottom.png", "RTQI HAT Bottom 3D View", "Bottom-mounted J6 40-pin Samtec receptacle.")}
  </div>
</div>"""
    p2.write_text(inject_after_first_h1_or_breadcrumbs(p2.read_text(encoding="utf-8"), t2), encoding="utf-8")


def enhance_srs():
    p = PAGES_DIR / "srs-hrs.html"
    block = f"""<div class="visual-section">
  <h2>Requirements &amp; Verification Overview</h2>
  <div class="chart-grid">
    <div class="chart-card">
      <h3>Requirements by Category (76 Total)</h3>
      <p class="chart-subtitle">Functional (FR-001..038), Non-Functional (NFR-001..025), Hardware (HR-001..013)</p>
      {REQ_BAR_SVG}
    </div>
    <div class="chart-card">
      <h3>Automated Verification Coverage</h3>
      <p class="chart-subtitle">Software test suite status (hardware tests isolated &amp; marked)</p>
      {TEST_DONUT_SVG}
    </div>
  </div>
</div>"""
    p.write_text(inject_after_first_h1_or_breadcrumbs(p.read_text(encoding="utf-8"), block), encoding="utf-8")


def enhance_roadmap():
    p = PAGES_DIR / "roadmap.html"
    stages = [
        ("Stage 1 · Discovery & Pinout", 0, 12, "done", "Complete"),
        ("Stage 2 · SRS & HRS", 8, 12, "done", "Complete"),
        ("Stage 3 · System Architecture", 16, 12, "done", "Complete"),
        ("Stage 4 · Hardware Bench", 12, 16, "blocked", "Hardware Req"),
        ("Stage 5 · Jetson OS & Pinmux", 24, 12, "blocked", "Hardware Req"),
        ("Stage 6 · AI Model & TensorRT", 28, 18, "done", "SW Ready"),
        ("Stage 7 · Edge Application", 28, 18, "done", "Tested (SW)"),
        ("Stage 8 · SQLite WAL & Sync", 42, 14, "done", "Tested (SW)"),
        ("Stage 9 · Server & PostGIS", 28, 16, "done", "Tested (SW)"),
        ("Stage 10 · FastAPI REST APIs", 40, 14, "done", "Tested (SW)"),
        ("Stage 11 · GIS Web Dashboard", 50, 16, "done", "Tested (SW)"),
        ("Stage 12 · E2E Integration", 64, 14, "done", "78 Passed"),
        ("Stage 13 · Vehicle Field Trials", 78, 14, "blocked", "Hardware Req"),
        ("Stage 14 · Prod Deployment", 90, 10, "blocked", "Hardware Req"),
    ]
    rows_html = []
    for name, left, width, cls, status in stages:
        badge_cls = "badge-ok" if cls == "done" else "badge-warn"
        rows_html.append(
            f'<div class="gantt-row"><div><strong>{name}</strong></div>'
            f'<div class="gantt-track"><div class="gantt-bar {cls}" style="left:{left}%;width:{width}%;"></div></div>'
            f'<div><span class="badge {badge_cls}">{status}</span></div></div>'
        )
    block = f"""<div class="visual-section">
  <h2>14-Stage Delivery Schedule &amp; Status</h2>
  <div class="gantt-card">
    {"".join(rows_html)}
  </div>
</div>"""
    p.write_text(inject_after_first_h1_or_breadcrumbs(p.read_text(encoding="utf-8"), block), encoding="utf-8")


def enhance_bringup_and_guides():
    # jetson-bringup.html
    jb = PAGES_DIR / "jetson-bringup.html"
    jb_block = f"""<div class="visual-section">
  <h2>Safe Bring-up Sequence</h2>
  <div class="flow-pipeline">
    <div class="flow-step"><div class="flow-step-num">1</div><h4>Inspect J5 Shunts</h4><p>Keep both J5 shunts OPEN when powering Jetson and HAT separately.</p></div>
    <div class="flow-step"><div class="flow-step-num">2</div><h4>Verify HAT Rails</h4><p>Apply 15 V USB-C PD or 12.5 V bench supply (&gt;11.38 V UVLO) and check 5 V / 3.3 V.</p></div>
    <div class="flow-step"><div class="flow-step-num">3</div><h4>Configure Jetson-IO</h4><p>Enable SPI1, I2C1, UART1 (disable nvgetty), and GPIO PBB.00 (1PPS).</p></div>
    <div class="flow-step"><div class="flow-step-num">4</div><h4>Run Sensor Script</h4><p>Execute <code>examples/rtqi_hat.py</code> to verify IMU, Mag, RTC, and GNSS 1PPS.</p></div>
  </div>
  {figure_html("../assets/diagrams/03_pin_connection_diagram.png", "J6 <-> J41 Header Reference", "Verify physical pin 1 alignment before mating the HAT to the Jetson Nano B01.")}
</div>"""
    jb.write_text(inject_after_first_h1_or_breadcrumbs(jb.read_text(encoding="utf-8"), jb_block), encoding="utf-8")

    # execution-guide.html
    eg = PAGES_DIR / "execution-guide.html"
    eg_block = f"""<div class="visual-section">
  <h2>Deployment &amp; Execution Flow</h2>
  <div class="flow-pipeline">
    <div class="flow-step"><div class="flow-step-num">1</div><h4>Database &amp; Server</h4><p>Apply PostgreSQL + PostGIS DDL, run Alembic migrations, start FastAPI uvicorn service.</p></div>
    <div class="flow-step"><div class="flow-step-num">2</div><h4>Edge Runtime</h4><p>Configure <code>edge.yaml</code>, load TensorRT/ONNX weights, start <code>rtqi-edge.service</code>.</p></div>
    <div class="flow-step"><div class="flow-step-num">3</div><h4>GIS Dashboard</h4><p>Serve <code>dashboard/</code> over HTTPS/Nginx and authenticate with RBAC operator/admin role.</p></div>
    <div class="flow-step"><div class="flow-step-num">4</div><h4>Verify Suite</h4><p>Run <code>python -m pytest -q</code> (78 software tests pass; 6 hardware tests flagged).</p></div>
  </div>
  {figure_html("../assets/diagrams/07_deployment_architecture.png", "Deployment Topology", "Production vehicle-to-server deployment architecture.")}
</div>"""
    eg.write_text(inject_after_first_h1_or_breadcrumbs(eg.read_text(encoding="utf-8"), eg_block), encoding="utf-8")


def main():
    enhance_index()
    enhance_architecture()
    enhance_hardware_pages()
    enhance_srs()
    enhance_roadmap()
    enhance_bringup_and_guides()
    print("Enhanced all pages in:", RTQI_DIR)


if __name__ == "__main__":
    main()

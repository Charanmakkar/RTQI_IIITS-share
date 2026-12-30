#!/usr/bin/env python3
"""Wire RPi5 HAT V3 & V4 cleanly into all 25 hw-portal headers, hw-portal/index.html,
diagrams.html, Master Hub (index.html), pages/hardware.html, pages/reports.html,
assets/js/search-index.js (all 77 HTML files), and README.md.
"""
from __future__ import annotations

import html
import json
import re
from pathlib import Path

ROOT = Path(r"c:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS\RTQI_WEBSITE")
HW = ROOT / "hw-portal"

HW_RPI5_DOCS = [
    ("pages/docs/hardware/rpi5-hardware-review.html", "RPi 5 Hardware Design Review"),
    ("pages/docs/hardware/rpi5-bringup.html", "RPi 5 HAT Bring-Up Guide"),
    ("pages/docs/hardware/jetson-to-rpi5-migration.html", "Jetson → RPi 5 Migration Matrix"),
    ("pages/docs/hardware/schematic-circuit-analysis.html", "Schematic Circuit Analysis & DNP"),
    ("pages/docs/hardware/test-report-and-poc.html", "Hardware Test Report & POC"),
    ("pages/docs/hardware/circuit-test-results.html", "Circuit Test Results (23/25 · 2 Warn)"),
    ("pages/docs/hardware/final-integrity-report.html", "Final Board Integrity (10/10)"),
    ("pages/docs/hardware/build-2layer-report.html", "2-Layer PCB Build Report"),
    ("pages/docs/hardware/upgrade-v2-report.html", "HAT Design Upgrade v2 Report"),
    ("pages/docs/hardware/rtqi-rpi5-hat-rev1-2layer-bom.html", "RPi5_HAT Rev1 BOM (98 Rows)"),
    ("pages/docs/hardware/rtqi-rpi5-hat-rev1-2layer-cpl.html", "RPi5_HAT Pick & Place (CPL)"),
    ("pages/docs/hardware/rtqi-rpi5-hat-poc.html", "RPi5_HAT Driver POC (Python)"),
    ("pages/docs/hardware/rtqi-rpi5-hat-dts.html", "RPi5_HAT Device Tree Overlay"),
    ("pages/docs/hardware/eeprom-settings.html", "CAT24C32 EEPROM Settings"),
]

HW_JETSON_ARCHIVE = [
    ("pages/docs/hardware/rtqi-jetson-hat-bom-xlsx.html", "Production BOM (Rev2 XLSX)"),
    ("pages/docs/hardware/rtqi-jetson-hat-kicad-bom.html", "KiCad BOM (Rev2_Prod)"),
    ("pages/docs/hardware/rtqi-jetson-hat-pick-place.html", "Pick & Place (Rev2 CPL)"),
    ("pages/docs/hardware/rtqi-jetson-hat-schematic-pdf.html", "A3 Schematic Data"),
    ("pages/docs/hardware/rtqi-jetson-hat-drc-report.html", "Altium DRC Report"),
    ("pages/docs/hardware/rtqi-jetson-hat-kicad-drc.html", "KiCad DRC Evidence"),
    ("pages/docs/hardware/rtqi-jetson-hat-npth-drill.html", "NPTH Mounting Holes (Drill)"),
    ("pages/docs/hardware/rtqi-jetson-hat-fidelity-audit.html", "Net Fidelity Audit"),
]

HW_V4_PAGES = [
    ("pages/rpi5-hat-v4.html", "V4 Overview & 3D Gallery"),
    ("pages/rpi5-hat-v4-hardware-review.html", "V4 Hardware Design Review"),
    ("pages/rpi5-hat-v4-bringup-guide.html", "V4 12 Test Pads & Bring-Up"),
    ("pages/rpi5-hat-v4-verification.html", "V4 KiCad Verification (20/20)"),
    ("pages/rpi5-hat-v4-bom-budget.html", "V4 BOM, CPL & INR Budget"),
    ("pages/rpi5-hat-v4-config-fab.html", "V4 config.txt & Fab Info"),
]

HW_V3_PAGES = [
    ("pages/rpi5-hat-v3.html", "V3 Overview & 3D Gallery"),
    ("pages/rpi5-hat-v3-hardware-review.html", "V3 Hardware Design Review"),
    ("pages/rpi5-hat-v3-bringup-guide.html", "V3 60 Test Points & Bring-Up"),
    ("pages/rpi5-hat-v3-verification.html", "V3 KiCad Verification (23/23)"),
    ("pages/rpi5-hat-v3-bom-budget.html", "V3 BOM, CPL & INR Budget"),
    ("pages/rpi5-hat-v3-config-fab.html", "V3 Config, DTS & Fab Info"),
]


def build_hw_header(hw_prefix: str, root_prefix: str, cur_rel_hw: str) -> str:
    def item_link(rel_hw: str, label: str) -> str:
        act = ' class="active" aria-current="page"' if cur_rel_hw == rel_hw else ""
        return f'          <a href="{hw_prefix}{rel_hw}"{act}>{html.escape(label)}</a>'

    def root_link(rel_root: str, label: str) -> str:
        return f'          <a href="{root_prefix}{rel_root}">{html.escape(label)}</a>'

    hw_set = {
        "pages/hardware-discovery.html", "pages/hardware-review.html",
        "pages/schematic-circuit-analysis.html", "pages/pcb-mechanical-fit.html",
        "pages/jetson-bringup.html", "pages/migration.html",
        *(r for r, _ in HW_V4_PAGES),
        *(r for r, _ in HW_V3_PAGES),
    }
    hw_active = "active" if cur_rel_hw in hw_set else ""
    arch_active = "active" if cur_rel_hw in {
        "pages/architecture.html", "pages/srs-hrs.html", "pages/diagrams.html",
    } else ""
    del_active = "active" if cur_rel_hw in {
        "pages/roadmap.html", "pages/execution-guide.html", "pages/workbook.html",
    } else ""
    ov_active = " active" if cur_rel_hw == "index.html" else ""
    ov_curr = ' aria-current="page"' if cur_rel_hw == "index.html" else ""

    v4_links = "\n".join(item_link(u, lbl) for u, lbl in HW_V4_PAGES)
    v3_links = "\n".join(item_link(u, lbl) for u, lbl in HW_V3_PAGES)
    rpi5_links = "\n".join(root_link(u, lbl) for u, lbl in HW_RPI5_DOCS)
    jetson_links = "\n".join(root_link(u, lbl) for u, lbl in HW_JETSON_ARCHIVE)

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
          <div class="nav-dropdown-group">RPi5 HAT V4 — Low-Cost (6)</div>
{v4_links}
          <div class="nav-dropdown-group">RPi5 HAT V3 — Isolated (6)</div>
{v3_links}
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
{root_link("pages/docs/planning/pothole-detection-system-engineering-documentation.html", "Full Engineering Spec (Web)")}
{root_link("pages/docs/planning/pothole-detection-system-technical-workbook.html", "29-Sheet Workbook (Formula-Eval)")}
        </div>
      </li>
      <li class="nav-item">
        <button class="nav-dropdown-btn {del_active}" type="button">Delivery ▾</button>
        <div class="nav-dropdown-menu">
          <div class="nav-dropdown-group">Execution &amp; Data (3)</div>
{item_link("pages/roadmap.html", "14-Stage Roadmap & Status")}
{item_link("pages/execution-guide.html", "Project Execution Guide")}
{item_link("pages/workbook.html", "Technical Workbook (29 Sheets)")}
          <div class="nav-dropdown-group">Costing &amp; Planning</div>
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
          <div class="nav-dropdown-group">Interactive 3D Viewers (4)</div>
{item_link("3D/RTQI_RPi5_V4_3D_Viewer.html", "V4 3D Viewer (Low-Cost)")}
{item_link("3D/RTQI_RPi5_V3_3D_Viewer.html", "V3 3D Viewer (Isolated)")}
{item_link("3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html", "Rev2 Std 3D Viewer")}
{item_link("3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html", "Rev2 Zoned 3D Viewer")}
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


def update_all_hw_headers() -> int:
    files = [HW / "index.html", *sorted((HW / "pages").glob("*.html"))]
    for p in files:
        is_root = p.parent.name == "hw-portal"
        hw_prefix = "" if is_root else "../"
        root_prefix = "../" if is_root else "../../"
        cur_rel_hw = p.relative_to(HW).as_posix()
        txt = p.read_text(encoding="utf-8")
        txt = re.sub(r'<header class="site-header">[\s\S]*?</header>', build_hw_header(hw_prefix, root_prefix, cur_rel_hw), txt, count=1)
        p.write_text(txt, encoding="utf-8")
    return len(files)


def update_hw_index() -> None:
    p = HW / "index.html"
    txt = p.read_text(encoding="utf-8")

    # Add hero buttons for V4 & V3 (idempotent)
    txt = re.sub(r'\s*<a class="btn btn-outline" href="pages/rpi5-hat-v[34]\.html">[^<]*</a>', '', txt)
    txt = txt.replace(
        '<a class="btn btn-outline" href="pages/diagrams.html">View Diagrams (8)</a>',
        '<a class="btn btn-outline" href="pages/rpi5-hat-v4.html">RPi5 HAT V4 (Low-Cost)</a>\n'
        '      <a class="btn btn-outline" href="pages/rpi5-hat-v3.html">RPi5 HAT V3 (Isolated)</a>\n'
        '      <a class="btn btn-outline" href="pages/diagrams.html">View Diagrams &amp; 3D</a>',
        1,
    )

    # Remove prior injected spotlight block for idempotency
    txt = re.sub(r'<!-- RTQI_V3_V4_SPOTLIGHT_START -->[\s\S]*?<!-- RTQI_V3_V4_SPOTLIGHT_END -->\s*', '', txt)
    spotlight = """<!-- RTQI_V3_V4_SPOTLIGHT_START -->
  <section style="margin:24px 0 8px;">
    <h2 class="section-title">Latest Raspberry Pi 5 HAT Revisions — V4 (Low-Cost) &amp; V3 (Isolated)</h2>
    <div class="cards-grid">
      <article class="card">
        <div>
          <span class="card-tag">Rev V4.0 · Low-Cost · 20/20 Pass</span>
          <h3>RTQI RPi5 HAT V4 — Non-Isolated 2-Layer</h3>
          <p><code>65 × 56 mm</code>, <code>1 oz Cu</code> LF-HASL, single unified <code>GND</code>, <strong>68 items</strong> (12 test pads), <code>AP64501</code> 5.10 V/5 A buck, <code>AOD409</code> P-MOS, <code>AP2112K-3.3</code>, <code>ATGM336H</code> GNSS &amp; <code>LSM6DS3TR-C</code>. <strong>Raw BOM ₹852 (−84.4% vs V3)</strong> · Landed ₹10,057.</p>
          <p style="display:flex;flex-wrap:wrap;gap:6px;margin-top:10px;font-size:0.8rem;">
            <a class="wb-jump" href="pages/rpi5-hat-v4-hardware-review.html">HW Review</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-bringup-guide.html">12 TPs</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-verification.html">20/20 Verify</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-bom-budget.html">BOM/₹</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-config-fab.html">Config/Fab</a>
            <a class="wb-jump" href="3D/RTQI_RPi5_V4_3D_Viewer.html">3D Viewer ↗</a>
          </p>
        </div>
        <a class="card-link" href="pages/rpi5-hat-v4.html">Open V4 Overview &amp; 3D Artifacts →</a>
      </article>
      <article class="card">
        <div>
          <span class="card-tag">Rev V3.0 · 5 kVrms Isolated · 23/23 Pass</span>
          <h3>RTQI RPi5 HAT V3 — Isolated Dual-Buck</h3>
          <p><code>85 × 64 mm</code>, <code>2 oz Cu</code> ENIG, 2.5 mm isolation moat (<code>ISO7742</code> + <code>ISO7763</code>), <strong>174 footprints</strong>, dual bucks (<code>LM76005</code> + <code>LM76003</code>), <code>NEO-F10N</code> dual-band GNSS, <code>ISM330DHCX</code> + <code>IIS2MDC</code>, 60 ENIG TPs + 3 tap headers. <strong>Raw BOM ₹5,449</strong> · Landed ₹28,105.</p>
          <p style="display:flex;flex-wrap:wrap;gap:6px;margin-top:10px;font-size:0.8rem;">
            <a class="wb-jump" href="pages/rpi5-hat-v3-hardware-review.html">HW Review</a>
            <a class="wb-jump" href="pages/rpi5-hat-v3-bringup-guide.html">60 TPs</a>
            <a class="wb-jump" href="pages/rpi5-hat-v3-verification.html">23/23 Verify</a>
            <a class="wb-jump" href="pages/rpi5-hat-v3-bom-budget.html">BOM/₹</a>
            <a class="wb-jump" href="pages/rpi5-hat-v3-config-fab.html">DTS/Fab</a>
            <a class="wb-jump" href="3D/RTQI_RPi5_V3_3D_Viewer.html">3D Viewer ↗</a>
          </p>
        </div>
        <a class="card-link" href="pages/rpi5-hat-v3.html">Open V3 Overview &amp; 3D Artifacts →</a>
      </article>
    </div>
  </section>
<!-- RTQI_V3_V4_SPOTLIGHT_END -->
  """
    txt = txt.replace('<!-- RTQI_VISUAL_ENHANCEMENT_START -->', spotlight + '<!-- RTQI_VISUAL_ENHANCEMENT_START -->', 1)
    p.write_text(txt, encoding="utf-8")


def update_diagrams_page() -> None:
    p = HW / "pages" / "diagrams.html"
    txt = p.read_text(encoding="utf-8")
    txt = re.sub(r'<!-- RTQI_V3_V4_GALLERY_START -->[\s\S]*?<!-- RTQI_V3_V4_GALLERY_END -->\s*', '', txt)

    v3v4_gallery = """<!-- RTQI_V3_V4_GALLERY_START -->
  <h2 class="section-title">RPi5 HAT V4 — Low-Cost Non-Isolated Renders &amp; Engineering Views (9)</h2>
  <p style="color:var(--muted);margin:0 0 14px;"><code>65.0 × 56.0 mm</code> · 2-Layer 1 oz LF-HASL · <code>68</code> items · Raw BOM <code>₹852</code> · <code>20/20 PASS</code> · <a href="../pages/rpi5-hat-v4.html"><strong>V4 Overview &amp; CAD Artifacts →</strong></a> · <a href="../3D/RTQI_RPi5_V4_3D_Viewer.html"><strong>Launch V4 3D Viewer →</strong></a></p>
  <div class="diagram-grid">
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Isometric.png" alt="RPi5 HAT V4 — 3D Isometric View"><div class="diagram-card-body"><h3>V4 — 3D Isometric (Studio PBR)</h3><p>Compact 65 × 56 mm non-isolated assembly (<code>hw-portal/3D/</code>).</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Top.png" alt="RPi5 HAT V4 — 3D Top View (F.Cu)"><div class="diagram-card-body"><h3>V4 — 3D Top (F.Cu)</h3><p>Direct 3.3 V host, GNSS 50.24 Ω CPWG, IMU, AP64501 buck &amp; 12 TPs.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Bottom.png" alt="RPi5 HAT V4 — 3D Bottom View (B.Cu)"><div class="diagram-card-body"><h3>V4 — 3D Bottom (B.Cu)</h3><p>Single unified GND plane &amp; 20 mm J6 stacking header.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Side_Clearance.png" alt="RPi5 HAT V4 — Side Clearance Stack"><div class="diagram-card-body"><h3>V4 — Side Stack Clearance</h3><p>16–20 mm clearance check over RPi 5 Active Cooler.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_2D_Layout_Map.png" alt="RPi5 HAT V4 — 2D Layout Map"><div class="diagram-card-body"><h3>V4 — 2D Layout Map</h3><p>Zone map, FPC cutout, M2.5 mounting holes &amp; TP1–TP12.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_System_Block_Diagram.png" alt="RPi5 HAT V4 — System Block Diagram"><div class="diagram-card-body"><h3>V4 — System Block Diagram</h3><p>AOD409 protection, AP64501 buck, AP2112K LDO &amp; sensors.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Pinout_And_TestPoints.png" alt="RPi5 HAT V4 — Pinout & 12-TP Card"><div class="diagram-card-body"><h3>V4 — Pinout &amp; 12-TP Card</h3><p>40-pin J6 mapping &amp; TP1–TP12 probe table.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Simulation_Plots.png" alt="RPi5 HAT V4 — Circuit Simulation Plots"><div class="diagram-card-body"><h3>V4 — Simulation Plots</h3><p>Efficiency, thermal margin, inductor ripple &amp; LDO headroom.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Cost_Charts.png" alt="RPi5 HAT V4 — Cost Charts"><div class="diagram-card-body"><h3>V4 — Cost Charts (INR ₹)</h3><p>V2 vs V3 vs V4 landed cost across 3 fab/BOM vendors.</p></div></article>
  </div>

  <h2 class="section-title">RPi5 HAT V3 — Isolated Dual-Buck Renders &amp; Engineering Views (9)</h2>
  <p style="color:var(--muted);margin:0 0 14px;"><code>85.0 × 64.0 mm</code> · 2-Layer 2 oz ENIG · 5 kVrms isolation · <code>174</code> footprints · Raw BOM <code>₹5,449</code> · <code>23/23 PASS</code> · <a href="../pages/rpi5-hat-v3.html"><strong>V3 Overview &amp; CAD Artifacts →</strong></a> · <a href="../3D/RTQI_RPi5_V3_3D_Viewer.html"><strong>Launch V3 3D Viewer →</strong></a></p>
  <div class="diagram-grid">
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V3_3D_Isometric.png" alt="RPi5 HAT V3 — 3D Isometric View"><div class="diagram-card-body"><h3>V3 — 3D Isometric (Studio PBR)</h3><p>Isolated Rev V3.0 PCB with green Phoenix terminals &amp; 60 ENIG TPs.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V3_3D_Top.png" alt="RPi5 HAT V3 — 3D Top View (F.Cu)"><div class="diagram-card-body"><h3>V3 — 3D Top (F.Cu)</h3><p>2.5 mm L-shaped moat, dual bucks, NEO-F10N &amp; ISM330DHCX/IIS2MDC.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V3_3D_Bottom.png" alt="RPi5 HAT V3 — 3D Bottom View (B.Cu)"><div class="diagram-card-body"><h3>V3 — 3D Bottom (B.Cu)</h3><p>Split GND_RPI / GND_ISO planes &amp; 20 mm J6 stacking header.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V3_3D_Side_Clearance.png" alt="RPi5 HAT V3 — Side Clearance Stack"><div class="diagram-card-body"><h3>V3 — Side Stack Clearance</h3><p>20 mm M2.5 standoff clearance over RPi 5 Active Cooler.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v3/RTQI_RPi5_V3_2D_Layout_Map.png" alt="RPi5 HAT V3 — 2D Layout Map"><div class="diagram-card-body"><h3>V3 — 2D Zoned Layout Map</h3><p>Isolation barrier, keep-outs &amp; TP1–TP60 banks.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v3/RTQI_RPi5_V3_System_Block_Diagram.png" alt="RPi5 HAT V3 — System Block Diagram"><div class="diagram-card-body"><h3>V3 — System Block Diagram</h3><p>Dual synchronous bucks, 5 kVrms isolators &amp; sensors.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v3/RTQI_RPi5_V3_Pinout_And_TestPoints.png" alt="RPi5 HAT V3 — Pinout & 60-TP Card"><div class="diagram-card-body"><h3>V3 — Pinout &amp; 60-TP Card</h3><p>40-pin J6 mapping, DuPont tap headers &amp; TP1–TP60.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v3/RTQI_RPi5_V3_Simulation_Plots.png" alt="RPi5 HAT V3 — Circuit Simulation Plots"><div class="diagram-card-body"><h3>V3 — Simulation Plots</h3><p>Buck efficiency, thermal curve, ripple, UVLO &amp; magnetic keep-out.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v3/RTQI_RPi5_V3_Cost_Charts.png" alt="RPi5 HAT V3 — Cost Charts"><div class="diagram-card-body"><h3>V3 — Cost Charts (INR ₹)</h3><p>JLCPCB vs LionCircuits vs PCBWay &amp; V2 vs V3 delta.</p></div></article>
  </div>
<!-- RTQI_V3_V4_GALLERY_END -->
  """
    txt = txt.replace('<h2 class="section-title">RPi5 HAT+ Rev2', v3v4_gallery + '<h2 class="section-title">RPi5 HAT+ Rev2', 1)
    p.write_text(txt, encoding="utf-8")


def update_hub_pages(total_html: int) -> None:
    # 1. index.html
    ip = ROOT / "index.html"
    itxt = ip.read_text(encoding="utf-8")
    itxt = itxt.replace("Search all 62 pages", f"Search all {total_html} pages")
    itxt = itxt.replace("<span><strong>62</strong> HTML Webpages</span>", f"<span><strong>{total_html}</strong> HTML Webpages</span>")
    itxt = itxt.replace("<span><strong>13</strong> Full HW Portal Pages</span>", "<span><strong>25</strong> Full HW Portal Pages</span>")
    itxt = itxt.replace("<span><strong>18+2</strong> Diagrams, PBR Renders &amp; 3D</span>", "<span><strong>36+4</strong> Diagrams, PBR Renders &amp; 3D</span>")
    itxt = itxt.replace("13 Pages • 17 Visuals • Ctrl+K", "25 Pages • 36 Visuals • Ctrl+K")
    itxt = itxt.replace("Open HW Portal (13 Pages) →", "Open HW Portal (25 Pages) →")
    itxt = re.sub(r'\s*<a href="hw-portal/pages/rpi5-hat-v[34]\.html">[^<]*</a>', '', itxt)
    itxt = itxt.replace(
        '<a href="hw-portal/pages/hardware-discovery.html">Phase 0 Discovery</a>',
        '<a href="hw-portal/pages/rpi5-hat-v4.html">RPi5 HAT V4 (Low-Cost)</a>\n                <a href="hw-portal/pages/rpi5-hat-v3.html">RPi5 HAT V3 (Isolated)</a>\n                <a href="hw-portal/pages/hardware-discovery.html">Phase 0 Discovery</a>',
        1,
    )
    itxt = re.sub(r'\s*<a href="hw-portal/3D/RTQI_RPi5_V[34]_3D_Viewer\.html" class="btn">[^<]*</a>', '', itxt)
    itxt = itxt.replace(
        '<a href="hw-portal/3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html" class="btn">3D Viewer</a>',
        '<a href="hw-portal/3D/RTQI_RPi5_V4_3D_Viewer.html" class="btn">V4 3D</a>\n              <a href="hw-portal/3D/RTQI_RPi5_V3_3D_Viewer.html" class="btn">V3 3D</a>\n              <a href="hw-portal/3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html" class="btn">Rev2 3D</a>',
        1,
    )
    ip.write_text(itxt, encoding="utf-8")

    # 2. pages/hardware.html
    hp = ROOT / "pages" / "hardware.html"
    htxt = hp.read_text(encoding="utf-8")
    htxt = htxt.replace("Search all 62 pages", f"Search all {total_html} pages")
    htxt = htxt.replace("Launch Full HW Portal (13 Pages) →", "Launch Full HW Portal (25 Pages) →")
    htxt = re.sub(r'\s*<a href="\.\./hw-portal/pages/rpi5-hat-v[34]\.html" class="btn">[^<]*</a>', '', htxt)
    htxt = htxt.replace(
        '<a href="../hw-portal/3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html" class="btn">Interactive 3D Viewer</a>',
        '<a href="../hw-portal/pages/rpi5-hat-v4.html" class="btn">RPi5 HAT V4 (₹852 BOM)</a>\n        <a href="../hw-portal/pages/rpi5-hat-v3.html" class="btn">RPi5 HAT V3 (Isolated)</a>\n        <a href="../hw-portal/3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html" class="btn">Rev2 3D Viewer</a>',
        1,
    )
    hp.write_text(htxt, encoding="utf-8")

    # 3. pages/reports.html
    rp = ROOT / "pages" / "reports.html"
    rtxt = rp.read_text(encoding="utf-8")
    rtxt = rtxt.replace("Search all 62 pages", f"Search all {total_html} pages")
    rtxt = rtxt.replace(f"Full Web Document Library (62 Pages", f"Full Web Document Library ({total_html} Pages")
    rtxt = rtxt.replace("Full Embedded Engineering Portals (14 Pages)", "Full Embedded Engineering Portals (26 Pages)")
    rtxt = rtxt.replace("13 Pages • HW", "25 Pages • HW")
    rtxt = re.sub(r'<!-- RTQI_V3_V4_LIB_START -->[\s\S]*?<!-- RTQI_V3_V4_LIB_END -->\s*', '', rtxt)
    v3v4_lib = """<!-- RTQI_V3_V4_LIB_START -->
    <div class="card" data-filter-group="rpi5-v3-v4">
      <div class="section-head"><h2><span class="section-num">00B</span>RPi5 HAT V4 &amp; V3 Native Portal Pages (12 pages + 2 3D Viewers)</h2></div>
      <div class="grid-3" style="margin-bottom:0;">
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v4.html"><span class="pill pill-teal">V4 Overview</span><h3>RPi5 HAT V4 (Low-Cost)</h3><p>65×56 mm, 1 oz LF-HASL, ₹852 BOM, 20/20 PASS, 4 PBR renders &amp; CAD artifacts.</p></a>
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v4-hardware-review.html"><span class="pill pill-teal">V4 Review</span><h3>V4 Hardware Design Review</h3><p>Cost-cutting vs V3, TVS/P-MOS choices &amp; 1 oz CPWG.</p></a>
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v4-bringup-guide.html"><span class="pill pill-teal">V4 Bring-Up</span><h3>V4 12 Test Pads &amp; Bring-Up</h3><p>1-jumper JP1 modes, TP1–TP12 &amp; power-up checklist.</p></a>
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v4-verification.html"><span class="pill pill-green">20 / 20 Pass</span><h3>V4 KiCad Verification</h3><p>Filterable JSON check matrix &amp; pre-fab handoff.</p></a>
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v4-bom-budget.html"><span class="pill pill-amber">V4 BOM / ₹</span><h3>V4 BOM, CPL &amp; Cost Workbook</h3><p>7 formula sheets, 68 BOM rows &amp; 56 CPL rows.</p></a>
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v4-config-fab.html"><span class="pill pill-purple">V4 Config</span><h3>V4 config.txt &amp; Fab Info</h3><p>UART0/SPI0/1PPS snippet, BoardInfo &amp; NPTH drill.</p></a>
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v3.html"><span class="pill pill-blue">V3 Overview</span><h3>RPi5 HAT V3 (Isolated)</h3><p>85×64 mm, 2 oz ENIG, 5 kVrms moat, 23/23 PASS &amp; CAD artifacts.</p></a>
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v3-hardware-review.html"><span class="pill pill-blue">V3 Review</span><h3>V3 Hardware Design Review</h3><p>7 isolated subsystems, removed blocks &amp; 5 fixes.</p></a>
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v3-bringup-guide.html"><span class="pill pill-blue">V3 Bring-Up</span><h3>V3 60 Test Points &amp; Bring-Up</h3><p>JP1/JP2 modes, 3 DuPont headers &amp; TP1–TP60.</p></a>
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v3-verification.html"><span class="pill pill-green">23 / 23 Pass</span><h3>V3 KiCad Verification</h3><p>Filterable JSON check matrix &amp; KiCad handoff.</p></a>
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v3-bom-budget.html"><span class="pill pill-amber">V3 BOM / ₹</span><h3>V3 BOM, CPL &amp; Cost Workbook</h3><p>7 formula sheets, 174 BOM rows &amp; 114 CPL rows.</p></a>
        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/pages/rpi5-hat-v3-config-fab.html"><span class="pill pill-purple">V3 Config</span><h3>V3 Config, DTS &amp; Fab Info</h3><p>config.txt, rtqi-rpi5-v3.dts, BoardInfo &amp; NPTH drill.</p></a>
      </div>
    </div>
    <!-- RTQI_V3_V4_LIB_END -->
    """
    rtxt = rtxt.replace('<div class="card" data-filter-group="evaluation">', v3v4_lib + '<div class="card" data-filter-group="evaluation">', 1)
    rtxt = rtxt.replace('<button type="button" class="filter-chip active" data-cat="all">All (40)</button>', '<button type="button" class="filter-chip active" data-cat="all">All (52)</button>')
    rtxt = rtxt.replace('<button type="button" class="filter-chip" data-cat="rpi5-hw">RPi5_HAT HW (13)</button>', '<button type="button" class="filter-chip" data-cat="rpi5-hw">RPi5_HAT HW (25)</button>')
    rp.write_text(rtxt, encoding="utf-8")

    # Update remaining "Search all 62 pages" labels across hub/doc pages
    updated_aria = 0
    for hp_all in sorted(ROOT.rglob("*.html")):
        t = hp_all.read_text(encoding="utf-8")
        if "Search all 62 pages" in t:
            hp_all.write_text(t.replace("Search all 62 pages", f"Search all {total_html} pages"), encoding="utf-8")
            updated_aria += 1
    print(f"  Updated Search aria-label on {updated_aria} additional pages")


def rebuild_search_index() -> tuple[int, int]:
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

    html_files = sorted(ROOT.rglob("*.html"))
    for path in html_files:
        rel = path.relative_to(ROOT).as_posix()
        rel_l = rel.lower()
        txt = path.read_text(encoding="utf-8")
        tm = re.search(r'<title>([\s\S]*?)</title>', txt)
        raw_title = html.unescape(tm.group(1)).strip() if tm else path.stem
        clean_title = re.sub(r'\s*[—·]\s*(RTQI_IIITS|RTQI Docs).*$', '', raw_title).strip()

        if rel == "index.html" or re.match(r'^pages/[^/]+\.html$', rel):
            cat = "Hub"
        elif rel.startswith("pages/docs/"):
            cat = "Docs"
        elif "/3d-viewers/" in rel_l or "/3d/" in rel_l:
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
    return len(html_files), len(items)


def update_readme(total_html: int, search_entries: int) -> None:
    counts = {}
    for p in ROOT.rglob("*"):
        if p.is_file() and ".git" not in p.parts:
            ext = p.suffix.lower() or "(no ext)"
            counts[ext] = counts.get(ext, 0) + 1
    n_png = counts.get(".png", 0)
    n_jpg = counts.get(".jpg", 0)
    n_js = counts.get(".js", 0)
    n_css = counts.get(".css", 0)
    n_3d = sum(counts.get(e, 0) for e in (".glb", ".obj", ".mtl", ".stl"))

    readme = f"""# RTQI_WEBSITE — Unified Offline Engineering Portal

Self-contained, offline-ready HTML documentation portal for **RTQI_IIITS** (Real-Time Quality Inspection — Pothole Detection & Road Quality Index).

> **Zero Raw Docs Policy:** Every Excel workbook, Word specification, Markdown document, CSV BOM/CPL table, JSON verification report, Python POC, DTS overlay, YAML config, DRC report, drill file, and schematic PDF text extraction is converted into a native, searchable, printable HTML page. Interactive CAD assembly exports (`.glb`, `.obj`, `.mtl`, `_Bare.stl`) for RPi5 HAT V3 & V4 live exclusively inside `hw-portal/3D/Assembly/` alongside their 3D renders and WebGL2 viewers.

## Quick Start
Open [index.html](index.html) directly in any modern browser — no internet connection, build step, or web server required.

## Highlights
- **Default Light Theme (`tokens.css`):** Loads in crisp **Light Mode** by default (`theme-init.js`), with optional manual Dark Mode toggle synced via `localStorage["rtqi-theme"]` across the Master Hub, all web docs, HW Portal, SW Portal, and all 4 WebGL2 3D viewers. All color pairs pass WCAG 2.1 AA contrast.
- **Unified Expandable Left Panel (`nav-tree.js`):** Single-source left navigation tree with expandable **HW Engineering Portal** and **SW Engineering Portal** groups and live menu filtering across all **{total_html}** HTML pages (docked toggleable panel on `hw-portal/` and slide-out `☰ All Pages` drawer on 3D viewers).
- **Global Offline Search (`Ctrl+K` / `/`):** Searches **{search_entries}** indexed pages and sections across all **{total_html}** HTML pages with category filter chips and full keyboard navigation.
- **Accessible & Responsive:** Single semantic `<h1>` per page, skip-to-content links, `:focus-visible` outlines, keyboard-accessible dropdowns/lightbox/tables, mobile drawers, `prefers-reduced-motion` support, and light-background print styles.

## Portal Structure (`{total_html}` HTML Pages)

| Path | Pages | Contents |
| :--- | :---: | :--- |
| **[index.html](index.html)** | 1 | Master Engineering Hub — split hero, KPI cards, live inventory strip, spotlights for both full HW & SW portals (with quick-jump pills for V4 & V3), hub module cards, and architecture/3D PCB showcase. |
| **[pages/](pages/reports.html)** | 7 | Core hub pages: `evaluation.html` (RPi 5 vs Jetson Nano), `rpi5-4gb-plan.html`, `hardware.html`, `software.html`, `planning.html`, `budget.html` (INR ₹), and `reports.html` (category-filtered, searchable master library). |
| **[pages/docs/](pages/reports.html)** | 39 | Full-content HTML editions of every project artifact (zero data loss):<br>• `budget/` (2): INR cost report + 7-sheet formula-evaluated PCB cost workbook<br>• `evaluation/` (2): RPi 5 vs Jetson Nano + RPi 5 (4 GB) execution plan<br>• `hardware/` (22): 14 `RPi5_HAT` docs/BOM/CPL/POC/DTS/EEPROM/schematic/verification pages + 8 Jetson HAT archive BOM/CPL/schematic-text/DRC/drill/audit pages<br>• `planning/` (4): Engineering specification, 29-sheet technical workbook with clickable cross-sheet links, architecture, roadmap<br>• `software/` (9): Pipeline & DB, module reference, RPi 5 setup & tuning, GPS/IMU wiring, usage & config, deployment & testing, testing & verification, `settings.yaml`, SW docs index |
| **[hw-portal/](hw-portal/index.html)** | 25 + 4 | Full HW Engineering Portal:<br>• **Core (13):** `RTQI_HW/rtqi` docs, schematic & DNP analysis, 8 diagrams, Rev2 renders, clickable 29-sheet workbook<br>• **RPi5 HAT V4 — Low-Cost Non-Isolated (6):** [Overview & 3D](hw-portal/pages/rpi5-hat-v4.html), HW Review, 12 TPs & Bring-Up, KiCad Verification (`20/20 PASS`), BOM/CPL & 7-sheet INR workbook (`₹852` raw BOM), `config.txt` & fab info<br>• **RPi5 HAT V3 — 5 kVrms Isolated (6):** [Overview & 3D](hw-portal/pages/rpi5-hat-v3.html), HW Review, 60 TPs & Bring-Up, KiCad Verification (`23/23 PASS`), BOM/CPL & 7-sheet INR workbook (`₹5,449` raw BOM), `config.txt` / `.dts` / fab info<br>• **WebGL2 3D Viewers (4):** `hw-portal/3D/` (`RTQI_RPi5_V4_3D_Viewer.html`, `RTQI_RPi5_V3_3D_Viewer.html` + 8 PBR PNG renders + 8 CAD artifacts in `Assembly/`) and `hw-portal/3d-viewers/` (`RTQI_RPi5_HAT_3D_Viewer.html`, `RTQI_RPi5_HAT_Zoned_3D_Viewer.html`) |
| **[sw-portal/](sw-portal/index.html)** | 1 | Full embedded copy of `RTQI_SW/html-doc` (synced light/dark mode, live sidebar filter, global `Ctrl+K` search, 10 theme-aware inline SVG diagrams, interactive severity calculator, companion docs grid). |
| **`assets/`** | — | Shared design tokens (`css/tokens.css`), hub/docs stylesheet (`css/style.css`), vanilla JS (`js/theme-init.js`, `js/nav-tree.js`, `js/portal-core.js`, `js/search-index.js`, `js/app.js`), renders, charts & `images/docx_media/`. |

## Asset & File Inventory
- **Files:** `{total_html}` `.html`, `{n_png}` `.png`, `{n_jpg}` `.jpg`, `{n_3d}` 3D CAD artifacts (`.glb`/`.obj`/`.mtl`/`.stl`), `{n_js}` `.js`, `{n_css}` `.css` (+ this `README.md`)
- **Theme:** Light default (`theme-init.js`), synced Dark mode toggle, WCAG 2.1 AA contrast (`27/27` pairs passing).
- **Note:** External manufacturer datasheet links (TI, ST, Analog Devices, u-blox, Bourns, Keystone) inside `hw-portal/` remain direct HTTPS links.
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")


def main() -> None:
    print("1. Updating all HW portal headers (25 pages)...")
    print("   Updated:", update_all_hw_headers())
    print("2. Adding V4 & V3 spotlights to hw-portal/index.html...")
    update_hw_index()
    print("3. Adding V4 & V3 galleries to hw-portal/pages/diagrams.html...")
    update_diagrams_page()
    print("4. Rebuilding assets/js/search-index.js...")
    total_html, entries = rebuild_search_index()
    print(f"   Indexed {total_html} HTML pages -> {entries} entries")
    print("5. Updating Hub pages (index.html, hardware.html, reports.html)...")
    update_hub_pages(total_html)
    print("6. Updating README.md...")
    update_readme(total_html, entries)
    print("Done!")


if __name__ == "__main__":
    main()

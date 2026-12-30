#!/usr/bin/env python3
"""Generate native, theme-consistent HTML pages for RTQI RPi5 HAT V4 inside hw-portal/,
enhance the V4 WebGL2 3D Viewer with Light-synced HUD & unified left panel,
and update V3 verification search / copy toolbar / cross-links + Rev2 viewer HUD links.
"""
from __future__ import annotations

import csv
import html
import json
import re
from pathlib import Path

import openpyxl

SRC_V4 = Path(r"C:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS\RTQI_HW\RPI5-HAT-V4")
ROOT = Path(r"c:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS\RTQI_WEBSITE")
HW = ROOT / "hw-portal"
HW_PAGES = HW / "pages"

ALERT_ICONS = {
    "CAUTION": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"/><path d="M12 8v4M12 16h.01"/></svg>',
    "WARNING": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4M12 17h.01"/></svg>',
    "IMPORTANT": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/></svg>',
    "NOTE": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>',
    "TIP": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6M10 22h4"/></svg>',
}

V4_SEQUENCE = [
    ("rpi5-hat-v4.html", "RPi5 HAT V4 Overview & 3D"),
    ("rpi5-hat-v4-hardware-review.html", "V4 Hardware Design Review"),
    ("rpi5-hat-v4-bringup-guide.html", "V4 12 Test Pads & Bring-Up"),
    ("rpi5-hat-v4-verification.html", "V4 KiCad Verification (20/20)"),
    ("rpi5-hat-v4-bom-budget.html", "V4 BOM, CPL & INR Budget"),
    ("rpi5-hat-v4-config-fab.html", "V4 config.txt & Fab Info"),
]


def get_hw_shell_parts() -> tuple[str, str]:
    idx_txt = (HW / "index.html").read_text(encoding="utf-8")
    bridge = re.search(r'<nav class="rtqi-master-bridge"[\s\S]*?</nav>', idx_txt).group(0)
    header = re.search(r'<header class="site-header">[\s\S]*?</header>', idx_txt).group(0)
    return bridge, header


def rewrite_rel_links(block: str, hw_prefix: str = "../", root_prefix: str = "../../") -> str:
    def repl(m: re.Match) -> str:
        href = m.group(1)
        if href.startswith(("#", "http://", "https://")):
            return m.group(0)
        if href.startswith("../"):
            return f'href="{root_prefix}{href[3:]}"'
        return f'href="{hw_prefix}{href}"'
    return re.sub(r'href="([^"]+)"', repl, block)


def slugify(text: str) -> str:
    plain = html.unescape(re.sub(r'<[^>]+>', '', text))
    return re.sub(r'[^a-zA-Z0-9]+', '-', plain.lower()).strip('-') or "section"


def human_size(path: Path) -> str:
    b = path.stat().st_size
    if b >= 1024 * 1024:
        return f"{b / (1024 * 1024):.2f} MB"
    if b >= 1024:
        return f"{b / 1024:.1f} KB"
    return f"{b} B"


def map_v4_link(href: str) -> str:
    if href.startswith(("http://", "https://", "#")):
        return href
    name = href.split("/")[-1].lower()
    mapping = {
        "hardware-design-review.md": "rpi5-hat-v4-hardware-review.html",
        "bringup-and-testpoints-guide.md": "rpi5-hat-v4-bringup-guide.html",
        "kicad-verification-report.md": "rpi5-hat-v4-verification.html",
        "bom-and-budget-report.md": "rpi5-hat-v4-bom-budget.html",
        "verification_results.json": "rpi5-hat-v4-verification.html#raw-json",
        "rtqi_rpi5_v4_bom.csv": "rpi5-hat-v4-bom-budget.html#bom-table",
        "rtqi_rpi5_v4_cpl.csv": "rpi5-hat-v4-bom-budget.html#cpl-table",
        "rtqi_rpi5_v4_cost_estimate.xlsx": "rpi5-hat-v4-bom-budget.html#cost-workbook",
        "config_txt_snippet.txt": "rpi5-hat-v4-config-fab.html#config-txt",
        "rtqi_rpi5_v4_boardinfo.txt": "rpi5-hat-v4-config-fab.html#board-info",
        "rtqi_rpi5_v4-npth.drl": "rpi5-hat-v4-config-fab.html#npth-drill",
        "rtqi_rpi5_v4_3d_viewer.html": "../3D/RTQI_RPi5_V4_3D_Viewer.html",
        "rtqi_rpi5_v4.glb": "../3D/Assembly/RTQI_RPi5_V4.glb",
        "rtqi_rpi5_v4.obj": "../3D/Assembly/RTQI_RPi5_V4.obj",
        "rtqi_rpi5_v4.mtl": "../3D/Assembly/RTQI_RPi5_V4.mtl",
        "rtqi_rpi5_v4_bare.stl": "../3D/Assembly/RTQI_RPi5_V4_Bare.stl",
    }
    if name in mapping:
        return mapping[name]
    if name.endswith(".png"):
        if "_3d_" in name:
            return f"../3D/{href.split('/')[-1]}"
        return f"../assets/previews/v4/{href.split('/')[-1]}"
    return ""


def inline_md(text: str) -> str:
    s = html.escape(text, quote=False)
    codes: list[str] = []

    def save_code(m: re.Match) -> str:
        codes.append(f"<code>{m.group(1)}</code>")
        return f"\x00CODE{len(codes)-1}\x00"

    s = re.sub(r'`([^`]+)`', save_code, s)

    def repl_link(m: re.Match) -> str:
        lbl = m.group(1)
        url = html.unescape(m.group(2))
        mapped = map_v4_link(url)
        if not mapped:
            return f"<strong>{lbl}</strong>"
        return f'<a href="{html.escape(mapped)}">{lbl}</a>'

    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', repl_link, s)
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', s)
    for i, c in enumerate(codes):
        s = s.replace(f"\x00CODE{i}\x00", c)
    return s


def md_to_html(md_text: str, drop_h1: bool = True) -> tuple[str, list[tuple[int, str, str]]]:
    lines = md_text.splitlines()
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    used_ids: dict[str, int] = {}
    i = 0
    n = len(lines)

    def uniq_id(base: str) -> str:
        cnt = used_ids.get(base, 0)
        used_ids[base] = cnt + 1
        return base if cnt == 0 else f"{base}-{cnt}"

    while i < n:
        ln = lines[i]
        stripped = ln.strip()
        if not stripped:
            i += 1
            continue

        im = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)$', stripped)
        if im:
            alt = im.group(1)
            src = map_v4_link(im.group(2))
            if src:
                out.append(
                    f'<figure class="figure-embed"><img src="{html.escape(src)}" alt="{html.escape(alt)}">'
                    f'<figcaption class="figure-caption"><strong>{html.escape(alt)}</strong><span>Click image to zoom</span></figcaption></figure>'
                )
            i += 1
            continue

        hm = re.match(r'^(#{1,4})\s+(.*)$', ln)
        if hm:
            lvl = len(hm.group(1))
            raw_title = hm.group(2).strip()
            if lvl == 1 and drop_h1:
                i += 1
                continue
            inner = inline_md(raw_title)
            hid = uniq_id(slugify(inner))
            out.append(f'<h{lvl} id="{hid}">{inner}</h{lvl}>')
            if lvl in (2, 3):
                toc.append((lvl, hid, re.sub(r'<[^>]+>', '', html.unescape(inner))))
            i += 1
            continue

        if stripped.startswith(">"):
            q_lines = []
            while i < n and lines[i].strip().startswith(">"):
                q_lines.append(re.sub(r'^>\s?', '', lines[i]).strip())
                i += 1
            joined = " ".join(q_lines)
            am = re.match(r'^\[!(CAUTION|WARNING|IMPORTANT|NOTE|TIP)\]\s*(.*)$', joined, re.I)
            if am:
                kind = am.group(1).upper()
                body = inline_md(am.group(2))
                cls = f"rtqi-alert-{kind.lower()}"
                out.append(
                    f'<div class="rtqi-alert {cls}" role="note">{ALERT_ICONS[kind]}'
                    f'<div class="callout-content"><span class="callout-label">{kind}</span>{body}</div></div>'
                )
            else:
                out.append(f'<blockquote><p>{inline_md(joined)}</p></blockquote>')
            continue

        if "|" in ln and i + 1 < n and re.match(r'^\s*\|?[\s:|\-]+\|?\s*$', lines[i + 1]) and "-" in lines[i + 1]:
            hdr_cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            i += 2
            body_rows = []
            while i < n and "|" in lines[i] and lines[i].strip():
                body_rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            ths = "".join(f"<th>{inline_md(c)}</th>" for c in hdr_cells)
            trs = []
            for r in body_rows:
                while len(r) < len(hdr_cells):
                    r.append("")
                tds = "".join(f"<td>{inline_md(c)}</td>" for c in r[:len(hdr_cells)])
                trs.append(f"<tr>{tds}</tr>")
            out.append(f'<div class="table-wrap"><table><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>')
            continue

        if re.match(r'^\s*\d+\.\s+', ln):
            items = []
            while i < n and re.match(r'^\s*\d+\.\s+', lines[i]):
                item_txt = re.sub(r'^\s*\d+\.\s+', '', lines[i]).strip()
                i += 1
                while i < n and lines[i].strip() and not re.match(r'^\s*(\d+\.|[-*]|#|```|>|\|)', lines[i]):
                    item_txt += " " + lines[i].strip()
                    i += 1
                items.append(f"<li>{inline_md(item_txt)}</li>")
            out.append(f"<ol>{''.join(items)}</ol>")
            continue

        if re.match(r'^\s*[-*]\s+', ln):
            items = []
            while i < n and re.match(r'^\s*[-*]\s+', lines[i]):
                item_txt = re.sub(r'^\s*[-*]\s+', '', lines[i]).strip()
                i += 1
                while i < n and lines[i].strip() and not re.match(r'^\s*([-*]|\d+\.|#|```|>|\|)', lines[i]):
                    item_txt += " " + lines[i].strip()
                    i += 1
                items.append(f"<li>{inline_md(item_txt)}</li>")
            out.append(f"<ul>{''.join(items)}</ul>")
            continue

        p_lines = [stripped]
        i += 1
        while i < n and lines[i].strip() and not re.match(r'^\s*(#|[-*]|\d+\.|>|\|!|!\[)', lines[i]) and not ("|" in lines[i] and i + 1 < n and "---" in lines[i + 1]):
            p_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline_md(' '.join(p_lines))}</p>")

    return "\n".join(out), toc


def build_v4_pager(cur_file: str) -> str:
    idx = next((i for i, (f, _) in enumerate(V4_SEQUENCE) if f == cur_file), -1)
    parts = []
    if idx > 0:
        pf, pt = V4_SEQUENCE[idx - 1]
        parts.append(f'<a class="pager-link" href="{pf}"><span class="pager-dir">← Previous V4 Page</span><span class="pager-title">{html.escape(pt)}</span></a>')
    else:
        parts.append('<a class="pager-link" href="rpi5-hat-v3.html"><span class="pager-dir">← Compare Isolated</span><span class="pager-title">RPi5 HAT V3 Overview &amp; 3D</span></a>')
    if idx < len(V4_SEQUENCE) - 1:
        nf, nt = V4_SEQUENCE[idx + 1]
        parts.append(f'<a class="pager-link" style="text-align:right;margin-left:auto;" href="{nf}"><span class="pager-dir">Next V4 Page →</span><span class="pager-title">{html.escape(nt)}</span></a>')
    else:
        parts.append('<a class="pager-link" style="text-align:right;margin-left:auto;" href="../3D/RTQI_RPi5_V4_3D_Viewer.html"><span class="pager-dir">Interactive 3D →</span><span class="pager-title">V4 WebGL2 3D PCB Viewer</span></a>')
    return f'<nav class="page-pager" aria-label="RPi5 HAT V4 page navigation">{"".join(parts)}</nav>'


def wrap_hw_page(filename: str, title: str, h1: str, breadcrumb_lbl: str, toc: list[tuple[int, str, str]], body_html: str) -> None:
    bridge_raw, header_raw = get_hw_shell_parts()
    bridge = rewrite_rel_links(bridge_raw)
    header = rewrite_rel_links(header_raw)
    header = header.replace('class="nav-link active"', 'class="nav-link"').replace(' aria-current="page"', '')
    header = header.replace('<button class="nav-dropdown-btn " type="button">Hardware ▾</button>', '<button class="nav-dropdown-btn active" type="button">Hardware ▾</button>')

    toc_items = "\n".join(
        f'<li class="toc-h{lvl}"><a href="#{hid}">{html.escape(lbl)}</a></li>'
        for lvl, hid, lbl in toc
    )
    sub_nav = (
        '<nav class="portal-context-nav" aria-label="RPi5 HAT V4 navigation">'
        '<div class="pcn-links"><span class="pcn-label">RPi5 HAT V4</span>'
        + "".join(
            f'<a class="pcn-pill{" pcn-primary" if f == filename else ""}" href="{f}"'
            + (' aria-current="page"' if f == filename else '')
            + f'>{html.escape(short)}</a>'
            for f, short in [
                ("rpi5-hat-v4.html", "Overview & 3D"),
                ("rpi5-hat-v4-hardware-review.html", "HW Review"),
                ("rpi5-hat-v4-bringup-guide.html", "12 TPs & Bring-Up"),
                ("rpi5-hat-v4-verification.html", "Verification (20/20)"),
                ("rpi5-hat-v4-bom-budget.html", "BOM & Budget"),
                ("rpi5-hat-v4-config-fab.html", "Config & Fab"),
            ]
        )
        + '<a class="pcn-pill" href="../3D/RTQI_RPi5_V4_3D_Viewer.html">Interactive 3D ↗</a>'
        + '<a class="pcn-pill" href="rpi5-hat-v3.html">← Compare V3</a>'
        + '</div></nav>'
    )

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} · RTQI Docs</title>
  <meta name="color-scheme" content="light dark">
  <link rel="stylesheet" href="../../assets/css/tokens.css">
  <link rel="stylesheet" href="../css/styles.css">
  <script src="../../assets/js/theme-init.js"></script>
</head>
<body>
<a class="skip-link" href="#main-content">Skip to main content</a>
{bridge}
{header}
<div class="doc-layout">
  <aside class="doc-sidebar" aria-label="On this page">
    <div class="sidebar-heading">On This Page</div>
    <ul class="toc-list">
{toc_items}
    </ul>
  </aside>
  <main class="doc-main" id="main-content" tabindex="-1">
    <div class="doc-toolbar">
      <div class="breadcrumbs"><a href="../index.html">HW Portal</a> / <a href="rpi5-hat-v4.html">RPi5 HAT V4</a> / {html.escape(breadcrumb_lbl)}</div>
      <button class="print-btn" type="button" onclick="window.print()">Print / Save PDF</button>
    </div>
    <h1>{html.escape(h1)}</h1>
    {sub_nav}
{body_html}
    {build_v4_pager(filename)}
  </main>
</div>
<footer class="site-footer">
  <div>RTQI RPi5 HAT V4 (Rev V4.0 · 2-Layer Low-Cost Non-Isolated) · HW Engineering Documentation Portal · <a href="../index.html">HW Portal Home</a> · <a href="../../index.html">Master Hub</a></div>
</footer>
<script src="../../assets/js/search-index.js"></script>
<script src="../../assets/js/nav-tree.js"></script>
<script src="../../assets/js/portal-core.js"></script>
<script src="../js/main.js"></script>
</body>
</html>
"""
    (HW_PAGES / filename).write_text(page, encoding="utf-8")


def build_overview_page() -> None:
    readme_md = (SRC_V4 / "README.md").read_text(encoding="utf-8")
    modes_md = readme_md.split("## Power-Source Modes")[1].split("## Repository Structure")[0]
    modes_html, _ = md_to_html("## Power-Source Modes" + modes_md, drop_h1=False)

    d3 = HW / "3D"
    kpis = """<div class="stats-grid" style="margin:18px 0 22px;">
  <div class="stat-card"><div class="stat-value">20 / 20</div><div class="stat-label">Machine Checks PASS (0 Warn · 0 Fail)</div></div>
  <div class="stat-card"><div class="stat-value">₹852</div><div class="stat-label">1× Raw BOM (LCSC · −84.4% vs V3)</div></div>
  <div class="stat-card"><div class="stat-value">68 Items</div><div class="stat-label">53 SMD + 3 THT + 12 TPs (−61% vs V3)</div></div>
  <div class="stat-card"><div class="stat-value">₹10,057</div><div class="stat-label">All-In Landed (JLCPCB + LCSC)</div></div>
</div>
<p>Ultra-low-cost, non-isolated <strong>2-layer Raspberry Pi 5 carrier board (<code>65.0 × 56.0 mm</code>, <code>F.Cu</code> + <code>B.Cu</code> ONLY, <code>1 oz Cu</code>, Lead-Free HASL)</strong> designed for maximum PCB simplicity and minimum BOM cost with a <strong>single unified <code>GND</code> plane</strong>, <strong>1-jumper power selector (<code>JP1</code>)</strong>, <strong><code>AP64501SP-13</code> 5.10 V / 5 A buck</strong>, <strong><code>AOD409</code> P-MOS reverse polarity</strong>, <strong><code>AP2112K-3.3</code> LDO</strong>, <strong><code>ATGM336H-5N31</code> L1 GNSS + 1PPS</strong>, and <strong><code>LSM6DS3TR-C</code> 6-axis IMU</strong>.</p>
<div class="rtqi-alert rtqi-alert-tip" role="note">""" + ALERT_ICONS["TIP"] + """<div class="callout-content"><span class="callout-label">Interactive 3D &amp; Cost Savings</span>Open the self-contained <a href="../3D/RTQI_RPi5_V4_3D_Viewer.html"><strong>V4 WebGL2 PBR 3D PCB Viewer →</strong></a> (zero external deps, Light/Dark studio, RPi 5 stack toggle). All V4 3D render images and CAD assembly artifacts (<code>.glb</code>, <code>.obj</code>, <code>.mtl</code>, <code>_Bare.stl</code>) are stored together in <code>hw-portal/3D/</code>.</div></div>"""

    gallery = f"""<h2 id="studio-3d-renders">Studio WebGL2 PBR 3D Renders (4)</h2>
<div class="diagram-grid">
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Isometric.png" alt="RPi5 HAT V4 — Studio 3D Isometric View"><div class="diagram-card-body"><h3>Isometric Assembly</h3><p>Compact <code>65 × 56 mm</code> non-isolated <code>Rev V4.0</code> PCB with <code>WJ500V</code> green terminal, <code>AP64501</code> buck, <code>ATGM336H</code> GNSS &amp; 12 test pads.</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Top.png" alt="RPi5 HAT V4 — Studio 3D Top View (F.Cu)"><div class="diagram-card-body"><h3>Top View (F.Cu)</h3><p>Zone A (direct 3.3 V host), Zone B1 (GNSS 50.24 Ω CPWG), Zone B2 (<code>LSM6DS3TR-C</code> IMU), Zone C (11–24 V buck &amp; LDO).</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Bottom.png" alt="RPi5 HAT V4 — Studio 3D Bottom View (B.Cu)"><div class="diagram-card-body"><h3>Bottom View (B.Cu)</h3><p>Single unified solid <code>GND</code> return plane, 1 oz Cu 2.2–2.4 mm 5 A power routes, and 20 mm <code>J6</code> stacking header.</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Side_Clearance.png" alt="RPi5 HAT V4 — Side Stack Clearance"><div class="diagram-card-body"><h3>Side Stack Clearance</h3><p>Mechanical stacking clearance above RPi 5 Active Cooler with 16–20 mm M2.5 standoffs.</p></div></article>
</div>

<h2 id="artifacts-3d">3D Viewer &amp; CAD Assembly Artifacts (<code>hw-portal/3D/</code>)</h2>
<div class="table-wrap"><table>
  <thead><tr><th>Artifact</th><th>Format</th><th>Size</th><th>Purpose</th><th>Open / Download</th></tr></thead>
  <tbody>
    <tr><td><strong>Interactive 3D PCB Viewer</strong></td><td>WebGL2 HTML</td><td>{human_size(d3 / "RTQI_RPi5_V4_3D_Viewer.html")}</td><td>Cook-Torrance GGX PBR, Orbit/Zoom, 6 camera presets, RPi 5 stack toggle</td><td><a class="wb-jump" href="../3D/RTQI_RPi5_V4_3D_Viewer.html">Launch 3D Viewer →</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4.glb</code></td><td>glTF Binary (GLB)</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4.glb")}</td><td>Full PBR 3D assembly for Blender, CAD viewers, or web embeds</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4.glb">Open GLB</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4.obj</code></td><td>Wavefront OBJ</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4.obj")}</td><td>Universal 3D mesh export (pair with <code>.mtl</code>)</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4.obj">Open OBJ</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4.mtl</code></td><td>Material Library</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4.mtl")}</td><td>Surface materials for <code>RTQI_RPi5_V4.obj</code></td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4.mtl">Open MTL</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4_Bare.stl</code></td><td>STL Mesh</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4_Bare.stl")}</td><td>Bare board mechanical fit-check / 3D-printed template</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4_Bare.stl">Open STL</a></td></tr>
  </tbody>
</table></div>

<h2 id="engineering-views">Engineering Diagrams, Pinout &amp; Plots (5)</h2>
<div class="diagram-grid">
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_2D_Layout_Map.png" alt="V4 2D Layout Map"><div class="diagram-card-body"><h3>2D Layout Map</h3><p>65 × 56 mm PCB zones, FPC cutout, 4× M2.5 holes &amp; 12 labeled SMD test pads.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_System_Block_Diagram.png" alt="V4 System Block Diagram"><div class="diagram-card-body"><h3>System Block Diagram</h3><p>11–24 V input, <code>AOD409</code> protection, <code>AP64501</code> buck, <code>AP2112K</code> LDO &amp; direct 3.3 V sensors.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Pinout_And_TestPoints.png" alt="V4 Pinout & 12-TP Card"><div class="diagram-card-body"><h3>Pinout &amp; 12-TP Reference Card</h3><p>40-pin J6 mapping &amp; TP1–TP12 silkscreen probe locations.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Simulation_Plots.png" alt="V4 Circuit Simulation Plots"><div class="diagram-card-body"><h3>Circuit Simulation Plots</h3><p><code>AP64501</code> efficiency, thermal margin, inductor ripple, LDO headroom &amp; 1 oz CPWG.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Cost_Charts.png" alt="V4 Cost Charts"><div class="diagram-card-body"><h3>Cost Comparison Charts</h3><p>V2 vs V3 vs V4 generational cost reduction across JLCPCB, LionCircuits &amp; PCBWay.</p></div></article>
</div>"""

    compare = """<h2 id="v2-v3-v4-compare">V2 vs V3 vs V4 Quick Comparison</h2>
<div class="table-wrap"><table>
  <thead><tr><th>Board Revision</th><th>Outline &amp; Fab</th><th>Isolation</th><th>Footprints</th><th>Raw 1× BOM (LCSC)</th><th>Landed (JLCPCB+LCSC)</th></tr></thead>
  <tbody>
    <tr><td><strong>Rev2 (<code>Rev2_RPi5_2Layer</code>)</strong></td><td>65 × 56 mm, 2L</td><td>None</td><td>109</td><td>₹6,826</td><td>₹27,734</td></tr>
    <tr><td><a href="rpi5-hat-v3.html"><strong>V3 (Isolated Dual-Buck)</strong></a></td><td>85 × 64 mm, 2L 2 oz ENIG</td><td>5 kVrms (2.5 mm moat)</td><td>174</td><td>₹5,449</td><td>₹28,105</td></tr>
    <tr><td><strong>V4 (Low-Cost Non-Iso)</strong></td><td><strong>65 × 56 mm, 2L 1 oz HASL</strong></td><td><strong>None (Unified GND)</strong></td><td><strong>68</strong></td><td><strong>₹852 (−84.4%)</strong></td><td><strong>₹10,057 (−64.2%)</strong></td></tr>
  </tbody>
</table></div>"""

    pages_grid = """<h2 id="v4-documentation-pages">RPi5 HAT V4 Documentation Pages (6)</h2>
<div class="cards-grid">
  <article class="card"><div><span class="card-tag">HW Review</span><h3>Hardware Design Review</h3><p>Subsystem-by-subsystem cost-cutting vs V3, TVS/P-MOS trade-offs, 1 oz CPWG &amp; visual evidence.</p></div><a class="card-link" href="rpi5-hat-v4-hardware-review.html">Read Review →</a></article>
  <article class="card"><div><span class="card-tag">Bring-Up</span><h3>12 Test Pads &amp; Bring-Up Guide</h3><p>1-jumper <code>JP1</code> truth table, all 12 SMD test pads (<code>TP1–TP12</code>) &amp; 5-step power-up checklist.</p></div><a class="card-link" href="rpi5-hat-v4-bringup-guide.html">Open Guide →</a></article>
  <article class="card"><div><span class="card-tag">20 / 20 Pass</span><h3>KiCad Verification Report</h3><p>20/20 automated checks (0 warn / 0 fail), filterable JSON matrix &amp; pre-fab handoff steps.</p></div><a class="card-link" href="rpi5-hat-v4-verification.html">View Results →</a></article>
  <article class="card"><div><span class="card-tag">INR ₹</span><h3>BOM, CPL &amp; 7-Sheet Cost Workbook</h3><p>₹852 raw LCSC BOM, 68 BOM rows, 56 CPL rows &amp; formula-evaluated 7-sheet workbook.</p></div><a class="card-link" href="rpi5-hat-v4-bom-budget.html">Explore BOM &amp; Cost →</a></article>
  <article class="card"><div><span class="card-tag">Config / Fab</span><h3>config.txt, BoardInfo &amp; NPTH Drill</h3><p>RPi 5 UART0/SPI0/1PPS snippet, 1 oz LF-HASL fab spec &amp; 4× M2.5 Excellon drill file.</p></div><a class="card-link" href="rpi5-hat-v4-config-fab.html">View Configs →</a></article>
  <article class="card"><div><span class="card-tag">WebGL2 PBR</span><h3>Interactive 3D PCB Viewer</h3><p>Self-contained WebGL2 PBR viewer with Light/Dark studio &amp; RPi 5 stack presets.</p></div><a class="card-link" href="../3D/RTQI_RPi5_V4_3D_Viewer.html">Launch 3D →</a></article>
</div>"""

    body = kpis + "\n" + modes_html + "\n" + gallery + "\n" + compare + "\n" + pages_grid
    toc = [
        (2, "power-source-modes-jp1-only-single-unified-gnd", "Power-Source Modes (JP1)"),
        (2, "studio-3d-renders", "Studio WebGL2 PBR 3D Renders (4)"),
        (2, "artifacts-3d", "3D Viewer & CAD Artifacts"),
        (2, "engineering-views", "Engineering Diagrams & Plots (5)"),
        (2, "v2-v3-v4-compare", "V2 vs V3 vs V4 Comparison"),
        (2, "v4-documentation-pages", "V4 Documentation Pages (6)"),
    ]
    wrap_hw_page(
        "rpi5-hat-v4.html",
        "RPi5 HAT V4 — Low-Cost Non-Isolated Overview & 3D",
        "RTQI RPi5 HAT V4 — Ultra-Low-Cost Non-Isolated 2-Layer PCB",
        "Overview & 3D Gallery",
        toc,
        body,
    )


def build_hw_review_page() -> None:
    md = (SRC_V4 / "Docs" / "hardware-design-review.md").read_text(encoding="utf-8")
    body, toc = md_to_html(md, drop_h1=True)
    wrap_hw_page(
        "rpi5-hat-v4-hardware-review.html",
        "RPi5 HAT V4 — Hardware Design Review",
        "Hardware Design Review — RTQI RPi5 HAT V4 (Rev V4.0)",
        "Hardware Design Review",
        toc,
        body,
    )


def build_bringup_page() -> None:
    md = (SRC_V4 / "Docs" / "bringup-and-testpoints-guide.md").read_text(encoding="utf-8")
    body, toc = md_to_html(md, drop_h1=True)
    pin_fig = (
        '<figure class="figure-embed">'
        '<img src="../assets/previews/v4/RTQI_RPi5_V4_Pinout_And_TestPoints.png" alt="RTQI RPi5 HAT V4 Pinout & 12 Test Pads Reference Card">'
        '<figcaption class="figure-caption"><strong>Pinout &amp; 12 Test Pads Reference Card</strong><span>Click image to zoom</span></figcaption></figure>'
    )
    toc.insert(0, (2, "pinout-tp-card", "Pinout & 12-TP Reference Card"))
    body = f'<h2 id="pinout-tp-card">Pinout &amp; 12-TP Reference Card</h2>\n{pin_fig}\n' + body
    wrap_hw_page(
        "rpi5-hat-v4-bringup-guide.html",
        "RPi5 HAT V4 — 12 Test Pads & Bring-Up Guide",
        "Bring-Up & 12 Test Pads Guide — RPi5 HAT V4",
        "12 Test Pads & Bring-Up",
        toc,
        body,
    )


def build_verification_page() -> None:
    md = (SRC_V4 / "Docs" / "kicad-verification-report.md").read_text(encoding="utf-8")
    raw_json_txt = (SRC_V4 / "Verification" / "verification_results.json").read_text(encoding="utf-8")
    data = json.loads(raw_json_txt)
    tests = data["tests"]
    total, passed, warn, fail = data["total"], data["pass"], data["warn"], data["fail"]

    handoff_part = md.split("## 2. Pre-Fabrication KiCad 9/10 Handoff Checklist")[1]
    handoff_html, handoff_toc = md_to_html("## Pre-Fabrication KiCad 9/10 Handoff Checklist" + handoff_part, drop_h1=False)

    rows = "".join(
        f'<tr><td><code>{html.escape(t["id"])}</code></td>'
        f'<td><strong>{html.escape(t["name"])}</strong></td>'
        f'<td>{html.escape(t["status"])}</td>'
        f'<td>{html.escape(t["measured"])}</td>'
        f'<td>{html.escape(t["spec"])}</td>'
        f'<td>{html.escape(t["notes"])}</td></tr>'
        for t in tests
    )
    body = f"""<div class="stats-grid" style="margin:16px 0 18px;">
  <div class="stat-card"><div class="stat-value">{total}</div><div class="stat-label">Total Machine Checks</div></div>
  <div class="stat-card"><div class="stat-value">{passed} PASS</div><div class="stat-label">100% Pass Rate</div></div>
  <div class="stat-card"><div class="stat-value">{warn} WARN</div><div class="stat-label">Zero Warnings</div></div>
  <div class="stat-card"><div class="stat-value">{fail} FAIL</div><div class="stat-label">Zero Failures</div></div>
</div>
<h2 id="verification-matrix">Complete Automated Verification Matrix ({total} Checks)</h2>
<input type="search" class="search-box" style="width:100%;max-width:480px;margin:0 0 8px;" data-table-search="#v4-verify-table" aria-label="Filter V4 verification checks" placeholder="Filter by ID, check name, value, or note…">
<div class="row-count-note" data-count-for="#v4-verify-table">Showing {total} of {total} rows</div>
<div class="table-wrap"><table id="v4-verify-table"><thead><tr><th>ID</th><th>Check</th><th>Status</th><th>Measured</th><th>Spec</th><th>Notes</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2 id="simulation-plots">Simulation &amp; Analysis Plots</h2>
<figure class="figure-embed"><img src="../assets/previews/v4/RTQI_RPi5_V4_Simulation_Plots.png" alt="RTQI RPi5 HAT V4 Simulation Plots"><figcaption class="figure-caption"><strong>Circuit Simulation Plots (AP64501 Efficiency, Thermal, Ripple, LDO &amp; 1 oz CPWG)</strong><span>Click image to zoom</span></figcaption></figure>
{handoff_html}
<h2 id="raw-json">Raw Verification JSON (Unmodified Source)</h2>
<details class="raw-json-collapse">
  <summary>View Complete verification_results.json ({total} tests)</summary>
  <pre><code id="v4-json-raw">{html.escape(raw_json_txt)}</code></pre>
</details>"""

    toc = [
        (2, "verification-matrix", f"Verification Matrix ({total} Checks)"),
        (2, "simulation-plots", "Simulation & Analysis Plots"),
        *handoff_toc,
        (2, "raw-json", "Raw Verification JSON"),
    ]
    wrap_hw_page(
        "rpi5-hat-v4-verification.html",
        "RPi5 HAT V4 — KiCad Verification (20/20 PASS)",
        "KiCad Verification Report & Fab Handoff — RPi5 HAT V4",
        "KiCad Verification (20/20)",
        toc,
        body,
    )


def format_xlsx_val(val) -> str:
    if val is None:
        return ""
    if isinstance(val, float):
        if abs(val - round(val)) < 1e-6:
            return f"{int(round(val)):,}"
        return f"{val:,.2f}"
    if isinstance(val, int):
        return f"{val:,}"
    return str(val)


def build_cost_workbook_html() -> tuple[str, int, int]:
    xlsx_path = SRC_V4 / "Outputs" / "BOM" / "RTQI_RPi5_V4_Cost_Estimate.xlsx"
    wb_val = openpyxl.load_workbook(xlsx_path, data_only=True)
    wb_frm = openpyxl.load_workbook(xlsx_path, data_only=False)

    tabs = []
    panels = []
    none_formulas = 0
    total_formulas = 0
    for idx, name in enumerate(wb_val.sheetnames):
        ws_v = wb_val[name]
        ws_f = wb_frm[name]
        sid = f"v4-sheet-{idx}"
        act = " active" if idx == 0 else ""
        tabs.append(f'<button class="wb-tab{act}" type="button" data-sheet="{sid}">{html.escape(name.replace("_", " "))}</button>')

        rows_html = []
        max_col = ws_v.max_column
        for r_idx in range(1, ws_v.max_row + 1):
            row_vals = [ws_v.cell(r_idx, c).value for c in range(1, max_col + 1)]
            row_frms = [ws_f.cell(r_idx, c).value for c in range(1, max_col + 1)]
            if all(v is None or str(v).strip() == "" for v in row_vals) and all(f is None for f in row_frms):
                continue
            tds = []
            for v, f in zip(row_vals, row_frms):
                is_formula = isinstance(f, str) and f.startswith("=")
                if is_formula:
                    total_formulas += 1
                    if v is None:
                        none_formulas += 1
                fmt = ws_v.cell(r_idx, len(tds) + 1).number_format or ""
                if isinstance(v, (int, float)) and ("₹" in fmt or "INR" in fmt):
                    disp = f"₹{v:,.0f}" if abs(v - round(v)) < 0.01 else f"₹{v:,.2f}"
                elif isinstance(v, (int, float)) and "$" in fmt:
                    disp = f"${v:,.2f}"
                elif isinstance(v, (int, float)) and "%" in fmt:
                    disp = f"{v*100:.1f}%"
                else:
                    disp = format_xlsx_val(v)
                num_cls = ' class="num"' if isinstance(v, (int, float)) else ""
                if is_formula:
                    tds.append(f'<td{num_cls} data-formula="{html.escape(f)}" title="Formula: {html.escape(f)}">{html.escape(disp)}</td>')
                else:
                    tds.append(f"<td{num_cls}>{html.escape(disp)}</td>")
            row_cls = ""
            first_str = str(row_vals[0] or "").upper()
            if r_idx == 1:
                row_cls = ' class="title-row"'
            elif "TOTAL" in first_str or "ALL-IN" in first_str:
                row_cls = ' class="total-row"'
            rows_html.append(f"<tr{row_cls}>{''.join(tds)}</tr>")

        panels.append(
            f'<section class="wb-panel{act}" id="{sid}"><h3>{html.escape(name.replace("_", " "))} '
            f'<span style="font-size:0.78rem;font-weight:500;color:var(--muted);">({len(rows_html)} non-empty rows)</span></h3>'
            f'<div class="table-wrap"><table class="sheet-table"><tbody>{"".join(rows_html)}</tbody></table></div></section>'
        )

    out = (
        '<div class="wb-controls"><input class="wb-search" id="wb-search" type="search" aria-label="Filter rows in active worksheet" placeholder="Filter rows in active worksheet…"></div>'
        f'<div class="wb-tabs">{"".join(tabs)}</div>'
        + "".join(panels)
    )
    return out, total_formulas, none_formulas


def csv_to_table(csv_path: Path, table_id: str, search_placeholder: str) -> tuple[str, int]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = list(csv.reader(f))
    hdr, body = reader[0], reader[1:]
    ths = "".join(f"<th>{html.escape(h)}</th>" for h in hdr)
    trs = [f"<tr>{''.join(f'<td>{html.escape(c)}</td>' for c in row)}</tr>" for row in body]
    tbl = (
        f'<input type="search" class="search-box" style="width:100%;max-width:480px;margin:0 0 8px;" data-table-search="#{table_id}" aria-label="{html.escape(search_placeholder)}" placeholder="{html.escape(search_placeholder)}">'
        f'<div class="row-count-note" data-count-for="#{table_id}">Showing {len(body)} of {len(body)} rows</div>'
        f'<div class="table-wrap"><table id="{table_id}"><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
    )
    return tbl, len(body)


def build_bom_budget_page() -> None:
    md = (SRC_V4 / "Docs" / "bom-and-budget-report.md").read_text(encoding="utf-8")
    md_html, md_toc = md_to_html(md, drop_h1=True)
    wb_html, tot_f, none_f = build_cost_workbook_html()
    print(f"  V4 workbook formulas: {tot_f} total, {none_f} uncached (None)")
    bom_html, bom_cnt = csv_to_table(SRC_V4 / "Outputs" / "BOM" / "RTQI_RPi5_V4_BOM.csv", "v4-bom-table", "Search V4 BOM (ref, MPN, category, zone)…")
    cpl_html, cpl_cnt = csv_to_table(SRC_V4 / "Outputs" / "BOM" / "RTQI_RPi5_V4_CPL.csv", "v4-cpl-table", "Search V4 Pick & Place (ref, package, layer)…")

    body = f"""<div class="stats-grid" style="margin:16px 0 18px;">
  <div class="stat-card"><div class="stat-value">₹852</div><div class="stat-label">1× Raw BOM (LCSC · −84.4% vs V3)</div></div>
  <div class="stat-card"><div class="stat-value">₹10,057</div><div class="stat-label">All-In Landed (JLCPCB + LCSC)</div></div>
  <div class="stat-card"><div class="stat-value">₹12,258</div><div class="stat-label">All-In Domestic (LionCircuits IN)</div></div>
  <div class="stat-card"><div class="stat-value">{bom_cnt} / {cpl_cnt}</div><div class="stat-label">BOM Rows / SMT CPL Rows</div></div>
</div>
{md_html}
<h2 id="cost-workbook">7-Sheet Interactive Cost Workbook (INR ₹, Formula-Evaluated)</h2>
<p style="font-size:0.88rem;color:var(--muted);">Hover any dotted cell to inspect its exact Excel formula.</p>
{wb_html}
<h2 id="bom-table">Complete Bill of Materials ({bom_cnt} Rows)</h2>
{bom_html}
<h2 id="cpl-table">Complete SMT Pick &amp; Place CPL ({cpl_cnt} Rows)</h2>
{cpl_html}"""

    toc = [
        *md_toc,
        (2, "cost-workbook", "7-Sheet Cost Workbook (INR)"),
        (2, "bom-table", f"Complete BOM ({bom_cnt} Rows)"),
        (2, "cpl-table", f"Pick & Place CPL ({cpl_cnt} Rows)"),
    ]
    wrap_hw_page(
        "rpi5-hat-v4-bom-budget.html",
        "RPi5 HAT V4 — BOM, CPL & INR Budget",
        "BOM, Pick & Place & INR Budget — RPi5 HAT V4",
        "BOM, CPL & INR Budget",
        toc,
        body,
    )


def build_config_fab_page() -> None:
    cfg = (SRC_V4 / "Outputs" / "Config" / "config_txt_snippet.txt").read_text(encoding="utf-8")
    brd = (SRC_V4 / "Outputs" / "Gerber" / "RTQI_RPi5_V4_BoardInfo.txt").read_text(encoding="utf-8")
    drl = (SRC_V4 / "Outputs" / "Drill" / "RTQI_RPi5_V4-NPTH.drl").read_text(encoding="utf-8")

    body = f"""<div class="rtqi-alert rtqi-alert-important" role="note">{ALERT_ICONS["IMPORTANT"]}<div class="callout-content"><span class="callout-label">No HAT+ ID EEPROM &amp; No Custom DTS Overlay in V4</span>V4 uses stock Raspberry Pi OS overlays directly under <code>[all]</code> in <code>/boot/firmware/config.txt</code> (<code>dtparam=uart0=on</code> at <code>9600 bps</code> for <code>ATGM336H</code>, <code>dtparam=spi=on</code> for <code>LSM6DS3TR-C</code> <code>WHO_AM_I = 0x6A</code>, and <code>dtoverlay=pps-gpio,gpiopin=12</code>).</div></div>

<h2 id="config-txt">1. Raspberry Pi 5 <code>/boot/firmware/config.txt</code> Snippet</h2>
<pre><code id="v4-cfg-code">{html.escape(cfg)}</code></pre>

<h2 id="board-info">2. Fabrication Specification (<code>RTQI_RPi5_V4_BoardInfo.txt</code>)</h2>
<pre><code id="v4-brd-code">{html.escape(brd)}</code></pre>

<h2 id="npth-drill">3. NPTH Mounting Hole Drill File (<code>RTQI_RPi5_V4-NPTH.drl</code>)</h2>
<p>Excellon Metric, <code>4× Ø2.75 mm</code> M2.5 mounting holes (<code>65.0 × 56.0 mm</code> outline).</p>
<pre><code id="v4-drl-code">{html.escape(drl)}</code></pre>"""

    toc = [
        (2, "config-txt", "config.txt Snippet"),
        (2, "board-info", "Fabrication Specification"),
        (2, "npth-drill", "NPTH Mounting Holes"),
    ]
    wrap_hw_page(
        "rpi5-hat-v4-config-fab.html",
        "RPi5 HAT V4 — Config & Fab Info",
        "RPi 5 Config & Fabrication Info — V4 (1 oz LF-HASL)",
        "Config & Fab Info",
        toc,
        body,
    )


def enhance_viewer_hud(path: Path, active: str) -> None:
    txt = path.read_text(encoding="utf-8")
    # Sync darkBg with shared rtqi-theme (Light default unless ?bg=dark or localStorage === 'dark')
    txt = txt.replace(
        "let darkBg = params.get('bg') === 'dark';",
        "let darkBg = params.has('bg') ? params.get('bg') === 'dark' : (() => { try { return localStorage.getItem('rtqi-theme') === 'dark'; } catch (e) { return false; } })();",
    )
    if "tokens.css" not in txt:
        txt = txt.replace("</head>", '<link rel="stylesheet" href="../../assets/css/tokens.css">\n</head>', 1)

    nav_css = (
        "  .hud-nav { display:flex; flex-wrap:wrap; gap:5px; align-items:center; margin-bottom:7px; padding-bottom:6px; border-bottom:1px solid rgba(15,23,42,0.12); }\n"
        "  body.dark .hud-nav { border-bottom-color:rgba(148,163,184,0.22); }\n"
        "  .hud-nav a { text-decoration:none; font-size:10.8px; font-weight:700; color:#0f766e; background:rgba(15,118,110,0.08); border:1px solid rgba(15,118,110,0.28); border-radius:999px; padding:2px 8px; }\n"
        "  .hud-nav a:hover, .hud-nav a.active { background:#0f766e; color:#fff; border-color:#0f766e; }\n"
        "  body.dark .hud-nav a { color:#5eead4; background:rgba(20,184,166,0.14); border-color:rgba(94,234,212,0.34); }\n"
        "  body.dark .hud-nav a:hover, body.dark .hud-nav a.active { background:#14b8a6; color:#042f2e; border-color:#14b8a6; }\n"
    )
    txt = re.sub(r'[ \t]*\.hud-nav[^\n]*\n(?:[ \t]*body\.dark \.hud-nav[^\n]*\n)?(?:[ \t]*\.hud-nav a[^\n]*\n)?(?:[ \t]*\.hud-nav a:hover[^\n]*\n)?(?:[ \t]*body\.dark \.hud-nav a[^\n]*\n)?(?:[ \t]*body\.dark \.hud-nav a:hover[^\n]*\n)?', '', txt)
    txt = txt.replace("  body.hide-hud #hud", nav_css + "  body.hide-hud #hud", 1)

    in_cap_3d = active in ("v3", "v4")
    v3_href = "RTQI_RPi5_V3_3D_Viewer.html" if in_cap_3d else "../3D/RTQI_RPi5_V3_3D_Viewer.html"
    v4_href = "RTQI_RPi5_V4_3D_Viewer.html" if in_cap_3d else "../3D/RTQI_RPi5_V4_3D_Viewer.html"
    r2_std = "../3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html" if in_cap_3d else "RTQI_RPi5_HAT_3D_Viewer.html"
    r2_zon = "../3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html" if in_cap_3d else "RTQI_RPi5_HAT_Zoned_3D_Viewer.html"

    back_map = {
        "v4": ('../pages/rpi5-hat-v4.html', '← V4 Overview'),
        "v3": ('../pages/rpi5-hat-v3.html', '← V3 Overview'),
        "std": ('../index.html', '← HW Portal'),
        "zoned": ('../index.html', '← HW Portal'),
    }
    bh, bl = back_map[active]
    act_attr = lambda key: ' class="active" aria-current="page"' if active == key else ""

    extra_hw = '    <a href="../index.html">HW Portal</a>\n' if in_cap_3d else ""
    hud_nav = (
        '  <nav class="hud-nav" aria-label="3D viewer navigation">\n'
        f'    <a href="{bh}">{bl}</a>\n'
        + extra_hw
        + '    <a href="../../index.html">Master Home</a>\n'
        + f'    <a href="{v4_href}"{act_attr("v4")}>V4 3D</a>\n'
        + f'    <a href="{v3_href}"{act_attr("v3")}>V3 3D</a>\n'
        + f'    <a href="{r2_std}"{act_attr("std")}>Rev2 Std 3D</a>\n'
        + f'    <a href="{r2_zon}"{act_attr("zoned")}>Rev2 Zoned 3D</a>\n'
        + '  </nav>'
    )
    txt = re.sub(r'[ \t]*<nav class="hud-nav"[\s\S]*?</nav>\s*', '', txt)
    txt = txt.replace('<div id="hud">\n', '<div id="hud">\n' + hud_nav + '\n', 1)

    txt = re.sub(r'[ \t]*<script src="[^"]*nav-tree\.js"></script>\s*', '', txt)
    txt = txt.replace("</body>", '<script src="../../assets/js/nav-tree.js"></script>\n</body>', 1)
    path.write_text(txt, encoding="utf-8")


def patch_v3_pages() -> None:
    # 1. Add "V4 Low-Cost →" cross-link pill to all 6 V3 pages
    for fname, _ in [
        ("rpi5-hat-v3.html", ""), ("rpi5-hat-v3-hardware-review.html", ""),
        ("rpi5-hat-v3-bringup-guide.html", ""), ("rpi5-hat-v3-verification.html", ""),
        ("rpi5-hat-v3-bom-budget.html", ""), ("rpi5-hat-v3-config-fab.html", ""),
    ]:
        p = HW_PAGES / fname
        txt = p.read_text(encoding="utf-8")
        if 'href="rpi5-hat-v4.html"' not in txt:
            txt = txt.replace(
                '<a class="pcn-pill" href="../3D/RTQI_RPi5_V3_3D_Viewer.html">Interactive 3D ↗</a>',
                '<a class="pcn-pill" href="../3D/RTQI_RPi5_V3_3D_Viewer.html">Interactive 3D ↗</a>'
                '<a class="pcn-pill" href="rpi5-hat-v4.html">V4 Low-Cost →</a>',
                1,
            )
        p.write_text(txt, encoding="utf-8")

    # 2. Fix V3 verification search input (wb-search -> data-table-search) and remove redundant code-toolbar
    vp = HW_PAGES / "rpi5-hat-v3-verification.html"
    vtxt = vp.read_text(encoding="utf-8")
    vtxt = vtxt.replace(
        '<input type="search" class="wb-search" style="width:100%;max-width:460px;margin-bottom:10px;" id="wb-search" aria-label="Filter verification checks" placeholder="Filter by ID, check name, value, or note…">',
        '<input type="search" class="search-box" style="width:100%;max-width:480px;margin:0 0 8px;" data-table-search="#v3-verify-table" aria-label="Filter V3 verification checks" placeholder="Filter by ID, check name, value, or note…">\n<div class="row-count-note" data-count-for="#v3-verify-table">Showing 23 of 23 rows</div>',
    )
    vtxt = re.sub(r'\s*<div class="code-toolbar">[\s\S]*?</div>', '', vtxt)
    vp.write_text(vtxt, encoding="utf-8")


def main() -> None:
    print("Building 6 native RPi5 HAT V4 HTML pages...")
    build_overview_page()
    build_hw_review_page()
    build_bringup_page()
    build_verification_page()
    build_bom_budget_page()
    build_config_fab_page()
    print("Enhancing all 4 WebGL2 3D Viewer HUDs (V4, V3, Rev2 Std, Rev2 Zoned)...")
    enhance_viewer_hud(HW / "3D" / "RTQI_RPi5_V4_3D_Viewer.html", "v4")
    enhance_viewer_hud(HW / "3D" / "RTQI_RPi5_V3_3D_Viewer.html", "v3")
    enhance_viewer_hud(HW / "3d-viewers" / "RTQI_RPi5_HAT_3D_Viewer.html", "std")
    enhance_viewer_hud(HW / "3d-viewers" / "RTQI_RPi5_HAT_Zoned_3D_Viewer.html", "zoned")
    print("Patching V3 cross-links & verification search...")
    patch_v3_pages()
    print("Done!")


if __name__ == "__main__":
    main()

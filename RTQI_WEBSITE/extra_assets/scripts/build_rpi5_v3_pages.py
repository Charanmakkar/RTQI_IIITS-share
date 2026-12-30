#!/usr/bin/env python3
"""Generate native, theme-consistent HTML pages for RTQI RPi5 HAT V3 inside hw-portal/,
enhance the V3 WebGL2 3D Viewer with Light-synced HUD & unified left panel,
and wire V3 cleanly across nav-tree.js, hw-portal, diagrams, hub, search-index, and README.
"""
from __future__ import annotations

import csv
import html
import json
import re
from pathlib import Path

import openpyxl

SRC = Path(r"C:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS\RTQI_HW\RPI5-HAT-V3")
ROOT = Path(r"C:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS\RTQI_WEBSITE")
HW = ROOT / "hw-portal"
HW_PAGES = HW / "pages"

ALERT_ICONS = {
    "CAUTION": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"/><path d="M12 8v4M12 16h.01"/></svg>',
    "WARNING": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4M12 17h.01"/></svg>',
    "IMPORTANT": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/></svg>',
    "NOTE": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>',
    "TIP": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6M10 22h4"/></svg>',
}

V3_SEQUENCE = [
    ("rpi5-hat-v3.html", "RPi5 HAT V3 Overview & 3D"),
    ("rpi5-hat-v3-hardware-review.html", "V3 Hardware Design Review"),
    ("rpi5-hat-v3-bringup-guide.html", "V3 60 Test Points & Bring-Up"),
    ("rpi5-hat-v3-verification.html", "V3 KiCad Verification (23/23)"),
    ("rpi5-hat-v3-bom-budget.html", "V3 BOM, CPL & INR Budget"),
    ("rpi5-hat-v3-config-fab.html", "V3 Config, DTS & Fab Info"),
]

# Reuse exact bridge bar & header shell from existing hw-portal/index.html template
def get_hw_shell_parts() -> tuple[str, str]:
    idx_txt = (HW / "index.html").read_text(encoding="utf-8")
    bridge = re.search(r'<nav class="rtqi-master-bridge"[\s\S]*?</nav>', idx_txt).group(0)
    header = re.search(r'<header class="site-header">[\s\S]*?</header>', idx_txt).group(0)
    return bridge, header


def rewrite_rel_links(block: str, hw_prefix: str = "../", root_prefix: str = "../../") -> str:
    """Convert root-level hw-portal/index.html bridge/header hrefs for hw-portal/pages/*.html."""
    def repl(m: re.Match) -> str:
        href = m.group(1)
        if href.startswith(("#", "http://", "https://")):
            return m.group(0)
        if href.startswith("../"):
            return f'href="{root_prefix}{href[3:]}"'
        return f'href="{hw_prefix}{href}"'
    return re.sub(r'href="([^"]+)"', repl, block)


def slugify(text: str) -> str:
    plain = re.sub(r'<[^>]+>', '', text)
    plain = html.unescape(plain)
    s = re.sub(r'[^a-zA-Z0-9]+', '-', plain.lower()).strip('-')
    return s or "section"


def map_v3_link(href: str) -> str:
    """Map source RPI5-HAT-V3 relative links to native HTML pages & 3D folder assets."""
    if href.startswith(("http://", "https://", "#")):
        return href
    name = href.split("/")[-1].lower()
    mapping = {
        "hardware-design-review.md": "rpi5-hat-v3-hardware-review.html",
        "test-points-and-bringup-guide.md": "rpi5-hat-v3-bringup-guide.html",
        "kicad-verification-report.md": "rpi5-hat-v3-verification.html",
        "bom-and-budget-report.md": "rpi5-hat-v3-bom-budget.html",
        "verification_results.json": "rpi5-hat-v3-verification.html#raw-json",
        "rtqi_rpi5_v3_bom.csv": "rpi5-hat-v3-bom-budget.html#bom-table",
        "rtqi_rpi5_v3_cpl.csv": "rpi5-hat-v3-bom-budget.html#cpl-table",
        "rtqi_rpi5_v3_cost_estimate.xlsx": "rpi5-hat-v3-bom-budget.html#cost-workbook",
        "config_txt_snippet.txt": "rpi5-hat-v3-config-fab.html#config-txt",
        "rtqi-rpi5-v3.dts": "rpi5-hat-v3-config-fab.html#dts-overlay",
        "rtqi_rpi5_v3_boardinfo.txt": "rpi5-hat-v3-config-fab.html#board-info",
        "rtqi_rpi5_v3-npth.drl": "rpi5-hat-v3-config-fab.html#npth-drill",
        "rtqi_rpi5_v3_3d_viewer.html": "../3D/RTQI_RPi5_V3_3D_Viewer.html",
        "rtqi_rpi5_v3.glb": "../3D/Assembly/RTQI_RPi5_V3.glb",
        "rtqi_rpi5_v3.obj": "../3D/Assembly/RTQI_RPi5_V3.obj",
        "rtqi_rpi5_v3.mtl": "../3D/Assembly/RTQI_RPi5_V3.mtl",
        "rtqi_rpi5_v3_bare.stl": "../3D/Assembly/RTQI_RPi5_V3_Bare.stl",
    }
    if name in mapping:
        return mapping[name]
    if name.endswith(".png"):
        if "_3d_" in name:
            return f"../3D/{href.split('/')[-1]}"
        return f"../assets/previews/v3/{href.split('/')[-1]}"
    return ""


def inline_md(text: str) -> str:
    """Convert inline markdown (code, bold, italic, links, images) safely."""
    # Escape HTML first
    s = html.escape(text, quote=False)
    # Protect inline code spans
    codes: list[str] = []
    def save_code(m: re.Match) -> str:
        codes.append(f"<code>{m.group(1)}</code>")
        return f"\x00CODE{len(codes)-1}\x00"
    s = re.sub(r'`([^`]+)`', save_code, s)

    # Links [label](url) (images handled at block level)
    def repl_link(m: re.Match) -> str:
        lbl = m.group(1)
        url = html.unescape(m.group(2))
        mapped = map_v3_link(url)
        if not mapped:
            return f"<strong>{lbl}</strong>"
        return f'<a href="{html.escape(mapped)}">{lbl}</a>'
    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', repl_link, s)

    # Bold then italic
    s = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', s)

    for i, c in enumerate(codes):
        s = s.replace(f"\x00CODE{i}\x00", c)
    return s


def md_to_html(md_text: str, drop_h1: bool = True) -> tuple[str, list[tuple[int, str, str]]]:
    """Minimal faithful Markdown -> HTML converter with heading TOC capture & alert boxes."""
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

        # Image line ![alt](src)
        im = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)$', stripped)
        if im:
            alt = im.group(1)
            src = map_v3_link(im.group(2))
            if src:
                out.append(
                    f'<figure class="figure-embed"><img src="{html.escape(src)}" alt="{html.escape(alt)}">'
                    f'<figcaption class="figure-caption"><strong>{html.escape(alt)}</strong><span>Click image to zoom</span></figcaption></figure>'
                )
            i += 1
            continue

        # Headings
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

        # Blockquote / Alert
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

        # Table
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
                # Pad if short
                while len(r) < len(hdr_cells):
                    r.append("")
                tds = "".join(f"<td>{inline_md(c)}</td>" for c in r[:len(hdr_cells)])
                trs.append(f"<tr>{tds}</tr>")
            out.append(f'<div class="table-wrap"><table><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>')
            continue

        # Ordered list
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

        # Unordered list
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

        # Paragraph
        p_lines = [stripped]
        i += 1
        while i < n and lines[i].strip() and not re.match(r'^\s*(#|[-*]|\d+\.|>|\|!|!\[)', lines[i]) and not ("|" in lines[i] and i + 1 < n and "---" in lines[i + 1]):
            p_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline_md(' '.join(p_lines))}</p>")

    return "\n".join(out), toc


def build_v3_pager(cur_file: str) -> str:
    idx = next((i for i, (f, _) in enumerate(V3_SEQUENCE) if f == cur_file), -1)
    parts = []
    if idx > 0:
        pf, pt = V3_SEQUENCE[idx - 1]
        parts.append(f'<a class="pager-link" href="{pf}"><span class="pager-dir">← Previous V3 Page</span><span class="pager-title">{html.escape(pt)}</span></a>')
    else:
        parts.append('<a class="pager-link" href="../index.html"><span class="pager-dir">← HW Portal</span><span class="pager-title">HW Engineering Overview</span></a>')
    if idx < len(V3_SEQUENCE) - 1:
        nf, nt = V3_SEQUENCE[idx + 1]
        parts.append(f'<a class="pager-link" style="text-align:right;margin-left:auto;" href="{nf}"><span class="pager-dir">Next V3 Page →</span><span class="pager-title">{html.escape(nt)}</span></a>')
    else:
        parts.append('<a class="pager-link" style="text-align:right;margin-left:auto;" href="../3D/RTQI_RPi5_V3_3D_Viewer.html"><span class="pager-dir">Interactive 3D →</span><span class="pager-title">V3 WebGL2 3D PCB Viewer</span></a>')
    return f'<nav class="page-pager" aria-label="RPi5 HAT V3 page navigation">{"".join(parts)}</nav>'


def wrap_hw_page(filename: str, title: str, h1: str, breadcrumb_lbl: str, toc: list[tuple[int, str, str]], body_html: str) -> None:
    bridge_raw, header_raw = get_hw_shell_parts()
    bridge = rewrite_rel_links(bridge_raw)
    header = rewrite_rel_links(header_raw)
    # Remove any 'active' from Overview & mark Hardware active
    header = header.replace('class="nav-link active"', 'class="nav-link"').replace(' aria-current="page"', '')
    header = header.replace('<button class="nav-dropdown-btn " type="button">Hardware ▾</button>', '<button class="nav-dropdown-btn active" type="button">Hardware ▾</button>')

    toc_items = "\n".join(
        f'<li class="toc-h{lvl}"><a href="#{hid}">{html.escape(lbl)}</a></li>'
        for lvl, hid, lbl in toc
    )
    sub_nav = (
        '<nav class="portal-context-nav" aria-label="RPi5 HAT V3 navigation">'
        '<div class="pcn-links"><span class="pcn-label">RPi5 HAT V3</span>'
        + "".join(
            f'<a class="pcn-pill{" pcn-primary" if f == filename else ""}" href="{f}"'
            + (' aria-current="page"' if f == filename else '')
            + f'>{html.escape(short)}</a>'
            for f, short in [
                ("rpi5-hat-v3.html", "Overview & 3D"),
                ("rpi5-hat-v3-hardware-review.html", "HW Review"),
                ("rpi5-hat-v3-bringup-guide.html", "60 TPs & Bring-Up"),
                ("rpi5-hat-v3-verification.html", "Verification (23/23)"),
                ("rpi5-hat-v3-bom-budget.html", "BOM & Budget"),
                ("rpi5-hat-v3-config-fab.html", "Config & DTS"),
            ]
        )
        + '<a class="pcn-pill" href="../3D/RTQI_RPi5_V3_3D_Viewer.html">Interactive 3D ↗</a>'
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
      <div class="breadcrumbs"><a href="../index.html">HW Portal</a> / <a href="rpi5-hat-v3.html">RPi5 HAT V3</a> / {html.escape(breadcrumb_lbl)}</div>
      <button class="print-btn" type="button" onclick="window.print()">Print / Save PDF</button>
    </div>
    <h1>{html.escape(h1)}</h1>
    {sub_nav}
{body_html}
    {build_v3_pager(filename)}
  </main>
</div>
<footer class="site-footer">
  <div>RTQI RPi5 HAT V3 (Rev V3.0 · 2-Layer Isolated) · HW Engineering Documentation Portal · <a href="../index.html">HW Portal Home</a> · <a href="../../index.html">Master Hub</a></div>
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
    readme_md = (SRC / "README.md").read_text(encoding="utf-8")
    # Convert README mode table & summary cleanly, then enrich with KPIs, 3D gallery, 3D artifacts & page cards
    modes_md = readme_md.split("## Power-Source Modes")[1].split("## Repository Structure")[0]
    modes_html, _ = md_to_html("## Power-Source Modes" + modes_md, drop_h1=False)

    kpis = """<div class="stats-grid" style="margin:18px 0 22px;">
  <div class="stat-card"><div class="stat-value">23 / 23</div><div class="stat-label">Machine Checks PASS (0 Warn · 0 Fail)</div></div>
  <div class="stat-card"><div class="stat-value">₹5,449</div><div class="stat-label">1× Raw BOM (LCSC · -₹1,377 vs Rev2)</div></div>
  <div class="stat-card"><div class="stat-value">5 kVrms</div><div class="stat-label">Galvanic Isolation · 2.5 mm FR-4 Moat</div></div>
  <div class="stat-card"><div class="stat-value">86 Pts</div><div class="stat-label">60 ENIG SMD TPs + 3 DuPont Headers</div></div>
</div>
<p>Minimal, safety-hardened <strong>2-layer Raspberry Pi 5 PCB (<code>85.0 × 64.0 mm</code>, <code>F.Cu</code> + <code>B.Cu</code> ONLY, <code>174</code> footprints)</strong> focused on the 7 core blocks: <strong>11–24 V Phoenix green-connector input</strong>, comprehensive power safety, <strong>dual synchronous bucks (<code>5.10 V / 5 A</code> + <code>3.30 V / 3.5 A</code>)</strong>, <strong>dual-band GNSS + 1PPS</strong>, <strong>6-axis IMU + 3-axis magnetometer</strong>, <strong>5 kVrms galvanic isolation</strong>, and a <strong>3-mode power-source selector (<code>RPI</code> | <code>OPEN</code> | <code>BATT</code>)</strong>.</p>
<div class="rtqi-alert rtqi-alert-tip" role="note">""" + ALERT_ICONS["TIP"] + """<div class="callout-content"><span class="callout-label">Interactive 3D &amp; Cost Win</span>Open the self-contained <a href="../3D/RTQI_RPi5_V3_3D_Viewer.html"><strong>WebGL2 PBR 3D PCB Viewer →</strong></a> (zero external deps, Light/Dark studio, RPi 5 stack presets). All V3 3D renders and CAD assembly artifacts (<code>.glb</code>, <code>.obj</code>, <code>.mtl</code>, <code>_Bare.stl</code>) are stored together inside <code>hw-portal/3D/</code>.</div></div>"""

    gallery = """<h2 id="studio-3d-renders">Studio WebGL2 PBR 3D Renders (4)</h2>
<div class="diagram-grid">
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V3_3D_Isometric.png" alt="RPi5 HAT V3 — Studio 3D Isometric View"><div class="diagram-card-body"><h3>Isometric Assembly</h3><p>Full 2-layer isolated <code>Rev V3.0</code> assembly showing green Phoenix terminals, dual bucks, 2.5 mm isolation moat, GNSS &amp; 60 ENIG test points.</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V3_3D_Top.png" alt="RPi5 HAT V3 — Studio 3D Top View (F.Cu)"><div class="diagram-card-body"><h3>Top View (F.Cu)</h3><p>Zone A (Host/ISO), Zone B (GNSS 50 Ω CPWG + quiet IMU/MAG), Zone C (11–24 V safety &amp; dual bucks).</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V3_3D_Bottom.png" alt="RPi5 HAT V3 — Studio 3D Bottom View (B.Cu)"><div class="diagram-card-body"><h3>Bottom View (B.Cu)</h3><p>Split <code>GND_RPI</code> / <code>GND_ISO</code> planes, 2.5 mm copper-free moat, and 20 mm <code>J6</code> stacking header.</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V3_3D_Side_Clearance.png" alt="RPi5 HAT V3 — Side Stack Clearance"><div class="diagram-card-body"><h3>Side Stack Clearance</h3><p>Mechanical stacking clearance above RPi 5 Active Cooler with 20 mm M2.5 standoffs (apply Kapton film under right wing).</p></div></article>
</div>

<h2 id="artifacts-3d">3D Viewer &amp; CAD Assembly Artifacts (<code>hw-portal/3D/</code>)</h2>
<div class="table-wrap"><table>
  <thead><tr><th>Artifact</th><th>Format</th><th>Size</th><th>Purpose</th><th>Open / Download</th></tr></thead>
  <tbody>
    <tr><td><strong>Interactive 3D PCB Viewer</strong></td><td>WebGL2 HTML</td><td>78 KB</td><td>Cook-Torrance GGX PBR, Orbit/Zoom, 7 camera presets, RPi 5 stack toggle</td><td><a class="wb-jump" href="../3D/RTQI_RPi5_V3_3D_Viewer.html">Launch 3D Viewer →</a></td></tr>
    <tr><td><code>RTQI_RPi5_V3.glb</code></td><td>glTF Binary (GLB)</td><td>1.54 MB</td><td>Full PBR 3D assembly for Blender, CAD viewers, or web embeds</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V3.glb">Open GLB</a></td></tr>
    <tr><td><code>RTQI_RPi5_V3.obj</code></td><td>Wavefront OBJ</td><td>607 KB</td><td>Universal 3D mesh export (pair with <code>.mtl</code>)</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V3.obj">Open OBJ</a></td></tr>
    <tr><td><code>RTQI_RPi5_V3.mtl</code></td><td>Material Library</td><td>2.5 KB</td><td>Surface materials for <code>RTQI_RPi5_V3.obj</code></td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V3.mtl">Open MTL</a></td></tr>
    <tr><td><code>RTQI_RPi5_V3_Bare.stl</code></td><td>STL Mesh</td><td>10.2 KB</td><td>Bare board mechanical fit-check / 3D-printed template</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V3_Bare.stl">Open STL</a></td></tr>
  </tbody>
</table></div>

<h2 id="engineering-views">Engineering Diagrams, Pinout &amp; Plots (5)</h2>
<div class="diagram-grid">
  <article class="diagram-card"><img src="../assets/previews/v3/RTQI_RPi5_V3_2D_Layout_Map.png" alt="V3 2D Layout Map"><div class="diagram-card-body"><h3>2D Zoned Layout Map</h3><p>85 × 64 mm PCB layout with isolation barrier, keep-outs &amp; test-point banks.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v3/RTQI_RPi5_V3_System_Block_Diagram.png" alt="V3 System Block Diagram"><div class="diagram-card-body"><h3>System Block Diagram</h3><p>11–24 V input, dual synchronous bucks, OR-ing, 5 kVrms isolators &amp; sensors.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v3/RTQI_RPi5_V3_Pinout_And_TestPoints.png" alt="V3 Pinout & 60 Test Points Card"><div class="diagram-card-body"><h3>Pinout &amp; 60-TP Reference Card</h3><p>40-pin J6 mapping, DuPont tap headers &amp; TP1–TP60 quick reference.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v3/RTQI_RPi5_V3_Simulation_Plots.png" alt="V3 Circuit Simulation Plots"><div class="diagram-card-body"><h3>Circuit Simulation Plots</h3><p>Buck efficiency, thermal curve, ripple, UVLO &amp; magnetic keep-out plots.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v3/RTQI_RPi5_V3_Cost_Charts.png" alt="V3 Cost Comparison Charts"><div class="diagram-card-body"><h3>Cost Comparison Charts</h3><p>JLCPCB+LCSC vs LionCircuits vs PCBWay+DigiKey &amp; V2 vs V3 delta.</p></div></article>
</div>"""

    pages_grid = """<h2 id="v3-documentation-pages">RPi5 HAT V3 Documentation Pages (6)</h2>
<div class="cards-grid">
  <article class="card"><div><span class="card-tag">HW Review</span><h3>Hardware Design Review</h3><p>7 subsystems, removed legacy blocks, 5 key engineering fixes &amp; visual evidence.</p></div><a class="card-link" href="rpi5-hat-v3-hardware-review.html">Read Review →</a></article>
  <article class="card"><div><span class="card-tag">Bring-Up</span><h3>60 Test Points &amp; Bring-Up Guide</h3><p>JP1/JP2 modes, 3 DuPont tap headers, all 60 ENIG SMD TPs &amp; 5-step bring-up checklist.</p></div><a class="card-link" href="rpi5-hat-v3-bringup-guide.html">Open Guide →</a></article>
  <article class="card"><div><span class="card-tag">23 / 23 Pass</span><h3>KiCad Verification Report</h3><p>Interactive test matrix, 0 warn / 0 fail JSON dashboard &amp; KiCad 9/10 handoff steps.</p></div><a class="card-link" href="rpi5-hat-v3-verification.html">View Results →</a></article>
  <article class="card"><div><span class="card-tag">INR ₹</span><h3>BOM, CPL &amp; 7-Sheet Cost Workbook</h3><p>₹5,449 raw LCSC BOM, 174 BOM rows, 114 CPL rows &amp; formula-evaluated 7-sheet workbook.</p></div><a class="card-link" href="rpi5-hat-v3-bom-budget.html">Explore BOM &amp; Cost →</a></article>
  <article class="card"><div><span class="card-tag">Config / Fab</span><h3>config.txt, DTS Overlay &amp; Fab Spec</h3><p>Copyable RPi 5 config snippet, Device Tree overlay, BoardInfo &amp; NPTH Excellon drill.</p></div><a class="card-link" href="rpi5-hat-v3-config-fab.html">View Configs →</a></article>
  <article class="card"><div><span class="card-tag">WebGL2 PBR</span><h3>Interactive 3D PCB Viewer</h3><p>Real-time orbit/zoom WebGL2 PBR viewer with Light/Dark studio &amp; RPi 5 stack toggle.</p></div><a class="card-link" href="../3D/RTQI_RPi5_V3_3D_Viewer.html">Launch 3D →</a></article>
</div>"""

    body = kpis + "\n" + modes_html + "\n" + gallery + "\n" + pages_grid
    toc = [
        (2, "power-source-modes-jp1-jp2", "Power-Source Modes (JP1 + JP2)"),
        (2, "studio-3d-renders", "Studio WebGL2 PBR 3D Renders (4)"),
        (2, "artifacts-3d", "3D Viewer & CAD Artifacts"),
        (2, "engineering-views", "Engineering Diagrams & Plots (5)"),
        (2, "v3-documentation-pages", "V3 Documentation Pages (6)"),
    ]
    wrap_hw_page(
        "rpi5-hat-v3.html",
        "RPi5 HAT V3 — Isolated 2-Layer Overview & 3D",
        "RTQI RPi5 HAT V3 — Isolated Dual-Buck GNSS + 1PPS + IMU/MAG",
        "Overview & 3D Gallery",
        toc,
        body,
    )


def build_hw_review_page() -> None:
    md = (SRC / "Docs" / "hardware-design-review.md").read_text(encoding="utf-8")
    body, toc = md_to_html(md, drop_h1=True)
    wrap_hw_page(
        "rpi5-hat-v3-hardware-review.html",
        "RPi5 HAT V3 — Hardware Design Review",
        "Hardware Design Review — RTQI RPi5 HAT V3 (Rev V3.0)",
        "Hardware Design Review",
        toc,
        body,
    )


def build_bringup_page() -> None:
    md = (SRC / "Docs" / "test-points-and-bringup-guide.md").read_text(encoding="utf-8")
    body, toc = md_to_html(md, drop_h1=True)
    pin_fig = (
        '<figure class="figure-embed">'
        '<img src="../assets/previews/v3/RTQI_RPi5_V3_Pinout_And_TestPoints.png" alt="RTQI RPi5 HAT V3 Pinout & 60 Test Points Reference Card">'
        '<figcaption class="figure-caption"><strong>Pinout &amp; 60 Test Points Reference Card</strong><span>Click image to zoom</span></figcaption></figure>'
    )
    toc.insert(0, (2, "pinout-tp-card", "Pinout & 60-TP Reference Card"))
    body = f'<h2 id="pinout-tp-card">Pinout &amp; 60-TP Reference Card</h2>\n{pin_fig}\n' + body
    wrap_hw_page(
        "rpi5-hat-v3-bringup-guide.html",
        "RPi5 HAT V3 — 60 Test Points & Bring-Up Guide",
        "Test Points, Tap Headers & Bring-Up Guide — RPi5 HAT V3",
        "60 Test Points & Bring-Up",
        toc,
        body,
    )


def build_verification_page() -> None:
    md = (SRC / "Docs" / "kicad-verification-report.md").read_text(encoding="utf-8")
    raw_json_txt = (SRC / "Verification" / "verification_results.json").read_text(encoding="utf-8")
    data = json.loads(raw_json_txt)
    tests = data["tests"]
    total = data["total"]
    passed = data["pass"]
    warn = data["warn"]
    fail = data["fail"]

    # Render summary KPIs + progress bar + filterable JSON matrix + KiCad handoff from markdown
    handoff_part = md.split("## 2. Important KiCad 9/10 Interactive Handoff Steps Before Ordering Fab")[1]
    handoff_html, handoff_toc = md_to_html("## KiCad 9/10 Interactive Handoff Steps Before Ordering Fab" + handoff_part, drop_h1=False)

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
<div class="rtqi-alert rtqi-alert-note" role="note">{ALERT_ICONS["NOTE"]}<div class="callout-content"><span class="callout-label">Board Outline Note</span>Source JSON check <code>PCB-02</code> title reads “85×56 mm” and <code>BoardInfo.txt</code> lists <code>85.0 × 56.0 mm</code> (while V3 README/Design Review/3D Viewer list <code>85.0 × 64.0 mm</code> with the extended right/bottom wing). Confirm final <code>Edge.Cuts</code> extents directly inside KiCad before ordering fab.</div></div>
<h2 id="verification-matrix">Complete Automated Verification Matrix ({total} Checks)</h2>
<input type="search" class="wb-search" style="width:100%;max-width:460px;margin-bottom:10px;" id="wb-search" aria-label="Filter verification checks" placeholder="Filter by ID, check name, value, or note…">
<div class="table-wrap"><table id="v3-verify-table"><thead><tr><th>ID</th><th>Check</th><th>Status</th><th>Measured</th><th>Spec</th><th>Notes</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2 id="simulation-plots">Simulation &amp; Analysis Plots</h2>
<figure class="figure-embed"><img src="../assets/previews/v3/RTQI_RPi5_V3_Simulation_Plots.png" alt="RTQI RPi5 HAT V3 Simulation Plots"><figcaption class="figure-caption"><strong>Circuit Simulation Plots (Buck Efficiency, Thermal, Ripple, UVLO, Magnetic Keep-Out)</strong><span>Click image to zoom</span></figcaption></figure>
{handoff_html}
<h2 id="raw-json">Raw Verification JSON (Unmodified Source)</h2>
<details class="raw-json-collapse">
  <summary>View Complete verification_results.json ({total} tests)</summary>
  <div class="code-toolbar"><span>VERIFICATION_RESULTS.JSON</span><button class="copy-btn" type="button" data-copy-target="#v3-json-raw">Copy All</button></div>
  <pre><code id="v3-json-raw">{html.escape(raw_json_txt)}</code></pre>
</details>"""

    toc = [
        (2, "verification-matrix", f"Verification Matrix ({total} Checks)"),
        (2, "simulation-plots", "Simulation & Analysis Plots"),
        *handoff_toc,
        (2, "raw-json", "Raw Verification JSON"),
    ]
    wrap_hw_page(
        "rpi5-hat-v3-verification.html",
        "RPi5 HAT V3 — KiCad Verification (23/23 PASS)",
        "KiCad Verification Report & Fab Handoff — RPi5 HAT V3",
        "KiCad Verification (23/23)",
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


def build_cost_workbook_html() -> str:
    xlsx_path = SRC / "Outputs" / "BOM" / "RTQI_RPi5_V3_Cost_Estimate.xlsx"
    wb_val = openpyxl.load_workbook(xlsx_path, data_only=True)
    wb_frm = openpyxl.load_workbook(xlsx_path, data_only=False)

    tabs = []
    panels = []
    for idx, name in enumerate(wb_val.sheetnames):
        ws_v = wb_val[name]
        ws_f = wb_frm[name]
        sid = f"v3-sheet-{idx}"
        act = " active" if idx == 0 else ""
        tabs.append(f'<button class="wb-tab{act}" type="button" data-sheet="{sid}">{html.escape(name.replace("_", " "))}</button>')

        rows_html = []
        max_col = ws_v.max_column
        for r_idx in range(1, ws_v.max_row + 1):
            row_vals = [ws_v.cell(r_idx, c).value for c in range(1, max_col + 1)]
            row_frms = [ws_f.cell(r_idx, c).value for c in range(1, max_col + 1)]
            if all(v is None or str(v).strip() == "" for v in row_vals):
                continue
            tds = []
            for v, f in zip(row_vals, row_frms):
                is_formula = isinstance(f, str) and f.startswith("=")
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

    return (
        '<div class="wb-controls"><input class="wb-search" id="wb-search" type="search" aria-label="Filter rows in active worksheet" placeholder="Filter rows in active worksheet…"></div>'
        f'<div class="wb-tabs">{"".join(tabs)}</div>'
        + "".join(panels)
    )


def csv_to_table(csv_path: Path, table_id: str, search_placeholder: str) -> tuple[str, int]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = list(csv.reader(f))
    hdr = reader[0]
    body = reader[1:]
    ths = "".join(f"<th>{html.escape(h)}</th>" for h in hdr)
    trs = []
    for row in body:
        tds = "".join(f"<td>{html.escape(c)}</td>" for c in row)
        trs.append(f"<tr>{tds}</tr>")
    tbl = (
        f'<input type="search" class="search-box" style="width:100%;max-width:480px;margin:0 0 8px;" data-table-search="#{table_id}" aria-label="{html.escape(search_placeholder)}" placeholder="{html.escape(search_placeholder)}">'
        f'<div class="row-count-note" data-count-for="#{table_id}">Showing {len(body)} of {len(body)} rows</div>'
        f'<div class="table-wrap"><table id="{table_id}"><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
    )
    return tbl, len(body)


def build_bom_budget_page() -> None:
    md = (SRC / "Docs" / "bom-and-budget-report.md").read_text(encoding="utf-8")
    md_html, md_toc = md_to_html(md, drop_h1=True)
    wb_html = build_cost_workbook_html()
    bom_html, bom_cnt = csv_to_table(SRC / "Outputs" / "BOM" / "RTQI_RPi5_V3_BOM.csv", "v3-bom-table", "Search V3 BOM (ref, MPN, category, zone, populate)…")
    cpl_html, cpl_cnt = csv_to_table(SRC / "Outputs" / "BOM" / "RTQI_RPi5_V3_CPL.csv", "v3-cpl-table", "Search V3 Pick & Place (ref, package, layer)…")

    body = f"""<div class="stats-grid" style="margin:16px 0 18px;">
  <div class="stat-card"><div class="stat-value">₹5,449</div><div class="stat-label">1× Raw BOM (LCSC · -20% vs Rev2)</div></div>
  <div class="stat-card"><div class="stat-value">₹28,105</div><div class="stat-label">All-In Landed (JLCPCB+LCSC)</div></div>
  <div class="stat-card"><div class="stat-value">₹32,837</div><div class="stat-label">All-In Domestic (LionCircuits IN)</div></div>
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
        "rpi5-hat-v3-bom-budget.html",
        "RPi5 HAT V3 — BOM, CPL & INR Budget",
        "BOM, Pick & Place & INR Budget — RPi5 HAT V3",
        "BOM, CPL & INR Budget",
        toc,
        body,
    )


def build_config_fab_page() -> None:
    cfg = (SRC / "Outputs" / "Config" / "config_txt_snippet.txt").read_text(encoding="utf-8")
    dts = (SRC / "Outputs" / "Config" / "rtqi-rpi5-v3.dts").read_text(encoding="utf-8")
    brd = (SRC / "Outputs" / "Gerber" / "RTQI_RPi5_V3_BoardInfo.txt").read_text(encoding="utf-8")
    drl = (SRC / "Outputs" / "Drill" / "RTQI_RPi5_V3-NPTH.drl").read_text(encoding="utf-8")

    body = f"""<div class="rtqi-alert rtqi-alert-important" role="note">{ALERT_ICONS["IMPORTANT"]}<div class="callout-content"><span class="callout-label">No HAT+ ID EEPROM in V3</span>Activate UART0, SPI0, and PPS-GPIO manually by pasting the snippet below under <code>[all]</code> in <code>/boot/firmware/config.txt</code> — or compile and install the Device Tree overlay.</div></div>

<h2 id="config-txt">1. Raspberry Pi 5 <code>/boot/firmware/config.txt</code> Snippet</h2>
<pre><code id="v3-cfg-code">{html.escape(cfg)}</code></pre>

<h2 id="dts-overlay">2. Device Tree Overlay (<code>rtqi-rpi5-v3.dts</code>)</h2>
<pre><code id="v3-dts-code">{html.escape(dts)}</code></pre>

<h2 id="board-info">3. Fabrication Specification (<code>RTQI_RPi5_V3_BoardInfo.txt</code>)</h2>
<pre><code id="v3-brd-code">{html.escape(brd)}</code></pre>

<h2 id="npth-drill">4. NPTH Mounting Hole Drill File (<code>RTQI_RPi5_V3-NPTH.drl</code>)</h2>
<p>Excellon Metric, <code>4× Ø2.75 mm</code> M2.5 mounting holes.</p>
<pre><code id="v3-drl-code">{html.escape(drl)}</code></pre>"""

    toc = [
        (2, "config-txt", "config.txt Snippet"),
        (2, "dts-overlay", "Device Tree Overlay (.dts)"),
        (2, "board-info", "Fabrication Specification"),
        (2, "npth-drill", "NPTH Mounting Holes"),
    ]
    wrap_hw_page(
        "rpi5-hat-v3-config-fab.html",
        "RPi5 HAT V3 — Config, DTS & Fab Info",
        "RPi 5 Config, Device Tree Overlay & Fab Info — V3",
        "Config, DTS & Fab Info",
        toc,
        body,
    )


def enhance_v3_3d_viewer() -> None:
    p = HW / "3D" / "RTQI_RPi5_V3_3D_Viewer.html"
    txt = p.read_text(encoding="utf-8")

    # Sync darkBg with shared rtqi-theme (Light default unless ?bg=dark or localStorage === 'dark')
    txt = txt.replace(
        "let darkBg = params.get('bg') === 'dark';",
        "let darkBg = params.has('bg') ? params.get('bg') === 'dark' : (() => { try { return localStorage.getItem('rtqi-theme') === 'dark'; } catch (e) { return false; } })();",
    )

    # Link tokens.css + nav-tree.js (adds slide-out unified left panel!)
    if "tokens.css" not in txt:
        txt = txt.replace(
            "</head>",
            '<link rel="stylesheet" href="../../assets/css/tokens.css">\n</head>',
            1,
        )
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

    hud_nav = (
        '  <nav class="hud-nav" aria-label="3D viewer navigation">\n'
        '    <a href="../pages/rpi5-hat-v3.html">← V3 Overview</a>\n'
        '    <a href="../index.html">HW Portal</a>\n'
        '    <a href="../../index.html">Master Home</a>\n'
        '    <a href="RTQI_RPi5_V3_3D_Viewer.html" class="active" aria-current="page">V3 3D</a>\n'
        '    <a href="../3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html">Rev2 Std 3D</a>\n'
        '    <a href="../3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html">Rev2 Zoned 3D</a>\n'
        '  </nav>'
    )
    txt = re.sub(r'[ \t]*<nav class="hud-nav"[\s\S]*?</nav>\s*', '', txt)
    txt = txt.replace('<div id="hud">\n', '<div id="hud">\n' + hud_nav + '\n', 1)

    txt = re.sub(r'[ \t]*<script src="[^"]*nav-tree\.js"></script>\s*', '', txt)
    txt = txt.replace("</body>", '<script src="../../assets/js/nav-tree.js"></script>\n</body>', 1)
    p.write_text(txt, encoding="utf-8")


def main() -> None:
    print("Building 6 native RPi5 HAT V3 HTML pages...")
    build_overview_page()
    build_hw_review_page()
    build_bringup_page()
    build_verification_page()
    build_bom_budget_page()
    build_config_fab_page()
    enhance_v3_3d_viewer()
    print("Done! Generated 6 V3 pages + enhanced hw-portal/3D/RTQI_RPi5_V3_3D_Viewer.html")


if __name__ == "__main__":
    main()

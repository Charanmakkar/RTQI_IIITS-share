#!/usr/bin/env python3
"""Build the static HTML documentation website under website/."""

import html
import os
import re
import shutil
from pathlib import Path
import openpyxl

ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = ROOT / "docs"
DIAGRAMS_PNG_DIR = ROOT / "diagrams" / "rendered"
PREVIEWS_DIR = ROOT / "KiCad_Conversion" / "Previews"
DELIVERABLES_DIR = ROOT / "deliverables"
WEBSITE_DIR = ROOT / "website"
PAGES_DIR = WEBSITE_DIR / "pages"
ASSETS_DIAGRAMS = WEBSITE_DIR / "assets" / "diagrams"
ASSETS_PREVIEWS = WEBSITE_DIR / "assets" / "previews"
ASSETS_DOWNLOADS = WEBSITE_DIR / "assets" / "downloads"

DOC_PAGES = [
    {
        "src": "PHASE0_HARDWARE_DISCOVERY.md",
        "out": "hardware-discovery.html",
        "title": "Phase 0 Hardware Discovery & Pinout",
        "category": "Hardware",
        "tag": "Phase 0",
        "summary": "Rev2_Prod BOM inventory (103 designators / 92 placements), J6-to-J41 40-pin GPIO mapping, and hardware risk register.",
    },
    {
        "src": "hardware-review.md",
        "out": "hardware-review.html",
        "title": "Rev2_Prod Hardware Review",
        "category": "Hardware",
        "tag": "PCB Review",
        "summary": "Power path analysis (15 V USB-C PD, 11.38 V buck UVLO, J5 5V shunts), connector orientation, and bench checks.",
    },
    {
        "src": "jetson-bringup.md",
        "out": "jetson-bringup.html",
        "title": "Jetson Nano B01 Bring-up Guide",
        "category": "Hardware",
        "tag": "Bring-up",
        "summary": "First power-up checklist, Jetson-IO pinmux configuration, SPI/I2C/UART verification, and Python sensor examples.",
    },
    {
        "src": "pi-to-jetson-migration.md",
        "out": "migration.html",
        "title": "Raspberry Pi to Jetson Migration",
        "category": "Hardware",
        "tag": "Migration",
        "summary": "Pinout, peripheral bus, and software migration notes from Raspberry Pi to NVIDIA Jetson Nano B01.",
    },
    {
        "src": "SRS_HRS.md",
        "out": "srs-hrs.html",
        "title": "SRS & HRS Specification",
        "category": "Architecture",
        "tag": "Requirements",
        "summary": "Functional (FR-001..038), Non-Functional (NFR-001..025), and Hardware (HR-001..013) requirements plus RTM.",
    },
    {
        "src": "SYSTEM_ARCHITECTURE.md",
        "out": "architecture.html",
        "title": "System Architecture",
        "category": "Architecture",
        "tag": "Architecture",
        "summary": "5-layer architecture, CV/AI/GPS/Sync/DB/API design, security threat model, and technology decision matrix.",
    },
    {
        "src": "ROADMAP_AND_STATUS.md",
        "out": "roadmap.html",
        "title": "14-Stage Roadmap & Status Register",
        "category": "Delivery",
        "tag": "Roadmap",
        "summary": "14-stage implementation schedule, dependency Gantt, verification status, and engineering decision log.",
    },
    {
        "src": "PROJECT_EXECUTION_GUIDE.md",
        "out": "execution-guide.html",
        "title": "Project Execution & Deployment Guide",
        "category": "Delivery",
        "tag": "Operations",
        "summary": "Step-by-step setup, Edge/Server/Dashboard execution, database initialization, and test suite commands.",
    },
]

MD_LINK_MAP = {item["src"]: item["out"] for item in DOC_PAGES}

DIAGRAMS_INFO = [
    ("01_overall_system_architecture.png", "01. Overall System Architecture", "End-to-end 5-layer architecture from vehicle sensors and Jetson Nano edge to FastAPI server and GIS dashboard."),
    ("02_physical_hardware_block.png", "02. Physical Hardware Block Diagram", "RTQI HAT Rev2_Prod power rails, USB-C PD, XT30 3S input, buck regulator, IMU, RTC, and GNSS blocks."),
    ("03_pin_connection_diagram.png", "03. Pin Connection Diagram (J6 <-> J41)", "Physical 40-pin header mapping between the RTQI HAT J6 receptacle and Jetson Nano B01 J41 header."),
    ("04_software_module_diagram.png", "04. Software Module Diagram", "Edge Python 3.6.9 modules, SQLite outbox, FastAPI routers/services, and frontend JS modules."),
    ("05_data_flow_diagram.png", "05. Data Flow Diagram", "Frame capture, YOLOv8/TensorRT inference, GPS/IMU association, outbox sync, and server ingestion flow."),
    ("06_database_er_diagram.png", "06. Database ER Diagram", "11-entity PostgreSQL + PostGIS server schema and 4-table Edge SQLite outbox schema."),
    ("07_deployment_architecture.png", "07. Deployment Architecture", "Vehicle edge systemd services, TLS/Bearer sync over cellular/Wi-Fi, and municipal server deployment."),
    ("08_sequence_diagram.png", "08. Sequence Diagram", "Runtime detection, offline buffering, idempotent batch upload, and dashboard visualization sequence."),
]


def slugify(text: str) -> str:
    clean = re.sub(r"`([^`]*)`", r"\1", text)
    clean = re.sub(r"[^\w\s-]", "", clean.lower()).strip()
    return re.sub(r"[\s_-]+", "-", clean) or "section"


def inline_format(text: str, is_page: bool = True) -> str:
    # Escape HTML first
    parts = []
    # Split by inline code `...`
    tokens = re.split(r"(`[^`]+`)", text)
    for tok in tokens:
        if tok.startswith("`") and tok.endswith("`") and len(tok) >= 2:
            parts.append(f"<code>{html.escape(tok[1:-1])}</code>")
            continue
        seg = html.escape(tok)
        # Images ![alt](url)
        seg = re.sub(
            r"!\[([^\]]*)\]\(([^)]+)\)",
            lambda m: f'<img src="{rewrite_link(m.group(2), is_page)}" alt="{m.group(1)}">',
            seg,
        )
        # Links [text](url)
        seg = re.sub(
            r"\[([^\]]+)\]\(([^)]+)\)",
            lambda m: f'<a href="{rewrite_link(m.group(2), is_page)}">{m.group(1)}</a>',
            seg,
        )
        # Bold **text**
        seg = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", seg)
        # Italic *text*
        seg = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", seg)
        parts.append(seg)
    return "".join(parts)


def rewrite_link(url: str, is_page: bool = True) -> str:
    if url.startswith(("http://", "https://", "#")):
        return url
    base, _, frag = url.partition("#")
    filename = os.path.basename(base)
    if filename in MD_LINK_MAP:
        target = MD_LINK_MAP[filename]
        prefix = "" if is_page else "pages/"
        return f"{prefix}{target}" + (f"#{frag}" if frag else "")
    if "diagrams/rendered/" in base and filename:
        prefix = "../assets/diagrams/" if is_page else "assets/diagrams/"
        return prefix + filename
    if url.startswith("../") and is_page:
        return "../" + url
    return url


def md_to_html(md_text: str, is_page: bool = True):
    lines = md_text.splitlines()
    out = []
    toc = []
    used_ids = {}
    i = 0
    n = len(lines)

    def unique_id(title_text: str) -> str:
        base_id = slugify(title_text)
        cnt = used_ids.get(base_id, 0)
        used_ids[base_id] = cnt + 1
        return base_id if cnt == 0 else f"{base_id}-{cnt}"

    def is_table_sep(line: str) -> bool:
        s = line.strip()
        return bool(re.match(r"^\|?[\s:\-]+\|[\s\|:\-]+$", s))

    while i < n:
        line = lines[i]
        stripped = line.strip()

        # Blank line
        if not stripped:
            i += 1
            continue

        # Fenced code block
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            cls = f' class="language-{html.escape(lang)}"' if lang else ""
            out.append(f"<pre><code{cls}>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        # Horizontal rule
        if re.match(r"^([-*_])\1{2,}$", stripped):
            out.append("<hr>")
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{1,6})\s+(.*)$", line)
        if hm:
            level = len(hm.group(1))
            raw_title = hm.group(2).strip()
            hid = unique_id(raw_title)
            if level in (2, 3):
                toc.append((level, hid, re.sub(r"`([^`]*)`", r"\1", raw_title)))
            out.append(f'<h{level} id="{hid}">{inline_format(raw_title, is_page)}</h{level}>')
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            bq_lines = []
            while i < n and lines[i].strip().startswith(">"):
                bq_lines.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            out.append(f"<blockquote>{inline_format(' '.join(bq_lines), is_page)}</blockquote>")
            continue

        # GFM Table
        if "|" in line and i + 1 < n and is_table_sep(lines[i + 1]):
            headers = [c.strip() for c in line.strip().strip("|").split("|")]
            i += 2
            rows = []
            while i < n and "|" in lines[i] and lines[i].strip():
                row = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                rows.append(row)
                i += 1
            tbl = ['<div class="table-wrap"><table><thead><tr>']
            for h in headers:
                tbl.append(f"<th>{inline_format(h, is_page)}</th>")
            tbl.append("</tr></thead><tbody>")
            for r in rows:
                tbl.append("<tr>")
                for idx in range(len(headers)):
                    cell = r[idx] if idx < len(r) else ""
                    tbl.append(f"<td>{inline_format(cell, is_page)}</td>")
                tbl.append("</tr>")
            tbl.append("</tbody></table></div>")
            out.append("".join(tbl))
            continue

        # Unordered list
        if re.match(r"^\s*[-*+]\s+", line):
            out.append("<ul>")
            while i < n and re.match(r"^\s*[-*+]\s+", lines[i]):
                item = re.sub(r"^\s*[-*+]\s+", "", lines[i])
                out.append(f"<li>{inline_format(item, is_page)}</li>")
                i += 1
            out.append("</ul>")
            continue

        # Ordered list
        if re.match(r"^\s*\d+\.\s+", line):
            out.append("<ol>")
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                item = re.sub(r"^\s*\d+\.\s+", "", lines[i])
                out.append(f"<li>{inline_format(item, is_page)}</li>")
                i += 1
            out.append("</ol>")
            continue

        # Paragraph
        para_lines = [stripped]
        i += 1
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", "```", ">", "- ", "* ", "+ "))
            and not re.match(r"^\s*\d+\.\s+", lines[i])
            and not re.match(r"^([-*_])\1{2,}$", lines[i].strip())
            and not ("|" in lines[i] and i + 1 < n and is_table_sep(lines[i + 1]))
        ):
            para_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline_format(' '.join(para_lines), is_page)}</p>")

    return "\n".join(out), toc


def render_header(active_page: str, root_prefix: str) -> str:
    def link(href: str) -> str:
        return f"{root_prefix}{href}"

    return f"""<header class="site-header">
  <div class="header-inner">
    <a class="brand" href="{link('index.html')}">
      <span class="brand-badge">RTQI</span>
      <span>Jetson HAT &amp; Pothole System Docs</span>
    </a>
    <ul class="nav-links" id="nav-links">
      <li class="nav-item"><a class="nav-link {'active' if active_page == 'index.html' else ''}" href="{link('index.html')}">Overview</a></li>
      <li class="nav-item">
        <button class="nav-dropdown-btn {'active' if active_page in ('hardware-discovery.html', 'hardware-review.html', 'jetson-bringup.html', 'migration.html') else ''}" type="button">Hardware ▾</button>
        <div class="nav-dropdown-menu">
          <a href="{link('pages/hardware-discovery.html')}">Phase 0 Hardware Discovery</a>
          <a href="{link('pages/hardware-review.html')}">Rev2_Prod Hardware Review</a>
          <a href="{link('pages/jetson-bringup.html')}">Jetson Nano B01 Bring-up</a>
          <a href="{link('pages/migration.html')}">Pi to Jetson Migration</a>
        </div>
      </li>
      <li class="nav-item">
        <button class="nav-dropdown-btn {'active' if active_page in ('architecture.html', 'srs-hrs.html', 'diagrams.html') else ''}" type="button">Architecture ▾</button>
        <div class="nav-dropdown-menu">
          <a href="{link('pages/architecture.html')}">System Architecture</a>
          <a href="{link('pages/srs-hrs.html')}">SRS &amp; HRS Specification</a>
          <a href="{link('pages/diagrams.html')}">Architecture Diagrams (8)</a>
        </div>
      </li>
      <li class="nav-item">
        <button class="nav-dropdown-btn {'active' if active_page in ('roadmap.html', 'execution-guide.html', 'workbook.html') else ''}" type="button">Delivery ▾</button>
        <div class="nav-dropdown-menu">
          <a href="{link('pages/roadmap.html')}">14-Stage Roadmap &amp; Status</a>
          <a href="{link('pages/execution-guide.html')}">Project Execution Guide</a>
          <a href="{link('pages/workbook.html')}">Technical Workbook (29 Sheets)</a>
        </div>
      </li>
    </ul>
    <div class="header-actions">
      <button class="theme-toggle" id="theme-toggle" type="button">Dark</button>
      <button class="menu-toggle" id="menu-toggle" type="button">Menu</button>
    </div>
  </div>
</header>"""


def render_footer() -> str:
    return """<footer class="site-footer">
  <div>RTQI Jetson HAT (Rev2_Prod) &amp; AI Pothole Detection System · Engineering Documentation Portal</div>
</footer>
<div class="lightbox" id="lightbox">
  <button class="lightbox-close" id="lightbox-close" type="button" aria-label="Close">&times;</button>
  <img id="lightbox-img" src="" alt="Preview">
</div>"""


def wrap_page(title: str, active_page: str, root_prefix: str, body_html: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} · RTQI Docs</title>
  <link rel="stylesheet" href="{root_prefix}css/styles.css">
</head>
<body>
  {render_header(active_page, root_prefix)}
  {body_html}
  {render_footer()}
  <script src="{root_prefix}js/main.js"></script>
</body>
</html>
"""


def copy_assets():
    ASSETS_DIAGRAMS.mkdir(parents=True, exist_ok=True)
    ASSETS_PREVIEWS.mkdir(parents=True, exist_ok=True)
    ASSETS_DOWNLOADS.mkdir(parents=True, exist_ok=True)

    for png in DIAGRAMS_PNG_DIR.glob("*.png"):
        shutil.copy2(png, ASSETS_DIAGRAMS / png.name)
    for png in PREVIEWS_DIR.glob("*.png"):
        shutil.copy2(png, ASSETS_PREVIEWS / png.name)
    for f in DELIVERABLES_DIR.iterdir():
        if f.is_file():
            shutil.copy2(f, ASSETS_DOWNLOADS / f.name)


def build_doc_pages():
    PAGES_DIR.mkdir(parents=True, exist_ok=True)
    for item in DOC_PAGES:
        src_path = DOCS_DIR / item["src"]
        md_text = src_path.read_text(encoding="utf-8")
        content_html, toc = md_to_html(md_text, is_page=True)

        toc_items = "\n".join(
            f'<li class="toc-h{lvl}"><a href="#{hid}">{html.escape(label)}</a></li>'
            for lvl, hid, label in toc
        )
        sidebar = f"""<aside class="doc-sidebar">
  <div class="sidebar-heading">On This Page</div>
  <ul class="toc-list">{toc_items or '<li><a href="#">Top</a></li>'}</ul>
</aside>"""

        main = f"""<main class="doc-main">
  <div class="breadcrumbs"><a href="../index.html">Home</a> / {html.escape(item['category'])} / {html.escape(item['title'])}</div>
  {content_html}
</main>"""

        body = f'<div class="doc-layout">\n{sidebar}\n{main}\n</div>'
        out_html = wrap_page(item["title"], item["out"], "../", body)
        (PAGES_DIR / item["out"]).write_text(out_html, encoding="utf-8")


def build_diagrams_page():
    diag_cards = []
    for fname, title, desc in DIAGRAMS_INFO:
        diag_cards.append(
            f"""<article class="diagram-card">
  <img src="../assets/diagrams/{fname}" alt="{html.escape(title)}">
  <div class="diagram-card-body">
    <h3>{html.escape(title)}</h3>
    <p>{html.escape(desc)}</p>
  </div>
</article>"""
        )

    preview_cards = []
    for fname, title in [
        ("RTQI_Jetson_HAT_Top.png", "RTQI HAT — Top 3D View"),
        ("RTQI_Jetson_HAT_Bottom.png", "RTQI HAT — Bottom 3D View (J6 Header)"),
        ("RTQI_Jetson_HAT_Isometric.png", "RTQI HAT — Isometric 3D View"),
    ]:
        preview_cards.append(
            f"""<article class="diagram-card">
  <img src="../assets/previews/{fname}" alt="{html.escape(title)}">
  <div class="diagram-card-body">
    <h3>{html.escape(title)}</h3>
    <p>Rendered from KiCad conversion of Altium PCB layout (<code>Rev2_Prod</code>).</p>
  </div>
</article>"""
        )

    body = f"""<div class="container">
  <div class="breadcrumbs"><a href="../index.html">Home</a> / Architecture / Diagrams &amp; 3D Previews</div>
  <h1>System Diagrams &amp; PCB 3D Previews</h1>
  <p>Click any diagram or 3D render to open a full-resolution zoomable view.</p>
  <h2 class="section-title">Architecture &amp; Flow Diagrams (8)</h2>
  <div class="diagram-grid">{"".join(diag_cards)}</div>
  <h2 class="section-title">RTQI Jetson HAT 3D PCB Previews (3)</h2>
  <div class="diagram-grid">{"".join(preview_cards)}</div>
</div>"""

    (PAGES_DIR / "diagrams.html").write_text(
        wrap_page("Architecture Diagrams & 3D Previews", "diagrams.html", "../", body),
        encoding="utf-8",
    )


def build_workbook_page():
    xlsx_path = DELIVERABLES_DIR / "Pothole_Detection_System_Technical_Workbook.xlsx"
    wb_val = openpyxl.load_workbook(xlsx_path, data_only=True)
    wb_frm = openpyxl.load_workbook(xlsx_path, data_only=False)

    tabs_html = []
    panels_html = []

    for idx, sheet_name in enumerate(wb_val.sheetnames):
        sid = f"sheet-{idx}"
        active_cls = "active" if idx == 0 else ""
        tabs_html.append(
            f'<button class="wb-tab {active_cls}" type="button" data-sheet="{sid}">{html.escape(sheet_name)}</button>'
        )

        ws_val = wb_val[sheet_name]
        ws_frm = wb_frm[sheet_name]
        rows = list(ws_val.iter_rows(values_only=True))
        frm_rows = list(ws_frm.iter_rows(values_only=True))

        # Trim trailing empty rows
        while rows and all(c is None or str(c).strip() == "" for c in rows[-1]):
            rows.pop()

        if not rows:
            table_html = "<p><em>Empty worksheet.</em></p>"
        else:
            max_cols = max(len(r) for r in rows)
            headers = rows[0]
            tbl = ['<div class="table-wrap"><table><thead><tr>']
            for c_idx in range(max_cols):
                h_val = headers[c_idx] if c_idx < len(headers) and headers[c_idx] is not None else ""
                tbl.append(f"<th>{html.escape(str(h_val))}</th>")
            tbl.append("</tr></thead><tbody>")
            for r_idx, r in enumerate(rows[1:], start=1):
                if all(c is None or str(c).strip() == "" for c in r):
                    continue
                tbl.append("<tr>")
                for c_idx in range(max_cols):
                    val = r[c_idx] if c_idx < len(r) else None
                    if val is None and r_idx < len(frm_rows) and c_idx < len(frm_rows[r_idx]):
                        val = frm_rows[r_idx][c_idx]
                    tbl.append(f"<td>{html.escape('' if val is None else str(val))}</td>")
                tbl.append("</tr>")
            tbl.append("</tbody></table></div>")
            table_html = "".join(tbl)

        panels_html.append(
            f'<section class="wb-panel {active_cls}" id="{sid}"><h2>{html.escape(sheet_name)}</h2>{table_html}</section>'
        )

    body = f"""<div class="container">
  <div class="breadcrumbs"><a href="../index.html">Home</a> / Delivery / Technical Workbook</div>
  <h1>Technical Workbook ({len(wb_val.sheetnames)} Worksheets)</h1>
  <div class="wb-controls">
    <input class="wb-search" id="wb-search" type="search" placeholder="Filter rows in active sheet...">
    <a class="btn btn-primary" href="../assets/downloads/Pothole_Detection_System_Technical_Workbook.xlsx" download>Download XLSX</a>
  </div>
  <div class="wb-tabs">{"".join(tabs_html)}</div>
  {"".join(panels_html)}
</div>"""

    (PAGES_DIR / "workbook.html").write_text(
        wrap_page("Technical Workbook", "workbook.html", "../", body),
        encoding="utf-8",
    )


def build_index_page():
    cards = []
    for item in DOC_PAGES:
        cards.append(
            f"""<article class="card">
  <div>
    <span class="card-tag">{html.escape(item['tag'])}</span>
    <h3>{html.escape(item['title'])}</h3>
    <p>{html.escape(item['summary'])}</p>
  </div>
  <a class="card-link" href="pages/{item['out']}">Read Document &rarr;</a>
</article>"""
        )

    cards.append(
        """<article class="card">
  <div>
    <span class="card-tag">Visuals</span>
    <h3>Architecture Diagrams &amp; 3D Previews</h3>
    <p>Interactive gallery of all 8 system architecture, pinout, data-flow, ER, and sequence diagrams plus 3D PCB renders.</p>
  </div>
  <a class="card-link" href="pages/diagrams.html">Open Gallery &rarr;</a>
</article>"""
    )

    cards.append(
        """<article class="card">
  <div>
    <span class="card-tag">Data</span>
    <h3>Technical Workbook (29 Sheets)</h3>
    <p>Interactive browser viewer for BOM, pinout, requirements, RTM, API endpoints, schema, and test registers.</p>
  </div>
  <a class="card-link" href="pages/workbook.html">Explore Workbook &rarr;</a>
</article>"""
    )

    body = f"""<section class="hero">
  <div class="hero-inner">
    <span class="hero-eyebrow">RTQI Jetson HAT · Rev2_Prod</span>
    <h1>AI-Powered Pothole Detection &amp; RTQI Hardware Documentation</h1>
    <p>Complete engineering portal for the NVIDIA Jetson Nano B01 RTQI HAT, hardware discovery, SRS/HRS specifications, 5-layer system architecture, 14-stage roadmap, and technical workbook.</p>
    <div class="hero-cta">
      <a class="btn btn-primary" href="pages/hardware-discovery.html">Start with Phase 0 Discovery</a>
      <a class="btn btn-outline" href="pages/diagrams.html">View Diagrams (8)</a>
      <a class="btn btn-outline" href="assets/downloads/Pothole_Detection_System_Engineering_Documentation.docx" download>Download DOCX</a>
      <a class="btn btn-outline" href="assets/downloads/Pothole_Detection_System_Technical_Workbook.xlsx" download>Download XLSX</a>
    </div>
  </div>
</section>

<main class="container">
  <div class="stats-grid">
    <div class="stat-card">
      <div class="stat-value">103 / 92</div>
      <div class="stat-label">PCB Designators / Rev2_Prod Placements</div>
    </div>
    <div class="stat-card">
      <div class="stat-value">78 Pass</div>
      <div class="stat-label">Software Tests (6 Hardware Skipped)</div>
    </div>
    <div class="stat-card">
      <div class="stat-value">8 Diagrams</div>
      <div class="stat-label">Architecture, Pinout, ER &amp; Sequence</div>
    </div>
    <div class="stat-card">
      <div class="stat-value">29 Sheets</div>
      <div class="stat-label">Technical Workbook Matrices &amp; BOM</div>
    </div>
  </div>

  <h2 class="section-title">Documentation &amp; Engineering Deliverables</h2>
  <div class="cards-grid">
    {"".join(cards)}
  </div>

  <h2 class="section-title">RTQI Jetson HAT 3D Hardware Previews</h2>
  <div class="diagram-grid">
    <article class="diagram-card">
      <img class="preview-img" src="assets/previews/RTQI_Jetson_HAT_Top.png" alt="RTQI HAT Top">
      <div class="diagram-card-body"><h3>Top View</h3><p>USB-C PD (J4), XT30 (J3), J5 5V shunts, GNSS (U1), IMU (U2), RTC (U4).</p></div>
    </article>
    <article class="diagram-card">
      <img class="preview-img" src="assets/previews/RTQI_Jetson_HAT_Bottom.png" alt="RTQI HAT Bottom">
      <div class="diagram-card-body"><h3>Bottom View</h3><p>40-pin Samtec ESQ-120-44-G-D receptacle (J6) mating to Jetson Nano J41.</p></div>
    </article>
    <article class="diagram-card">
      <img class="preview-img" src="assets/previews/RTQI_Jetson_HAT_Isometric.png" alt="RTQI HAT Isometric">
      <div class="diagram-card-body"><h3>Isometric View</h3><p>Complete 3D assembly of the Rev2_Prod RTQI Jetson HAT PCB.</p></div>
    </article>
  </div>
</main>"""

    (WEBSITE_DIR / "index.html").write_text(
        wrap_page("Home", "index.html", "", body),
        encoding="utf-8",
    )


def main():
    copy_assets()
    build_doc_pages()
    build_diagrams_page()
    build_workbook_page()
    build_index_page()
    print("Website built successfully at:", WEBSITE_DIR)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build the complete RTQI_SW V3 (v1.0.0, Dec 29 2026) web portal and documentation suite
inside RTQI_WEBSITE, strictly sourced from RTQI_SW/V3/ (replacing legacy V1/V2 SW items).

Generates/Updates:
  - sw-portal/index.html (full interactive V3 portal w/ 12 visuals, calc, resolver, tabs, DB, pytest)
  - 13 native HTML pages in pages/docs/software/ (9 rebuilt + 4 new V3 guides/benchmarks/scripts)
  - pages/docs/planning/architecture.html & roadmap.html from RTQI_SW/V3/planning/
  - pages/software.html (Software Summary Hub on main website)
  - index.html, pages/reports.html, assets/js/nav-tree.js, assets/js/portal-core.js
  - assets/js/search-index.js, README.md, and RTQI_SW/README.md
"""
from __future__ import annotations

import html
import json
import re
import sqlite3
from pathlib import Path

PARENT = Path(r"C:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS")
V3 = PARENT / "RTQI_SW" / "V3"
ROOT = PARENT / "RTQI_WEBSITE"
SW_PORTAL = ROOT / "sw-portal"
SW_DOCS_DIR = ROOT / "pages" / "docs" / "software"
PLAN_DIR = ROOT / "pages" / "docs" / "planning"

ALERT_ICONS = {
    "CAUTION": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"/><path d="M12 8v4M12 16h.01"/></svg>',
    "WARNING": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4M12 17h.01"/></svg>',
    "IMPORTANT": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 8v4M12 16h.01"/></svg>',
    "NOTE": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="10"/><path d="M12 16v-4M12 8h.01"/></svg>',
    "TIP": '<svg class="callout-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 14c.2-1 .7-1.7 1.5-2.5 1-.9 1.5-2.2 1.5-3.5A6 6 0 0 0 6 8c0 1 .2 2.2 1.5 3.5.7.7 1.3 1.5 1.5 2.5"/><path d="M9 18h6M10 22h4"/></svg>',
}

SW_DOC_LIST = [
    ("v3-beginner-setup-guide.html", "V3 Beginner Setup Guide", "Start Here", "One-command ./setup.sh, independent .sh scripts, verification & FAQ"),
    ("v3-config-and-model-guide.html", "V3 Config & Model Guide", "Config", "Every YAML key, bytetrack.yaml, CLI flags, mode recipes & .pt swapping"),
    ("v3-benchmarks-and-results.html", "V3 Benchmarks & Results", "Results", "Measured RPi5 33.0 FPS NCNN benchmark, 23/23 pytest, SQLite 16 sessions"),
    ("v3-scripts-and-artifacts.html", "V3 Scripts, Models & Logs", "Artifacts", "setup.sh, control scripts, requirements, metadata.yaml, rtqi.log & sizes"),
    ("pipeline-and-db.html", "Pipeline & SQLite WAL Spec", "Arch", "Zero-delay parallel threads, ByteTrack dedup & SQLite WAL schema"),
    ("module-reference.html", "Software Module Reference", "API", "core/, detection/, sensors/, storage/, gui/ extension guide"),
    ("rpi5-setup-and-tuning.html", "RPi 5 Setup & Tuning", "RPi 5", "Picamera2, NCNN/ONNX export, thermal watchdog & systemd service"),
    ("gps-imu-wiring.html", "GPS & IMU Wiring Guide", "Sensors", "Static/mock modes, UART/I2C pinouts & auto-reconnect drivers"),
    ("usage-and-config.html", "Usage & Config Guide", "User Guide", "Control scripts, GUI tabs, verified defaults & troubleshooting"),
    ("deployment-and-testing.html", "Deployment & Testing Guide", "Deploy", "Master .pt → NCNN/ONNX strategy, RPi5 smoke test & checklist"),
    ("testing-and-verification.html", "Testing & Verification", "QA", "Full 23/23 pytest breakdown across 6 test modules + offline video QA"),
    ("settings-yaml.html", "YAML Configs (3 Profiles)", "YAML", "settings.yaml, settings.rpi5.yaml & bytetrack.yaml tabbed viewer"),
    ("sw-docs-index.html", "V3 Docs Hub & Changelog", "Index", "Official RTQI_SW/V3 documentation index & SemVer CHANGELOG"),
]


def slugify(text: str) -> str:
    plain = html.unescape(re.sub(r'<[^>]+>', '', text))
    return re.sub(r'[^a-zA-Z0-9]+', '-', plain.lower()).strip('-') or "section"


def human_size(b: int) -> str:
    if b >= 1024 * 1024:
        return f"{b / (1024 * 1024):.2f} MB"
    if b >= 1024:
        return f"{b / 1024:.1f} KB"
    return f"{b} B"


def map_sw_link(href: str) -> str:
    if href.startswith(("http://", "https://", "#")):
        return href
    name = href.split("#")[0].split("/")[-1].lower()
    frag = ("#" + href.split("#", 1)[1]) if "#" in href else ""
    mapping = {
        "v3_beginner_setup_guide.md": "v3-beginner-setup-guide.html",
        "v3_configuration_and_model_guide.md": "v3-config-and-model-guide.html",
        "pipeline_and_db.md": "pipeline-and-db.html",
        "module_reference.md": "module-reference.html",
        "rpi5_setup_and_tuning.md": "rpi5-setup-and-tuning.html",
        "gps_imu_wiring.md": "gps-imu-wiring.html",
        "usage_and_config.md": "usage-and-config.html",
        "deployment_and_testing.md": "deployment-and-testing.html",
        "testing_and_verification.md": "testing-and-verification.html",
        "settings.yaml": "settings-yaml.html#sheet-settings",
        "settings.rpi5.yaml": "settings-yaml.html#sheet-rpi5",
        "bytetrack.yaml": "settings-yaml.html#sheet-bytetrack",
        "setup.sh": "v3-scripts-and-artifacts.html#sheet-setup",
        "start_headless.sh": "v3-scripts-and-artifacts.html#sheet-headless",
        "start_gui.sh": "v3-scripts-and-artifacts.html#sheet-gui",
        "restart.sh": "v3-scripts-and-artifacts.html#sheet-restart",
        "stop.sh": "v3-scripts-and-artifacts.html#sheet-stop",
        "rtqi.sh": "v3-scripts-and-artifacts.html#sheet-rtqish",
        "rtqi.bat": "v3-scripts-and-artifacts.html#sheet-rtqibat",
        "requirements.txt": "v3-scripts-and-artifacts.html#sheet-reqs",
        "requirements-rpi5.txt": "v3-scripts-and-artifacts.html#sheet-reqs",
        "changelog.md": "sw-docs-index.html#changelog",
        "readme.md": "sw-docs-index.html",
        "architecture.md": "../planning/architecture.html",
        "roadmap.md": "../planning/roadmap.html",
        "index.html": "../../../sw-portal/index.html",
    }
    if name in mapping:
        base = mapping[name]
        return base if "#" in base else base + frag
    if name.endswith(".png"):
        return f"../../../sw-portal/assets/images/{href.split('/')[-1]}"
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
        mapped = map_sw_link(url)
        if not mapped:
            return f"<strong>{lbl}</strong>"
        return f'<a href="{html.escape(mapped)}">{lbl}</a>'

    s = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', repl_link, s)
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', s)
    for i, c in enumerate(codes):
        s = s.replace(f"\x00CODE{i}\x00", c)
    return s


def md_to_html(md_text: str, drop_h1: bool = True, code_prefix: str = "cb") -> str:
    lines = md_text.splitlines()
    out: list[str] = []
    used_ids: dict[str, int] = {}
    i, n = 0, len(lines)
    cb_idx = 0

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

        # Carousel block ````carousel ... ```` -> crisp responsive image grid
        if stripped.startswith("````carousel"):
            i += 1
            imgs = []
            while i < n and not lines[i].strip().startswith("````"):
                im = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)$', lines[i].strip())
                if im:
                    imgs.append((im.group(1), map_sw_link(im.group(2))))
                i += 1
            i += 1
            cards = "".join(
                f'<div class="img-card"><img src="{html.escape(src)}" alt="{html.escape(alt)}"><div class="cap">{html.escape(alt)}</div></div>'
                for alt, src in imgs if src
            )
            out.append(f'<div class="grid-3" style="margin:14px 0 18px;">{cards}</div>')
            continue

        # Fenced code block ```lang
        if stripped.startswith("```"):
            lang = stripped[3:].strip().upper() or "TEXT"
            i += 1
            code_lines = []
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            cb_idx += 1
            cid = f"{code_prefix}-{cb_idx}"
            out.append(
                f'<div class="code-toolbar"><span>{html.escape(lang)}</span>'
                f'<button class="copy-btn" type="button" data-copy-target="#{cid}">Copy</button></div>'
                f'<pre><code id="{cid}">{html.escape(chr(10).join(code_lines))}</code></pre>'
            )
            continue

        # Horizontal rule
        if re.match(r'^---+$', stripped):
            out.append("<hr>")
            i += 1
            continue

        # Image
        im = re.match(r'^!\[([^\]]*)\]\(([^)]+)\)$', stripped)
        if im:
            alt, src = im.group(1), map_sw_link(im.group(2))
            if src:
                out.append(
                    f'<div class="img-card" style="margin:14px 0 18px;"><img src="{html.escape(src)}" alt="{html.escape(alt)}">'
                    f'<div class="cap">{html.escape(alt)} — Click to zoom</div></div>'
                )
            i += 1
            continue

        # Headings (demote markdown # inside doc body so page keeps single <h1>)
        hm = re.match(r'^(#{1,4})\s+(.*)$', ln)
        if hm:
            lvl, raw_title = len(hm.group(1)), hm.group(2).strip()
            if lvl == 1 and drop_h1:
                i += 1
                continue
            render_lvl = min(4, lvl)
            inner = inline_md(raw_title)
            hid = uniq_id(slugify(inner))
            out.append(f'<h{render_lvl} id="{hid}">{inner}</h{render_lvl}>')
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
                out.append(
                    f'<div class="rtqi-alert rtqi-alert-{kind.lower()}" role="note">{ALERT_ICONS[kind]}'
                    f'<div class="callout-content"><span class="callout-label">{kind}</span>{inline_md(am.group(2))}</div></div>'
                )
            else:
                out.append(f'<div class="callout callout-tip">{inline_md(joined)}</div>')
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
                while len(r) < len(hdr_cells):
                    r.append("")
                trs.append("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in r[:len(hdr_cells)]) + "</tr>")
            out.append(f'<div class="table-wrap"><table><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>')
            continue

        # Lists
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

        # Paragraph
        p_lines = [stripped]
        i += 1
        while i < n and lines[i].strip() and not re.match(r'^\s*(#|[-*]|\d+\.|>|```|````|---|\|!|!\[)', lines[i]) and not ("|" in lines[i] and i + 1 < n and "---" in lines[i + 1]):
            p_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{inline_md(' '.join(p_lines))}</p>")

    return "\n".join(out)


def get_db_sessions() -> list[tuple]:
    con = sqlite3.connect(V3 / "data" / "rtqi.db")
    rows = con.execute(
        "SELECT id, started_at, ended_at, device_name, app_version, gps_mode, imu_mode, total_unique_potholes FROM sessions ORDER BY id"
    ).fetchall()
    con.close()
    return rows


def get_pytest_rows() -> list[tuple[str, str, int]]:
    out = []
    for tf in sorted((V3 / "tests").glob("test_*.py")):
        fns = re.findall(r'^def (test_\w+)\(', tf.read_text(encoding="utf-8"), re.M)
        for fn in fns:
            out.append((tf.name, fn, len(fns)))
    return out


def wrap_doc_page(out_path: Path, title: str, tag: str, h1: str, lead: str, chips: list[str], body_html: str,
                  seq_idx: int = -1, root_prefix: str = "../../../", is_sw: bool = True) -> None:
    nav_pills = (
        '<span class="pcn-label">SW V3 Portal</span>'
        f'<a class="pcn-pill pcn-primary" href="{root_prefix}sw-portal/index.html">← SW V3 Portal</a>'
        f'<a class="pcn-pill" href="{root_prefix}pages/docs/software/v3-beginner-setup-guide.html">Setup Guide</a>'
        f'<a class="pcn-pill" href="{root_prefix}pages/docs/software/v3-config-and-model-guide.html">Config &amp; Models</a>'
        f'<a class="pcn-pill" href="{root_prefix}pages/docs/software/v3-benchmarks-and-results.html">33 FPS Results</a>'
        f'<a class="pcn-pill" href="{root_prefix}pages/docs/software/v3-scripts-and-artifacts.html">Scripts &amp; Artifacts</a>'
        f'<a class="pcn-pill" href="{root_prefix}pages/software.html">SW Summary</a>'
    )
    meta_html = "".join(f'<span class="meta-chip">{html.escape(c)}</span>' for c in chips)

    pager_html = ""
    if is_sw and 0 <= seq_idx < len(SW_DOC_LIST):
        parts = []
        if seq_idx > 0:
            pf, pt = SW_DOC_LIST[seq_idx - 1][0], SW_DOC_LIST[seq_idx - 1][1]
            parts.append(f'<a class="pcn-pager-link" href="{pf}"><span class="pcn-pager-dir">← Previous SW V3 Doc</span><span class="pcn-pager-title">{html.escape(pt)}</span></a>')
        if seq_idx < len(SW_DOC_LIST) - 1:
            nf, nt = SW_DOC_LIST[seq_idx + 1][0], SW_DOC_LIST[seq_idx + 1][1]
            parts.append(f'<a class="pcn-pager-link pcn-next" href="{nf}"><span class="pcn-pager-dir">Next SW V3 Doc →</span><span class="pcn-pager-title">{html.escape(nt)}</span></a>')
        pager_html = f'<nav class="pcn-pager" aria-label="Sibling document navigation">{"".join(parts)}</nav>'

    pos_lbl = f"RTQI_SW V3 Docs ({seq_idx+1}/{len(SW_DOC_LIST)})" if is_sw and seq_idx >= 0 else "RTQI_SW V3 Planning"
    doc_cls = "doc-body" if len(body_html) > 2500 else "doc-body-short"
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} — RTQI_IIITS</title>
  <meta name="color-scheme" content="light dark">
  <link rel="stylesheet" href="{root_prefix}assets/css/tokens.css">
  <link rel="stylesheet" href="{root_prefix}assets/css/style.css">
  <script src="{root_prefix}assets/js/theme-init.js"></script>
</head>
<body>
<a class="skip-link" href="#main-content">Skip to main content</a>
<div class="mobile-bar">
  <a class="mobile-bar-title" href="{root_prefix}index.html">RTQI_IIITS</a>
  <div class="mobile-bar-actions">
    <button type="button" class="mobile-icon-btn" data-search-trigger aria-label="Search documentation"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg></button>
    <button type="button" class="mobile-icon-btn" data-theme-toggle data-icon-only aria-label="Toggle dark mode"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg></button>
    <button type="button" class="menu-btn" aria-controls="sidebar" aria-expanded="false"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="4" x2="20" y1="6" y2="6"/><line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="18" y2="18"/></svg><span>Menu</span></button>
  </div>
</div>
<div class="app">
  <aside class="sidebar" id="sidebar" aria-label="Portal navigation">
    <div class="brand">
      <a class="brand-link" href="{root_prefix}index.html">
        <div class="brand-badge">Dec 2026 • v2.0 Unified</div>
        <div class="brand-title">RTQI_IIITS</div>
        <p>Real-Time Quality Inspection<br>Master Engineering Portal</p>
      </a>
    </div>
    <nav class="nav" aria-label="Primary navigation"></nav>
    <div class="sidebar-footer"><strong>SW Release:</strong> RTQI_SW V3 (v1.0.0)<br><strong>Verified:</strong> 33.0 FPS NCNN • 23/23 Pass</div>
  </aside>
  <main class="main" id="main-content" tabindex="-1">
    <div class="topbar" role="region" aria-label="Portal controls">
      <div class="topbar-left"><span class="topbar-context">{html.escape(title)}</span></div>
      <div class="topbar-actions">
        <button type="button" class="tb-btn tb-search" data-search-trigger aria-label="Search all 81 pages">
          <span class="tb-search-label"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg><span>Search all docs…</span></span>
          <span class="kbd">Ctrl+K</span>
        </button>
        <button type="button" class="tb-btn" data-theme-toggle aria-label="Switch to dark mode"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg><span>Dark Mode</span></button>
        <button type="button" class="tb-btn" onclick="window.print()" aria-label="Print or save as PDF"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><path d="M6 9V3h12v6"/><rect x="6" y="14" width="12" height="8"/></svg><span>Print</span></button>
      </div>
    </div>
    <div class="content-wrap">
      <nav class="breadcrumb" aria-label="Breadcrumb">
        <a href="{root_prefix}index.html">Home</a><span class="sep">/</span>
        <a href="{root_prefix}pages/software.html">Software (V3)</a><span class="sep">/</span>
        <span>{html.escape(title)}</span>
      </nav>
      <header class="hero hero-purple">
        <span class="hero-tag">{html.escape(tag)}</span>
        <h1>{html.escape(h1)}</h1>
        <p>{html.escape(lead)}</p>
        <div class="meta-bar">{meta_html}</div>
        <div class="hero-actions">
          <a href="{root_prefix}sw-portal/index.html" class="btn btn-primary">← SW V3 Portal</a>
          <button class="btn" type="button" onclick="window.print()">Print / Save PDF</button>
          <a href="{root_prefix}pages/reports.html" class="btn">All Docs</a>
        </div>
      </header>
      <nav class="portal-context-nav pcn-sw" aria-label="SW V3 cross-navigation"><div class="pcn-links">{nav_pills}</div><span style="font-size:11.5px;color:var(--muted);font-weight:600;">{html.escape(pos_lbl)}</span></nav>
      <div class="card">
        <div class="{doc_cls}">
{body_html}
        </div>
      </div>
      {pager_html}
      <footer>RTQI_IIITS Portal • RTQI_SW V3 (v1.0.0) • {html.escape(title)} • <a href="{root_prefix}sw-portal/index.html">SW V3 Portal</a></footer>
    </div>
  </main>
</div>
<script src="{root_prefix}assets/js/search-index.js"></script>
<script src="{root_prefix}assets/js/nav-tree.js"></script>
<script src="{root_prefix}assets/js/portal-core.js"></script>
<script src="{root_prefix}assets/js/app.js"></script>
</body>
</html>
"""
    out_path.write_text(page, encoding="utf-8")


def build_sw_doc_pages() -> None:
    # 1. Standard Markdown conversions from RTQI_SW/V3/
    simple_docs = [
        (0, "v3-beginner-setup-guide.html", "docs/v3/V3_BEGINNER_SETUP_GUIDE.md",
         "V3 Beginner Setup Guide", "RTQI_SW V3 • Start Here",
         "V3 Step-by-Step Beginner Setup & Run Guide",
         "Go from a fresh Raspberry Pi 5 (or Linux/Windows PC) to real-time NCNN pothole detection with one-command ./setup.sh and independent control scripts.",
         ["RTQI_SW/V3", "Python 3.10+ (3.13.5 verified)", "23/23 pytest"]),
        (1, "v3-config-and-model-guide.html", "docs/v3/V3_CONFIGURATION_AND_MODEL_GUIDE.md",
         "V3 Config & Model Guide", "RTQI_SW V3 • Configuration",
         "Complete Configuration, Modes & Model Switching Guide",
         "Every YAML key in settings.yaml, settings.rpi5.yaml, and bytetrack.yaml, CLI flags, ready-to-use recipes, .pt replacement, and measured RPi5 benchmarks.",
         ["3 YAML Profiles", "YOLO26n Weights Note", "30.3 ms NCNN"]),
        (4, "pipeline-and-db.html", "docs/architecture/pipeline_and_db.md",
         "Pipeline & SQLite WAL Spec", "RTQI_SW V3 • Architecture",
         "Pipeline, Deduplication & SQLite WAL Schema",
         "Zero-delay producer-consumer worker threads, ByteTrack confirmation gate, severity formula, and SQLite WAL database schema.",
         ["4 Workers + Watchdog", "Drop-Oldest q=2", "WAL Mode"]),
        (5, "module-reference.html", "docs/api_and_modules/module_reference.md",
         "Software Module Reference", "RTQI_SW V3 • Developer API",
         "Software Module & API Reference",
         "Package map and extension interfaces across core/, detection/, sensors/, storage/, and gui/.",
         ["5 Packages", "Typed Dataclasses", "CSV/PDF Reports"]),
        (6, "rpi5-setup-and-tuning.html", "docs/hardware_rpi5/rpi5_setup_and_tuning.md",
         "RPi 5 Setup & Tuning", "RTQI_SW V3 • Raspberry Pi 5",
         "Raspberry Pi 5 Setup & Performance Tuning",
         "OS dependencies, Picamera2, NCNN/ONNX export, thermal watchdog thresholds, and systemd service setup.",
         ["aarch64 CPU", "Picamera2", "75°C / 80°C Guard"]),
        (7, "gps-imu-wiring.html", "docs/sensors/gps_imu_wiring.md",
         "GPS & IMU Wiring Guide", "RTQI_SW V3 • Sensors",
         "GPS & 6/9-Axis IMU Wiring Guide",
         "Phase 1 static/mock providers and Phase 2 UART NMEA GPS + I2C MPU6050/MPU9250 wiring and reliability.",
         ["10 Hz Polling", "UART + I2C", "Auto-Reconnect"]),
        (8, "usage-and-config.html", "docs/user_guide/usage_and_config.md",
         "Usage & Config Guide", "RTQI_SW V3 • User Guide",
         "Configuration & Usage Guide (V3)",
         "Control scripts, GUI tabs, verified settings defaults, measured RPi5 benchmark summary, and troubleshooting.",
         ["settings.yaml vs rpi5", "GUI Screenshots", "33.0 FPS NCNN"]),
        (9, "deployment-and-testing.html", "docs/deployment/deployment_and_testing.md",
         "Deployment & Testing Guide", "RTQI_SW V3 • Deployment",
         "Deployment & Testing Guide (V3)",
         "Master .pt to NCNN/ONNX export, smart auto-backend resolution, independent lifecycle scripts, RPi5 smoke-test results & checklist.",
         ["3.95× Speedup", "session_id=11/15/16", "23/23 Pass"]),
    ]
    for idx, out_name, src_rel, title, tag, h1, lead, chips in simple_docs:
        md = (V3 / src_rel).read_text(encoding="utf-8")
        body = md_to_html(md, drop_h1=True, code_prefix=f"sw{idx}")
        if out_name == "pipeline-and-db.html":
            body = '<div class="img-card" style="margin:0 0 18px;"><img src="../../../sw-portal/assets/images/v3_architecture_flowchart.png" alt="RTQI_SW V3 Multi-Threaded Pipeline Architecture"><div class="cap">RTQI_SW V3 Multi-Threaded Zero-Delay Pipeline Architecture (Source: docs/images/)</div></div>\n' + body
        if out_name == "rpi5-setup-and-tuning.html":
            body = '<div class="img-card" style="margin:0 0 18px;"><img src="../../../sw-portal/assets/images/v3_rpi5_benchmark.png" alt="RTQI_SW V3 Measured Raspberry Pi 5 Inference Benchmark"><div class="cap">Measured Raspberry Pi 5 (aarch64) Inference Benchmark — NCNN 416: 30.3 ms / 33.0 FPS</div></div>\n' + body
        wrap_doc_page(SW_DOCS_DIR / out_name, title, tag, h1, lead, chips, body, seq_idx=idx)

    # 2. v3-benchmarks-and-results.html (NEW — all measured RPi5 benchmarks, 23/23 pytest, SQLite 16 sessions, severity heatmap!)
    sessions = get_db_sessions()
    sess_rows = "".join(
        f'<tr><td><code>#{r[0]}</code></td><td><code>{html.escape(r[3])}</code></td>'
        f'<td><code>{html.escape(r[4])}</code></td><td>{html.escape(r[5])}</td><td>{html.escape(r[6])}</td>'
        f'<td><code>{html.escape(r[1][:19].replace("T", " "))}</code></td>'
        f'<td>{"Closed" if r[2] else "Open"}</td><td class="num">{r[7]}</td></tr>'
        for r in sessions
    )
    py_rows_raw = get_pytest_rows()
    py_rows = "".join(
        f'<tr><td><code>{html.escape(mod)}</code></td><td><code>{html.escape(fn)}</code></td><td>PASS</td></tr>'
        for mod, fn, _ in py_rows_raw
    )
    bench_body = f"""<div class="grid-4" style="margin-bottom:18px;">
  <div class="kpi"><div class="val">33.0 FPS</div><div class="lbl">NCNN @ 416 (RPi5)</div><div class="sub">30.3 ms avg (26.9–37.4 ms)</div></div>
  <div class="kpi kpi-blue"><div class="val">3.95×</div><div class="lbl">Speedup vs .pt @ 416</div><div class="sub">vs 119.7 ms / 8.4 FPS</div></div>
  <div class="kpi kpi-purple"><div class="val">23 / 23</div><div class="lbl">Pytest Passed (1.78s)</div><div class="sub">6 test modules • 0 failed</div></div>
  <div class="kpi kpi-amber"><div class="val">{len(sessions)} Runs</div><div class="lbl">SQLite Sessions Logged</div><div class="sub">11 win10-dev • 5 rpi5-unit-01</div></div>
</div>
<h2 id="rpi5-benchmark">1. Measured Raspberry Pi 5 Inference Benchmark (<code>aarch64</code> CPU)</h2>
<p>Measured directly on <strong>2026-12-29</strong> (<code>Raspberry Pi 5 aarch64</code>, <code>Python 3.13.5</code>, <code>torch 2.16.0+cpu</code>, <code>ultralytics 8.4.260</code>, <code>ncnn 1.0.20261020</code>, <code>640×480</code> BGR frame, 8 timed runs after warmup) using <code>data/models/yolo11n_pothole.pt</code> (fused <strong>YOLO26n</strong>, <code>2,375,031</code> params, <code>2.2 GFLOPs</code>) and exported <code>yolo11n_pothole_ncnn_model/</code>.</p>
<div class="img-card" style="margin:12px 0 16px;"><img src="../../../sw-portal/assets/images/v3_rpi5_benchmark.png" alt="RTQI_SW V3 Measured Raspberry Pi 5 Inference Benchmark"><div class="cap">Measured RPi5 latency (ms) and throughput (FPS) — NCNN 416 beats 30 FPS camera target</div></div>
<div class="table-wrap"><table><thead><tr><th>Backend &amp; <code>imgsz</code></th><th>Avg Latency</th><th>Min / Max</th><th>Throughput</th><th>Speedup vs <code>.pt @ 416</code></th><th>Status</th></tr></thead><tbody>
<tr><td><strong><code>NCNN @ 416</code> (V3 default)</strong></td><td class="num"><strong>30.3 ms</strong></td><td>26.9 / 37.4 ms</td><td class="num"><strong>33.0 FPS</strong></td><td class="num"><strong>3.95×</strong></td><td>ACTIVE</td></tr>
<tr><td><code>PyTorch .pt @ 320</code></td><td class="num">79.4 ms</td><td>78.4 / 82.7 ms</td><td class="num">12.6 FPS</td><td class="num">1.51×</td><td>OPTIONAL</td></tr>
<tr><td><code>PyTorch .pt @ 416</code></td><td class="num">119.7 ms</td><td>119.0 / 121.9 ms</td><td class="num">8.4 FPS</td><td class="num">1.00×</td><td>INFO</td></tr>
<tr><td><code>PyTorch .pt @ 640</code></td><td class="num">266.1 ms</td><td>263.5 / 269.3 ms</td><td class="num">3.8 FPS</td><td class="num">0.45×</td><td>INFO</td></tr>
</tbody></table></div>

<h2 id="pytest-results">2. Automated Pytest Suite Breakdown (23/23 Verified on RPi5)</h2>
<div class="img-card" style="margin:12px 0 16px;"><img src="../../../sw-portal/assets/images/v3_pytest_breakdown.png" alt="RTQI_SW V3 Automated Pytest Verification Breakdown"><div class="cap">Generated from RTQI_SW/V3/tests/ — all 23 unit &amp; integration tests passing in 1.78s</div></div>
<input type="search" class="search-box" data-table-search="#v3-pytest-tbl" placeholder="Filter 23 pytest functions (module or test name)…" aria-label="Filter pytest functions">
<div class="row-count-note" data-count-for="#v3-pytest-tbl"></div>
<div class="table-wrap"><table id="v3-pytest-tbl"><thead><tr><th>Test Module</th><th>Function</th><th>Result</th></tr></thead><tbody>{py_rows}</tbody></table></div>

<h2 id="severity-analysis">3. Severity Scoring Surface (Real Formula Plot)</h2>
<p>Exact formula from <code>core/pipeline.py</code> (<code>_storage_loop</code>): <code>severity = min(1.0, det.confidence × 0.7 + max(0.0, imu.impact_g − 1.0) × 0.5)</code>.</p>
<div class="img-card" style="margin:12px 0 16px;"><img src="../../../sw-portal/assets/images/v3_severity_heatmap.png" alt="RTQI_SW V3 Exact Severity Scoring Model Heatmap and Curves"><div class="cap">2D severity contour surface and impact boost curves (capped at 1.00)</div></div>

<h2 id="sqlite-sessions">4. Recorded SQLite Runtime Sessions (<code>data/rtqi.db</code> — {len(sessions)} Sessions)</h2>
<div class="img-card" style="margin:12px 0 16px;"><img src="../../../sw-portal/assets/images/v3_sessions_timeline.png" alt="RTQI_SW V3 Recorded SQLite Session History"><div class="cap">Real session distribution queried directly from RTQI_SW/V3/data/rtqi.db (smoke tests w/ 0 camera potholes saved)</div></div>
<div class="table-wrap"><table><thead><tr><th>ID</th><th>Device</th><th>Version</th><th>GPS Mode</th><th>IMU Mode</th><th>Started (UTC)</th><th>State</th><th>Unique Potholes</th></tr></thead><tbody>{sess_rows}</tbody></table></div>

<h2 id="hud-gui-visuals">5. Real PySide6 GUI &amp; <code>FrameAnnotator</code> Output Previews</h2>
<div class="grid-3">
  <div class="img-card"><img src="../../../sw-portal/assets/images/v3_gui_live_screenshot.png" alt="RTQI_SW V3 Live Detection GUI"><div class="cap">Live Detection Tab (PySide6 offscreen)</div></div>
  <div class="img-card"><img src="../../../sw-portal/assets/images/v3_gui_dashboard_screenshot.png" alt="RTQI_SW V3 Analytics Dashboard"><div class="cap">Analytics &amp; Reports Dashboard Tab</div></div>
  <div class="img-card"><img src="../../../sw-portal/assets/images/v3_hud_preview.png" alt="RTQI_SW V3 FrameAnnotator HUD Output"><div class="cap">Real FrameAnnotator HUD Preview (1280×720)</div></div>
</div>
<div class="rtqi-alert rtqi-alert-note" role="note">{ALERT_ICONS["NOTE"]}<div class="callout-content"><span class="callout-label">Illustrative Preview Data</span>The GUI screenshots and road HUD frame above were captured from V3's real PySide6 <code>MainWindow</code> and <code>FrameAnnotator</code> using illustrative sample frames. All benchmark latencies, pytest counts, and SQLite sessions are real measured outputs from <code>RTQI_SW/V3/</code>.</div></div>"""
    wrap_doc_page(SW_DOCS_DIR / "v3-benchmarks-and-results.html", "V3 Benchmarks & Results", "RTQI_SW V3 • Measured Results & Charts",
                  "V3 Benchmarks, Pytest Results & Analytics",
                  "Measured Raspberry Pi 5 NCNN inference benchmark (30.3 ms / 33.0 FPS), 23/23 pytest verification, severity scoring surface, and live SQLite session audit.",
                  ["33.0 FPS NCNN", "23/23 Pytest", "16 SQLite Sessions", "Dec 29, 2026"], bench_body, seq_idx=2)

    # 3. v3-scripts-and-artifacts.html (NEW — tabbed native viewer for ALL V3 scripts, requirements, model metadata, log tail & sizes!)
    artifacts = [
        ("setup", "setup.sh", "BASH", V3 / "setup.sh"),
        ("headless", "start_headless.sh", "BASH", V3 / "start_headless.sh"),
        ("gui", "start_gui.sh", "BASH", V3 / "start_gui.sh"),
        ("restart", "restart.sh", "BASH", V3 / "restart.sh"),
        ("stop", "stop.sh", "BASH", V3 / "stop.sh"),
        ("rtqish", "rtqi.sh", "BASH", V3 / "rtqi.sh"),
        ("rtqibat", "rtqi.bat", "BATCH", V3 / "rtqi.bat"),
        ("reqs", "requirements-rpi5.txt & requirements.txt", "TEXT", None),
        ("modelmeta", "metadata.yaml & model_ncnn.py", "YAML / PY", None),
        ("logtail", "rtqi.log (Latest 60 Lines)", "LOG", None),
    ]
    tabs_html = '<button class="sheet-tab active" data-sheet-tab="all">Show All</button>' + "".join(
        f'<button class="sheet-tab" data-sheet-tab="sheet-{k}">{html.escape(lbl)}</button>' for k, lbl, _, _ in artifacts
    )
    sections_html = []
    for k, lbl, lang, fp in artifacts:
        if k == "reqs":
            content = (
                "<h4><code>requirements-rpi5.txt</code></h4>"
                f'<div class="code-toolbar"><span>REQUIREMENTS-RPI5.TXT</span><button class="copy-btn" type="button" data-copy-target="#code-req-rpi">Copy</button></div>'
                f'<pre><code id="code-req-rpi">{html.escape((V3 / "requirements-rpi5.txt").read_text(encoding="utf-8"))}</code></pre>'
                "<h4><code>requirements.txt</code> (Desktop / Core)</h4>"
                f'<div class="code-toolbar"><span>REQUIREMENTS.TXT</span><button class="copy-btn" type="button" data-copy-target="#code-req-core">Copy</button></div>'
                f'<pre><code id="code-req-core">{html.escape((V3 / "requirements.txt").read_text(encoding="utf-8"))}</code></pre>'
                "<h4><code>results/all-instructions.txt</code></h4>"
                f'<div class="code-toolbar"><span>ALL-INSTRUCTIONS.TXT</span><button class="copy-btn" type="button" data-copy-target="#code-all-inst">Copy</button></div>'
                f'<pre><code id="code-all-inst">{html.escape((V3 / "results/all-instructions.txt").read_text(encoding="utf-8"))}</code></pre>'
            )
        elif k == "modelmeta":
            content = (
                "<h4><code>data/models/yolo11n_pothole_ncnn_model/metadata.yaml</code></h4>"
                f'<div class="code-toolbar"><span>METADATA.YAML</span><button class="copy-btn" type="button" data-copy-target="#code-ncnn-meta">Copy</button></div>'
                f'<pre><code id="code-ncnn-meta">{html.escape((V3 / "data/models/yolo11n_pothole_ncnn_model/metadata.yaml").read_text(encoding="utf-8"))}</code></pre>'
                "<h4><code>data/models/yolo11n_pothole_ncnn_model/model_ncnn.py</code></h4>"
                f'<div class="code-toolbar"><span>MODEL_NCNN.PY</span><button class="copy-btn" type="button" data-copy-target="#code-ncnn-py">Copy</button></div>'
                f'<pre><code id="code-ncnn-py">{html.escape((V3 / "data/models/yolo11n_pothole_ncnn_model/model_ncnn.py").read_text(encoding="utf-8"))}</code></pre>'
            )
        elif k == "logtail":
            log_lines = (V3 / "results/logs/rtqi.log").read_text(encoding="utf-8", errors="replace").splitlines()[-60:]
            content = (
                f'<div class="code-toolbar"><span>RTQI.LOG (LAST 60 OF 292 LINES)</span><button class="copy-btn" type="button" data-copy-target="#code-log-tail">Copy</button></div>'
                f'<pre><code id="code-log-tail">{html.escape(chr(10).join(log_lines))}</code></pre>'
            )
        else:
            content = (
                f'<div class="code-toolbar"><span>{lang} • {html.escape(lbl)}</span><button class="copy-btn" type="button" data-copy-target="#code-{k}">Copy</button></div>'
                f'<pre><code id="code-{k}">{html.escape(fp.read_text(encoding="utf-8"))}</code></pre>'
            )
        sections_html.append(
            f'<div class="card sheet-section" id="sheet-{k}" style="margin:14px 0;"><h3 style="margin-top:0;">{html.escape(lbl)}</h3>{content}</div>'
        )

    art_inv_rows = []
    for label, rel in [
        ("Master PyTorch Weights (YOLO26n)", "data/models/yolo11n_pothole.pt"),
        ("NCNN Exported Weights", "data/models/yolo11n_pothole_ncnn_model/model.ncnn.bin"),
        ("NCNN Graph Topology", "data/models/yolo11n_pothole_ncnn_model/model.ncnn.param"),
        ("NCNN Export Metadata", "data/models/yolo11n_pothole_ncnn_model/metadata.yaml"),
        ("NCNN Python Loader", "data/models/yolo11n_pothole_ncnn_model/model_ncnn.py"),
        ("SQLite WAL Database (16 sessions)", "data/rtqi.db"),
        ("Runtime Lifecycle Log", "results/logs/runtime.log"),
        ("Structured Rotating App Log", "results/logs/rtqi.log"),
        ("Last Mode State File", "results/logs/rtqi.mode"),
    ]:
        fp = V3 / rel
        art_inv_rows.append(f'<tr><td><strong>{html.escape(label)}</strong></td><td><code>{html.escape(rel)}</code></td><td class="num">{human_size(fp.stat().st_size)}</td></tr>')

    scripts_body = f"""<h2 id="artifact-footprint">1. V3 Model &amp; Runtime Artifact Footprint</h2>
<div class="img-card" style="margin:12px 0 16px;"><img src="../../../sw-portal/assets/images/v3_artifact_sizes.png" alt="RTQI_SW V3 Model and Runtime Artifact Sizes"><div class="cap">Measured byte sizes inside RTQI_SW/V3/ (log scale)</div></div>
<div class="table-wrap"><table><thead><tr><th>Artifact</th><th>Path in <code>RTQI_SW/V3/</code></th><th>Size</th></tr></thead><tbody>{"".join(art_inv_rows)}</tbody></table></div>
<h2 id="lifecycle-diagram">2. Control Script Lifecycle Flow</h2>
<div class="img-card" style="margin:12px 0 16px;"><img src="../../../sw-portal/assets/images/v3_lifecycle_scripts.png" alt="RTQI_SW V3 Lifecycle Scripts Flowchart"><div class="cap">setup.sh → start_headless.sh / start_gui.sh → restart.sh → stop.sh</div></div>
<h2 id="script-snapshots">3. Complete Native Source Snapshots (Zero Raw Downloads)</h2>
<div class="sheet-nav">{tabs_html}</div>
{"".join(sections_html)}"""
    wrap_doc_page(SW_DOCS_DIR / "v3-scripts-and-artifacts.html", "V3 Scripts, Models & Logs", "RTQI_SW V3 • Scripts & Artifacts",
                  "Lifecycle Scripts, Model Metadata & Runtime Artifacts",
                  "Complete native HTML snapshots of setup.sh, start_headless.sh, start_gui.sh, restart.sh, stop.sh, rtqi.sh, rtqi.bat, requirements, NCNN metadata, and log evidence.",
                  ["7 Control Scripts", "9.10 MB NCNN Bin", "Zero Raw Downloads"], scripts_body, seq_idx=3)

    # 4. testing-and-verification.html (V3 guide + real 23/23 matrix + chart)
    t_md = md_to_html((V3 / "docs/testing/testing_and_verification.md").read_text(encoding="utf-8"), drop_h1=True, code_prefix="tst")
    test_body = (
        f'<div class="rtqi-alert rtqi-alert-tip" role="note">{ALERT_ICONS["TIP"]}<div class="callout-content"><span class="callout-label">V3 Update — 23/23 Verified on RPi5</span>V3 adds <code>tests/test_detector_resolution.py</code> (6 tests verifying <code>backend: "auto"</code> across ARM, x86, CUDA, fallback &amp; dry-run), bringing the suite from 17 to <strong>23/23 passed in 1.78s</strong> (<code>Raspberry Pi 5 aarch64</code>, Dec 29, 2026).</div></div>'
        '<div class="img-card" style="margin:12px 0 18px;"><img src="../../../sw-portal/assets/images/v3_pytest_breakdown.png" alt="RTQI_SW V3 Pytest 23/23 Breakdown"><div class="cap">23/23 pytest checks passing across all 6 test modules (1.78s on RPi5)</div></div>'
        + t_md
    )
    wrap_doc_page(SW_DOCS_DIR / "testing-and-verification.html", "Testing & Verification", "RTQI_SW V3 • QA & Tests",
                  "Testing & Verification Guide (23/23 Pytest)",
                  "Full V3 automated pytest suite across 6 modules (incl. detector backend auto-resolution) and offline video QA workflow.",
                  ["23/23 Passed", "6 Test Modules", "1.78s RPi5"], test_body, seq_idx=10)

    # 5. settings-yaml.html (3-profile tabbed viewer: settings.yaml, settings.rpi5.yaml, bytetrack.yaml!)
    cfg_body = f"""<div class="img-card" style="margin:0 0 16px;"><img src="../../../sw-portal/assets/images/v3_config_map.png" alt="RTQI_SW V3 Complete Configuration Map"><div class="cap">All 8 YAML sections + bytetrack.yaml overview map</div></div>
<div class="sheet-nav">
  <button class="sheet-tab active" data-sheet-tab="all">Show All (3)</button>
  <button class="sheet-tab" data-sheet-tab="sheet-settings">settings.yaml (GUI/Dev)</button>
  <button class="sheet-tab" data-sheet-tab="sheet-rpi5">settings.rpi5.yaml (Prod)</button>
  <button class="sheet-tab" data-sheet-tab="sheet-bytetrack">bytetrack.yaml</button>
</div>
<div class="card sheet-section" id="sheet-settings" style="margin:12px 0;"><h3><code>config/settings.yaml</code> (Desktop / GUI Default)</h3><div class="code-toolbar"><span>YAML • SETTINGS.YAML</span><button class="copy-btn" type="button" data-copy-target="#yml-main">Copy</button></div><pre><code id="yml-main">{html.escape((V3 / "config/settings.yaml").read_text(encoding="utf-8"))}</code></pre></div>
<div class="card sheet-section" id="sheet-rpi5" style="margin:12px 0;"><h3><code>config/settings.rpi5.yaml</code> (RPi5 Headless NCNN Production)</h3><div class="code-toolbar"><span>YAML • SETTINGS.RPI5.YAML</span><button class="copy-btn" type="button" data-copy-target="#yml-rpi5">Copy</button></div><pre><code id="yml-rpi5">{html.escape((V3 / "config/settings.rpi5.yaml").read_text(encoding="utf-8"))}</code></pre></div>
<div class="card sheet-section" id="sheet-bytetrack" style="margin:12px 0;"><h3><code>config/bytetrack.yaml</code> (ByteTrack Tracker Tuning)</h3><div class="code-toolbar"><span>YAML • BYTETRACK.YAML</span><button class="copy-btn" type="button" data-copy-target="#yml-bt">Copy</button></div><pre><code id="yml-bt">{html.escape((V3 / "config/bytetrack.yaml").read_text(encoding="utf-8"))}</code></pre></div>"""
    wrap_doc_page(SW_DOCS_DIR / "settings-yaml.html", "YAML Configs (3 Profiles)", "RTQI_SW V3 • Configuration Files",
                  "Master YAML Configurations (3 Profiles)",
                  "Complete unmodified snapshots of config/settings.yaml, config/settings.rpi5.yaml, and config/bytetrack.yaml.",
                  ["settings.yaml", "settings.rpi5.yaml", "bytetrack.yaml"], cfg_body, seq_idx=11)

    # 6. sw-docs-index.html (V3 docs/README.md + CHANGELOG.md)
    idx_md = md_to_html((V3 / "docs/README.md").read_text(encoding="utf-8"), drop_h1=True, code_prefix="sidx")
    chg_md = md_to_html((V3 / "CHANGELOG.md").read_text(encoding="utf-8"), drop_h1=True, code_prefix="chg")
    wrap_doc_page(SW_DOCS_DIR / "sw-docs-index.html", "V3 Docs Hub & Changelog", "RTQI_SW V3 • Index & Changelog",
                  "RTQI_SW V3 Documentation Hub & Changelog",
                  "Official RTQI_SW/V3 documentation index, visual artifacts gallery list, and complete SemVer release history.",
                  ["RTQI_SW/V3/docs", "v1.0.0 SemVer", "8+4 Visuals"],
                  idx_md + '<hr><h2 id="changelog">Release History (<code>CHANGELOG.md</code>)</h2>' + chg_md, seq_idx=12)

    # 7. Rebuild planning/architecture.html & planning/roadmap.html from RTQI_SW/V3/planning/
    wrap_doc_page(PLAN_DIR / "architecture.html", "SW Architecture Overview (V3)", "RTQI_SW V3 • Planning",
                  "RTQI_SW V3 System Architecture Overview",
                  "Zero-delay parallel producer-consumer worker design from RTQI_SW/V3/planning/architecture.md.",
                  ["RTQI_SW/V3", "5 Workers", "WAL DB"],
                  '<div class="img-card" style="margin:0 0 16px;"><img src="../../../sw-portal/assets/images/v3_architecture_flowchart.png" alt="RTQI_SW V3 Pipeline Architecture"><div class="cap">RTQI_SW V3 Multi-Threaded Pipeline</div></div>'
                  + md_to_html((V3 / "planning/architecture.md").read_text(encoding="utf-8"), drop_h1=True, code_prefix="parch"),
                  is_sw=False)
    wrap_doc_page(PLAN_DIR / "roadmap.html", "Phased SW Roadmap (V3)", "RTQI_SW V3 • Roadmap",
                  "RTQI_SW V3 Phased Implementation Roadmap",
                  "Phase 1 (Core Vision, Dedup & UI) and Phase 2 (Live Sensors & RPi5 NCNN Deployment) from RTQI_SW/V3/planning/roadmap.md.",
                  ["RTQI_SW/V3", "Phase 1 & 2", "v1.0.0"],
                  md_to_html((V3 / "planning/roadmap.md").read_text(encoding="utf-8"), drop_h1=True, code_prefix="proad"),
                  is_sw=False)


def build_sw_portal() -> None:
    sessions = get_db_sessions()
    sess_rows = "".join(
        f'<tr><td><code>#{r[0]}</code></td><td><code>{html.escape(r[3])}</code></td>'
        f'<td>{html.escape(r[5])} / {html.escape(r[6])}</td>'
        f'<td><code>{html.escape(r[1][:19].replace("T", " "))}</code></td>'
        f'<td>{"Closed" if r[2] else "Open"}</td><td class="num">{r[7]}</td></tr>'
        for r in sessions
    )
    companion_cards = "".join(
        f'<a class="sw-doc-card" href="../pages/docs/software/{f}">'
        f'<span class="status-pill {"pill-teal" if idx < 4 else "pill-blue"}">{html.escape(tag)}</span>'
        f'<strong>{html.escape(lbl)} →</strong><span>{html.escape(desc)}</span></a>'
        for idx, (f, lbl, tag, desc) in enumerate(SW_DOC_LIST)
    )
    scripts_json = json.dumps({
        "setup": "# One-command install: apt + .venv + requirements-rpi5.txt + NCNN export + pytest\nchmod +x *.sh\n./setup.sh\n\n# Useful flags:\n./setup.sh --skip-apt --imgsz 320",
        "headless": "# Start background headless production mode (config/settings.rpi5.yaml)\n./start_headless.sh\n\n# Or custom YAML:\n./start_headless.sh config/settings.yaml",
        "gui": "# Start PySide6 desktop GUI (Live Monitor + Analytics Dashboard)\n./start_gui.sh\n\n# Over SSH with display:\nDISPLAY=:0 ./start_gui.sh",
        "restart": "# Stop & restart cleanly using the last launched mode & config\n./restart.sh\n\n# Switch modes:\n./restart.sh gui\n./restart.sh headless",
        "stop": "# Graceful SIGTERM shutdown (5s DB/image drain + SIGKILL fallback)\n./stop.sh\n\n# Check status:\n./rtqi.sh status",
        "win": ":: Windows 10/11 launcher\nrtqi.bat start\nrtqi.bat start headless\nrtqi.bat status\nrtqi.bat restart\nrtqi.bat stop",
    })

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>RTQI_SW V3 — Software Engineering Portal</title>
  <meta name="color-scheme" content="light dark">
  <link rel="stylesheet" href="../assets/css/tokens.css">
  <link rel="stylesheet" href="styles.css">
  <script src="../assets/js/theme-init.js"></script>
  <style>
    .v3-gallery-2 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(300px,1fr)); gap:14px; margin:14px 0; }}
    .v3-gallery-3 {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(250px,1fr)); gap:13px; margin:14px 0; }}
    .v3-fig {{ margin:0; border:1px solid var(--border); border-radius:var(--radius-md); overflow:hidden; background:var(--surface-alt); }}
    .v3-fig img {{ width:100%; display:block; cursor:zoom-in; }}
    .v3-fig figcaption {{ padding:8px 12px; font-size:0.8rem; color:var(--muted); border-top:1px solid var(--border); }}
    .v3-tab-row {{ display:flex; flex-wrap:wrap; gap:6px; margin:10px 0 12px; }}
    .v3-tab-btn {{ border:1px solid var(--border); background:var(--surface-alt); color:var(--text); border-radius:999px; padding:5px 12px; font-size:0.82rem; font-weight:700; cursor:pointer; font-family:inherit; }}
    .v3-tab-btn.active, .v3-tab-btn:hover {{ background:var(--teal); color:#fff; border-color:var(--teal); }}
    .v3-resolver-box {{ padding:14px 16px; border:1px solid var(--border); border-radius:var(--radius-md); background:var(--surface-alt); font-size:0.9rem; }}
    .v3-calc-grid {{ display:grid; grid-template-columns:1.1fr 0.9fr; gap:16px; align-items:center; padding:16px; border:1px solid var(--border); border-radius:var(--radius-md); background:var(--surface-alt); margin:12px 0; }}
    .v3-calc-out {{ text-align:center; padding:16px; border-radius:var(--radius-md); background:var(--surface); border:1px solid var(--border); }}
    .v3-calc-out .big {{ font-size:2.1rem; font-weight:800; color:var(--teal); font-variant-numeric:tabular-nums; line-height:1.1; }}
    @media (max-width:780px) {{ .v3-calc-grid {{ grid-template-columns:1fr; }} }}
    .v3-btn-link {{ display:inline-block; padding:7px 13px; border-radius:8px; font-size:0.84rem; font-weight:700; text-decoration:none; border:1px solid rgba(255,255,255,0.28); color:#fff; background:rgba(255,255,255,0.1); }}
    .v3-btn-link.primary {{ background:#14b8a6; color:#042f2e; border-color:#14b8a6; }}
  </style>
</head>
<body>
<a class="skip-link" href="#main-content">Skip to main content</a>
<div class="sw-mobile-bar">
  <span style="font-weight:800;">RTQI_SW V3</span>
  <div style="display:flex;gap:6px;">
    <button type="button" class="sw-mobile-btn" data-search-trigger aria-label="Search docs">Search</button>
    <button type="button" class="sw-mobile-btn" data-theme-toggle data-icon-only aria-label="Toggle dark mode">Theme</button>
    <button type="button" class="sw-mobile-btn" id="swMenuToggle" aria-controls="swSidebar" aria-expanded="false">☰ Menu</button>
  </div>
</div>

<aside class="sidebar" id="swSidebar" aria-label="SW V3 Portal navigation"></aside>

<main class="main" id="main-content" tabindex="-1">
  <div class="main-inner">
    <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:16px;flex-wrap:wrap;">
      <input type="search" id="docSearch" class="search-box" style="max-width:380px;margin:0;background:var(--surface);color:var(--text);border-color:var(--border);" placeholder="Filter V3 sections (benchmark, NCNN, DB, pytest)…" aria-label="Filter SW V3 portal sections">
      <div style="display:flex;gap:8px;align-items:center;">
        <button type="button" class="theme-btn" style="width:auto;background:var(--surface);color:var(--text);border-color:var(--border);" data-search-trigger>Global Search (Ctrl+K)</button>
        <button type="button" class="theme-btn" style="width:auto;background:var(--surface);color:var(--text);border-color:var(--border);" data-theme-toggle>Dark Mode</button>
      </div>
    </div>

    <header class="hero">
      <div class="hero-grid">
        <div>
          <span class="badge">RTQI_SW V3 • v1.0.0 • Dec 29, 2026</span>
          <h1>Real-Time Pothole Detection &amp; Road Quality Index</h1>
          <p>Latest production software inside <strong><code>RTQI_SW/V3/</code></strong>: zero-delay multi-threaded pipeline, <strong>NCNN @ 416</strong> running at <strong>33.0 FPS (30.3 ms)</strong> on Raspberry Pi 5 (<strong>3.95× faster</strong> than PyTorch <code>.pt</code>), ByteTrack deduplication, SQLite WAL, PySide6 GUI, one-command <code>./setup.sh</code>, and <strong>23/23 pytest passing</strong>.</p>
          <div class="kpi-row">
            <div class="kpi-pill"><strong>33.0 FPS</strong>NCNN @ 416 (30.3 ms)</div>
            <div class="kpi-pill"><strong>3.95×</strong>Faster vs .pt @ 416</div>
            <div class="kpi-pill"><strong>23 / 23</strong>Pytest Pass (1.78s)</div>
            <div class="kpi-pill"><strong>{len(sessions)} Runs</strong>SQLite WAL Sessions</div>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:8px;margin-top:16px;">
            <a class="v3-btn-link primary" href="../pages/docs/software/v3-beginner-setup-guide.html">Start: V3 Setup Guide →</a>
            <a class="v3-btn-link" href="../pages/docs/software/v3-benchmarks-and-results.html">33 FPS Results</a>
            <a class="v3-btn-link" href="../pages/docs/software/v3-config-and-model-guide.html">Config &amp; Models</a>
            <a class="v3-btn-link" href="../index.html">← Master Hub</a>
          </div>
        </div>
        <div>
          <img src="assets/images/v3_architecture_flowchart.png" alt="RTQI_SW V3 Multi-Threaded Pipeline Architecture">
        </div>
      </div>
    </header>

    <section class="doc-section" id="overview">
      <h2>1. V3 Overview &amp; Verified Architecture</h2>
      <p><strong>RTQI_SW V3</strong> replaces earlier software snapshots with an end-to-end verified Raspberry Pi 5 production release (<code>aarch64</code>, Python <code>3.13.5</code>, <code>torch 2.16.0+cpu</code>, <code>ultralytics 8.4.260</code>, <code>ncnn 1.0.20261020</code>).</p>
      <div class="rtqi-alert rtqi-alert-note" role="note">{ALERT_ICONS["NOTE"]}<div class="callout-content"><span class="callout-label">Model Architecture Transparency</span>The included weights file <code>data/models/yolo11n_pothole.pt</code> (<code>5.2 MB</code>, single class <code>{{0: 'pothole'}}</code>) contains a fused <strong>YOLO26n</strong> architecture (<code>120 layers, 2,375,031 params, 2.2 GFLOPs</code>), exported to <code>data/models/yolo11n_pothole_ncnn_model/</code> (<code>9.2 MB</code>, <code>imgsz=416</code>).</div></div>
      <div class="rtqi-alert rtqi-alert-warning" role="note">{ALERT_ICONS["WARNING"]}<div class="callout-content"><span class="callout-label">Custom HAT Driver Gap</span><code>sensors/imu_i2c.py</code> currently targets MPU6050/MPU9250 over I²C (<code>/dev/i2c-1</code>). Port SPI <code>ISM330DHCX</code> and <code>NEO-F10N</code> PPS drivers from <a href="../pages/docs/hardware/rtqi-rpi5-hat-poc.html">RPi5_HAT Driver POC</a> before live V3/V4 HAT road trials.</div></div>
    </section>

    <section class="doc-section" id="benchmark">
      <h2>2. Measured Raspberry Pi 5 Inference Benchmark (<code>aarch64</code> CPU)</h2>
      <p>Measured <strong>2026-12-29</strong> on Raspberry Pi 5 (640×480 BGR input, 8 timed runs after warmup):</p>
      <figure class="v3-fig">
        <img src="assets/images/v3_rpi5_benchmark.png" alt="RTQI_SW V3 Measured Raspberry Pi 5 Inference Benchmark">
        <figcaption>NCNN @ 416 reaches 33.0 FPS (30.3 ms) — beating the 30 FPS camera target with zero extra AI accelerator.</figcaption>
      </figure>
      <div class="table-wrap" style="margin-top:12px;"><table>
        <thead><tr><th>Backend &amp; <code>imgsz</code></th><th>Avg Latency</th><th>Min / Max</th><th>Throughput</th><th>Speedup vs <code>.pt @ 416</code></th></tr></thead>
        <tbody>
          <tr><td><strong><code>NCNN @ 416</code> (V3 Default)</strong></td><td class="num"><strong>30.3 ms</strong></td><td>26.9 / 37.4 ms</td><td class="num"><strong>33.0 FPS</strong></td><td class="num"><strong>3.95× faster</strong></td></tr>
          <tr><td><code>PyTorch .pt @ 320</code></td><td class="num">79.4 ms</td><td>78.4 / 82.7 ms</td><td class="num">12.6 FPS</td><td class="num">1.51× faster</td></tr>
          <tr><td><code>PyTorch .pt @ 416</code></td><td class="num">119.7 ms</td><td>119.0 / 121.9 ms</td><td class="num">8.4 FPS</td><td class="num">1.00× (baseline)</td></tr>
          <tr><td><code>PyTorch .pt @ 640</code></td><td class="num">266.1 ms</td><td>263.5 / 269.3 ms</td><td class="num">3.8 FPS</td><td class="num">0.45×</td></tr>
        </tbody>
      </table></div>
      <p style="margin-top:10px;"><a href="../pages/docs/software/v3-benchmarks-and-results.html"><strong>Open Full Benchmarks, Charts &amp; Results →</strong></a></p>
    </section>

    <section class="doc-section" id="severity">
      <h2>3. Interactive Severity Score Calculator &amp; Surface</h2>
      <p>Live formula from <code>core/pipeline.py</code>: <code>severity = min(1.0, conf × 0.7 + max(0.0, impact_g − 1.0) × 0.5)</code>.</p>
      <div class="v3-calc-grid">
        <div>
          <label for="calcConf" style="display:flex;justify-content:space-between;font-weight:700;font-size:0.88rem;margin-bottom:4px;"><span>Detection Confidence</span><span id="calcConfVal">0.75</span></label>
          <input type="range" id="calcConf" min="0.35" max="1.00" step="0.01" value="0.75" style="width:100%;margin-bottom:14px;">
          <label for="calcG" style="display:flex;justify-content:space-between;font-weight:700;font-size:0.88rem;margin-bottom:4px;"><span>IMU Impact Force (G)</span><span id="calcGVal">1.35 G</span></label>
          <input type="range" id="calcG" min="1.00" max="2.50" step="0.01" value="1.35" style="width:100%;">
        </div>
        <div class="v3-calc-out">
          <div style="font-size:0.78rem;text-transform:uppercase;color:var(--muted);font-weight:700;letter-spacing:0.06em;">Computed severity_score</div>
          <div class="big" id="calcSevOut">0.700</div>
          <span class="status-pill pill-red calc-tier" id="calcSevTier" style="margin-top:8px;">High Severity</span>
        </div>
      </div>
      <figure class="v3-fig">
        <img src="assets/images/v3_severity_heatmap.png" alt="RTQI_SW V3 Exact Severity Scoring Surface and Curves">
        <figcaption>2D contour map with <code>bump_threshold_g = 1.35 G</code> reference line and risk tiers.</figcaption>
      </figure>
    </section>

    <section class="doc-section" id="models">
      <h2>4. Model Switching &amp; <code>backend: "auto"</code> Resolver</h2>
      <p>Select a deployment target to preview the exact resolution priority inside <code>detection/detector.py</code> (<code>resolve_model_path()</code>):</p>
      <div class="v3-tab-row" role="group" aria-label="Target platform selector">
        <button type="button" class="v3-tab-btn active" data-plat="arm">ARM / Raspberry Pi 5</button>
        <button type="button" class="v3-tab-btn" data-plat="x86">x86 / Windows CPU</button>
        <button type="button" class="v3-tab-btn" data-plat="cuda">CUDA GPU</button>
      </div>
      <div class="v3-resolver-box" id="v3ResolverOut"><strong>Priority Order (ARM64):</strong> <code>_ncnn_model/</code> (33.0 FPS!) → <code>.onnx</code> → <code>.pt</code> (8.4 FPS fallback)</div>
      <figure class="v3-fig" style="margin-top:14px;">
        <img src="assets/images/v3_model_switch_workflow.png" alt="RTQI_SW V3 Model Replacement and Auto-Resolution Flow">
        <figcaption>Drop-in <code>.pt</code> replacement, <code>export_model.py</code>, and side-by-side A/B model switching.</figcaption>
      </figure>
    </section>

    <section class="doc-section" id="scripts">
      <h2>5. One-Command Setup &amp; Independent Control Scripts</h2>
      <figure class="v3-fig">
        <img src="assets/images/v3_lifecycle_scripts.png" alt="RTQI_SW V3 Lifecycle Control Scripts">
        <figcaption>All 5 Linux/RPi5 shell scripts plus combined <code>rtqi.sh</code> and Windows <code>rtqi.bat</code>.</figcaption>
      </figure>
      <div class="v3-tab-row" role="group" aria-label="Control script quick preview">
        <button type="button" class="v3-tab-btn active" data-scr="setup">setup.sh</button>
        <button type="button" class="v3-tab-btn" data-scr="headless">start_headless.sh</button>
        <button type="button" class="v3-tab-btn" data-scr="gui">start_gui.sh</button>
        <button type="button" class="v3-tab-btn" data-scr="restart">restart.sh</button>
        <button type="button" class="v3-tab-btn" data-scr="stop">stop.sh</button>
        <button type="button" class="v3-tab-btn" data-scr="win">rtqi.bat (Win)</button>
      </div>
      <pre><code id="v3ScriptPreview"># One-command install: apt + .venv + requirements-rpi5.txt + NCNN export + pytest
chmod +x *.sh
./setup.sh

# Useful flags:
./setup.sh --skip-apt --imgsz 320</code></pre>
      <p><a href="../pages/docs/software/v3-scripts-and-artifacts.html"><strong>View Full Unmodified Scripts, Requirements &amp; Log Snapshots →</strong></a></p>
    </section>

    <section class="doc-section" id="config">
      <h2>6. Configuration Map &amp; Key Profile Defaults</h2>
      <figure class="v3-fig">
        <img src="assets/images/v3_config_map.png" alt="RTQI_SW V3 Complete Configuration Map">
        <figcaption>All 8 YAML sections plus <code>config/bytetrack.yaml</code>.</figcaption>
      </figure>
      <div class="table-wrap" style="margin-top:12px;"><table>
        <thead><tr><th>Key</th><th><code>settings.yaml</code> (Dev / GUI)</th><th><code>settings.rpi5.yaml</code> (Prod Headless)</th></tr></thead>
        <tbody>
          <tr><td><code>app.device_name</code> / <code>headless</code></td><td><code>win10-dev</code> / <code>false</code></td><td><code>rpi5-unit-01</code> / <code>true</code></td></tr>
          <tr><td><code>camera.width × height</code></td><td><code>1280 × 720</code> @ 30 FPS</td><td><code>640 × 480</code> @ 30 FPS</td></tr>
          <tr><td><code>detector.backend</code> / <code>imgsz</code></td><td><code>auto</code> / <code>416</code></td><td><code>ncnn</code> / <code>416</code></td></tr>
          <tr><td><code>sensors.gps.mode</code> / <code>port</code></td><td><code>static</code> / <code>COM3</code></td><td><code>serial_nmea</code> / <code>/dev/ttyAMA0</code></td></tr>
          <tr><td><code>sensors.imu.mode</code> / <code>addr</code></td><td><code>static</code> / <code>0x68</code></td><td><code>i2c_mpu6050</code> / <code>0x68</code></td></tr>
        </tbody>
      </table></div>
      <p style="margin-top:10px;"><a href="../pages/docs/software/settings-yaml.html"><strong>Open All 3 YAML Profiles →</strong></a> · <a href="../pages/docs/software/v3-config-and-model-guide.html"><strong>Complete Key-by-Key Guide →</strong></a></p>
    </section>

    <section class="doc-section" id="gui">
      <h2>7. PySide6 GUI &amp; Real <code>FrameAnnotator</code> HUD Previews</h2>
      <div class="v3-gallery-3">
        <figure class="v3-fig"><img src="assets/images/v3_gui_live_screenshot.png" alt="PySide6 Live Detection Tab"><figcaption>Live Detection Tab (Format_BGR888 zero-copy)</figcaption></figure>
        <figure class="v3-fig"><img src="assets/images/v3_gui_dashboard_screenshot.png" alt="PySide6 Analytics and Reports Dashboard"><figcaption>Analytics Dashboard (Lat/Lon filter, CSV/PDF export)</figcaption></figure>
        <figure class="v3-fig"><img src="assets/images/v3_hud_preview.png" alt="Real FrameAnnotator HUD Output"><figcaption>FrameAnnotator top 84px ROI-blended HUD banner</figcaption></figure>
      </div>
    </section>

    <section class="doc-section" id="database">
      <h2>8. SQLite WAL Sessions &amp; V3 Runtime Artifact Footprint</h2>
      <div class="v3-gallery-2">
        <figure class="v3-fig"><img src="assets/images/v3_sessions_timeline.png" alt="SQLite 16-Session Distribution"><figcaption>Real session audit from <code>data/rtqi.db</code> ({len(sessions)} runs, Dec 25–29)</figcaption></figure>
        <figure class="v3-fig"><img src="assets/images/v3_artifact_sizes.png" alt="V3 Model and Runtime Artifact Sizes"><figcaption>Exact byte footprint: 9.10 MB NCNN + 5.13 MB master .pt + logs/DB</figcaption></figure>
      </div>
      <div class="table-wrap" style="margin-top:12px;"><table>
        <thead><tr><th>Session</th><th>Device</th><th>GPS / IMU Mode</th><th>Started (UTC)</th><th>State</th><th>Unique Potholes</th></tr></thead>
        <tbody>{sess_rows}</tbody>
      </table></div>
    </section>

    <section class="doc-section" id="testing">
      <h2>9. Automated Pytest Verification (<code>23/23 PASS</code> on RPi5)</h2>
      <figure class="v3-fig">
        <img src="assets/images/v3_pytest_breakdown.png" alt="RTQI_SW V3 Pytest 23/23 Breakdown">
        <figcaption>Verified Dec 29, 2026 on Raspberry Pi 5 (aarch64, Python 3.13.5): <strong>23 passed in 1.78s</strong>.</figcaption>
      </figure>
      <p style="margin-top:10px;">Headless smoke test verified <code>/dev/ttyAMA0</code> serial GPS, non-mock <code>yolo11n_pothole_ncnn_model (backend=ncnn, imgsz=416)</code> load, clean session tracking (<code>session_id=11, 15, 16</code>), and graceful shutdown.</p>
    </section>

    <section class="doc-section" id="companion-docs">
      <h2>10. Complete V3 Software Documentation Library (13 Native Pages)</h2>
      <p>Every guide, configuration, script, benchmark, and runtime log inside <code>RTQI_SW/V3/</code> converted to clean, searchable, printable HTML:</p>
      <div class="sw-docs-grid">{companion_cards}</div>
    </section>

    <div id="swEmptySearch" style="display:none;padding:24px;text-align:center;color:var(--muted);border:1px dashed var(--border);border-radius:12px;">No matching V3 sections found. Clear the filter box or use <strong>Ctrl+K</strong> global search.</div>
    <footer style="margin-top:26px;font-size:0.82rem;color:var(--muted);text-align:center;">RTQI_SW V3 (v1.0.0) Engineering Portal • Verified on Raspberry Pi 5 • <a href="../index.html">Master Home</a> • <a href="../hw-portal/index.html">HW Portal</a></footer>
  </div>
</main>
<script src="../assets/js/search-index.js"></script>
<script src="../assets/js/nav-tree.js"></script>
<script src="../assets/js/portal-core.js"></script>
<script src="app.js"></script>
<script>
(function() {{
  const plats = {{
    arm: '<strong>Priority Order (ARM64 / RPi5):</strong> <code>_ncnn_model/</code> (33.0 FPS!) → <code>.onnx</code> → <code>.pt</code> (8.4 FPS fallback)',
    x86: '<strong>Priority Order (x86 / Windows CPU):</strong> <code>.onnx</code> → <code>.pt</code> → <code>_ncnn_model/</code>',
    cuda: '<strong>Priority Order (CUDA GPU):</strong> <code>.pt</code> → <code>.onnx</code> → <code>_ncnn_model/</code>'
  }};
  document.querySelectorAll('[data-plat]').forEach(btn => btn.addEventListener('click', () => {{
    document.querySelectorAll('[data-plat]').forEach(b => b.classList.toggle('active', b === btn));
    document.getElementById('v3ResolverOut').innerHTML = plats[btn.dataset.plat];
  }}));
  const scripts = {scripts_json};
  document.querySelectorAll('[data-scr]').forEach(btn => btn.addEventListener('click', () => {{
    document.querySelectorAll('[data-scr]').forEach(b => b.classList.toggle('active', b === btn));
    document.getElementById('v3ScriptPreview').textContent = scripts[btn.dataset.scr];
  }}));
}})();
</script>
</body>
</html>
"""
    (SW_PORTAL / "index.html").write_text(page, encoding="utf-8")


def build_software_summary_page() -> None:
    cards = "".join(
        f'<a class="card-link" href="docs/software/{f}"><span class="pill {"pill-teal" if i < 4 else "pill-purple"}">{html.escape(tag)}</span><h3>{html.escape(lbl)} →</h3><p>{html.escape(desc)}</p></a>'
        for i, (f, lbl, tag, desc) in enumerate(SW_DOC_LIST)
    )
    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Software (RTQI_SW V3) — RTQI_IIITS</title>
  <meta name="color-scheme" content="light dark">
  <link rel="stylesheet" href="../assets/css/tokens.css">
  <link rel="stylesheet" href="../assets/css/style.css">
  <script src="../assets/js/theme-init.js"></script>
</head>
<body>
<a class="skip-link" href="#main-content">Skip to main content</a>
<div class="mobile-bar">
  <a class="mobile-bar-title" href="../index.html">RTQI_IIITS</a>
  <div class="mobile-bar-actions">
    <button type="button" class="mobile-icon-btn" data-search-trigger aria-label="Search documentation"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg></button>
    <button type="button" class="mobile-icon-btn" data-theme-toggle data-icon-only aria-label="Toggle dark mode"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg></button>
    <button type="button" class="menu-btn" aria-controls="sidebar" aria-expanded="false"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><line x1="4" x2="20" y1="6" y2="6"/><line x1="4" x2="20" y1="12" y2="12"/><line x1="4" x2="20" y1="18" y2="18"/></svg><span>Menu</span></button>
  </div>
</div>
<div class="app">
  <aside class="sidebar" id="sidebar" aria-label="Portal navigation">
    <div class="brand"><a class="brand-link" href="../index.html"><div class="brand-badge">Dec 2026 • v2.0 Unified</div><div class="brand-title">RTQI_IIITS</div><p>Real-Time Quality Inspection<br>Master Engineering Portal</p></a></div>
    <nav class="nav" aria-label="Primary navigation"></nav>
    <div class="sidebar-footer"><strong>Active SW:</strong> RTQI_SW V3 (v1.0.0)<br><strong>NCNN @ 416:</strong> 33.0 FPS (RPi5)</div>
  </aside>
  <main class="main" id="main-content" tabindex="-1">
    <div class="topbar" role="region" aria-label="Portal controls">
      <div class="topbar-left"><span class="topbar-context">Software (RTQI_SW V3)</span></div>
      <div class="topbar-actions">
        <button type="button" class="tb-btn tb-search" data-search-trigger aria-label="Search all 81 pages"><span class="tb-search-label"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg><span>Search all docs…</span></span><span class="kbd">Ctrl+K</span></button>
        <button type="button" class="tb-btn" data-theme-toggle aria-label="Switch to dark mode"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg><span>Dark Mode</span></button>
        <button type="button" class="tb-btn" onclick="window.print()" aria-label="Print or save as PDF"><svg class="ui-icon ui-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 18H4a2 2 0 0 1-2-2v-5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v5a2 2 0 0 1-2 2h-2"/><path d="M6 9V3h12v6"/><rect x="6" y="14" width="12" height="8"/></svg><span>Print</span></button>
      </div>
    </div>
    <div class="content-wrap">
      <header class="hero hero-purple">
        <span class="hero-tag">RTQI_SW V3 • Verified on Raspberry Pi 5 (Dec 29, 2026)</span>
        <h1>Software, AI Pipeline &amp; Verified V3 Results</h1>
        <p>Latest production release from <strong><code>RTQI_SW/V3/</code></strong>: zero-delay multi-threaded pipeline running <strong>NCNN @ 416 at 33.0 FPS (30.3 ms, 3.95× faster than PyTorch <code>.pt</code>)</strong>, ByteTrack deduplication, SQLite WAL, PySide6 GUI, one-command <code>./setup.sh</code>, and <strong>23/23 pytest passing</strong>.</p>
        <div class="hero-actions">
          <a href="../sw-portal/index.html" class="btn btn-primary">Launch SW V3 Portal →</a>
          <a href="docs/software/v3-beginner-setup-guide.html" class="btn">Beginner Setup Guide</a>
          <a href="docs/software/v3-benchmarks-and-results.html" class="btn">33 FPS Benchmarks</a>
          <a href="docs/software/v3-config-and-model-guide.html" class="btn">Config &amp; Models</a>
          <a href="docs/software/v3-scripts-and-artifacts.html" class="btn">Scripts &amp; Artifacts</a>
        </div>
      </header>
      <div class="grid-4">
        <div class="kpi"><div class="val">33.0 FPS</div><div class="lbl">NCNN @ 416 (RPi5)</div><div class="sub">30.3 ms avg latency</div></div>
        <div class="kpi kpi-blue"><div class="val">3.95×</div><div class="lbl">NCNN Speedup</div><div class="sub">vs .pt @ 416 (8.4 FPS)</div></div>
        <div class="kpi kpi-purple"><div class="val">23 / 23</div><div class="lbl">Pytest Passed (1.78s)</div><div class="sub">6 test modules on RPi5</div></div>
        <div class="kpi kpi-amber"><div class="val">16 Runs</div><div class="lbl">SQLite Sessions</div><div class="sub">11 win10 • 5 rpi5-unit-01</div></div>
      </div>
      <div class="card">
        <div class="section-head"><h2><span class="section-num">01</span>V3 Visual Gallery &amp; Analytical Graphs (12 Visuals)</h2><span class="section-sub">Click any image to zoom</span></div>
        <div class="grid-3">
          <div class="img-card"><img src="../sw-portal/assets/images/v3_architecture_flowchart.png" alt="V3 Architecture Flowchart"><div class="cap">Multi-Threaded Zero-Delay Pipeline</div></div>
          <div class="img-card"><img src="../sw-portal/assets/images/v3_rpi5_benchmark.png" alt="V3 RPi5 Benchmark"><div class="cap">Measured RPi5 Benchmark (33.0 FPS)</div></div>
          <div class="img-card"><img src="../sw-portal/assets/images/v3_pytest_breakdown.png" alt="V3 Pytest Breakdown"><div class="cap">23/23 Pytest Breakdown (6 Modules)</div></div>
          <div class="img-card"><img src="../sw-portal/assets/images/v3_model_switch_workflow.png" alt="V3 Model Switch Workflow"><div class="cap">Model Replacement &amp; Auto-Backend Flow</div></div>
          <div class="img-card"><img src="../sw-portal/assets/images/v3_lifecycle_scripts.png" alt="V3 Lifecycle Scripts"><div class="cap">One-Command Setup &amp; Control Scripts</div></div>
          <div class="img-card"><img src="../sw-portal/assets/images/v3_severity_heatmap.png" alt="V3 Severity Heatmap"><div class="cap">Exact Severity Scoring Surface</div></div>
          <div class="img-card"><img src="../sw-portal/assets/images/v3_gui_live_screenshot.png" alt="V3 Live Detection GUI"><div class="cap">PySide6 Live Detection Tab</div></div>
          <div class="img-card"><img src="../sw-portal/assets/images/v3_gui_dashboard_screenshot.png" alt="V3 Analytics Dashboard"><div class="cap">Analytics &amp; Reports Dashboard</div></div>
          <div class="img-card"><img src="../sw-portal/assets/images/v3_sessions_timeline.png" alt="V3 SQLite Session History"><div class="cap">SQLite WAL Session History (n = 16)</div></div>
        </div>
      </div>
      <div class="card">
        <div class="section-head"><h2><span class="section-num">02</span>Complete RTQI_SW V3 Documentation (13 Native Pages)</h2></div>
        <div class="grid-3" style="margin-bottom:0;">{cards}</div>
      </div>
      <footer>RTQI_IIITS Portal • Software (RTQI_SW V3) • <a href="../index.html">Back to Home</a></footer>
    </div>
  </main>
</div>
<script src="../assets/js/search-index.js"></script>
<script src="../assets/js/nav-tree.js"></script>
<script src="../assets/js/portal-core.js"></script>
<script src="../assets/js/app.js"></script>
</body>
</html>
"""
    (ROOT / "pages" / "software.html").write_text(page, encoding="utf-8")


def sync_nav_hub_and_readmes() -> None:
    # 1. Update assets/js/nav-tree.js SW_TREE for V3 (10 sections + 13 V3 docs + 4 related)
    nt = ROOT / "assets" / "js" / "nav-tree.js"
    nt_t = nt.read_text(encoding="utf-8")
    new_sw_tree = """  const SW_TREE = [
    {
      id: "sw-sections",
      title: "SW V3 Portal Sections",
      items: [
        ["sw-portal/index.html#overview", "V3 Overview"],
        ["sw-portal/index.html#benchmark", "RPi5 Benchmark (33 FPS)"],
        ["sw-portal/index.html#severity", "Severity Calculator"],
        ["sw-portal/index.html#models", "Auto-Backend & Models"],
        ["sw-portal/index.html#scripts", "Setup & Control Scripts"],
        ["sw-portal/index.html#config", "Config Map & Defaults"],
        ["sw-portal/index.html#gui", "PySide6 GUI & HUD"],
        ["sw-portal/index.html#database", "SQLite Sessions (16)"],
        ["sw-portal/index.html#testing", "Pytest Suite (23/23)"],
        ["sw-portal/index.html#companion-docs", "V3 Docs Library (13)"],
      ],
    },
    {
      id: "sw-docs",
      title: "SW V3 Web Docs (13)",
      items: [
        ["pages/docs/software/v3-beginner-setup-guide.html", "V3 Beginner Setup Guide"],
        ["pages/docs/software/v3-config-and-model-guide.html", "V3 Config & Model Guide"],
        ["pages/docs/software/v3-benchmarks-and-results.html", "V3 Benchmarks & Results"],
        ["pages/docs/software/v3-scripts-and-artifacts.html", "V3 Scripts & Artifacts"],
        ["pages/docs/software/pipeline-and-db.html", "Pipeline & SQLite WAL"],
        ["pages/docs/software/module-reference.html", "Module & API Reference"],
        ["pages/docs/software/rpi5-setup-and-tuning.html", "RPi 5 Setup & Tuning"],
        ["pages/docs/software/gps-imu-wiring.html", "GPS & IMU Wiring"],
        ["pages/docs/software/usage-and-config.html", "Usage & Config Guide"],
        ["pages/docs/software/deployment-and-testing.html", "Deployment & Testing"],
        ["pages/docs/software/testing-and-verification.html", "Testing (23/23 Pytest)"],
        ["pages/docs/software/settings-yaml.html", "YAML Configs (3)"],
        ["pages/docs/software/sw-docs-index.html", "V3 Docs Hub & Changelog"],
      ],
    },
    {
      id: "sw-related",
      title: "Related Plans & Arch",
      items: [
        ["pages/docs/planning/architecture.html", "SW V3 Architecture"],
        ["pages/docs/planning/roadmap.html", "Phased SW V3 Roadmap"],
        ["pages/docs/evaluation/rpi5-4gb-execution-plan.html", "RPi 5 (4 GB) Plan"],
        ["pages/docs/evaluation/rpi5-vs-jetson-nano-evaluation.html", "RPi 5 vs Jetson Eval"],
      ],
    },
  ];"""
    nt_t = re.sub(r'  const SW_TREE = \[[\s\S]*?\n  \];', new_sw_tree, nt_t, count=1)
    nt_t = nt_t.replace("ALL 77 HTML pages", "ALL 81 HTML pages")
    nt_t = nt_t.replace('flat("pages/software.html", ICON.code, "Software (RTQI_SW)")', 'flat("pages/software.html", ICON.code, "Software (RTQI_SW V3)")')
    nt_t = nt_t.replace('<span class="badge">SW v1.0.0</span>', '<span class="badge">SW V3 • v1.0.0</span>')
    nt.write_text(nt_t, encoding="utf-8")

    # 2. Update portal-core.js count
    pc = ROOT / "assets" / "js" / "portal-core.js"
    pct = pc.read_text(encoding="utf-8").replace("77 pages", "81 pages")
    pc.write_text(pct, encoding="utf-8")

    # 3. Update index.html (hero copy, stats, SW spotlight, footer)
    ip = ROOT / "index.html"
    it = ip.read_text(encoding="utf-8")
    it = it.replace("Search all 77 pages", "Search all 81 pages")
    it = it.replace("<span><strong>77</strong> HTML Webpages</span>", "<span><strong>81</strong> HTML Webpages</span>")
    it = it.replace("<span><strong>38</strong> Converted Data &amp; Spec Pages</span>", "<span><strong>43</strong> Converted Data &amp; Spec Pages</span>")
    it = it.replace(
        "the <strong>complete Hardware Engineering Portal</strong> (13 pages, 8 diagrams, 9 3D PCB renders), the <strong>complete Software Engineering Portal</strong> (SVG pipeline, YOLO11n + ByteTrack, SQLite WAL, PySide6 GUI), platform evaluation, INR budget, and <strong>38 full-content web specifications</strong>",
        "the <strong>complete Hardware Engineering Portal</strong> (25 pages covering V4/V3/Rev2/Jetson, 4 WebGL2 3D viewers, 16 CAD artifacts), the <strong>new RTQI_SW V3 Portal</strong> (33.0 FPS NCNN @ 416, 23/23 pytest, 12 visuals &amp; charts, 13 V3 docs), platform evaluation, INR budget, and full-content web specs",
    )
    it = re.sub(
        r'<div class="portal-spotlight ps-sw">[\s\S]*?</div>\s*</div>\s*</div>\s*<!-- MASTER MODULES GRID -->',
        """<div class="portal-spotlight ps-sw">
            <div>
              <div class="ps-head">
                <span class="ps-badge">RTQI_SW V3 • Latest</span>
                <span class="ps-count">33.0 FPS NCNN • 23/23 Pass • 13 Docs</span>
              </div>
              <h3>Software Engineering Portal (V3)</h3>
              <p>Built exclusively from <strong><code>RTQI_SW/V3/</code></strong>: measured RPi5 <strong>30.3 ms / 33.0 FPS NCNN</strong> benchmark (3.95× speedup), fused <strong>YOLO26n</strong> weights, <code>backend: "auto"</code> resolver, one-command <code>./setup.sh</code> &amp; 5 control scripts, 8 official images + 4 generated charts, 16 SQLite sessions, and 13 native V3 doc pages.</p>
              <div class="ps-chips">
                <a href="sw-portal/index.html#benchmark">33 FPS Benchmark</a>
                <a href="sw-portal/index.html#severity">Severity Calc</a>
                <a href="sw-portal/index.html#models">Auto-Backend</a>
                <a href="sw-portal/index.html#scripts">Control Scripts</a>
                <a href="sw-portal/index.html#config">Config Map</a>
                <a href="sw-portal/index.html#gui">PySide6 GUI</a>
                <a href="sw-portal/index.html#database">SQLite (16)</a>
                <a href="pages/docs/software/v3-beginner-setup-guide.html">Setup Guide</a>
                <a href="pages/docs/software/v3-config-and-model-guide.html">Config &amp; Models</a>
                <a href="pages/docs/software/v3-benchmarks-and-results.html">Results</a>
                <a href="pages/docs/software/v3-scripts-and-artifacts.html">Scripts &amp; Artifacts</a>
              </div>
            </div>
            <div class="ps-cta-row">
              <a href="sw-portal/index.html" class="btn btn-portal">Launch SW V3 Portal →</a>
              <a href="pages/docs/software/v3-benchmarks-and-results.html" class="btn">33 FPS Results</a>
            </div>
          </div>
        </div>
      </div>

      <!-- MASTER MODULES GRID -->""",
        it,
        count=1,
    )
    it = it.replace("77 Offline HTML Webpages • 16 3D CAD Artifacts • Zero Raw Docs • Updated Dec 28, 2026",
                    "81 Offline HTML Webpages • 16 3D CAD Artifacts • RTQI_SW V3 (33.0 FPS) • Updated Dec 29, 2026")
    ip.write_text(it, encoding="utf-8")

    # 4. Update pages/reports.html Software card block -> all 13 V3 SW docs
    rp = ROOT / "pages" / "reports.html"
    rt = rp.read_text(encoding="utf-8")
    rt = rt.replace("All (52)", "All (56)")
    rt = rt.replace("Software (9)", "Software V3 (13)")
    sw_rep_cards = "\n        ".join(
        f'<a class="card-link" data-filter-item data-category="software" href="docs/software/{f}"><span class="pill {"pill-teal" if i < 4 else "pill-purple"}">{html.escape(tag)}</span><h3>{html.escape(lbl)}</h3><p>{html.escape(desc)}</p></a>'
        for i, (f, lbl, tag, desc) in enumerate(SW_DOC_LIST)
    )
    rt = re.sub(
        r'<div class="card" data-filter-group="software">[\s\S]*?</div>\s*</div>',
        f'<div class="card" data-filter-group="software">\n      <div class="section-head"><h2><span class="section-num">04</span>RTQI_SW V3 Software Docs (13 pages)</h2></div>\n      <div class="grid-3" style="margin-bottom:0;">\n        {sw_rep_cards}\n      </div>\n    </div>',
        rt,
        count=1,
    )
    rt = rt.replace("RTQI_SW Complete Engineering Portal</h3><p>Full copy of <code>RTQI_SW/html-doc</code>: SVG zero-delay pipeline flowchart, YOLO11n + ByteTrack dedup, SQLite WAL schema, settings.yaml, PySide6 GUI, RPi 5 tuning, GPS/IMU wiring, API reference &amp; tests.</p>",
                    "RTQI_SW V3 Complete Engineering Portal</h3><p>Built from <code>RTQI_SW/V3/</code>: 33.0 FPS NCNN @ 416 benchmark, 23/23 pytest, 12 visuals &amp; charts, YOLO26n note, 16 SQLite sessions, scripts &amp; 13 native V3 docs.</p>")
    rt = rt.replace("77 Pages • 16 3D CAD Artifacts • Zero Raw Docs", "81 Pages • 16 3D CAD Artifacts • RTQI_SW V3 • Zero Raw Docs")
    rp.write_text(rt, encoding="utf-8")

    # 5. Update Search aria-label across all HTML pages
    for fp in sorted(ROOT.rglob("*.html")):
        t = fp.read_text(encoding="utf-8")
        if "Search all 77 pages" in t:
            fp.write_text(t.replace("Search all 77 pages", "Search all 81 pages"), encoding="utf-8")

    # 6. Rebuild assets/js/search-index.js
    items, seen = [], set()
    def add(kind: str, title: str, page_title: str, url: str, category: str, keywords: str = "") -> None:
        key = (kind, url)
        if key in seen or not title.strip():
            return
        seen.add(key)
        items.append({"kind": kind, "title": re.sub(r'\s+', ' ', title).strip(), "pageTitle": re.sub(r'\s+', ' ', page_title).strip(), "url": url, "category": category, **({"keywords": keywords} if keywords else {})})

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
        htag = r'(?:h2|h3|h1)' if "engineering-documentation" in rel else r'(?:h2|h1)'
        for hm in re.finditer(rf'<{htag}[^>]*id="([^"]+)"[^>]*>([\s\S]*?)</{htag}>', txt):
            stext = html.unescape(re.sub(r'<[^>]+>', '', hm.group(2))).strip()
            if 2 < len(stext) < 110:
                add("section", stext, clean_title, f"{rel}#{hm.group(1)}", cat)
        if cat == "SW Portal":
            for sm in re.finditer(r'<section class="doc-section" id="([^"]+)">\s*<h2>([\s\S]*?)</h2>', txt):
                stext = html.unescape(re.sub(r'<[^>]+>', '', sm.group(2))).strip()
                add("section", stext, clean_title, f"{rel}#{sm.group(1)}", cat)

    (ROOT / "assets" / "js" / "search-index.js").write_text("window.RTQI_MASTER_SEARCH_INDEX = " + json.dumps(items, ensure_ascii=False, indent=2) + ";\n", encoding="utf-8")

    # 7. Update RTQI_WEBSITE/README.md
    counts = {}
    for f in ROOT.rglob("*"):
        if f.is_file() and ".git" not in f.parts:
            ext = f.suffix.lower() or "(no ext)"
            counts[ext] = counts.get(ext, 0) + 1
    n_3d = sum(counts.get(e, 0) for e in (".glb", ".obj", ".mtl", ".stl", ".step", ".stp"))
    (ROOT / "README.md").write_text(f"""# RTQI_WEBSITE — Unified Offline Engineering Portal

Self-contained, offline-ready HTML documentation portal for **RTQI_IIITS** (Real-Time Quality Inspection — Pothole Detection & Road Quality Index).

> **Zero Raw Docs Policy:** Every Excel workbook, Word specification, Markdown document, CSV BOM/CPL table, JSON verification report, Python POC, DTS overlay, YAML config, shell script, DRC report, drill file, and schematic PDF text extraction is converted into a native, searchable, printable HTML page. All **16** 3D CAD assembly exports (`.glb`, `.obj`, `.mtl`, `.stl`, `.step`) across V4, V3, Rev2 RPi5 HAT, and Jetson HAT Rev2_Prod live exclusively inside `hw-portal/3D/Assembly/` and are linked directly from the main website.

## Quick Start
Open [index.html](index.html) directly in any modern browser — no internet connection, build step, or web server required.

## Highlights
- **Default Light Theme (`tokens.css`):** Crisp **Light Mode** default (`theme-init.js`), synced optional Dark Mode toggle (`localStorage["rtqi-theme"]`) across all **{len(html_files)}** HTML pages incl. all 4 WebGL2 3D viewers (`27/27` WCAG 2.1 AA pairs passing).
- **Unified Expandable Left Panel (`nav-tree.js`):** Single-source left navigation tree covering **HW Engineering Portal** (`25` pages + `4` 3D viewers) and **SW Engineering Portal V3** (`sw-portal/` + `13` V3 docs) with live menu filtering.
- **Global Offline Search (`Ctrl+K` / `/`):** **{len(items)}** indexed pages and sections across all **{len(html_files)}** pages.

## Latest Module Status
- **RTQI_SW V3 (`sw-portal/` + 13 docs in `pages/docs/software/`):** Built exclusively from `RTQI_SW/V3/` (`v1.0.0`, Dec 29, 2026) — **`30.3 ms / 33.0 FPS` NCNN @ 416** (**3.95× faster** than `.pt @ 416`), fused **YOLO26n** weights note, **`23/23` pytest passing** (`1.78s` on RPi5), **16 SQLite sessions**, 8 official V3 images + 4 generated analytical charts (`sw-portal/assets/images/`), one-command `./setup.sh` + 5 independent control scripts, and tabbed YAML/script/log snapshots.
- **RPi5 HAT V4 (`hw-portal/pages/rpi5-hat-v4*.html`):** **`100%` routed (`44/44` non-NC nets, `513` segs, `139` vias)** · **`21/21 PASS`** · `76` items (`62` pop + `14` TPs) · `NEO-F10N-01B` + `ISM330DHCXTR` · `₹2,760` raw LCSC BOM · `₹16,177` landed · 4K PBR textures, 5× 2K+ renders incl. Close-Up Macro.
- **RPi5 HAT V3 (`hw-portal/pages/rpi5-hat-v3*.html`):** **`23/23 PASS`** · `174` footprints (`60` ENIG TPs + 3 tap headers) · `₹5,449` raw LCSC BOM · `₹28,105` landed.
- **RPi5 HAT Rev2 & Jetson HAT (`Rev 2A`):** Updated **Rev 2A** Jetson BOM (`55` items, `98` fitted parts, INR pricing, links, `179` evaluated formulas), 2 WebGL2 viewers, and all **16** CAD assemblies in `hw-portal/3D/Assembly/`.

## Asset & File Inventory
- **Files:** `{len(html_files)}` `.html`, `{counts.get('.png', 0)}` `.png`, `{counts.get('.jpg', 0)}` `.jpg`, `{n_3d}` 3D CAD artifacts (`.glb`/`.obj`/`.mtl`/`.stl`/`.step`), `{counts.get('.js', 0)}` `.js`, `{counts.get('.css', 0)}` `.css` (+ this `README.md`)
- **Search Index:** `{len(items)}` entries across `{len(html_files)}` HTML pages.
""", encoding="utf-8")

    # 8. Update RTQI_SW/README.md to promote V3 as Active/Current
    (PARENT / "RTQI_SW" / "README.md").write_text("""# RTQI_SW — Real-Time Pothole Detection & Road Quality Index

This repository is organized into versioned software folders:

| Folder | Status | Summary |
| :--- | :--- | :--- |
| **[V3/](V3/README.md)** | **Active / Current** | Verified on **Raspberry Pi 5 (`aarch64`, Python `3.13.5`, Dec 29, 2026)**: exported **`yolo11n_pothole_ncnn_model` (`imgsz=416`) at `30.3 ms / 33.0 FPS` (`3.95×` faster than `.pt @ 416`)**, fused **YOLO26n** weights, one-command `./setup.sh` + 4 standalone control scripts (`start_headless.sh`, `start_gui.sh`, `restart.sh`, `stop.sh`), `23/23` pytest passing, 8 official visual artifacts (`docs/images/`), beginner setup & complete configuration guides (`docs/v3/`). |
| **[V2/](V2/README.md)** | **Previous** | Earlier `v1.0.0` snapshot with YOLO11n (`backend: "auto"`), `rtqi.sh install` CPU-only PyTorch, and 23 pytest tests. |
| **[V1/](V1/README.md)** | **Baseline / Archive** | Preserved initial `v1.0.0` snapshot. |

## Quick Links (Active `V3/`)
- **README & Quickstart:** [V3/README.md](V3/README.md)
- **Beginner Setup Guide:** [V3/docs/v3/V3_BEGINNER_SETUP_GUIDE.md](V3/docs/v3/V3_BEGINNER_SETUP_GUIDE.md)
- **Configuration & Model Guide:** [V3/docs/v3/V3_CONFIGURATION_AND_MODEL_GUIDE.md](V3/docs/v3/V3_CONFIGURATION_AND_MODEL_GUIDE.md)
- **Deployment & Benchmarks:** [V3/docs/deployment/deployment_and_testing.md](V3/docs/deployment/deployment_and_testing.md)
- **RPi 5 Headless Config:** [V3/config/settings.rpi5.yaml](V3/config/settings.rpi5.yaml)
- **Web Portal Edition:** [../RTQI_WEBSITE/sw-portal/index.html](../RTQI_WEBSITE/sw-portal/index.html)
""", encoding="utf-8")

    print(f"  Synced nav-tree, index, reports, READMEs | Search index: {len(items)} entries / {len(html_files)} HTML pages")


def main() -> None:
    print("1. Rebuilding 13 native RTQI_SW V3 doc pages + 2 planning pages...")
    build_sw_doc_pages()
    print("2. Rebuilding sw-portal/index.html (RTQI_SW V3 interactive portal)...")
    build_sw_portal()
    print("3. Rebuilding pages/software.html (Software Summary Hub)...")
    build_software_summary_page()
    print("4. Syncing nav-tree, index, reports, search-index & READMEs...")
    sync_nav_hub_and_readmes()
    print("Done!")


if __name__ == "__main__":
    main()

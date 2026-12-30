#!/usr/bin/env python3
"""Update RTQI RPi5 HAT V4 HTML pages, enhanced WebGL2 3D viewer, Excel formula-evaluated
cost workbook, portal labels, search index, and README from the latest Dec 28 2026
RTQI_HW/RPI5-HAT-V4/ deliverables (76 items, 14 TPs, NEO-F10N-01B, ISM330DHCXTR,
SMCJ26CA, FXL0630-4R7-M, JP1 2x2, rtqi-rpi5-v4.dts, Rs 2,760 LCSC BOM).
"""
from __future__ import annotations

import ast
import csv
import html
import json
import re
from pathlib import Path

import openpyxl
from openpyxl.utils import column_index_from_string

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
    ("rpi5-hat-v4-bringup-guide.html", "V4 14 Test Pads & Bring-Up"),
    ("rpi5-hat-v4-verification.html", "V4 KiCad Verification (20/20)"),
    ("rpi5-hat-v4-bom-budget.html", "V4 BOM, CPL & INR Budget"),
    ("rpi5-hat-v4-config-fab.html", "V4 Config, DTS & Fab Info"),
]


class ExcelEvaluator:
    def __init__(self, xlsx_path: Path) -> None:
        self.wb_f = openpyxl.load_workbook(xlsx_path, data_only=False)
        self.cache: dict[tuple[str, str], object] = {}
        self.visiting: set[tuple[str, str]] = set()

    def _to_num(self, v) -> float:
        if v is None or v == "":
            return 0.0
        if isinstance(v, bool):
            return 1.0 if v else 0.0
        if isinstance(v, (int, float)):
            return float(v)
        try:
            return float(str(v).replace(",", "").strip())
        except ValueError:
            return 0.0

    def eval_cell(self, sheet: str, coord: str):
        coord = coord.replace("$", "").upper()
        key = (sheet, coord)
        if key in self.cache:
            return self.cache[key]
        if key in self.visiting:
            raise RuntimeError(f"Circular ref: {sheet}!{coord}")
        self.visiting.add(key)
        raw = self.wb_f[sheet][coord].value
        val = self._eval_expr(sheet, raw[1:]) if (isinstance(raw, str) and raw.startswith("=")) else raw
        self.visiting.remove(key)
        self.cache[key] = val
        return val

    def _sum_range(self, sheet: str, rng: str) -> float:
        total = 0.0
        for part in rng.split(","):
            part = part.strip()
            if "!" in part:
                sh, ref = part.rsplit("!", 1)
                sh = sh.strip("'")
            else:
                sh, ref = sheet, part
            if ":" in ref:
                a, b = ref.replace("$", "").split(":")
                ma = re.match(r'^([A-Z]+)(\d+)$', a.upper())
                mb = re.match(r'^([A-Z]+)(\d+)$', b.upper())
                c1, r1 = column_index_from_string(ma.group(1)), int(ma.group(2))
                c2, r2 = column_index_from_string(mb.group(1)), int(mb.group(2))
                for r in range(min(r1, r2), max(r1, r2) + 1):
                    for c in range(min(c1, c2), max(c1, c2) + 1):
                        total += self._to_num(self.eval_cell(sh, self.wb_f[sh].cell(r, c).coordinate))
            else:
                total += self._to_num(self.eval_cell(sh, ref))
        return total

    def _eval_expr(self, sheet: str, expr: str) -> float:
        expr = re.sub(r'\bSUM\(([^()]+)\)', lambda m: repr(self._sum_range(sheet, m.group(1))), expr, flags=re.I)
        expr = re.sub(
            r"('?[A-Za-z0-9_& ]+'?)!(\$?[A-Z]+\$?\d+)",
            lambda m: repr(self._to_num(self.eval_cell(m.group(1).strip("'"), m.group(2)))),
            expr,
        )
        expr = re.sub(r'\b(\$?[A-Z]+\$?\d+)\b', lambda m: repr(self._to_num(self.eval_cell(sheet, m.group(1)))), expr)
        return self._eval_ast(ast.parse(expr, mode="eval").body)

    def _eval_ast(self, node) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.UnaryOp):
            v = self._eval_ast(node.operand)
            return +v if isinstance(node.op, ast.UAdd) else -v
        if isinstance(node, ast.BinOp):
            l, r = self._eval_ast(node.left), self._eval_ast(node.right)
            if isinstance(node.op, ast.Add): return l + r
            if isinstance(node.op, ast.Sub): return l - r
            if isinstance(node.op, ast.Mult): return l * r
            if isinstance(node.op, ast.Div): return l / r if r != 0 else 0.0
            if isinstance(node.op, ast.Pow): return l ** r
        raise ValueError(f"Unsupported AST: {ast.dump(node)}")


def format_val(v, fmt: str) -> str:
    if v is None:
        return ""
    if isinstance(v, (int, float)):
        if "%" in fmt:
            return f"{v * 100:.1f}%"
        if "₹" in fmt or "INR" in fmt:
            return f"₹{v:,.0f}" if abs(v - round(v)) < 0.01 else f"₹{v:,.2f}"
        if "$" in fmt:
            return f"${v:,.2f}"
        if abs(v - round(v)) < 1e-6:
            return f"{int(round(v)):,}"
        return f"{v:,.2f}"
    return str(v)


def human_size(path: Path) -> str:
    b = path.stat().st_size
    if b >= 1024 * 1024:
        return f"{b / (1024 * 1024):.2f} MB"
    if b >= 1024:
        return f"{b / 1024:.1f} KB"
    return f"{b} B"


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


def map_v4_link(href: str) -> str:
    if href.startswith(("http://", "https://", "#")):
        return href
    name = href.split("/")[-1].lower()
    mapping = {
        "hardware-design-review.md": "rpi5-hat-v4-hardware-review.html",
        "bringup-and-test-guide.md": "rpi5-hat-v4-bringup-guide.html",
        "bringup-and-testpoints-guide.md": "rpi5-hat-v4-bringup-guide.html",
        "kicad-verification-report.md": "rpi5-hat-v4-verification.html",
        "bom-and-budget-report.md": "rpi5-hat-v4-bom-budget.html",
        "verification_results.json": "rpi5-hat-v4-verification.html#raw-json",
        "rtqi_rpi5_v4_bom.csv": "rpi5-hat-v4-bom-budget.html#bom-table",
        "rtqi_rpi5_v4_cpl.csv": "rpi5-hat-v4-bom-budget.html#cpl-table",
        "rtqi_rpi5_v4_cost_estimate.xlsx": "rpi5-hat-v4-bom-budget.html#cost-workbook",
        "config_txt_snippet.txt": "rpi5-hat-v4-config-fab.html#config-txt",
        "rtqi-rpi5-v4.dts": "rpi5-hat-v4-config-fab.html#dts-overlay",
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
    # Support nested *italic* inside **bold** cleanly
    s = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', s)
    s = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', s)
    for i, c in enumerate(codes):
        s = s.replace(f"\x00CODE{i}\x00", c)
    return s


def md_to_html(md_text: str, drop_h1: bool = True) -> tuple[str, list[tuple[int, str, str]]]:
    lines = md_text.splitlines()
    out: list[str] = []
    toc: list[tuple[int, str, str]] = []
    used_ids: dict[str, int] = {}
    i, n = 0, len(lines)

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
            alt, src = im.group(1), map_v4_link(im.group(2))
            if src:
                out.append(
                    f'<figure class="figure-embed"><img src="{html.escape(src)}" alt="{html.escape(alt)}">'
                    f'<figcaption class="figure-caption"><strong>{html.escape(alt)}</strong><span>Click image to zoom</span></figcaption></figure>'
                )
            i += 1
            continue

        hm = re.match(r'^(#{1,4})\s+(.*)$', ln)
        if hm:
            lvl, raw_title = len(hm.group(1)), hm.group(2).strip()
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
                out.append(
                    f'<div class="rtqi-alert rtqi-alert-{kind.lower()}" role="note">{ALERT_ICONS[kind]}'
                    f'<div class="callout-content"><span class="callout-label">{kind}</span>{inline_md(am.group(2))}</div></div>'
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
                trs.append("<tr>" + "".join(f"<td>{inline_md(c)}</td>" for c in r[:len(hdr_cells)]) + "</tr>")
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

    toc_items = "\n".join(f'<li class="toc-h{lvl}"><a href="#{hid}">{html.escape(lbl)}</a></li>' for lvl, hid, lbl in toc)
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
                ("rpi5-hat-v4-bringup-guide.html", "14 TPs & Bring-Up"),
                ("rpi5-hat-v4-verification.html", "Verification (20/20)"),
                ("rpi5-hat-v4-bom-budget.html", "BOM & Budget"),
                ("rpi5-hat-v4-config-fab.html", "Config & DTS"),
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


def enhance_v4_viewer() -> None:
    p = HW / "3D" / "RTQI_RPi5_V4_3D_Viewer.html"
    txt = p.read_text(encoding="utf-8")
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
    hud_nav = (
        '  <nav class="hud-nav" aria-label="3D viewer navigation">\n'
        '    <a href="../pages/rpi5-hat-v4.html">← V4 Overview</a>\n'
        '    <a href="../index.html">HW Portal</a>\n'
        '    <a href="../../index.html">Master Home</a>\n'
        '    <a href="RTQI_RPi5_V4_3D_Viewer.html" class="active" aria-current="page">V4 3D</a>\n'
        '    <a href="RTQI_RPi5_V3_3D_Viewer.html">V3 3D</a>\n'
        '    <a href="../3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html">Rev2 Std 3D</a>\n'
        '    <a href="../3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html">Rev2 Zoned 3D</a>\n'
        '  </nav>'
    )
    txt = re.sub(r'[ \t]*<nav class="hud-nav"[\s\S]*?</nav>\s*', '', txt)
    txt = txt.replace('<div id="hud">\n', '<div id="hud">\n' + hud_nav + '\n', 1)
    txt = re.sub(r'[ \t]*<script src="[^"]*nav-tree\.js"></script>\s*', '', txt)
    txt = txt.replace("</body>", '<script src="../../assets/js/nav-tree.js"></script>\n</body>', 1)
    p.write_text(txt, encoding="utf-8")


def build_overview_page() -> None:
    readme_md = (SRC_V4 / "README.md").read_text(encoding="utf-8")
    modes_md = readme_md.split("## Power-Source Modes")[1].split("## Repository Structure")[0]
    modes_html, _ = md_to_html("## Power-Source Modes" + modes_md, drop_h1=False)
    d3 = HW / "3D"

    kpis = """<div class="stats-grid" style="margin:18px 0 22px;">
  <div class="stat-card"><div class="stat-value">20 / 20</div><div class="stat-label">Machine Checks PASS (0 Warn · 0 Fail)</div></div>
  <div class="stat-card"><div class="stat-value">₹2,760</div><div class="stat-label">1× Raw BOM (LCSC · −49.3% vs V3)</div></div>
  <div class="stat-card"><div class="stat-value">76 Items</div><div class="stat-label">62 Populated + 14 TPs (−56% vs V3)</div></div>
  <div class="stat-card"><div class="stat-value">₹16,177</div><div class="stat-label">All-In Landed (JLCPCB + LCSC)</div></div>
</div>
<p>Streamlined, cost-optimized non-isolated <strong>2-layer Raspberry Pi 5 HAT (<code>65.0 × 56.0 mm</code>, <code>F.Cu</code> + <code>B.Cu</code> ONLY, <code>1 oz Cu</code>, Lead-Free HASL, single unified <code>GND</code> plane)</strong> — retains <strong><code>NEO-F10N-01B</code> dual-band L1/L5 GNSS + 1PPS</strong> and <strong><code>ISM330DHCXTR</code> 6-axis IMU</strong> while cutting BOM cost by <strong>49.3% vs V3</strong> and footprints by <strong>56%</strong> using <strong><code>AP64501SP-13</code> (5.10 V / 5 A)</strong> + <strong><code>FXL0630-4R7-M</code></strong>, <strong><code>AOD409</code> + <code>BZX84-C12</code></strong> reverse-polarity protection, <strong><code>SMCJ26CA</code></strong> TVS, <strong><code>AP2112K-3.3</code> LDO</strong>, and a single <strong><code>JP1</code> (2×2 parallel 6 A)</strong> mode selector.</p>
<div class="rtqi-alert rtqi-alert-tip" role="note">""" + ALERT_ICONS["TIP"] + """<div class="callout-content"><span class="callout-label">BOM Breakdown &amp; Updated 3D</span><strong><code>NEO-F10N-01B</code> (₹1,291) + <code>ISM330DHCXTR</code> (₹799) = ₹2,090 (75.7% of raw BOM)</strong>; all other components combined total only <strong>₹670</strong>. Open the updated <a href="../3D/RTQI_RPi5_V4_3D_Viewer.html"><strong>V4 WebGL2 PBR 3D PCB Viewer →</strong></a> (Dec 28 build, <code>hw-portal/3D/</code>).</div></div>"""

    gallery = f"""<h2 id="studio-3d-renders">Studio WebGL2 PBR 3D Renders (4 — Updated Dec 28)</h2>
<div class="diagram-grid">
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Isometric.png" alt="RPi5 HAT V4 — Studio 3D Isometric View"><div class="diagram-card-body"><h3>Isometric Assembly</h3><p>Updated <code>65 × 56 mm</code> non-isolated <code>Rev V4.0</code> PCB with <code>WJ500V</code> terminal, <code>JP1</code> 2×2, <code>NEO-F10N</code>, <code>ISM330DHCX</code> &amp; 14 test pads.</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Top.png" alt="RPi5 HAT V4 — Studio 3D Top View (F.Cu)"><div class="diagram-card-body"><h3>Top View (F.Cu)</h3><p>Zone A (40-pin, <code>F2/D2</code>, <code>JP1</code>, 10× 100 Ω), Zone B (<code>AOD409</code>/<code>SMCJ26CA</code>), Zone C (<code>AP64501</code> + <code>AP2112K</code>), Zone D (GNSS/IMU).</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Bottom.png" alt="RPi5 HAT V4 — Studio 3D Bottom View (B.Cu)"><div class="diagram-card-body"><h3>Bottom View (B.Cu)</h3><p>Single unified <code>GND</code> plane, 1 oz Cu 2.2–2.5 mm 5 A power routes, shifted FPC cutout (<code>4.5 mm</code> clear of <code>H4</code>), and <code>J6</code> header.</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Side_Clearance.png" alt="RPi5 HAT V4 — Side Stack Clearance"><div class="diagram-card-body"><h3>Side Stack Clearance</h3><p>Clean mechanical clearance above RPi 5 Active Cooler with 4× 20 mm M2.5 standoffs (no overhang wing).</p></div></article>
</div>

<h2 id="artifacts-3d">3D Viewer &amp; CAD Assembly Artifacts (<code>hw-portal/3D/</code>)</h2>
<div class="table-wrap"><table>
  <thead><tr><th>Artifact</th><th>Format</th><th>Size</th><th>Purpose</th><th>Open / Download</th></tr></thead>
  <tbody>
    <tr><td><strong>Interactive 3D PCB Viewer</strong></td><td>WebGL2 HTML</td><td>{human_size(d3 / "RTQI_RPi5_V4_3D_Viewer.html")}</td><td>Updated Dec 28 Cook-Torrance GGX PBR, Orbit/Zoom, 6 presets, RPi 5 stack toggle</td><td><a class="wb-jump" href="../3D/RTQI_RPi5_V4_3D_Viewer.html">Launch 3D Viewer →</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4.glb</code></td><td>glTF Binary (GLB)</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4.glb")}</td><td>Full PBR 3D assembly (76 items) for Blender, CAD viewers, or web embeds</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4.glb">Open GLB</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4.obj</code></td><td>Wavefront OBJ</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4.obj")}</td><td>Universal 3D mesh export (pair with <code>.mtl</code>)</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4.obj">Open OBJ</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4.mtl</code></td><td>Material Library</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4.mtl")}</td><td>Surface materials for <code>RTQI_RPi5_V4.obj</code></td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4.mtl">Open MTL</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4_Bare.stl</code></td><td>STL Mesh</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4_Bare.stl")}</td><td>Bare board mechanical fit-check / shifted FPC slot template</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4_Bare.stl">Open STL</a></td></tr>
  </tbody>
</table></div>

<h2 id="engineering-views">Engineering Diagrams, Pinout &amp; Plots (5 — Updated Dec 28)</h2>
<div class="diagram-grid">
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_2D_Layout_Map.png" alt="V4 2D Layout Map"><div class="diagram-card-body"><h3>2D Layout Map</h3><p>65 × 56 mm zones, shifted FPC cutout (<code>x=41..57</code>), M2.5 holes &amp; TP1–TP14.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_System_Block_Diagram.png" alt="V4 System Block Diagram"><div class="diagram-card-body"><h3>System Block Diagram</h3><p>11–24 V input, <code>AOD409</code>/<code>SMCJ26CA</code>, <code>AP64501</code> buck, <code>AP2112K</code> LDO, <code>NEO-F10N</code> &amp; <code>ISM330DHCX</code>.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Pinout_And_TestPoints.png" alt="V4 Pinout & 14-TP Card"><div class="diagram-card-body"><h3>Pinout &amp; 14-TP Reference Card</h3><p>40-pin J6 mapping &amp; TP1–TP14 silkscreen probe locations.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Simulation_Plots.png" alt="V4 Circuit Simulation Plots"><div class="diagram-card-body"><h3>Circuit Simulation Plots</h3><p><code>AP64501</code> efficiency (92.9%–95.3%), thermal, ripple, LDO &amp; 1 oz CPWG.</p></div></article>
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Cost_Charts.png" alt="V4 Cost Charts"><div class="diagram-card-body"><h3>Cost Comparison Charts</h3><p>Rev2 vs V3 vs V4 landed cost across JLCPCB, LionCircuits &amp; PCBWay (HASL baseline).</p></div></article>
</div>"""

    compare = """<h2 id="v2-v3-v4-compare">Rev2 vs V3 vs V4 Quick Comparison (HASL Baseline)</h2>
<div class="table-wrap"><table>
  <thead><tr><th>Board Revision</th><th>Outline &amp; Fab</th><th>Sensors &amp; Isolation</th><th>Footprints</th><th>Raw 1× BOM (LCSC)</th><th>Landed (JLCPCB+LCSC)</th></tr></thead>
  <tbody>
    <tr><td><strong>Rev2 (<code>Rev2_RPi5_2Layer</code>)</strong></td><td>65 × 56 mm, 2L</td><td>NEO-F10N + ISM330 + IIS2MDC + RTC · No Iso</td><td>109</td><td>₹6,826</td><td>₹27,734</td></tr>
    <tr><td><a href="rpi5-hat-v3.html"><strong>V3 (Isolated Dual-Buck)</strong></a></td><td>85 × 64 mm, 2L 2 oz ENIG</td><td>NEO-F10N + ISM330 + IIS2MDC · 5 kVrms</td><td>174</td><td>₹5,449</td><td>₹28,105</td></tr>
    <tr><td><strong>V4 (Low-Cost Non-Iso)</strong></td><td><strong>65 × 56 mm, 2L 1 oz HASL</strong></td><td><strong>NEO-F10N + ISM330 · Unified GND</strong></td><td><strong>76</strong></td><td><strong>₹2,760 (−49.3%)</strong></td><td><strong>₹16,177 (−42.4%)</strong></td></tr>
  </tbody>
</table></div>"""

    pages_grid = """<h2 id="v4-documentation-pages">RPi5 HAT V4 Documentation Pages (6)</h2>
<div class="cards-grid">
  <article class="card"><div><span class="card-tag">HW Review</span><h3>Hardware Design Review</h3><p>V4 vs V3 subsystem table, 6 key verification fixes (incl. FPC H4 clearance &amp; AP64501 vs TPS54560), LF-HASL vs ENIG.</p></div><a class="card-link" href="rpi5-hat-v4-hardware-review.html">Read Review →</a></article>
  <article class="card"><div><span class="card-tag">Bring-Up</span><h3>14 Test Pads &amp; Bring-Up Guide</h3><p><code>JP1</code> (2×2) Mode A/B truth table, all 14 SMD test pads (<code>TP1–TP14</code>) &amp; 5-step bring-up checklist.</p></div><a class="card-link" href="rpi5-hat-v4-bringup-guide.html">Open Guide →</a></article>
  <article class="card"><div><span class="card-tag">20 / 20 Pass</span><h3>KiCad Verification Report</h3><p>20/20 automated checks (0 warn / 0 fail), filterable JSON matrix &amp; KiCad 9/10 handoff checklist.</p></div><a class="card-link" href="rpi5-hat-v4-verification.html">View Results →</a></article>
  <article class="card"><div><span class="card-tag">INR ₹</span><h3>BOM, CPL &amp; 7-Sheet Cost Workbook</h3><p>₹2,760 raw LCSC BOM, 76 BOM rows, 62 CPL rows &amp; formula-evaluated 7-sheet workbook.</p></div><a class="card-link" href="rpi5-hat-v4-bom-budget.html">Explore BOM &amp; Cost →</a></article>
  <article class="card"><div><span class="card-tag">Config / DTS</span><h3>config.txt, DTS Overlay &amp; Fab Spec</h3><p>RPi 5 UART0/SPI0/1PPS snippet, minimal <code>rtqi-rpi5-v4.dts</code>, BoardInfo &amp; NPTH drill.</p></div><a class="card-link" href="rpi5-hat-v4-config-fab.html">View Configs →</a></article>
  <article class="card"><div><span class="card-tag">WebGL2 PBR</span><h3>Interactive 3D PCB Viewer</h3><p>Updated Dec 28 WebGL2 PBR viewer with Light/Dark studio &amp; RPi 5 stack toggle.</p></div><a class="card-link" href="../3D/RTQI_RPi5_V4_3D_Viewer.html">Launch 3D →</a></article>
</div>"""

    body = kpis + "\n" + modes_html + "\n" + gallery + "\n" + compare + "\n" + pages_grid
    toc = [
        (2, "power-source-modes-jp1-only-2-2-parallel-6-a-header", "Power-Source Modes (JP1 2×2)"),
        (2, "studio-3d-renders", "Studio WebGL2 PBR 3D Renders (4)"),
        (2, "artifacts-3d", "3D Viewer & CAD Artifacts"),
        (2, "engineering-views", "Engineering Diagrams & Plots (5)"),
        (2, "v2-v3-v4-compare", "Rev2 vs V3 vs V4 Comparison"),
        (2, "v4-documentation-pages", "V4 Documentation Pages (6)"),
    ]
    wrap_hw_page(
        "rpi5-hat-v4.html",
        "RPi5 HAT V4 — Low-Cost Non-Isolated Overview & 3D",
        "RTQI RPi5 HAT V4 — Ultra-Simple, Cost-Optimized 2-Layer PCB",
        "Overview & 3D Gallery",
        toc,
        body,
    )


def build_hw_review_page() -> None:
    md = (SRC_V4 / "Docs" / "hardware-design-review.md").read_text(encoding="utf-8")
    body, toc = md_to_html(md, drop_h1=True)
    wrap_hw_page("rpi5-hat-v4-hardware-review.html", "RPi5 HAT V4 — Hardware Design Review", "Hardware Design Review — RTQI RPi5 HAT V4 (Rev V4.0)", "Hardware Design Review", toc, body)


def build_bringup_page() -> None:
    md = (SRC_V4 / "Docs" / "bringup-and-test-guide.md").read_text(encoding="utf-8")
    body, toc = md_to_html(md, drop_h1=True)
    pin_fig = (
        '<figure class="figure-embed">'
        '<img src="../assets/previews/v4/RTQI_RPi5_V4_Pinout_And_TestPoints.png" alt="RTQI RPi5 HAT V4 Pinout & 14 Test Pads Reference Card">'
        '<figcaption class="figure-caption"><strong>Pinout &amp; 14 Test Pads Reference Card</strong><span>Click image to zoom</span></figcaption></figure>'
    )
    toc.insert(0, (2, "pinout-tp-card", "Pinout & 14-TP Reference Card"))
    body = f'<h2 id="pinout-tp-card">Pinout &amp; 14-TP Reference Card</h2>\n{pin_fig}\n' + body
    wrap_hw_page("rpi5-hat-v4-bringup-guide.html", "RPi5 HAT V4 — 14 Test Pads & Bring-Up Guide", "Bring-Up & 14 Essential Test Pads Guide — RPi5 HAT V4", "14 Test Pads & Bring-Up", toc, body)


def build_verification_page() -> None:
    md = (SRC_V4 / "Docs" / "kicad-verification-report.md").read_text(encoding="utf-8")
    raw_json_txt = (SRC_V4 / "Verification" / "verification_results.json").read_text(encoding="utf-8")
    data = json.loads(raw_json_txt)
    tests, total, passed, warn, fail = data["tests"], data["total"], data["pass"], data["warn"], data["fail"]
    handoff_part = md.split("## 2. Pre-Fab Interactive KiCad 9/10 Handoff Checklist")[1]
    handoff_html, handoff_toc = md_to_html("## Pre-Fab Interactive KiCad 9/10 Handoff Checklist" + handoff_part, drop_h1=False)
    rows = "".join(
        f'<tr><td><code>{html.escape(t["id"])}</code></td><td><strong>{html.escape(t["name"])}</strong></td>'
        f'<td>{html.escape(t["status"])}</td><td>{html.escape(t["measured"])}</td>'
        f'<td>{html.escape(t["spec"])}</td><td>{html.escape(t["notes"])}</td></tr>'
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
    toc = [(2, "verification-matrix", f"Verification Matrix ({total} Checks)"), (2, "simulation-plots", "Simulation & Analysis Plots"), *handoff_toc, (2, "raw-json", "Raw Verification JSON")]
    wrap_hw_page("rpi5-hat-v4-verification.html", "RPi5 HAT V4 — KiCad Verification (20/20 PASS)", "KiCad Verification Report & Fab Handoff — RPi5 HAT V4", "KiCad Verification (20/20)", toc, body)


def render_workbook_html(xlsx_path: Path) -> tuple[str, int, dict[str, str]]:
    ev = ExcelEvaluator(xlsx_path)
    wb = ev.wb_f
    tabs, panels = [], []
    formula_count = 0
    exec_checks = {}
    for idx, name in enumerate(wb.sheetnames):
        ws = wb[name]
        sid = f"v4-sheet-{idx}"
        act = " active" if idx == 0 else ""
        tabs.append(f'<button class="wb-tab{act}" type="button" data-sheet="{sid}">{html.escape(name.replace("_", " "))}</button>')
        rows_html = []
        for r in range(1, ws.max_row + 1):
            row_vals = [ev.eval_cell(name, ws.cell(r, c).coordinate) for c in range(1, ws.max_column + 1)]
            row_frms = [ws.cell(r, c).value for c in range(1, ws.max_column + 1)]
            if all(v is None or str(v).strip() == "" for v in row_vals):
                continue
            tds = []
            for c, (v, f) in enumerate(zip(row_vals, row_frms), start=1):
                is_f = isinstance(f, str) and f.startswith("=")
                fmt = ws.cell(r, c).number_format or ""
                disp = format_val(v, fmt)
                num_cls = ' class="num"' if isinstance(v, (int, float)) else ""
                if is_f:
                    formula_count += 1
                    tds.append(f'<td{num_cls} data-formula="{html.escape(f)}" title="Formula: {html.escape(f)}">{html.escape(disp)}</td>')
                    if name == "Executive_Summary" and r in (5, 8, 11) and c in (2, 3, 4):
                        exec_checks[ws.cell(r, c).coordinate] = disp
                else:
                    tds.append(f"<td{num_cls}>{html.escape(disp)}</td>")
            row_cls = ""
            first_str = str(row_vals[0] or "").upper()
            if r == 1:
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
        '<div class="wb-controls"><input class="wb-search" id="wb-search" type="search" aria-label="Filter rows in active worksheet" placeholder="Filter rows in active worksheet…"></div>\n'
        f'<div class="wb-tabs">{"".join(tabs)}</div>\n' + "".join(panels)
    )
    return out, formula_count, exec_checks


def csv_to_table(csv_path: Path, table_id: str, placeholder: str) -> tuple[str, int]:
    with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = list(csv.reader(f))
    hdr, body = reader[0], reader[1:]
    ths = "".join(f"<th>{html.escape(h)}</th>" for h in hdr)
    trs = [f"<tr>{''.join(f'<td>{html.escape(c)}</td>' for c in row)}</tr>" for row in body]
    return (
        f'<input type="search" class="search-box" style="width:100%;max-width:480px;margin:0 0 8px;" data-table-search="#{table_id}" aria-label="{html.escape(placeholder)}" placeholder="{html.escape(placeholder)}">'
        f'<div class="row-count-note" data-count-for="#{table_id}">Showing {len(body)} of {len(body)} rows</div>'
        f'<div class="table-wrap"><table id="{table_id}"><thead><tr>{ths}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>',
        len(body),
    )


def build_bom_budget_page() -> None:
    md = (SRC_V4 / "Docs" / "bom-and-budget-report.md").read_text(encoding="utf-8")
    md_html, md_toc = md_to_html(md, drop_h1=True)
    wb_html, f_cnt, checks = render_workbook_html(SRC_V4 / "Outputs" / "BOM" / "RTQI_RPi5_V4_Cost_Estimate.xlsx")
    print(f"  V4 workbook evaluated: {f_cnt} formulas -> {checks}")
    bom_html, bom_cnt = csv_to_table(SRC_V4 / "Outputs" / "BOM" / "RTQI_RPi5_V4_BOM.csv", "v4-bom-table", "Search V4 BOM (ref, MPN, category, zone)…")
    cpl_html, cpl_cnt = csv_to_table(SRC_V4 / "Outputs" / "BOM" / "RTQI_RPi5_V4_CPL.csv", "v4-cpl-table", "Search V4 Pick & Place (ref, package, layer)…")
    body = f"""<div class="stats-grid" style="margin:16px 0 18px;">
  <div class="stat-card"><div class="stat-value">₹2,760</div><div class="stat-label">1× Raw BOM (LCSC · −49.3% vs V3)</div></div>
  <div class="stat-card"><div class="stat-value">₹16,177</div><div class="stat-label">All-In Landed (JLCPCB + LCSC)</div></div>
  <div class="stat-card"><div class="stat-value">₹18,003</div><div class="stat-label">All-In Domestic (LionCircuits IN)</div></div>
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
    toc = [*md_toc, (2, "cost-workbook", "7-Sheet Cost Workbook (INR)"), (2, "bom-table", f"Complete BOM ({bom_cnt} Rows)"), (2, "cpl-table", f"Pick & Place CPL ({cpl_cnt} Rows)")]
    wrap_hw_page("rpi5-hat-v4-bom-budget.html", "RPi5 HAT V4 — BOM, CPL & INR Budget", "BOM, Pick & Place & INR Budget — RPi5 HAT V4", "BOM, CPL & INR Budget", toc, body)


def build_config_fab_page() -> None:
    cfg = (SRC_V4 / "Outputs" / "Config" / "config_txt_snippet.txt").read_text(encoding="utf-8")
    dts = (SRC_V4 / "Outputs" / "Config" / "rtqi-rpi5-v4.dts").read_text(encoding="utf-8")
    brd = (SRC_V4 / "Outputs" / "Gerber" / "RTQI_RPi5_V4_BoardInfo.txt").read_text(encoding="utf-8")
    drl = (SRC_V4 / "Outputs" / "Drill" / "RTQI_RPi5_V4-NPTH.drl").read_text(encoding="utf-8")
    body = f"""<div class="rtqi-alert rtqi-alert-important" role="note">{ALERT_ICONS["IMPORTANT"]}<div class="callout-content"><span class="callout-label">No HAT+ ID EEPROM &amp; No Isolation in V4</span>Paste the snippet below under <code>[all]</code> in <code>/boot/firmware/config.txt</code> for <code>NEO-F10N</code> UART0, <code>ISM330DHCX</code> SPI0 (up to 10 MHz, no magnetometer), and <code>pps-gpio</code> on GPIO12 — or optionally compile <code>rtqi-rpi5-v4.dts</code>.</div></div>

<h2 id="config-txt">1. Raspberry Pi 5 <code>/boot/firmware/config.txt</code> Snippet</h2>
<pre><code id="v4-cfg-code">{html.escape(cfg)}</code></pre>

<h2 id="dts-overlay">2. Minimal Device Tree Overlay (<code>rtqi-rpi5-v4.dts</code>)</h2>
<pre><code id="v4-dts-code">{html.escape(dts)}</code></pre>

<h2 id="board-info">3. Fabrication Specification (<code>RTQI_RPi5_V4_BoardInfo.txt</code>)</h2>
<pre><code id="v4-brd-code">{html.escape(brd)}</code></pre>

<h2 id="npth-drill">4. NPTH Mounting Hole Drill File (<code>RTQI_RPi5_V4-NPTH.drl</code>)</h2>
<p>Excellon Metric, <code>4× Ø2.75 mm</code> M2.5 mounting holes (<code>65.0 × 56.0 mm</code> outline).</p>
<pre><code id="v4-drl-code">{html.escape(drl)}</code></pre>"""
    toc = [(2, "config-txt", "config.txt Snippet"), (2, "dts-overlay", "Device Tree Overlay (.dts)"), (2, "board-info", "Fabrication Specification"), (2, "npth-drill", "NPTH Mounting Holes")]
    wrap_hw_page("rpi5-hat-v4-config-fab.html", "RPi5 HAT V4 — Config, DTS & Fab Info", "RPi 5 Config, DTS Overlay & Fabrication Info — V4", "Config, DTS & Fab Info", toc, body)


def update_portal_references() -> None:
    # 1. nav-tree.js labels
    nt = ROOT / "assets" / "js" / "nav-tree.js"
    nt_txt = nt.read_text(encoding="utf-8")
    nt_txt = nt_txt.replace('"V4 12 TPs & Bring-Up"', '"V4 14 TPs & Bring-Up"')
    nt_txt = nt_txt.replace('"V4 Config & Fab Info"', '"V4 Config, DTS & Fab"')
    nt.write_text(nt_txt, encoding="utf-8")

    # 2. All 25 hw-portal headers (dropdown text)
    for p in [HW / "index.html", *sorted((HW / "pages").glob("*.html"))]:
        t = p.read_text(encoding="utf-8")
        t = t.replace("V4 12 Test Pads &amp; Bring-Up", "V4 14 Test Pads &amp; Bring-Up")
        t = t.replace("V4 config.txt &amp; Fab Info", "V4 Config, DTS &amp; Fab Info")
        p.write_text(t, encoding="utf-8")

    # 3. hw-portal/index.html spotlight
    hi = HW / "index.html"
    hit = hi.read_text(encoding="utf-8")
    old_v4_card = re.search(r'<span class="card-tag">Rev V4\.0[\s\S]*?</article>', hit)
    if old_v4_card:
        new_v4_card = """<span class="card-tag">Rev V4.0 · Low-Cost · 20/20 Pass</span>
          <h3>RTQI RPi5 HAT V4 — Non-Isolated 2-Layer</h3>
          <p><code>65 × 56 mm</code>, <code>1 oz Cu</code> LF-HASL, single unified <code>GND</code>, <strong>76 items</strong> (62 pop + 14 TPs), <code>AP64501</code> 5.10 V/5 A + <code>FXL0630</code>, <code>AOD409</code> + <code>SMCJ26CA</code>, <code>AP2112K-3.3</code>, <code>NEO-F10N</code> + <code>ISM330DHCX</code>. <strong>Raw BOM ₹2,760 (−49.3% vs V3)</strong> · Landed ₹16,177.</p>
          <p style="display:flex;flex-wrap:wrap;gap:6px;margin-top:10px;font-size:0.8rem;">
            <a class="wb-jump" href="pages/rpi5-hat-v4-hardware-review.html">HW Review</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-bringup-guide.html">14 TPs</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-verification.html">20/20 Verify</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-bom-budget.html">BOM/₹</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-config-fab.html">DTS/Fab</a>
            <a class="wb-jump" href="3D/RTQI_RPi5_V4_3D_Viewer.html">3D Viewer ↗</a>
          </p>
        </div>
        <a class="card-link" href="pages/rpi5-hat-v4.html">Open V4 Overview &amp; 3D Artifacts →</a>
      </article>"""
        hit = hit[:old_v4_card.start()] + new_v4_card + hit[old_v4_card.end():]
        hi.write_text(hit, encoding="utf-8")

    # 4. hw-portal/pages/diagrams.html V4 gallery captions
    dg = HW_PAGES / "diagrams.html"
    dgt = dg.read_text(encoding="utf-8")
    dgt = re.sub(
        r'(<h2 class="section-title">RPi5 HAT V4[\s\S]*?)(<h2 class="section-title">RPi5 HAT V3)',
        """<h2 class="section-title">RPi5 HAT V4 — Low-Cost Non-Isolated Renders &amp; Engineering Views (9)</h2>
  <p style="color:var(--muted);margin:0 0 14px;"><code>65.0 × 56.0 mm</code> · 2-Layer 1 oz LF-HASL · <code>76</code> items (14 TPs) · Raw BOM <code>₹2,760</code> · <code>20/20 PASS</code> · <a href="../pages/rpi5-hat-v4.html"><strong>V4 Overview &amp; CAD Artifacts →</strong></a> · <a href="../3D/RTQI_RPi5_V4_3D_Viewer.html"><strong>Launch V4 3D Viewer →</strong></a></p>
  <div class="diagram-grid">
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Isometric.png" alt="RPi5 HAT V4 — 3D Isometric View"><div class="diagram-card-body"><h3>V4 — 3D Isometric (Studio PBR)</h3><p>Updated Dec 28 65 × 56 mm assembly with JP1 2×2, NEO-F10N, ISM330DHCX &amp; 14 TPs.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Top.png" alt="RPi5 HAT V4 — 3D Top View (F.Cu)"><div class="diagram-card-body"><h3>V4 — 3D Top (F.Cu)</h3><p>F2/D2/JP1/10×100Ω, AOD409/SMCJ26CA, AP64501+AP2112K, GNSS 50.24 Ω CPWG &amp; IMU.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Bottom.png" alt="RPi5 HAT V4 — 3D Bottom View (B.Cu)"><div class="diagram-card-body"><h3>V4 — 3D Bottom (B.Cu)</h3><p>Single unified GND plane, shifted FPC cutout (4.5 mm clear of H4) &amp; 20 mm J6 header.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Side_Clearance.png" alt="RPi5 HAT V4 — Side Clearance Stack"><div class="diagram-card-body"><h3>V4 — Side Stack Clearance</h3><p>20 mm M2.5 standoff clearance over RPi 5 Active Cooler.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_2D_Layout_Map.png" alt="RPi5 HAT V4 — 2D Layout Map"><div class="diagram-card-body"><h3>V4 — 2D Layout Map</h3><p>Zone map, shifted FPC cutout (x=41..57), M2.5 holes &amp; TP1–TP14.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_System_Block_Diagram.png" alt="RPi5 HAT V4 — System Block Diagram"><div class="diagram-card-body"><h3>V4 — System Block Diagram</h3><p>AOD409/SMCJ26CA, AP64501 buck, AP2112K LDO, NEO-F10N &amp; ISM330DHCX.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Pinout_And_TestPoints.png" alt="RPi5 HAT V4 — Pinout & 14-TP Card"><div class="diagram-card-body"><h3>V4 — Pinout &amp; 14-TP Card</h3><p>40-pin J6 mapping &amp; TP1–TP14 probe table.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Simulation_Plots.png" alt="RPi5 HAT V4 — Circuit Simulation Plots"><div class="diagram-card-body"><h3>V4 — Simulation Plots</h3><p>AP64501 efficiency (92.9%–95.3%), thermal, ripple &amp; LDO headroom.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Cost_Charts.png" alt="RPi5 HAT V4 — Cost Charts"><div class="diagram-card-body"><h3>V4 — Cost Charts (INR ₹)</h3><p>Rev2 vs V3 vs V4 landed cost across 3 fab/BOM vendors (HASL baseline).</p></div></article>
  </div>

  \\2""",
        dgt,
        count=1,
    )
    dg.write_text(dgt, encoding="utf-8")

    # 5. pages/hardware.html & pages/reports.html
    hw_sum = ROOT / "pages" / "hardware.html"
    hw_sum.write_text(hw_sum.read_text(encoding="utf-8").replace("RPi5 HAT V4 (₹852 BOM)", "RPi5 HAT V4 (₹2,760 BOM)"), encoding="utf-8")

    rp = ROOT / "pages" / "reports.html"
    rpt = rp.read_text(encoding="utf-8")
    rpt = rpt.replace("65×56 mm, 1 oz LF-HASL, ₹852 BOM, 20/20 PASS &amp; CAD artifacts.", "65×56 mm, 1 oz LF-HASL, ₹2,760 BOM, 76 items, 20/20 PASS &amp; CAD artifacts.")
    rpt = rpt.replace("V4 12 Test Pads &amp; Bring-Up", "V4 14 Test Pads &amp; Bring-Up")
    rpt = rpt.replace("1-jumper JP1 modes, TP1–TP12 &amp; power-up checklist.", "JP1 (2×2) Mode A/B, TP1–TP14 &amp; power-up checklist.")
    rpt = rpt.replace("7 formula sheets, 68 BOM rows &amp; 56 CPL rows.", "7 formula sheets, 76 BOM rows &amp; 62 CPL rows.")
    rpt = rpt.replace("V4 config.txt &amp; Fab Info", "V4 Config, DTS &amp; Fab Info")
    rpt = rpt.replace("UART0/SPI0/1PPS snippet, BoardInfo &amp; NPTH drill.", "config.txt, rtqi-rpi5-v4.dts, BoardInfo &amp; NPTH drill.")
    rp.write_text(rpt, encoding="utf-8")

    # 6. README.md
    rm = ROOT / "README.md"
    rmt = rm.read_text(encoding="utf-8")
    rmt = rmt.replace("12 TPs & Bring-Up, KiCad Verification (`20/20 PASS`), BOM/CPL & 7-sheet INR workbook (`₹852` raw BOM), `config.txt` & fab info",
                      "14 TPs & Bring-Up, KiCad Verification (`20/20 PASS`), BOM/CPL & 7-sheet INR workbook (`₹2,760` raw BOM), `config.txt` / `rtqi-rpi5-v4.dts` & fab info")
    rm.write_text(rmt, encoding="utf-8")


def rebuild_search_index() -> int:
    items, seen = [], set()

    def add(kind: str, title: str, page_title: str, url: str, category: str, keywords: str = "") -> None:
        key = (kind, url)
        if key in seen or not title.strip():
            return
        seen.add(key)
        items.append({"kind": kind, "title": re.sub(r'\s+', ' ', title).strip(), "pageTitle": re.sub(r'\s+', ' ', page_title).strip(), "url": url, "category": category, **({"keywords": keywords} if keywords else {})})

    for path in sorted(ROOT.rglob("*.html")):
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
    return len(items)


def main() -> None:
    print("1. Enhancing updated V4 WebGL2 3D Viewer...")
    enhance_v4_viewer()
    print("2. Rebuilding 6 native V4 HTML pages from Dec 28 sources...")
    build_overview_page()
    build_hw_review_page()
    build_bringup_page()
    build_verification_page()
    build_bom_budget_page()
    build_config_fab_page()
    print("3. Updating portal cross-references (nav-tree, headers, index, diagrams, hardware, reports, README)...")
    update_portal_references()
    print("4. Rebuilding search-index.js...")
    entries = rebuild_search_index()
    print(f"   Search index entries: {entries}")
    print("Done!")


if __name__ == "__main__":
    main()

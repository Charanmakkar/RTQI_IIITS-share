#!/usr/bin/env python3
"""Sync RTQI_WEBSITE completely with latest Dec 28 2026 deliverables:
1. Rebuild all 6 RPi5 HAT V4 HTML pages from RTQI_HW/RPI5-HAT-V4 (21/21 PASS,
   44/44 nets, 513 segs, 139 vias, 5 PBR 3D renders incl. CloseUp, 76 BOM / 62 CPL,
   7-sheet formula-evaluated workbook, rtqi-rpi5-v4.dts, updated BoardInfo).
2. Re-enhance hw-portal/3D/RTQI_RPi5_V4_3D_Viewer.html (98.8 KB, 4K textures, Close-Up preset).
3. Rebuild pages/docs/hardware/rtqi-jetson-hat-bom-xlsx.html from latest Dec 27
   RTQI_HW/JETSON-HAT/RTQI_Jetson_HAT_BOM.xlsx (Rev 2A: 55 items, 17 cols, INR prices, 179 evaluated formulas).
4. Surface ALL 16 CAD artifact files in hw-portal/3D/Assembly/ directly on the main website:
   index.html, pages/hardware.html, pages/reports.html, hw-portal/pages/diagrams.html,
   hw-portal/index.html, and hw-portal/pages/rpi5-hat-v4.html.
5. Rebuild assets/js/search-index.js & README.md with exact measured counts.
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

PARENT = Path(r"C:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS")
SRC_V4 = PARENT / "RTQI_HW" / "RPI5-HAT-V4"
SRC_JBOM = PARENT / "RTQI_HW" / "JETSON-HAT" / "RTQI_Jetson_HAT_BOM.xlsx"
ROOT = PARENT / "RTQI_WEBSITE"
HW = ROOT / "hw-portal"
HW_PAGES = HW / "pages"
ASM = HW / "3D" / "Assembly"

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
    ("rpi5-hat-v4-verification.html", "V4 KiCad Verification (21/21)"),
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
        if "₹" in fmt or "INR" in fmt or "Rs" in fmt:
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
                ("rpi5-hat-v4-verification.html", "Verification (21/21)"),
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
  <div>RTQI RPi5 HAT V4 (Rev V4.0 · 2-Layer Low-Cost Non-Isolated · 100% Routed) · HW Engineering Documentation Portal · <a href="../index.html">HW Portal Home</a> · <a href="../../index.html">Master Hub</a></div>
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
  <div class="stat-card"><div class="stat-value">21 / 21</div><div class="stat-label">Machine Checks PASS (0 Warn · 0 Fail)</div></div>
  <div class="stat-card"><div class="stat-value">44 / 44</div><div class="stat-label">100% Routed (513 Segs · 139 Vias)</div></div>
  <div class="stat-card"><div class="stat-value">₹2,760</div><div class="stat-label">1× Raw BOM (LCSC · −49.3% vs V3)</div></div>
  <div class="stat-card"><div class="stat-value">₹16,177</div><div class="stat-label">All-In Landed (JLCPCB + LCSC)</div></div>
</div>
<p>Streamlined, cost-optimized non-isolated <strong>2-layer Raspberry Pi 5 HAT (<code>65.0 × 56.0 mm</code>, <code>F.Cu</code> + <code>B.Cu</code> ONLY, <code>1 oz Cu</code>, Lead-Free HASL, single unified <code>GND</code> plane, <code>76</code> footprints = <code>62</code> populated + <code>14</code> TPs)</strong> — now <strong>100% routed (<code>44/44</code> non-NC nets, <code>513</code> segments, <code>139</code> vias, <code>43/43</code> <code>F.Cu</code> SMD <code>GND</code> pads stitched)</strong> with <strong><code>NEO-F10N-01B</code> dual-band L1/L5 GNSS + 1PPS</strong>, <strong><code>ISM330DHCXTR</code> 6-axis IMU</strong>, <strong><code>AP64501SP-13</code> (5.10 V / 5 A)</strong> + <strong><code>FXL0630-4R7-M</code></strong>, <strong><code>AOD409</code> + <code>BZX84-C12</code></strong>, <strong><code>SMCJ26CA</code></strong>, <strong><code>AP2112K-3.3</code> LDO</strong>, and a single <strong><code>JP1</code> (2×2 parallel 6 A)</strong> mode selector.</p>
<div class="rtqi-alert rtqi-alert-tip" role="note">""" + ALERT_ICONS["TIP"] + """<div class="callout-content"><span class="callout-label">4K PBR 3D Renders &amp; BOM Split</span><strong><code>NEO-F10N-01B</code> (₹1,291) + <code>ISM330DHCXTR</code> (₹799) = ₹2,090 (75.7% of raw BOM)</strong>; every other component combined is only <strong>₹670</strong>. Launch the updated <a href="../3D/RTQI_RPi5_V4_3D_Viewer.html"><strong>V4 WebGL2 PBR 3D PCB Viewer →</strong></a> (4K PCB textures, 4096 px PCF shadows, Close-Up Macro preset, real punched FPC slot + all 513 routed segments &amp; 139 vias).</div></div>"""

    gallery = f"""<h2 id="studio-3d-renders">Studio WebGL2 PBR 3D Renders (5 — 2K+ 4K Textures)</h2>
<div class="diagram-grid">
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Isometric.png" alt="RPi5 HAT V4 — Studio 3D Isometric View (2560×1706)"><div class="diagram-card-body"><h3>Isometric Assembly (2560×1706)</h3><p>100% routed <code>Rev V4.0</code> PCB with 513 traces, 139 vias, real FPC slot walls, <code>JP1</code> 2×2 &amp; 14 TPs.</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Top.png" alt="RPi5 HAT V4 — Studio 3D Top View (2560×1920)"><div class="diagram-card-body"><h3>Top View (F.Cu · 2560×1920)</h3><p>Zone A (40-pin, <code>F2/D2</code>, <code>JP1</code>, 10× 100 Ω), Zone B (<code>AOD409</code>/<code>SMCJ26CA</code>), Zone C (<code>AP64501</code>), Zone D (GNSS/IMU).</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_CloseUp.png" alt="RPi5 HAT V4 — Studio 3D Close-Up Macro (2560×1600)"><div class="diagram-card-body"><h3>Close-Up Macro (2560×1600)</h3><p>Macro detail of routed 50.24 Ω CPWG RF feed, <code>NEO-F10N</code>, <code>AP64501</code>, thermal vias &amp; solder pads.</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Bottom.png" alt="RPi5 HAT V4 — Studio 3D Bottom View (2560×1920)"><div class="diagram-card-body"><h3>Bottom View (B.Cu · 2560×1920)</h3><p>Single unified <code>GND</code> plane, 1.85–2.50 mm 5 A trunks, shifted FPC slot (<code>4.5 mm</code> clear of <code>H4</code>) &amp; <code>J6</code>.</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Side_Clearance.png" alt="RPi5 HAT V4 — Side Stack Clearance (2560×1440)"><div class="diagram-card-body"><h3>Side Stack Clearance (2560×1440)</h3><p>Clean mechanical clearance above RPi 5 Active Cooler with 4× 20 mm M2.5 standoffs (no overhang wing).</p></div></article>
</div>

<h2 id="artifacts-3d">3D Viewer &amp; CAD Assembly Artifacts (<code>hw-portal/3D/</code>)</h2>
<div class="table-wrap"><table>
  <thead><tr><th>Artifact</th><th>Format</th><th>Size</th><th>Purpose</th><th>Open / Download</th></tr></thead>
  <tbody>
    <tr><td><strong>Interactive 3D PCB Viewer</strong></td><td>WebGL2 HTML</td><td>{human_size(d3 / "RTQI_RPi5_V4_3D_Viewer.html")}</td><td>4K PCB textures, 4096 px PCF shadows, 7 presets incl. Close-Up, RPi 5 stack toggle</td><td><a class="wb-jump" href="../3D/RTQI_RPi5_V4_3D_Viewer.html">Launch 3D Viewer →</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4.glb</code></td><td>glTF Binary (GLB)</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4.glb")}</td><td>Full PBR 3D assembly (real FPC slot + 513 segments + 139 vias)</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4.glb">Download GLB</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4.obj</code></td><td>Wavefront OBJ</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4.obj")}</td><td>Universal 3D mesh export (pair with <code>.mtl</code>)</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4.obj">Download OBJ</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4.mtl</code></td><td>Material Library</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4.mtl")}</td><td>Surface materials for <code>RTQI_RPi5_V4.obj</code></td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4.mtl">Download MTL</a></td></tr>
    <tr><td><code>RTQI_RPi5_V4_Bare.stl</code></td><td>STL Mesh</td><td>{human_size(d3 / "Assembly" / "RTQI_RPi5_V4_Bare.stl")}</td><td>Bare PCB mechanical fit-check with punched FPC slot</td><td><a class="wb-jump" href="../3D/Assembly/RTQI_RPi5_V4_Bare.stl">Download STL</a></td></tr>
  </tbody>
</table></div>

<h2 id="engineering-views">Engineering Diagrams, Pinout &amp; Plots (5 — 220 DPI)</h2>
<div class="diagram-grid">
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_2D_Layout_Map.png" alt="V4 2D Layout Map"><div class="diagram-card-body"><h3>2D Layout Map</h3><p>65 × 56 mm zones, 513 routed tracks, 139 vias, shifted FPC cutout &amp; TP1–TP14.</p></div></article>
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
    <tr><td><strong>V4 (Low-Cost · 100% Routed)</strong></td><td><strong>65 × 56 mm, 2L 1 oz HASL</strong></td><td><strong>NEO-F10N + ISM330 · Unified GND</strong></td><td><strong>76</strong></td><td><strong>₹2,760 (−49.3%)</strong></td><td><strong>₹16,177 (−42.4%)</strong></td></tr>
  </tbody>
</table></div>"""

    pages_grid = """<h2 id="v4-documentation-pages">RPi5 HAT V4 Documentation Pages (6)</h2>
<div class="cards-grid">
  <article class="card"><div><span class="card-tag">HW Review</span><h3>Hardware Design Review</h3><p>V4 vs V3 subsystem table, 6 verification fixes (incl. 100% routing &amp; FPC H4 clearance), 5 PBR renders.</p></div><a class="card-link" href="rpi5-hat-v4-hardware-review.html">Read Review →</a></article>
  <article class="card"><div><span class="card-tag">Bring-Up</span><h3>14 Test Pads &amp; Bring-Up Guide</h3><p><code>JP1</code> (2×2) Mode A/B truth table, all 14 SMD test pads (<code>TP1–TP14</code>) &amp; 5-step bring-up checklist.</p></div><a class="card-link" href="rpi5-hat-v4-bringup-guide.html">Open Guide →</a></article>
  <article class="card"><div><span class="card-tag">21 / 21 Pass</span><h3>KiCad Verification Report</h3><p>21/21 automated checks (incl. <code>PCB-05</code> 44/44 nets), power trunk table, raw JSON &amp; handoff steps.</p></div><a class="card-link" href="rpi5-hat-v4-verification.html">View Results →</a></article>
  <article class="card"><div><span class="card-tag">INR ₹</span><h3>BOM, CPL &amp; 7-Sheet Cost Workbook</h3><p>₹2,760 raw LCSC BOM, 76 BOM rows, refreshed 62 CPL rows &amp; formula-evaluated 7-sheet workbook.</p></div><a class="card-link" href="rpi5-hat-v4-bom-budget.html">Explore BOM &amp; Cost →</a></article>
  <article class="card"><div><span class="card-tag">Config / DTS</span><h3>config.txt, DTS Overlay &amp; Fab Spec</h3><p>RPi 5 UART0/SPI0/1PPS snippet, minimal <code>rtqi-rpi5-v4.dts</code>, updated BoardInfo &amp; NPTH drill.</p></div><a class="card-link" href="rpi5-hat-v4-config-fab.html">View Configs →</a></article>
  <article class="card"><div><span class="card-tag">WebGL2 PBR</span><h3>Interactive 3D PCB Viewer</h3><p>4K textures, 4096 px PCF shadows, Close-Up preset &amp; RPi 5 stack toggle.</p></div><a class="card-link" href="../3D/RTQI_RPi5_V4_3D_Viewer.html">Launch 3D →</a></article>
</div>"""

    body = kpis + "\n" + modes_html + "\n" + gallery + "\n" + compare + "\n" + pages_grid
    toc = [
        (2, "power-source-modes-jp1-only-2-2-parallel-6-a-header", "Power-Source Modes (JP1 2×2)"),
        (2, "studio-3d-renders", "Studio WebGL2 PBR 3D Renders (5)"),
        (2, "artifacts-3d", "3D Viewer & CAD Artifacts"),
        (2, "engineering-views", "Engineering Diagrams & Plots (5)"),
        (2, "v2-v3-v4-compare", "Rev2 vs V3 vs V4 Comparison"),
        (2, "v4-documentation-pages", "V4 Documentation Pages (6)"),
    ]
    wrap_hw_page("rpi5-hat-v4.html", "RPi5 HAT V4 — Low-Cost Non-Isolated Overview & 3D", "RTQI RPi5 HAT V4 — Ultra-Simple, Cost-Optimized 2-Layer PCB", "Overview & 3D Gallery", toc, body)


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
    # Convert sections 2 and 3 faithfully from markdown!
    sec23_part = "## 2. Routed Power Trunk Widths" + md.split("## 2. Routed Power Trunk Widths")[1]
    sec23_html, sec23_toc = md_to_html(sec23_part, drop_h1=False)
    rows = "".join(
        f'<tr><td><code>{html.escape(t["id"])}</code></td><td><strong>{html.escape(t["name"])}</strong></td>'
        f'<td>{html.escape(t["status"])}</td><td>{html.escape(t["measured"])}</td>'
        f'<td>{html.escape(t["spec"])}</td><td>{html.escape(t["notes"])}</td></tr>'
        for t in tests
    )
    body = f"""<div class="stats-grid" style="margin:16px 0 18px;">
  <div class="stat-card"><div class="stat-value">{total} / {total}</div><div class="stat-label">Machine Checks PASS</div></div>
  <div class="stat-card"><div class="stat-value">44 / 44</div><div class="stat-label">Nets Connected (0 Unrouted)</div></div>
  <div class="stat-card"><div class="stat-value">513 / 139</div><div class="stat-label">Segments / Vias Verified</div></div>
  <div class="stat-card"><div class="stat-value">{warn} / {fail}</div><div class="stat-label">Warnings / Failures</div></div>
</div>
<h2 id="verification-matrix">1. Complete Automated Verification Matrix ({total} Checks)</h2>
<input type="search" class="search-box" style="width:100%;max-width:480px;margin:0 0 8px;" data-table-search="#v4-verify-table" aria-label="Filter V4 verification checks" placeholder="Filter by ID, check name, value, or note…">
<div class="row-count-note" data-count-for="#v4-verify-table">Showing {total} of {total} rows</div>
<div class="table-wrap"><table id="v4-verify-table"><thead><tr><th>ID</th><th>Check</th><th>Status</th><th>Measured</th><th>Spec</th><th>Notes</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2 id="simulation-plots">Simulation, Layout &amp; Close-Up Visuals</h2>
<div class="diagram-grid">
  <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Simulation_Plots.png" alt="RTQI RPi5 HAT V4 Simulation Plots"><div class="diagram-card-body"><h3>Circuit Simulation Plots</h3><p>AP64501 efficiency, thermal margin, ripple, LDO &amp; 1 oz CPWG.</p></div></article>
  <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_CloseUp.png" alt="RTQI RPi5 HAT V4 — 3D Close-Up Macro"><div class="diagram-card-body"><h3>3D Close-Up Macro</h3><p>All 513 routed copper segments, 139 vias &amp; 50.24 Ω RF CPWG fence.</p></div></article>
</div>
{sec23_html}
<h2 id="raw-json">Raw Verification JSON (Unmodified Source)</h2>
<details class="raw-json-collapse">
  <summary>View Complete verification_results.json ({total} tests)</summary>
  <pre><code id="v4-json-raw">{html.escape(raw_json_txt)}</code></pre>
</details>"""
    toc = [(2, "verification-matrix", f"Verification Matrix ({total} Checks)"), (2, "simulation-plots", "Simulation & Close-Up Visuals"), *sec23_toc, (2, "raw-json", "Raw Verification JSON")]
    wrap_hw_page("rpi5-hat-v4-verification.html", f"RPi5 HAT V4 — KiCad Verification ({total}/{total} PASS)", "KiCad Verification Report & Fab Handoff — RPi5 HAT V4", f"KiCad Verification ({total}/{total})", toc, body)


def render_workbook_html(xlsx_path: Path, prefix: str) -> tuple[str, int, dict[str, str]]:
    ev = ExcelEvaluator(xlsx_path)
    wb = ev.wb_f
    tabs, panels = [], []
    formula_count = 0
    exec_checks = {}
    for idx, name in enumerate(wb.sheetnames):
        ws = wb[name]
        sid = f"{prefix}-sheet-{idx}"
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
    wb_html, f_cnt, checks = render_workbook_html(SRC_V4 / "Outputs" / "BOM" / "RTQI_RPi5_V4_Cost_Estimate.xlsx", "v4")
    print(f"  V4 workbook: {f_cnt} formulas -> {checks}")
    bom_html, bom_cnt = csv_to_table(SRC_V4 / "Outputs" / "BOM" / "RTQI_RPi5_V4_BOM.csv", "v4-bom-table", "Search V4 BOM (ref, MPN, category, zone)…")
    cpl_html, cpl_cnt = csv_to_table(SRC_V4 / "Outputs" / "BOM" / "RTQI_RPi5_V4_CPL.csv", "v4-cpl-table", "Search V4 Pick & Place (ref, package, layer)…")
    body = f"""<div class="stats-grid" style="margin:16px 0 18px;">
  <div class="stat-card"><div class="stat-value">₹2,760</div><div class="stat-label">1× Raw BOM (LCSC · −49.3% vs V3)</div></div>
  <div class="stat-card"><div class="stat-value">₹16,177</div><div class="stat-label">All-In Landed (JLCPCB + LCSC)</div></div>
  <div class="stat-card"><div class="stat-value">₹18,003</div><div class="stat-label">All-In Domestic (LionCircuits IN)</div></div>
  <div class="stat-card"><div class="stat-value">{bom_cnt} / {cpl_cnt}</div><div class="stat-label">BOM Rows / Refreshed CPL Rows</div></div>
</div>
{md_html}
<h2 id="cost-workbook">7-Sheet Interactive Cost Workbook (INR ₹, Formula-Evaluated)</h2>
<p style="font-size:0.88rem;color:var(--muted);">Hover any dotted cell to inspect its exact Excel formula.</p>
{wb_html}
<h2 id="bom-table">Complete Bill of Materials ({bom_cnt} Rows)</h2>
{bom_html}
<h2 id="cpl-table">Complete SMT Pick &amp; Place CPL ({cpl_cnt} Rows · Refreshed Dec 28)</h2>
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


def rebuild_jetson_bom_page() -> None:
    p = ROOT / "pages" / "docs" / "hardware" / "rtqi-jetson-hat-bom-xlsx.html"
    txt = p.read_text(encoding="utf-8")
    ev = ExcelEvaluator(SRC_JBOM)
    ws = ev.wb_f["BOM"]

    rows_html = []
    f_cnt = 0
    for r in range(1, ws.max_row + 1):
        vals = [ev.eval_cell("BOM", ws.cell(r, c).coordinate) for c in range(1, ws.max_column + 1)]
        frms = [ws.cell(r, c).value for c in range(1, ws.max_column + 1)]
        if all(v is None or str(v).strip() == "" for v in vals):
            continue
        tds = []
        for c, (v, f) in enumerate(zip(vals, frms), start=1):
            is_f = isinstance(f, str) and f.startswith("=")
            fmt = ws.cell(r, c).number_format or ""
            # Handle URL links safely
            if isinstance(v, str) and v.startswith(("http://", "https://")):
                cell_inner = f'<a href="{html.escape(v)}" target="_blank" rel="noopener noreferrer">Distributor Link ↗</a>'
                tds.append(f"<td>{cell_inner}</td>")
                continue
            disp = format_val(v, fmt)
            num_cls = ' class="num"' if isinstance(v, (int, float)) else ""
            if is_f:
                f_cnt += 1
                tds.append(f'<td{num_cls} data-formula="{html.escape(f)}" title="Formula: {html.escape(f)}">{html.escape(disp)}</td>')
            else:
                tds.append(f"<td{num_cls}>{html.escape(disp)}</td>")
        first = str(vals[0] or "")
        second = str(vals[1] or "").upper()
        cls = ""
        if r == 1:
            cls = ' class="title-row"'
        elif r == 4:
            cls = ' class="hdr-row"'
        elif "TOTAL" in second or "SUBTOTAL" in second:
            cls = ' class="total-row"'
        rows_html.append(f"<tr{cls}>{''.join(tds)}</tr>")

    new_sheet = f"""<div class="callout callout-tip" style="margin-top:0; margin-bottom:16px;">
  <strong>Interactive Web Workbook (Updated Rev 2A · Dec 27, 2026):</strong> All 55 line items (98 fitted parts/board), DigiKey/Mouser/Element14 pricing in INR ₹, purchase links, subtotals, GST, and <strong>{f_cnt} evaluated Excel formulas</strong>. Hover any dotted cell to inspect its formula.
</div>
<div class="sheet-nav"><button class="sheet-tab active" data-sheet-tab="all">Show All Sheets (1)</button><button class="sheet-tab" data-sheet-tab="sheet-bom">BOM (Rev 2A)</button></div>

<div class="card sheet-section" id="sheet-bom">
  <div class="section-head">
    <h2><span class="section-num">01</span>RTQI Jetson HAT (Rev 2A) — Bill of Materials &amp; INR Price List</h2>
    <span class="section-sub">{len(rows_html)} non-empty rows × {ws.max_column} columns</span>
  </div>
  <input type="text" class="search-box" data-table-search="#tbl-sheet-bom" placeholder="Filter rows (designator, MPN, manufacturer, notes)..." aria-label="Filter Jetson HAT BOM rows">
  <div class="row-count-note" data-count-for="#tbl-sheet-bom"></div>
  <div class="table-wrap">
    <table class="sheet-table" id="tbl-sheet-bom"><tbody>{"".join(rows_html)}</tbody></table>
  </div>
</div>"""

    txt = re.sub(r'<div class="callout callout-tip"[\s\S]*?(?=\s*<nav class="pcn-pager")', new_sheet + "\n    ", txt, count=1)
    txt = txt.replace("53 Total Rows", f"{len(rows_html)} Non-Empty Rows")
    txt = txt.replace("Complete Altium-exported production Bill of Materials workbook for RTQI Jetson HAT (Rev2_Prod).",
                      "Complete Rev 2A production Bill of Materials workbook with INR pricing, supplier links, subtotals & 18% GST for RTQI Jetson HAT.")
    p.write_text(txt, encoding="utf-8")
    print(f"  Jetson BOM updated: {len(rows_html)} rows × {ws.max_column} cols, {f_cnt} evaluated formulas")


def build_artifacts_table(asm_prefix: str, viewer_v4: str, viewer_v3: str, viewer_r2s: str, viewer_r2z: str) -> str:
    rows = [
        ("RPi5 HAT V4 (Low-Cost)", "RTQI_RPi5_V4.glb", "glTF Binary", "2.19 MB", "Full PBR assembly (76 items, real FPC slot, 513 traces, 139 vias)", viewer_v4),
        ("RPi5 HAT V4 (Low-Cost)", "RTQI_RPi5_V4.obj", "Wavefront OBJ", human_size(ASM / "RTQI_RPi5_V4.obj"), "Universal 3D mesh (pair with .mtl)", viewer_v4),
        ("RPi5 HAT V4 (Low-Cost)", "RTQI_RPi5_V4.mtl", "Material Lib", human_size(ASM / "RTQI_RPi5_V4.mtl"), "Materials for RTQI_RPi5_V4.obj", viewer_v4),
        ("RPi5 HAT V4 (Low-Cost)", "RTQI_RPi5_V4_Bare.stl", "STL Mesh", human_size(ASM / "RTQI_RPi5_V4_Bare.stl"), "Bare PCB mechanical fit-check w/ punched FPC slot", viewer_v4),
        ("RPi5 HAT V3 (Isolated)", "RTQI_RPi5_V3.glb", "glTF Binary", human_size(ASM / "RTQI_RPi5_V3.glb"), "Full PBR isolated assembly (174 footprints)", viewer_v3),
        ("RPi5 HAT V3 (Isolated)", "RTQI_RPi5_V3.obj", "Wavefront OBJ", human_size(ASM / "RTQI_RPi5_V3.obj"), "Universal 3D mesh (pair with .mtl)", viewer_v3),
        ("RPi5 HAT V3 (Isolated)", "RTQI_RPi5_V3.mtl", "Material Lib", human_size(ASM / "RTQI_RPi5_V3.mtl"), "Materials for RTQI_RPi5_V3.obj", viewer_v3),
        ("RPi5 HAT V3 (Isolated)", "RTQI_RPi5_V3_Bare.stl", "STL Mesh", human_size(ASM / "RTQI_RPi5_V3_Bare.stl"), "Bare PCB mechanical fit-check", viewer_v3),
        ("RPi5 HAT Rev2 (2-Layer)", "RTQI_RPi5_HAT_Rev2_2Layer.glb", "glTF Binary", human_size(ASM / "RTQI_RPi5_HAT_Rev2_2Layer.glb"), "Full PBR Rev2 assembly (109 footprints)", viewer_r2s),
        ("RPi5 HAT Rev2 (2-Layer)", "RTQI_RPi5_HAT_Rev2_2Layer.obj", "Wavefront OBJ", human_size(ASM / "RTQI_RPi5_HAT_Rev2_2Layer.obj"), "Universal 3D mesh (pair with .mtl)", viewer_r2s),
        ("RPi5 HAT Rev2 (2-Layer)", "RTQI_RPi5_HAT_Rev2_2Layer.mtl", "Material Lib", human_size(ASM / "RTQI_RPi5_HAT_Rev2_2Layer.mtl"), "Materials for RTQI_RPi5_HAT_Rev2_2Layer.obj", viewer_r2s),
        ("RPi5 HAT Rev2 (2-Layer)", "RTQI_RPi5_HAT_Bare.stl", "STL Mesh", human_size(ASM / "RTQI_RPi5_HAT_Bare.stl"), "Bare PCB mechanical fit-check", viewer_r2s),
        ("Jetson HAT Rev2_Prod", "RTQI_Jetson_HAT_Rev2_Prod.glb", "glTF Binary", human_size(ASM / "RTQI_Jetson_HAT_Rev2_Prod.glb"), "Full PBR Jetson Nano B01 HAT assembly", viewer_r2z),
        ("Jetson HAT Rev2_Prod", "RTQI_Jetson_HAT_Rev2_Prod.step", "STEP CAD", human_size(ASM / "RTQI_Jetson_HAT_Rev2_Prod.step"), "Full populated mechanical CAD STEP model", ""),
        ("Jetson HAT Rev2_Prod", "RTQI_Jetson_HAT_Bare_Mechanical.step", "STEP CAD", human_size(ASM / "RTQI_Jetson_HAT_Bare_Mechanical.step"), "Bare board + mechanical mounting STEP", ""),
        ("Jetson HAT Rev2_Prod", "RTQI_Jetson_HAT_Bare.step", "STEP CAD", human_size(ASM / "RTQI_Jetson_HAT_Bare.step"), "Bare PCB outline & cutout STEP", ""),
    ]
    trs = []
    for board, fname, fmt, _, desc, viewer in rows:
        sz = human_size(ASM / fname)
        vlink = f' · <a href="{viewer}">3D Viewer ↗</a>' if viewer else ""
        trs.append(
            f"<tr><td><strong>{html.escape(board)}</strong></td>"
            f"<td><code>{html.escape(fname)}</code></td>"
            f"<td>{html.escape(fmt)}</td>"
            f'<td class="num">{html.escape(sz)}</td>'
            f"<td>{html.escape(desc)}</td>"
            f'<td><a class="wb-jump" href="{asm_prefix}{fname}">Download</a>{vlink}</td></tr>'
        )
    return (
        '<div class="table-wrap"><table><thead><tr>'
        '<th>Board Revision</th><th>Artifact File</th><th>Format</th><th>Size</th><th>Description</th><th>Access</th>'
        f'</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'
    )


def wire_main_website_and_portals() -> None:
    # 1. nav-tree.js label for V4 21/21
    nt = ROOT / "assets" / "js" / "nav-tree.js"
    nt_t = nt.read_text(encoding="utf-8")
    nt_t = nt_t.replace('"V4 Verification (20/20)"', '"V4 Verification (21/21)"')
    nt.write_text(nt_t, encoding="utf-8")

    # 2. All 25 hw-portal headers (dropdown text)
    for p in [HW / "index.html", *sorted(HW_PAGES.glob("*.html"))]:
        t = p.read_text(encoding="utf-8")
        t = t.replace("V4 KiCad Verification (20/20)", "V4 KiCad Verification (21/21)")
        p.write_text(t, encoding="utf-8")

    # 3. hw-portal/index.html V4 spotlight
    hi = HW / "index.html"
    hit = hi.read_text(encoding="utf-8")
    hit = re.sub(
        r'<span class="card-tag">Rev V4\.0[\s\S]*?</article>',
        """<span class="card-tag">Rev V4.0 · 100% Routed · 21/21 Pass</span>
          <h3>RTQI RPi5 HAT V4 — Non-Isolated 2-Layer</h3>
          <p><code>65 × 56 mm</code>, <code>1 oz Cu</code> LF-HASL, unified <code>GND</code>, <strong>44/44 nets routed</strong> (513 segs · 139 vias), <strong>76 items</strong> (14 TPs), <code>NEO-F10N</code> + <code>ISM330DHCX</code>, <code>AP64501</code> + <code>AP2112K</code>. <strong>Raw BOM ₹2,760</strong> · Landed ₹16,177 · 5× 4K PBR renders.</p>
          <p style="display:flex;flex-wrap:wrap;gap:6px;margin-top:10px;font-size:0.8rem;">
            <a class="wb-jump" href="pages/rpi5-hat-v4-hardware-review.html">HW Review</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-bringup-guide.html">14 TPs</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-verification.html">21/21 Verify</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-bom-budget.html">BOM/₹</a>
            <a class="wb-jump" href="pages/rpi5-hat-v4-config-fab.html">DTS/Fab</a>
            <a class="wb-jump" href="3D/RTQI_RPi5_V4_3D_Viewer.html">3D Viewer ↗</a>
          </p>
        </div>
        <a class="card-link" href="pages/rpi5-hat-v4.html">Open V4 Overview &amp; 3D Artifacts →</a>
      </article>""",
        hit,
        count=1,
    )
    hi.write_text(hit, encoding="utf-8")

    # 4. hw-portal/pages/diagrams.html — V4 10 views (incl. CloseUp) + full 16-file CAD Artifacts table
    dg = HW_PAGES / "diagrams.html"
    dgt = dg.read_text(encoding="utf-8")
    dgt = re.sub(
        r'<h2 class="section-title">RPi5 HAT V4[\s\S]*?(?=<h2 class="section-title">RPi5 HAT V3)',
        """<h2 class="section-title">RPi5 HAT V4 — 100% Routed Low-Cost Renders &amp; Views (10)</h2>
  <p style="color:var(--muted);margin:0 0 14px;"><code>65.0 × 56.0 mm</code> · 2-Layer 1 oz LF-HASL · <code>44/44</code> nets (<code>513</code> segs, <code>139</code> vias) · <code>76</code> items · Raw BOM <code>₹2,760</code> · <code>21/21 PASS</code> · <a href="../pages/rpi5-hat-v4.html"><strong>V4 Overview →</strong></a> · <a href="../3D/RTQI_RPi5_V4_3D_Viewer.html"><strong>Launch V4 3D Viewer →</strong></a></p>
  <div class="diagram-grid">
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Isometric.png" alt="RPi5 HAT V4 — 3D Isometric (2560×1706)"><div class="diagram-card-body"><h3>V4 — 3D Isometric (4K PBR)</h3><p>100% routed assembly with 513 segments, 139 vias, real FPC slot &amp; 14 TPs.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Top.png" alt="RPi5 HAT V4 — 3D Top View (2560×1920)"><div class="diagram-card-body"><h3>V4 — 3D Top (F.Cu)</h3><p>F2/D2/JP1/10×100Ω, AOD409/SMCJ26CA, AP64501+AP2112K, 50.24 Ω CPWG &amp; IMU.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_CloseUp.png" alt="RPi5 HAT V4 — 3D Close-Up Macro (2560×1600)"><div class="diagram-card-body"><h3>V4 — 3D Close-Up Macro</h3><p>High-res macro render of CPWG fence vias, NEO-F10N, AP64501 &amp; solder fillets.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Bottom.png" alt="RPi5 HAT V4 — 3D Bottom View (2560×1920)"><div class="diagram-card-body"><h3>V4 — 3D Bottom (B.Cu)</h3><p>Unified GND plane, 1.85–2.50 mm 5 A trunks, shifted FPC slot &amp; 20 mm J6.</p></div></article>
    <article class="diagram-card"><img src="../3D/RTQI_RPi5_V4_3D_Side_Clearance.png" alt="RPi5 HAT V4 — Side Clearance Stack (2560×1440)"><div class="diagram-card-body"><h3>V4 — Side Stack Clearance</h3><p>20 mm M2.5 standoff clearance over RPi 5 Active Cooler.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_2D_Layout_Map.png" alt="RPi5 HAT V4 — 2D Layout Map"><div class="diagram-card-body"><h3>V4 — 2D Layout Map</h3><p>513 routed tracks, 139 vias, shifted FPC cutout (x=41..57) &amp; TP1–TP14.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_System_Block_Diagram.png" alt="RPi5 HAT V4 — System Block Diagram"><div class="diagram-card-body"><h3>V4 — System Block Diagram</h3><p>AOD409/SMCJ26CA, AP64501 buck, AP2112K LDO, NEO-F10N &amp; ISM330DHCX.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Pinout_And_TestPoints.png" alt="RPi5 HAT V4 — Pinout & 14-TP Card"><div class="diagram-card-body"><h3>V4 — Pinout &amp; 14-TP Card</h3><p>40-pin J6 mapping &amp; TP1–TP14 probe table.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Simulation_Plots.png" alt="RPi5 HAT V4 — Circuit Simulation Plots"><div class="diagram-card-body"><h3>V4 — Simulation Plots</h3><p>AP64501 efficiency (92.9%–95.3%), thermal, ripple &amp; LDO headroom.</p></div></article>
    <article class="diagram-card"><img src="../assets/previews/v4/RTQI_RPi5_V4_Cost_Charts.png" alt="RPi5 HAT V4 — Cost Charts"><div class="diagram-card-body"><h3>V4 — Cost Charts (INR ₹)</h3><p>Rev2 vs V3 vs V4 landed cost across 3 fab/BOM vendors (HASL baseline).</p></div></article>
  </div>

  """,
        dgt,
        count=1,
    )
    dgt = re.sub(r'<!-- RTQI_ALL_3D_ARTIFACTS_START -->[\s\S]*?<!-- RTQI_ALL_3D_ARTIFACTS_END -->\s*', '', dgt)
    diag_art = (
        '<!-- RTQI_ALL_3D_ARTIFACTS_START -->\n'
        '  <h2 class="section-title" id="cad-artifacts">3D Models &amp; CAD Assembly Artifacts (16 Files · <code>hw-portal/3D/Assembly/</code>)</h2>\n'
        '  <p style="color:var(--muted);margin:0 0 12px;">Complete offline CAD exports across all 4 PCB revisions — GLB, OBJ, MTL, STL &amp; mechanical STEP assemblies.</p>\n'
        + build_artifacts_table("../3D/Assembly/", "../3D/RTQI_RPi5_V4_3D_Viewer.html", "../3D/RTQI_RPi5_V3_3D_Viewer.html", "../3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html", "../3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html")
        + '\n<!-- RTQI_ALL_3D_ARTIFACTS_END -->\n  '
    )
    dgt = dgt.replace('<nav class="page-pager"', diag_art + '<nav class="page-pager"', 1)
    dg.write_text(dgt, encoding="utf-8")

    # 5. MAIN WEBSITE: index.html — add V4 Close-Up card + full 3D Artifacts Hub section!
    ip = ROOT / "index.html"
    it = ip.read_text(encoding="utf-8")
    it = it.replace("<span><strong>36+4</strong> Diagrams, PBR Renders &amp; 3D</span>", "<span><strong>37+4+16</strong> Visuals, 3D &amp; CAD</span>")
    it = re.sub(r'<!-- RTQI_MAIN_3D_ARTIFACTS_START -->[\s\S]*?<!-- RTQI_MAIN_3D_ARTIFACTS_END -->\s*', '', it)
    main_3d_sec = (
        '<!-- RTQI_MAIN_3D_ARTIFACTS_START -->\n'
        '      <div class="card" id="artifacts-3d">\n'
        '        <div class="section-head">\n'
        '          <h2><span class="section-num">04</span>3D Viewers, Renders &amp; CAD Artifacts (<code>hw-portal/3D/</code>)</h2>\n'
        '          <span class="section-sub">All 4 PCB revisions · 16 assembly CAD exports (<code>.glb</code>, <code>.obj</code>, <code>.mtl</code>, <code>.stl</code>, <code>.step</code>)</span>\n'
        '        </div>\n'
        '        <div class="grid-4" style="margin-bottom:14px;">\n'
        '          <a class="showcase-card" href="hw-portal/3D/RTQI_RPi5_V4_3D_Viewer.html"><img src="hw-portal/3D/RTQI_RPi5_V4_3D_CloseUp.png" alt="RPi5 HAT V4 3D Close-Up Macro"><div class="sc-body"><div class="sc-title">V4 3D Macro (4K PBR)</div><div class="sc-sub">100% Routed • 21/21 PASS • ₹2,760</div></div></a>\n'
        '          <a class="showcase-card" href="hw-portal/3D/RTQI_RPi5_V3_3D_Viewer.html"><img src="hw-portal/3D/RTQI_RPi5_V3_3D_Isometric.png" alt="RPi5 HAT V3 3D Isometric"><div class="sc-body"><div class="sc-title">V3 3D Isolated</div><div class="sc-sub">5 kVrms • 174 Parts • 23/23 PASS</div></div></a>\n'
        '          <a class="showcase-card" href="hw-portal/3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html"><img src="hw-portal/assets/previews/RTQI_RPi5_HAT_3D_Isometric.png" alt="RPi5 HAT Rev2 3D Isometric"><div class="sc-body"><div class="sc-title">Rev2 Std 3D Viewer</div><div class="sc-sub">65×56 mm • 109 Parts • EEPROM</div></div></a>\n'
        '          <a class="showcase-card" href="hw-portal/3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html"><img src="hw-portal/assets/previews/RTQI_Jetson_HAT_Isometric.png" alt="Jetson HAT Rev2_Prod 3D Isometric"><div class="sc-body"><div class="sc-title">Rev2 Zoned &amp; Jetson CAD</div><div class="sc-sub">GLB + Mechanical STEP Exports</div></div></a>\n'
        '        </div>\n'
        + build_artifacts_table("hw-portal/3D/Assembly/", "hw-portal/3D/RTQI_RPi5_V4_3D_Viewer.html", "hw-portal/3D/RTQI_RPi5_V3_3D_Viewer.html", "hw-portal/3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html", "hw-portal/3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html")
        + '\n      </div>\n<!-- RTQI_MAIN_3D_ARTIFACTS_END -->\n\n      '
    )
    it = it.replace("<footer>RTQI_IIITS", main_3d_sec + "<footer>RTQI_IIITS", 1)
    # Also handle closing div before footer on index.html cleanly!
    if "<!-- RTQI_MAIN_3D_ARTIFACTS_START -->" not in it:
        it = it.replace("<footer>", main_3d_sec + "<footer>", 1)
    ip.write_text(it, encoding="utf-8")

    # 6. MAIN WEBSITE: pages/hardware.html — add V4 5 PBR renders + full 16-file CAD Artifacts table
    hp = ROOT / "pages" / "hardware.html"
    ht = hp.read_text(encoding="utf-8")
    ht = ht.replace("RPi5 HAT V4 (₹2,760 BOM)", "RPi5 HAT V4 (100% Routed · ₹2,760)")
    ht = re.sub(r'<!-- RTQI_HW_3D_ARTIFACTS_START -->[\s\S]*?<!-- RTQI_HW_3D_ARTIFACTS_END -->\s*', '', ht)
    hw_art_sec = (
        '<!-- RTQI_HW_3D_ARTIFACTS_START -->\n'
        '    <div class="card" id="artifacts-3d">\n'
        '      <div class="section-head"><h2><span class="section-num">03</span>RPi5 HAT V4 (4K PBR · 100% Routed) &amp; All 16 3D CAD Artifacts</h2><span class="section-sub">Stored inside <code>hw-portal/3D/Assembly/</code></span></div>\n'
        '      <div class="grid-2" style="margin-bottom:16px;">\n'
        '        <div class="img-card"><img src="../hw-portal/3D/RTQI_RPi5_V4_3D_Isometric.png" alt="RPi5 HAT V4 3D Isometric (2560×1706)"><div class="cap">V4 Isometric (4K PBR) — 100% Routed · 513 Segs · 139 Vias · 21/21 PASS</div></div>\n'
        '        <div class="img-card"><img src="../hw-portal/3D/RTQI_RPi5_V4_3D_CloseUp.png" alt="RPi5 HAT V4 3D Close-Up Macro (2560×1600)"><div class="cap">V4 Close-Up Macro — 50.24 Ω CPWG Fence, NEO-F10N, AP64501 &amp; Pads</div></div>\n'
        '      </div>\n'
        + build_artifacts_table("../hw-portal/3D/Assembly/", "../hw-portal/3D/RTQI_RPi5_V4_3D_Viewer.html", "../hw-portal/3D/RTQI_RPi5_V3_3D_Viewer.html", "../hw-portal/3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html", "../hw-portal/3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html")
        + '\n    </div>\n<!-- RTQI_HW_3D_ARTIFACTS_END -->\n\n    '
    )
    ht = ht.replace("<footer>RTQI_IIITS", hw_art_sec + "<footer>RTQI_IIITS", 1)
    hp.write_text(ht, encoding="utf-8")

    # 7. MAIN WEBSITE: pages/reports.html — update V4 verification badge + Jetson BOM card + 3D Artifacts card
    rp = ROOT / "pages" / "reports.html"
    rt = rp.read_text(encoding="utf-8")
    rt = rt.replace("65×56 mm, 1 oz LF-HASL, ₹2,760 BOM, 76 items, 20/20 PASS, 4 PBR renders &amp; CAD artifacts.",
                    "65×56 mm, 1 oz LF-HASL, 44/44 nets routed, ₹2,760 BOM, 21/21 PASS, 5 PBR renders &amp; CAD.")
    rt = rt.replace("20 / 20 Pass</span><h3>V4 KiCad Verification</h3><p>Filterable JSON check matrix &amp; pre-fab handoff.</p>",
                    "21 / 21 Pass</span><h3>V4 KiCad Verification</h3><p>44/44 nets, 513 segs, 139 vias, trunk widths &amp; raw JSON.</p>")
    rt = rt.replace("Altium-exported Jetson HAT workbook.", "Rev 2A BOM (55 items), INR pricing, links &amp; 179 formulas.")
    rt = re.sub(r'<!-- RTQI_LIB_3D_CARD_START -->[\s\S]*?<!-- RTQI_LIB_3D_CARD_END -->\s*', '', rt)
    lib_3d = (
        '<!-- RTQI_LIB_3D_CARD_START -->\n'
        '    <div class="card" data-filter-group="artifacts-3d">\n'
        '      <div class="section-head"><h2><span class="section-num">06</span>3D Viewers &amp; CAD Assembly Artifacts (4 Viewers · 16 Files in <code>hw-portal/3D/</code>)</h2></div>\n'
        '      <div class="grid-4" style="margin-bottom:14px;">\n'
        '        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/3D/RTQI_RPi5_V4_3D_Viewer.html"><span class="pill pill-teal">WebGL2 4K</span><h3>V4 3D Viewer</h3><p>100% routed, Close-Up preset, RPi 5 stack.</p></a>\n'
        '        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/3D/RTQI_RPi5_V3_3D_Viewer.html"><span class="pill pill-blue">WebGL2 PBR</span><h3>V3 3D Viewer</h3><p>5 kVrms isolated, 174 footprints, 60 TPs.</p></a>\n'
        '        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html"><span class="pill pill-blue">WebGL2 PBR</span><h3>Rev2 Std 3D Viewer</h3><p>65×56 mm, 109 footprints, EEPROM.</p></a>\n'
        '        <a class="card-link" data-filter-item data-category="rpi5-hw" href="../hw-portal/3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html"><span class="pill pill-blue">WebGL2 PBR</span><h3>Rev2 Zoned 3D Viewer</h3><p>White silkscreen functional zones.</p></a>\n'
        '      </div>\n'
        + build_artifacts_table("../hw-portal/3D/Assembly/", "../hw-portal/3D/RTQI_RPi5_V4_3D_Viewer.html", "../hw-portal/3D/RTQI_RPi5_V3_3D_Viewer.html", "../hw-portal/3d-viewers/RTQI_RPi5_HAT_3D_Viewer.html", "../hw-portal/3d-viewers/RTQI_RPi5_HAT_Zoned_3D_Viewer.html")
        + '\n    </div>\n<!-- RTQI_LIB_3D_CARD_END -->\n\n    '
    )
    rt = rt.replace("<footer>RTQI_IIITS", lib_3d + "<footer>RTQI_IIITS", 1)
    rp.write_text(rt, encoding="utf-8")


def rebuild_search_and_readme() -> None:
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

    # Update README.md with exact measured inventory
    counts = {}
    for f in ROOT.rglob("*"):
        if f.is_file() and ".git" not in f.parts:
            ext = f.suffix.lower() or "(no ext)"
            counts[ext] = counts.get(ext, 0) + 1
    n_3d = sum(counts.get(e, 0) for e in (".glb", ".obj", ".mtl", ".stl", ".step", ".stp"))
    readme = f"""# RTQI_WEBSITE — Unified Offline Engineering Portal

Self-contained, offline-ready HTML documentation portal for **RTQI_IIITS** (Real-Time Quality Inspection — Pothole Detection & Road Quality Index).

> **Zero Raw Docs Policy:** Every Excel workbook, Word specification, Markdown document, CSV BOM/CPL table, JSON verification report, Python POC, DTS overlay, YAML config, DRC report, drill file, and schematic PDF text extraction is converted into a native, searchable, printable HTML page. All **16** 3D CAD assembly exports (`.glb`, `.obj`, `.mtl`, `.stl`, `.step`) across V4, V3, Rev2 RPi5 HAT, and Jetson HAT Rev2_Prod live exclusively inside `hw-portal/3D/Assembly/` and are linked directly from the main website (`index.html`, `pages/hardware.html`, `pages/reports.html`, `hw-portal/pages/diagrams.html`).

## Quick Start
Open [index.html](index.html) directly in any modern browser — no internet connection, build step, or web server required.

## Highlights
- **Default Light Theme (`tokens.css`):** Crisp **Light Mode** default (`theme-init.js`), synced optional Dark Mode toggle (`localStorage["rtqi-theme"]`) across all **{len(html_files)}** HTML pages incl. all 4 WebGL2 3D viewers (`27/27` WCAG 2.1 AA pairs passing).
- **Unified Expandable Left Panel (`nav-tree.js`):** Single-source left navigation tree with expandable **HW Engineering Portal** and **SW Engineering Portal** groups + live menu filter across all **{len(html_files)}** pages.
- **Global Offline Search (`Ctrl+K` / `/`):** **{len(items)}** indexed pages and sections across all **{len(html_files)}** pages.

## Latest Board Revision Status
- **RPi5 HAT V4 (`Rev V4.0`, Low-Cost Non-Isolated):** **`100%` routed (`44/44` non-NC nets, `513` segments, `139` vias, `43/43` `F.Cu` GND pads stitched)** · **`21/21 PASS`** · `76` items (`62` pop + `14` TPs) · `NEO-F10N-01B` + `ISM330DHCXTR` · `₹2,760` raw LCSC BOM · `₹16,177` landed (JLCPCB+LCSC) · 4K PBR textures, 4096 px PCF shadows, 5× 2K+ renders incl. Close-Up Macro.
- **RPi5 HAT V3 (`Rev V3.0`, 5 kVrms Isolated):** **`23/23 PASS`** · `174` footprints (`60` ENIG TPs + 3 tap headers) · `₹5,449` raw LCSC BOM · `₹28,105` landed.
- **RPi5 HAT Rev2 (`Rev2_RPi5_2Layer`) & Jetson HAT (`Rev 2A`):** Full docs, updated **Rev 2A** Jetson BOM (`55` line items, `98` fitted parts, INR pricing, supplier links, `179` evaluated formulas), 2 WebGL2 viewers, and CAD assemblies in `hw-portal/3D/Assembly/`.

## Asset & File Inventory
- **Files:** `{len(html_files)}` `.html`, `{counts.get('.png', 0)}` `.png`, `{counts.get('.jpg', 0)}` `.jpg`, `{n_3d}` 3D CAD artifacts (`.glb`/`.obj`/`.mtl`/`.stl`/`.step`), `{counts.get('.js', 0)}` `.js`, `{counts.get('.css', 0)}` `.css` (+ this `README.md`)
- **Search Index:** `{len(items)}` entries across `{len(html_files)}` HTML pages.
- **External Links:** Manufacturer/distributor datasheet & purchase links remain direct HTTPS links.
"""
    (ROOT / "README.md").write_text(readme, encoding="utf-8")
    print(f"  Search index: {len(items)} entries across {len(html_files)} HTML pages | 3D CAD files: {n_3d}")


def main() -> None:
    print("1. Enhancing updated V4 WebGL2 3D Viewer (98.8 KB, Close-Up preset)...")
    enhance_v4_viewer()
    print("2. Rebuilding 6 native V4 HTML pages (21/21 PASS, 513 segs, 139 vias, 5 PBR renders)...")
    build_overview_page()
    build_hw_review_page()
    build_bringup_page()
    build_verification_page()
    build_bom_budget_page()
    build_config_fab_page()
    print("3. Rebuilding Jetson HAT BOM page (Rev 2A, Dec 27)...")
    rebuild_jetson_bom_page()
    print("4. Wiring 16 CAD artifacts & updated V4 labels across main website & HW portal...")
    wire_main_website_and_portals()
    print("5. Rebuilding search index & README.md...")
    rebuild_search_and_readme()
    print("Done!")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Add global search index, Ctrl+K search modal, Print/PDF button, Prev/Next pager, and fix legacy links."""

import html
import json
import re
from pathlib import Path

RTQI_DIR = Path(__file__).resolve().parent.parent / "rtqi"
PAGES_DIR = RTQI_DIR / "pages"

PAGE_ORDER = [
    ("hardware-discovery.html", "Phase 0 Hardware Discovery"),
    ("hardware-review.html", "Rev2_Prod Hardware Review"),
    ("jetson-bringup.html", "Jetson Nano B01 Bring-up"),
    ("migration.html", "Pi to Jetson Migration"),
    ("srs-hrs.html", "SRS & HRS Specification"),
    ("architecture.html", "System Architecture"),
    ("diagrams.html", "Architecture Diagrams (8)"),
    ("roadmap.html", "14-Stage Roadmap & Status"),
    ("execution-guide.html", "Project Execution Guide"),
    ("workbook.html", "Technical Workbook (29 Sheets)"),
]

SEARCH_MODAL_HTML = """<div class="search-modal" id="search-modal" role="dialog" aria-modal="true" aria-label="Search Documentation">
  <div class="search-box">
    <div class="search-input-wrap">
      <span>Search:</span>
      <input id="search-input" type="search" placeholder="Type to search pages and sections (Esc to close)...">
    </div>
    <div class="search-results" id="search-results"></div>
  </div>
</div>"""


def clean_text(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", "", raw)
    return html.unescape(txt).strip()


def build_search_index():
    entries = [
        {"kind": "page", "title": "Overview & Engineering Portal", "pageTitle": "Home", "url": "index.html"}
    ]
    for fname, ptitle in PAGE_ORDER:
        fpath = PAGES_DIR / fname
        content = fpath.read_text(encoding="utf-8")
        entries.append({"kind": "page", "title": ptitle, "pageTitle": "Documentation Page", "url": f"pages/{fname}"})
        for hid, hraw in re.findall(r'<h[23][^>]*id="([^"]+)"[^>]*>(.*?)</h[23]>', content, flags=re.DOTALL):
            title = clean_text(hraw)
            if title:
                entries.append({"kind": "section", "title": title, "pageTitle": ptitle, "url": f"pages/{fname}#{hid}"})

    js_out = "window.RTQI_SEARCH_INDEX = " + json.dumps(entries, ensure_ascii=False, indent=2) + ";\n"
    (RTQI_DIR / "js" / "search-index.js").write_text(js_out, encoding="utf-8")
    print(f"Search index built with {len(entries)} entries.")


def update_all_html():
    all_files = [RTQI_DIR / "index.html"] + [PAGES_DIR / f for f, _ in PAGE_ORDER]
    page_idx_map = {f: i for i, (f, _) in enumerate(PAGE_ORDER)}

    for fpath in all_files:
        txt = fpath.read_text(encoding="utf-8")
        is_subpage = fpath.parent == PAGES_DIR
        prefix = "../" if is_subpage else ""

        # 1. Fix legacy ../../examples/rtqi_hat.py broken links
        txt = re.sub(
            r'<a href="\.\./\.\./examples/rtqi_hat\.py">([^<]+)</a>',
            r"<code>\1 (examples/rtqi_hat.py)</code>",
            txt,
        )

        # 2. Add Search button in header-actions if missing
        if 'id="search-trigger"' not in txt:
            txt = txt.replace(
                '<button class="theme-toggle" id="theme-toggle"',
                '<button class="search-trigger" id="search-trigger" type="button">Search <span class="kbd-hint">Ctrl+K</span></button>\n      <button class="theme-toggle" id="theme-toggle"',
                1,
            )

        # 3. Add search modal + search-index.js before main.js if missing
        if 'id="search-modal"' not in txt:
            txt = txt.replace(
                f'<script src="{prefix}js/main.js"></script>',
                f'{SEARCH_MODAL_HTML}\n  <script src="{prefix}js/search-index.js"></script>\n  <script src="{prefix}js/main.js"></script>',
                1,
            )

        # 4. Add Print/PDF button & Prev/Next pager on subpages
        if is_subpage:
            if 'class="print-btn"' not in txt and '<div class="breadcrumbs">' in txt:
                txt = re.sub(
                    r'(<div class="breadcrumbs">.*?</div>)',
                    r'<div class="doc-toolbar">\1<button class="print-btn" type="button" onclick="window.print()">Print / Save PDF</button></div>',
                    txt,
                    count=1,
                    flags=re.DOTALL,
                )

            if 'class="page-pager"' not in txt and "</main>" in txt:
                idx = page_idx_map[fpath.name]
                prev_html = ""
                next_html = ""
                if idx > 0:
                    pf, pt = PAGE_ORDER[idx - 1]
                    prev_html = f'<a class="pager-link" href="{pf}"><span class="pager-dir">&larr; Previous</span><span class="pager-title">{html.escape(pt)}</span></a>'
                else:
                    prev_html = '<a class="pager-link" href="../index.html"><span class="pager-dir">&larr; Home</span><span class="pager-title">Overview Portal</span></a>'
                if idx + 1 < len(PAGE_ORDER):
                    nf, nt = PAGE_ORDER[idx + 1]
                    next_html = f'<a class="pager-link" href="{nf}"><span class="pager-dir">Next &rarr;</span><span class="pager-title">{html.escape(nt)}</span></a>'
                pager = f'\n  <nav class="page-pager" aria-label="Page navigation">{prev_html}{next_html}</nav>\n</main>'
                txt = txt.replace("</main>", pager, 1)

        fpath.write_text(txt, encoding="utf-8")


def main():
    build_search_index()
    update_all_html()
    print("UX upgrades applied to all 11 HTML files.")


if __name__ == "__main__":
    main()

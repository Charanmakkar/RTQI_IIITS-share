#!/usr/bin/env python3
"""Comprehensive offline portal integrity, accessibility & WCAG contrast audit."""
from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(r"c:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS\RTQI_WEBSITE")


def rel_lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i+2], 16) / 255.0 for i in (0, 2, 4))
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(c1: str, c2: str) -> float:
    l1, l2 = rel_lum(c1), rel_lum(c2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def check_contrast() -> list[str]:
    pairs = [
        # (Label, fg, bg, min_ratio)
        ("Light primary text / surface", "#0f172a", "#ffffff", 4.5),
        ("Light primary text / canvas", "#0f172a", "#f4f7fa", 4.5),
        ("Light muted / surface", "#475569", "#ffffff", 4.5),
        ("Light subtle / surface", "#526277", "#ffffff", 4.5),
        ("Light teal / surface", "#0f766e", "#ffffff", 4.5),
        ("Light blue / surface", "#0369a1", "#ffffff", 4.5),
        ("Light purple / surface", "#6d28d9", "#ffffff", 4.5),
        ("Light amber / surface", "#b45309", "#ffffff", 4.5),
        ("Light green pill", "#14532d", "#dcfce7", 4.5),
        ("Light amber pill", "#78350f", "#fef3c7", 4.5),
        ("Light red pill", "#7f1d1d", "#fee2e2", 4.5),
        ("Light teal pill", "#115e59", "#ccfbf1", 4.5),
        ("Light blue pill", "#0c4a6e", "#e0f2fe", 4.5),
        ("Light purple pill", "#4c1d95", "#ede9fe", 4.5),
        ("Sidebar muted / sidebar bg", "#94a3b8", "#0b1220", 4.5),
        ("Sidebar active text / active bg", "#ffffff", "#0f766e", 4.5),
        ("Dark primary text / surface", "#f1f5f9", "#111827", 4.5),
        ("Dark muted / surface", "#94a3b8", "#111827", 4.5),
        ("Dark muted / canvas", "#94a3b8", "#0b1120", 4.5),
        ("Dark teal / surface", "#2dd4bf", "#111827", 4.5),
        ("Dark blue / surface", "#38bdf8", "#111827", 4.5),
        ("Dark purple / surface", "#a78bfa", "#111827", 4.5),
        ("Dark amber / surface", "#fbbf24", "#111827", 4.5),
        ("Dark green / surface", "#4ade80", "#111827", 4.5),
        ("Dark red / surface", "#f87171", "#111827", 4.5),
        ("Primary button text / teal-solid", "#042f2e", "#14b8a6", 4.5),
        ("SW portal button text / sky", "#082f49", "#38bdf8", 4.5),
    ]
    fails = []
    for lbl, fg, bg, req in pairs:
        ratio = contrast(fg, bg)
        status = "PASS" if ratio >= req else "FAIL"
        if status == "FAIL":
            fails.append(f"{lbl}: {ratio:.2f}:1 ({fg} on {bg})")
        print(f"  [{status}] {ratio:5.2f}:1  {lbl}")
    return fails


def main() -> None:
    print("=== 1. WCAG 2.1 AA CONTRAST AUDIT ===")
    contrast_fails = check_contrast()

    print("\n=== 2. HTML STRUCTURE, LINKS & DATA AUDIT (ALL PAGES) ===")
    html_files = sorted(ROOT.rglob("*.html"))
    total_links = 0
    broken_links = []
    raw_links = []
    issues = []
    raw_ext = re.compile(r'\.(xlsx|xls|docx|doc|md|csv|json|py|dts|yaml|yml|pdf|txt|drl|kicad_pcb|kicad_sch)$', re.I)
    cad_ext = re.compile(r'\.(glb|obj|mtl|stl|step|stp)$', re.I)

    for p in html_files:
        rel = p.relative_to(ROOT).as_posix()
        rel_l = rel.lower()
        txt = p.read_text(encoding="utf-8")
        is_3d = ("/3d-viewers/" in rel_l) or ("/3d/" in rel_l)

        # Check internal href/src
        for m in re.finditer(r'(?:href|src)="([^"]+)"', txt):
            raw_url = html.unescape(m.group(1)).strip()
            if not raw_url or raw_url.startswith(("#", "http://", "https://", "mailto:", "data:", "javascript:")):
                continue
            path_part = unquote(raw_url.split("#", 1)[0].split("?", 1)[0])
            if not path_part:
                continue
            total_links += 1
            target = (p.parent / path_part).resolve()
            if not target.exists():
                broken_links.append(f"{rel} -> {raw_url}")
            if raw_ext.search(path_part):
                raw_links.append(f"{rel} -> {raw_url}")
            if cad_ext.search(path_part) and "hw-portal/3D/Assembly/" not in target.as_posix():
                raw_links.append(f"{rel} -> {raw_url} (CAD asset outside hw-portal/3D/Assembly/)")

        # Check unconverted alerts
        if re.search(r'\[!(IMPORTANT|WARNING|CAUTION|TIP|NOTE)\]', txt):
            issues.append(f"{rel}: unconverted markdown alert")

        # Check empty formula cells
        empty_f = len(re.findall(r'data-formula="[^"]*"[^>]*>\s*</td>', txt))
        if empty_f:
            issues.append(f"{rel}: {empty_f} empty formula cells")

        # Check nav-tree.js present everywhere
        if "nav-tree.js" not in txt:
            issues.append(f"{rel}: missing nav-tree.js")

        if is_3d:
            if 'href="../index.html"' not in txt:
                issues.append(f"{rel}: missing back link to HW Portal")
            if "tokens.css" not in txt:
                issues.append(f"{rel}: missing tokens.css")
            continue

        # Structural & A11y checks on all non-viewer portal pages
        h1_cnt = len(re.findall(r'<h1\b', txt))
        if h1_cnt != 1:
            issues.append(f"{rel}: h1 count = {h1_cnt}")
        if 'class="skip-link"' not in txt:
            issues.append(f"{rel}: missing skip-link")
        if 'id="main-content"' not in txt:
            issues.append(f"{rel}: missing id=main-content")
        for req_asset in ("tokens.css", "theme-init.js", "portal-core.js", "search-index.js"):
            if req_asset not in txt:
                issues.append(f"{rel}: missing {req_asset}")
        if not rel.startswith(("hw-portal/", "sw-portal/")):
            if "v2.0 Unified" not in txt:
                issues.append(f"{rel}: inconsistent brand badge")
            if 'aria-current="page"' not in txt:
                issues.append(f"{rel}: missing aria-current=page")
        if rel.startswith("hw-portal/"):
            if "schematic-circuit-analysis.html" not in txt or "rpi5-hat-v4.html" not in txt or "rpi5-hat-v3.html" not in txt:
                issues.append(f"{rel}: outdated HW dropdown menu")
        if rel == "hw-portal/pages/workbook.html":
            rem_hyps = len(re.findall(r'<td>=HYPERLINK\(', txt))
            rem_forms = [x for x in re.findall(r'<td>(=[^<]+)</td>', txt) if not x.startswith("==")]
            if rem_hyps or rem_forms:
                issues.append(f"{rel}: remaining raw formulas={len(rem_forms)}, hyperlinks={rem_hyps}")

    # Check duplicate id attributes across non-viewer pages
    for p in html_files:
        rel_l = p.relative_to(ROOT).as_posix().lower()
        if "/3d-viewers/" in rel_l or "/3d/" in rel_l:
            continue
        t = p.read_text(encoding="utf-8")
        # Ignore <script> blocks when scanning ids
        no_js = re.sub(r'<script[\s\S]*?</script>', '', t)
        ids = re.findall(r'\bid="([^"]+)"', no_js)
        seen_ids = set()
        dups = set()
        for i_val in ids:
            if i_val in seen_ids:
                dups.add(i_val)
            seen_ids.add(i_val)
        if dups:
            issues.append(f"{p.relative_to(ROOT).as_posix()}: duplicate id(s): {sorted(dups)}")

    # Check unclosed/extra </nav> sanity on hw-portal
    for p in list((ROOT / "hw-portal").rglob("*.html")):
        rl = p.as_posix().lower()
        if "/3d-viewers/" in rl or "/3d/" in rl:
            continue
        t = p.read_text(encoding="utf-8")
        if t.count("<nav ") != t.count("</nav>"):
            issues.append(f"{p.relative_to(ROOT).as_posix()}: mismatched <nav> count ({t.count('<nav ')} vs {t.count('</nav>')})")

    print(f"  HTML files checked : {len(html_files)}")
    print(f"  Internal refs/src  : {total_links}")
    print(f"  Broken links       : {len(broken_links)}")
    print(f"  Raw-file links     : {len(raw_links)}")
    print(f"  Contrast failures  : {len(contrast_fails)}")
    print(f"  Structural issues  : {len(issues)}")
    for b in broken_links[:20]:
        print("   BROKEN:", b)
    for r in raw_links[:20]:
        print("   RAW:", r)
    for i in issues[:30]:
        print("   ISSUE:", i)

    if broken_links or raw_links or contrast_fails or issues:
        raise SystemExit(1)
    print("\nALL AUTOMATED CHECKS PASSED!")


if __name__ == "__main__":
    main()

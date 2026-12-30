#!/usr/bin/env python3
"""Evaluate all uncached Excel formulas (SUM + arithmetic + cell/sheet refs) in both
RPi5 HAT V3 and V4 cost workbooks, verify exact INR totals, and patch the #cost-workbook
HTML inside rpi5-hat-v3-bom-budget.html and rpi5-hat-v4-bom-budget.html.
"""
from __future__ import annotations

import ast
import html
import re
from pathlib import Path

import openpyxl
from openpyxl.utils import column_index_from_string

ROOT = Path(r"c:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS\RTQI_WEBSITE")
HW_PAGES = ROOT / "hw-portal" / "pages"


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
        if isinstance(raw, str) and raw.startswith("="):
            val = self._eval_expr(sheet, raw[1:])
        else:
            val = raw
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
                        cell_coord = self.wb_f[sh].cell(r, c).coordinate
                        total += self._to_num(self.eval_cell(sh, cell_coord))
            else:
                total += self._to_num(self.eval_cell(sh, ref))
        return total

    def _eval_expr(self, sheet: str, expr: str) -> float:
        # Resolve SUM(...) calls first
        expr = re.sub(
            r'\bSUM\(([^()]+)\)',
            lambda m: repr(self._sum_range(sheet, m.group(1))),
            expr,
            flags=re.I,
        )

        # Resolve sheet!cell refs (supporting '&' in sheet names like PCB_Fab_&_PCBA)
        def repl_cross(m: re.Match) -> str:
            sh = m.group(1).strip("'")
            coord = m.group(2)
            return repr(self._to_num(self.eval_cell(sh, coord)))

        expr = re.sub(r"('?[A-Za-z0-9_& ]+'?)!(\$?[A-Z]+\$?\d+)", repl_cross, expr)

        # Resolve local cell refs
        def repl_local(m: re.Match) -> str:
            coord = m.group(1)
            return repr(self._to_num(self.eval_cell(sheet, coord)))

        expr = re.sub(r'\b(\$?[A-Z]+\$?\d+)\b', repl_local, expr)

        # Safe arithmetic AST evaluation
        node = ast.parse(expr, mode="eval")
        return self._eval_ast(node.body)

    def _eval_ast(self, node) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.UnaryOp):
            v = self._eval_ast(node.operand)
            if isinstance(node.op, ast.UAdd):
                return +v
            if isinstance(node.op, ast.USub):
                return -v
        if isinstance(node, ast.BinOp):
            l, r = self._eval_ast(node.left), self._eval_ast(node.right)
            if isinstance(node.op, ast.Add):
                return l + r
            if isinstance(node.op, ast.Sub):
                return l - r
            if isinstance(node.op, ast.Mult):
                return l * r
            if isinstance(node.op, ast.Div):
                return l / r if r != 0 else 0.0
            if isinstance(node.op, ast.Pow):
                return l ** r
        raise ValueError(f"Unsupported AST node: {ast.dump(node)}")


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


def render_workbook(ver: str, xlsx_path: Path, prefix: str) -> tuple[str, int, dict[str, str]]:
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
                # Fallback INR formatting for currency sheets if format string is General
                if is_f and isinstance(v, (int, float)) and fmt in ("General", "") and "Procurement" not in name:
                    if not (name == "Top_Cost_Drivers" and c == 8):
                        if name.endswith("BOM_Itemized") and c == 6:
                            pass
                disp = format_val(v, fmt)
                num_cls = ' class="num"' if isinstance(v, (int, float)) else ""
                if is_f:
                    formula_count += 1
                    tds.append(f'<td{num_cls} data-formula="{html.escape(f)}" title="Formula: {html.escape(f)}">{html.escape(disp)}</td>')
                    if name == "Executive_Summary" and r in (5, 8, 11) and c in (2, 3, 4):
                        exec_checks[f"{ws.cell(r, c).coordinate}"] = disp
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
        f'<div class="wb-tabs">{"".join(tabs)}</div>\n'
        + "".join(panels)
    )
    return out, formula_count, exec_checks


def patch_page(ver: str, prefix: str, html_name: str, xlsx_path: Path) -> None:
    wb_html, cnt, checks = render_workbook(ver, xlsx_path, prefix)
    p = HW_PAGES / html_name
    txt = p.read_text(encoding="utf-8")
    new_txt, n = re.subn(
        r'<div class="wb-controls">[\s\S]*?(?=\n<h2 id="bom-table">)',
        wb_html,
        txt,
        count=1,
    )
    if n != 1:
        raise RuntimeError(f"Failed to replace workbook block in {html_name} (n={n})")
    p.write_text(new_txt, encoding="utf-8")
    print(f"{ver}: evaluated {cnt} formulas -> Executive_Summary checks: {checks}")


def main() -> None:
    patch_page(
        "V3", "v3", "rpi5-hat-v3-bom-budget.html",
        Path(r"C:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS\RTQI_HW\RPI5-HAT-V3\Outputs\BOM\RTQI_RPi5_V3_Cost_Estimate.xlsx"),
    )
    patch_page(
        "V4", "v4", "rpi5-hat-v4-bom-budget.html",
        Path(r"C:\Users\dell\Downloads\PersonalDriveFolder\IIITS-Project\RTQI_IIITS\RTQI_HW\RPI5-HAT-V4\Outputs\BOM\RTQI_RPi5_V4_Cost_Estimate.xlsx"),
    )


if __name__ == "__main__":
    main()

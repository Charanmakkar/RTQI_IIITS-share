#!/usr/bin/env python3
"""
Build Deliverable A: Master Engineering Document (.DOCX)
Output: deliverables/Pothole_Detection_System_Engineering_Documentation.docx

Generates all 34 numbered chapters required by Planning/plan-prompt.md Section 24A,
grounded strictly in repository-verified hardware/software facts, BOM CSV,
OpenAPI spec, SQLAlchemy/SQLite schemas, and the 8 rendered architecture diagrams.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

REPO_ROOT = Path(__file__).resolve().parent.parent
DELIVERABLES_DIR = REPO_ROOT / "deliverables"
OUT_DOCX = DELIVERABLES_DIR / "Pothole_Detection_System_Engineering_Documentation.docx"
BOM_CSV = REPO_ROOT / "KiCad_Conversion" / "Outputs" / "RTQI_Jetson_HAT_Rev2_Prod_BOM.csv"
OPENAPI_JSON = REPO_ROOT / "server" / "openapi.json"
DIAGRAMS_DIR = REPO_ROOT / "diagrams" / "rendered"

# Palette
NAVY_HEX = "1B365D"
SLATE_HEX = "2C5282"
LIGHT_BG_HEX = "F4F7FA"
ALT_ROW_HEX = "EDF2F7"
WARN_BG_HEX = "FFFBEB"
CODE_BG_HEX = "F1F5F9"
BORDER_HEX = "CBD5E1"

NAVY_RGB = RGBColor(0x1B, 0x36, 0x5D)
SLATE_RGB = RGBColor(0x2C, 0x52, 0x82)
TEXT_RGB = RGBColor(0x1E, 0x29, 0x3B)
MUTED_RGB = RGBColor(0x64, 0x74, 0x8B)
WHITE_RGB = RGBColor(0xFF, 0xFF, 0xFF)


CHAPTER_TITLES: List[str] = [
    "1. Cover Page",
    "2. Document Control and Revision History",
    "3. Executive Summary",
    "4. Project Scope",
    "5. System Requirements",
    "6. Hardware Inventory",
    "7. PCB Analysis",
    "8. Pinout Documentation",
    "9. Electrical Connections",
    "10. Hardware Architecture",
    "11. Software Architecture",
    "12. Technology Stack",
    "13. AI/ML Architecture",
    "14. GPS Integration",
    "15. Detection Tracking",
    "16. Evidence Management",
    "17. Jetson Application",
    "18. Local Storage",
    "19. Server Architecture",
    "20. Database Design",
    "21. API Specifications",
    "22. Dashboard Design",
    "23. GIS Integration",
    "24. Security",
    "25. Installation",
    "26. Implementation Roadmap",
    "27. Testing",
    "28. Troubleshooting",
    "29. Deployment",
    "30. Maintenance",
    "31. Future Enhancements",
    "32. Glossary",
    "33. References",
    "34. Appendices",
]


class DocBuilder:
    def __init__(self) -> None:
        self.doc = Document()
        self.table_counter = 0
        self.figure_counter = 0
        self._configure_page_and_styles()

    def _configure_page_and_styles(self) -> None:
        section = self.doc.sections[0]
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)
        section.left_margin = Inches(0.75)
        section.right_margin = Inches(0.75)
        section.different_first_page_header_footer = True

        # Enable automatic field update on open in Word (settings.xml)
        settings = self.doc.settings.element
        update_fields = settings.find(qn("w:updateFields"))
        if update_fields is None:
            update_fields = OxmlElement("w:updateFields")
            update_fields.set(qn("w:val"), "true")
            settings.append(update_fields)
        else:
            update_fields.set(qn("w:val"), "true")

        # Base Normal style
        normal = self.doc.styles["Normal"]
        normal.font.name = "Calibri"
        normal.font.size = Pt(10.5)
        normal.font.color.rgb = TEXT_RGB
        normal.paragraph_format.space_after = Pt(5)
        normal.paragraph_format.line_spacing = 1.15

        # Heading 1 / 2 / 3
        h1 = self.doc.styles["Heading 1"]
        h1.font.name = "Calibri"
        h1.font.size = Pt(16)
        h1.font.bold = True
        h1.font.color.rgb = NAVY_RGB
        h1.paragraph_format.space_before = Pt(14)
        h1.paragraph_format.space_after = Pt(6)
        h1.paragraph_format.keep_with_next = True

        h2 = self.doc.styles["Heading 2"]
        h2.font.name = "Calibri"
        h2.font.size = Pt(13)
        h2.font.bold = True
        h2.font.color.rgb = SLATE_RGB
        h2.paragraph_format.space_before = Pt(10)
        h2.paragraph_format.space_after = Pt(4)
        h2.paragraph_format.keep_with_next = True

        h3 = self.doc.styles["Heading 3"]
        h3.font.name = "Calibri"
        h3.font.size = Pt(11)
        h3.font.bold = True
        h3.font.color.rgb = TEXT_RGB
        h3.paragraph_format.space_before = Pt(7)
        h3.paragraph_format.space_after = Pt(3)
        h3.paragraph_format.keep_with_next = True

        # Running Header & Footer (Pages 2+)
        header = section.header
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run(
            "RTQI Pothole Detection, Geo-Tagging & Monitoring System  |  RTQI-DOC-ENG-001 (Rev 2.0)"
        )
        hrun.font.size = Pt(8.5)
        hrun.font.color.rgb = MUTED_RGB

        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        fr1 = fp.add_run("IIIT Sri City / STRG  •  NVIDIA Jetson Nano 4GB B01 + RTQI_Jetson_HAT Rev2_Prod  •  Page ")
        fr1.font.size = Pt(8.5)
        fr1.font.color.rgb = MUTED_RGB
        self._add_field(fp, "PAGE")
        fr2 = fp.add_run(" of ")
        fr2.font.size = Pt(8.5)
        fr2.font.color.rgb = MUTED_RGB
        self._add_field(fp, "NUMPAGES")

    @staticmethod
    def _add_field(paragraph, field_name: str) -> None:
        run = paragraph.add_run()
        run.font.size = Pt(8.5)
        run.font.color.rgb = MUTED_RGB
        fld_char1 = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
        instr_text = parse_xml(r'<w:instrText %s xml:space="preserve"> %s </w:instrText>' % (nsdecls("w"), field_name))
        fld_char2 = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
        fld_char3 = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
        run._r.append(fld_char1)
        run._r.append(instr_text)
        run._r.append(fld_char2)
        run._r.append(fld_char3)

    @staticmethod
    def _set_cell_shading(cell, fill_hex: str) -> None:
        shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
        cell._tc.get_or_add_tcPr().append(shading)

    @staticmethod
    def _set_table_borders(table, border_color: str = BORDER_HEX) -> None:
        tbl_pr = table._tbl.tblPr
        borders = parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
            f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{border_color}"/>'
            f'<w:left w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
            f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
            f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="{border_color}"/>'
            f"</w:tblBorders>"
        )
        tbl_pr.append(borders)

    @staticmethod
    def _repeat_header_row(row) -> None:
        tr_pr = row._tr.get_or_add_trPr()
        tr_pr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
        tr_pr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))

    def h1(self, title: str, page_break: bool = True) -> None:
        if page_break:
            self.doc.add_page_break()
        p = self.doc.add_heading(title, level=1)
        # Add subtle bottom border to Heading 1
        p_pr = p._p.get_or_add_pPr()
        pbdr = parse_xml(
            f'<w:pBdr {nsdecls("w")}>'
            f'<w:bottom w:val="single" w:sz="8" w:space="4" w:color="{NAVY_HEX}"/>'
            f"</w:pBdr>"
        )
        p_pr.append(pbdr)

    def h2(self, title: str) -> None:
        self.doc.add_heading(title, level=2)

    def h3(self, title: str) -> None:
        self.doc.add_heading(title, level=3)

    def p(self, text: str, bold_prefix: Optional[str] = None) -> None:
        para = self.doc.add_paragraph()
        if bold_prefix:
            r_pre = para.add_run(bold_prefix)
            r_pre.bold = True
            r_pre.font.color.rgb = TEXT_RGB
        r = para.add_run(text)
        r.font.color.rgb = TEXT_RGB

    def bullets(self, items: Sequence[Tuple[str, str]]) -> None:
        for lead, body in items:
            para = self.doc.add_paragraph(style="List Bullet")
            if lead:
                r_lead = para.add_run(lead)
                r_lead.bold = True
                r_lead.font.color.rgb = TEXT_RGB
            r_body = para.add_run(body)
            r_body.font.color.rgb = TEXT_RGB

    def callout(self, title: str, body: str, bg_hex: str = WARN_BG_HEX) -> None:
        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        cell = tbl.cell(0, 0)
        cell.width = Inches(7.0)
        self._set_cell_shading(cell, bg_hex)
        tc_pr = cell._tc.get_or_add_tcPr()
        tc_pr.append(
            parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                f'<w:left w:val="single" w:sz="18" w:space="0" w:color="{NAVY_HEX}"/>'
                f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
                f'<w:right w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
                f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
                f"</w:tcBorders>"
            )
        )
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(4)
        rt = p.add_run(f"{title}: ")
        rt.bold = True
        rt.font.size = Pt(9.5)
        rt.font.color.rgb = NAVY_RGB
        rb = p.add_run(body)
        rb.font.size = Pt(9.5)
        rb.font.color.rgb = TEXT_RGB
        self.doc.add_paragraph()

    def code_block(self, code: str, caption: Optional[str] = None) -> None:
        if caption:
            cp = self.doc.add_paragraph()
            cp.paragraph_format.space_after = Pt(2)
            cp.paragraph_format.keep_with_next = True
            rc = cp.add_run(caption)
            rc.bold = True
            rc.font.size = Pt(9)
            rc.font.color.rgb = SLATE_RGB
        tbl = self.doc.add_table(rows=1, cols=1)
        tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
        tbl.autofit = False
        cell = tbl.cell(0, 0)
        cell.width = Inches(7.0)
        self._set_cell_shading(cell, CODE_BG_HEX)
        self._set_table_borders(tbl, BORDER_HEX)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.line_spacing = 1.05
        run = p.add_run(code.strip("\n"))
        run.font.name = "Consolas"
        run.font.size = Pt(8.5)
        run.font.color.rgb = TEXT_RGB
        self.doc.add_paragraph()

    def add_table(
        self,
        caption: str,
        headers: Sequence[str],
        rows: Sequence[Sequence[str]],
        col_widths: Optional[Sequence[float]] = None,
        font_size: float = 8.5,
    ) -> None:
        self.table_counter += 1
        cap_p = self.doc.add_paragraph()
        cap_p.paragraph_format.space_before = Pt(4)
        cap_p.paragraph_format.space_after = Pt(3)
        cap_p.paragraph_format.keep_with_next = True
        r_cap = cap_p.add_run(f"Table {self.table_counter}: {caption}")
        r_cap.bold = True
        r_cap.font.size = Pt(9.5)
        r_cap.font.color.rgb = NAVY_RGB

        num_cols = len(headers)
        widths = list(col_widths) if col_widths else [7.0 / num_cols] * num_cols
        table = self.doc.add_table(rows=len(rows) + 1, cols=num_cols)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        self._set_table_borders(table)

        # Header row
        hdr_row = table.rows[0]
        self._repeat_header_row(hdr_row)
        for idx, text in enumerate(headers):
            cell = hdr_row.cells[idx]
            cell.width = Inches(widths[idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            self._set_cell_shading(cell, NAVY_HEX)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(str(text))
            r.bold = True
            r.font.size = Pt(font_size)
            r.font.color.rgb = WHITE_RGB

        # Data rows
        for r_idx, row_data in enumerate(rows):
            row = table.rows[r_idx + 1]
            tr_pr = row._tr.get_or_add_trPr()
            tr_pr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
            fill = ALT_ROW_HEX if r_idx % 2 == 1 else "FFFFFF"
            for c_idx in range(num_cols):
                val = row_data[c_idx] if c_idx < len(row_data) else ""
                cell = row.cells[c_idx]
                cell.width = Inches(widths[c_idx])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.TOP
                self._set_cell_shading(cell, fill)
                p = cell.paragraphs[0]
                p.paragraph_format.space_before = Pt(2.5)
                p.paragraph_format.space_after = Pt(2.5)
                p.paragraph_format.line_spacing = 1.08
                r = p.add_run(str(val))
                r.font.size = Pt(font_size)
                r.font.color.rgb = TEXT_RGB

        self.doc.add_paragraph()

    def add_figure(self, filename: str, caption: str, width_in: float = 6.7) -> None:
        img_path = DIAGRAMS_DIR / filename
        if not img_path.is_file():
            raise FileNotFoundError(f"Missing rendered diagram PNG: {img_path}")
        self.figure_counter += 1
        p_img = self.doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(6)
        p_img.paragraph_format.space_after = Pt(3)
        p_img.paragraph_format.keep_with_next = True
        p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

        p_cap = self.doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_cap.paragraph_format.space_after = Pt(8)
        r = p_cap.add_run(f"Figure {self.figure_counter}: {caption}")
        r.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = NAVY_RGB

    def add_toc_and_summary(self) -> None:
        self.doc.add_page_break()
        p_title = self.doc.add_paragraph()
        p_title.paragraph_format.space_after = Pt(8)
        rt = p_title.add_run("Table of Contents")
        rt.bold = True
        rt.font.size = Pt(16)
        rt.font.color.rgb = NAVY_RGB

        # Word automatic TOC XML field
        p_toc = self.doc.add_paragraph()
        run = p_toc.add_run()
        fld_begin = parse_xml(r'<w:fldChar %s w:fldCharType="begin"/>' % nsdecls("w"))
        instr = parse_xml(
            r'<w:instrText %s xml:space="preserve"> TOC \o "1-3" \h \z \u </w:instrText>' % nsdecls("w")
        )
        fld_sep = parse_xml(r'<w:fldChar %s w:fldCharType="separate"/>' % nsdecls("w"))
        placeholder = parse_xml(
            r'<w:t %s>Right-click and select "Update Field" (or open in Microsoft Word with automatic field update enabled) to refresh page numbers.</w:t>'
            % nsdecls("w")
        )
        fld_end = parse_xml(r'<w:fldChar %s w:fldCharType="end"/>' % nsdecls("w"))
        run._r.append(fld_begin)
        run._r.append(instr)
        run._r.append(fld_sep)
        run._r.append(placeholder)
        run._r.append(fld_end)

        p_note = self.doc.add_paragraph()
        rn = p_note.add_run(
            "Note: settings.xml has w:updateFields=true configured. Table 2 below provides the programmatic 34-chapter Document Structure Summary."
        )
        rn.italic = True
        rn.font.size = Pt(9)
        rn.font.color.rgb = MUTED_RGB

        summaries = [
            ("1. Cover Page", "Title, platform target, revision, date, document ID, IIIT Sri City / STRG attribution"),
            ("2. Document Control and Revision History", "Metadata, classification legend (CONFIRMED/PROBABLE/UNVERIFIED), revision log"),
            ("3. Executive Summary", "End-to-end product architecture, readiness baseline, key architectural decisions"),
            ("4. Project Scope", "In-scope capabilities, v1 boundaries, explicitly unverified external hardware items"),
            ("5. System Requirements", "Formal SRS (FR-001..FR-038, NFR-001..NFR-025), HRS (HR-001..HR-013), Use Cases"),
            ("6. Hardware Inventory", "Jetson Nano B01 target, RTQI_Jetson_HAT Rev2_Prod 92-part BOM, external peripherals"),
            ("7. PCB Analysis", "4-layer stackup, power path (J3/J4/U5/U9/U6/U7/U10/U11), U1/U2/U3/U4/U8 analysis, V3 warning"),
            ("8. Pinout Documentation", "40-pin J6<->J41 physical vs logical Tegra GPIO, polarity, pull-ups, safe bench testing"),
            ("9. Electrical Connections", "Complete system wiring matrix, unverified external links, pre-power-on checklist"),
            ("10. Hardware Architecture", "Hardware block diagram (Figure 1) and pin connection matrix diagram (Figure 2)"),
            ("11. Software Architecture", "5-layer architecture (Figure 3), module diagram (Figure 4), DFD (Figure 5), sequence (Figure 6)"),
            ("12. Technology Stack", "Technology decision matrix, pinned dependencies, Native vs Docker evaluation"),
            ("13. AI/ML Architecture", "Dataset leakage guard, YOLOv8n/YOLO11n ONNX/TRT, FrameProcessor, SeverityEstimator, metrics"),
            ("14. GPS Integration", "NEO-F10N-01B NMEA/UART, time sync hierarchy, timestamp-aligned matching, GPS failure mode"),
            ("15. Detection Tracking", "Two-tier Edge Tracker vs Server Association, concurrency-safe pothole_code, anti-over-merging"),
            ("16. Evidence Management", "Immutable original + annotated/thumbnail, SHA-256, storage paths, privacy blur & access rules"),
            ("17. Jetson Application", "All 15 Python 3.6.9-safe edge modules + hat_sensors.py, concurrency model, directory tree"),
            ("18. Local Storage", "SQLite WAL outbox, sync state machine, backoff, power-loss recovery, FIFO completed-only pruning"),
            ("19. Server Architecture", "Option A vs Option B comparison, FastAPI responsibilities, upload security, rate limiting"),
            ("20. Database Design", "11 server tables + 4 edge tables, storage layout, ER diagram (Figure 7)"),
            ("21. API Specifications", "All 27 /api/v1/* endpoints, canonical JSON wire payloads, OpenAPI 3.1 parity"),
            ("22. Dashboard Design", "Zero-build Vanilla ES6 SPA, 10 KPIs, Bearer-blob viewer, RBAC workflow, Chart.js & exports"),
            ("23. GIS Integration", "Leaflet 1.9.4 + MarkerCluster + Heat, offline canvas fallback, unlocated potholes panel"),
            ("24. Security", "4-role RBAC matrix, physical-access vehicle threat model, PBKDF2/JWT, encrypted backups"),
            ("25. Installation", "Section 18 Installation Guides A-G (Jetson, Server, DB, Backend, Frontend, Map, Nginx/TLS)"),
            ("26. Implementation Roadmap", "14-stage execution roadmap (Stages 1-14), dependencies, and decision log"),
            ("27. Testing", "Software-verified automated suite vs Hardware-Not-Executed bench/field test matrix"),
            ("28. Troubleshooting", "Hardware, UART/SPI/I2C, AI/camera, SQLite/sync, server/API, and dashboard diagnostics"),
            ("29. Deployment", "Production topology, Nginx TLS, systemd units, Deployment Architecture diagram (Figure 8)"),
            ("30. Maintenance", "Daily/weekly/monthly/quarterly maintenance schedule, backup/restore drills, log rotation"),
            ("31. Future Enhancements", "Multi-vehicle fleet, multi-camera, crack/surface defects, depth fusion, municipal GIS"),
            ("32. Glossary", "System, hardware, GNSS, CV/AI, and software engineering terminology"),
            ("33. References", "Repository specifications, IC datasheets, NVIDIA JetPack docs, and library references"),
            ("34. Appendices", "Unverified hardware confirmation checklist, sample SQL schemas, edge/server config templates"),
        ]
        self.add_table(
            "Document Structure Summary (All 34 Chapters)",
            ["Chapter Title", "Primary Scope & Authoritative Content"],
            summaries,
            col_widths=[2.5, 4.5],
            font_size=8.5,
        )


def load_bom_rows() -> List[Dict[str, str]]:
    with BOM_CSV.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_openapi_endpoints() -> List[Tuple[str, str, str]]:
    spec = json.loads(OPENAPI_JSON.read_text(encoding="utf-8"))
    rows: List[Tuple[str, str, str]] = []
    for path, methods in spec.get("paths", {}).items():
        for method, meta in methods.items():
            if method.lower() in ("get", "post", "patch", "put", "delete"):
                rows.append((method.upper(), path, meta.get("summary", "")))
    return rows


def build_document() -> Path:
    DELIVERABLES_DIR.mkdir(parents=True, exist_ok=True)
    db = DocBuilder()
    bom_rows = load_bom_rows()
    openapi_rows = load_openapi_endpoints()

    # =========================================================================
    # CHAPTER 1: COVER PAGE
    # =========================================================================
    p_org = db.doc.add_paragraph()
    p_org.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_org.paragraph_format.space_before = Pt(36)
    r_org = p_org.add_run("INDIAN INSTITUTE OF INFORMATION TECHNOLOGY SRI CITY (IIITS)\nSMART TRANSPORTATION RESEARCH GROUP (STRG)")
    r_org.bold = True
    r_org.font.size = Pt(11)
    r_org.font.color.rgb = SLATE_RGB

    # Heading 1 for Chapter 1 right on cover page (styled nicely)
    p_h1 = db.doc.add_heading("1. Cover Page", level=1)
    p_h1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_h1.paragraph_format.space_before = Pt(28)
    p_h1.paragraph_format.space_after = Pt(6)

    p_title = db.doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(8)
    p_title.paragraph_format.space_after = Pt(12)
    r_t = p_title.add_run("AI-Powered Pothole Detection, Geo-Tagging & Monitoring System\n(RTQI_pcb)")
    r_t.bold = True
    r_t.font.size = Pt(24)
    r_t.font.color.rgb = NAVY_RGB

    p_sub = db.doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(24)
    r_sub = p_sub.add_run("Master Engineering Documentation — Hardware Reverse Engineering, Edge AI Pipeline, Central FastAPI Server, PostgreSQL Schema & Interactive GIS Dashboard")
    r_sub.font.size = Pt(12.5)
    r_sub.font.color.rgb = SLATE_RGB

    cover_meta = [
        ("Document ID", "RTQI-DOC-ENG-001"),
        ("Document Revision", "Rev 2.0 (Master Baseline — Aligned with Codebase & Rev2_Prod BOM)"),
        ("Issue Date", "2026-12-19"),
        ("Target Edge Platform", "NVIDIA Jetson Nano 4 GB Developer Kit (P3449 B01 Carrier, JetPack 4.6.x / Python 3.6.9)"),
        ("Target Sensor HAT", "RTQI_Jetson_HAT Rev2_Prod (4-Layer Altium PCB, 92 Assembled Placements + 11 DNP Pads)"),
        ("Hardware Attribution", "IIIT Sri City / Smart Transportation Research Group (STRG) — RTQI_Jetson_HAT"),
        ("Central Server Stack", "Python FastAPI + SQLAlchemy 2.0 + Alembic + PostgreSQL 15+ (Prod) / SQLite (Dev) + Nginx TLS"),
        ("Web GIS Frontend", "Vanilla HTML5 / CSS3 / ES6 Modules + Leaflet 1.9.4 + MarkerCluster + Heatmap + Chart.js 4.4.4"),
        ("Verification Integrity Mode", "Software-Verified (Dev/Mock/API/UI Tests) | Physical Bench & Vehicle Trials: Not Executed on Hardware"),
    ]
    p_cov_intro = db.doc.add_paragraph()
    p_cov_intro.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cov_intro.paragraph_format.space_after = Pt(6)
    r_ci = p_cov_intro.add_run("Table 1 summarizes document identification, hardware targets, and software stack metadata.")
    r_ci.font.size = Pt(9.5)
    r_ci.font.color.rgb = MUTED_RGB
    db.add_table("Document Identification & Target Platform Summary", ["Attribute", "Specification"], cover_meta, col_widths=[2.3, 4.7], font_size=9.5)

    db.callout(
        "HARDWARE INTEGRITY NOTICE",
        "All PCB pinouts, component MPNs, and net assignments reflect RTQI_Jetson_HAT Rev2_Prod CAD/BOM/netlist outputs. External peripherals (camera model/calibration, GNSS antenna model, power supply selection, CR2032 cell presence) and bench/vehicle measurements remain explicitly tagged [UNVERIFIED / MISSING] or [Not Executed on Hardware] until physical Stage 4/13 testing.",
    )

    # =========================================================================
    # AUTOMATIC TOC + 34-SECTION SUMMARY TABLE
    # =========================================================================
    db.add_toc_and_summary()

    # =========================================================================
    # CHAPTER 2: DOCUMENT CONTROL AND REVISION HISTORY
    # =========================================================================
    db.h1("2. Document Control and Revision History")
    db.p(
        "This Master Engineering Document serves as the single authoritative reference for the RTQI Pothole Detection, Geo-Tagging, and Monitoring System. Every hardware specification, database column, REST API route, configuration parameter, and file path in this document is synchronized directly with the repository source code and KiCad/Altium manufacturing outputs. Table 3 lists document control metadata, Table 4 defines the verification classification tags enforced throughout all chapters, and Table 5 records the revision history."
    )
    db.add_table(
        "Document Control Metadata",
        ["Field", "Value"],
        [
            ("Document Title", "Pothole Detection System Master Engineering Documentation"),
            ("Document ID", "RTQI-DOC-ENG-001"),
            ("Current Revision", "Rev 2.0"),
            ("Effective Date", "2026-12-19"),
            ("Authoring Team", "Multidisciplinary RTQI Engineering & Documentation Team (IIIT Sri City / STRG)"),
            ("Companion Workbook", "deliverables/Pothole_Detection_System_Technical_Workbook.xlsx (29 Worksheets)"),
            ("Source Specifications", "SPEC.md, Planning/plan-prompt.md, docs/PHASE0_HARDWARE_DISCOVERY.md, docs/SRS_HRS.md, docs/SYSTEM_ARCHITECTURE.md, docs/ROADMAP_AND_STATUS.md, docs/PROJECT_EXECUTION_GUIDE.md"),
            ("Hardware Baseline", "RTQI_Jetson_HAT Rev2_Prod (RTQI_Jetson_HAT_Rev2_Prod_BOM.csv, schematic-netlist.xml)"),
        ],
        col_widths=[2.2, 4.8],
    )
    db.add_table(
        "Verification Classification Legend",
        ["Classification Tag", "Meaning & Engineering Rule"],
        [
            ("CONFIRMED", "Directly verified from Altium PCB/schematic, KiCad netlist XML, Rev2_Prod BOM CSV, official IC/NVIDIA datasheets, or executed software implementation."),
            ("PROBABLE", "Inferred from sibling repository documentation (e.g., USB UVC camera in docs/pi-to-jetson-migration.md); requires physical confirmation on bench unit."),
            ("UNVERIFIED / MISSING", "Absent from supplied project artifacts or dependent on physical electrical/RF/thermal/mechanical bench measurement. Never fabricated."),
            ("Not Executed on Hardware", "Test or operational step requiring physical Jetson Nano B01, RTQI HAT Rev2_Prod, camera, antenna, or vehicle road trials."),
        ],
        col_widths=[1.9, 5.1],
    )
    db.add_table(
        "Revision History",
        ["Revision", "Date", "Author", "Description of Changes"],
        [
            ("Rev 0.1", "2026-12-17", "IIITS / STRG Hardware Team", "Altium RTQI_Jetson_HAT Rev2_Prod DRC clean export, BOM, and initial hardware review."),
            ("Rev 1.0", "2026-12-19", "RTQI Architecture Team", "Phase 0 discovery, formal SRS/HRS, 5-layer architecture, 8 editable diagrams, and 14-stage roadmap."),
            ("Rev 2.0", "2026-12-19", "RTQI Engineering Team", "Complete synchronization with implemented 15-module edge/rtqi_edge/, FastAPI 11-table server/, Leaflet dashboard/, 27 REST operations, and 34-chapter master DOCX."),
        ],
        col_widths=[0.9, 1.1, 1.8, 3.2],
    )

    # =========================================================================
    # CHAPTER 3: EXECUTIVE SUMMARY
    # =========================================================================
    db.h1("3. Executive Summary")
    db.p(
        "The RTQI Pothole Detection, Geo-Tagging & Monitoring System is an end-to-end, offline-resilient edge-to-cloud/local-server road inspection platform designed for municipal road maintenance and transportation research. Installed in a survey vehicle, an NVIDIA Jetson Nano 4 GB Developer Kit (P3449 B01 carrier) paired with the custom 4-layer RTQI_Jetson_HAT (Rev2_Prod) continuously acquires forward road imagery, executes real-time YOLO pothole detection, tracks and deduplicates candidate potholes across frames, aligns events to dual-band L1/L5 GNSS coordinates (u-blox NEO-F10N-01B) and battery-backed RTC time (DS3231SN#), and stores immutable JPEG evidence alongside a local SQLite Write-Ahead Log (WAL) outbox."
    )
    db.p(
        "Because survey vehicles frequently traverse cellular dead zones, the edge application enforces strict offline-first persistence: records and evidence images are never pruned until the Central Local Server returns HTTP 200/201 acknowledgements with verified SHA-256 checksums. On the server tier, a FastAPI backend backed by PostgreSQL 15+ (production) or SQLite (development/CI) associates incoming Detection_Events with unique physical Pothole_Entities using Haversine proximity combined with class, GPS quality, and same-pass track_id separation rules. Authorized municipal teams inspect located and unlocated potholes through a zero-build-step Leaflet/Chart.js GIS dashboard enforcing a 4-role RBAC policy (viewer, operator, reviewer, admin). Table 6 summarizes current subsystem readiness and verification boundaries."
    )
    db.add_table(
        "System Readiness & Integrity Summary",
        ["Subsystem", "Implementation Baseline", "Verification Status"],
        [
            ("Edge Hardware (Jetson B01 + Rev2_Prod HAT)", "103 PCB designators (92 assembled BOM parts + 11 DNP pads) audited; 40-pin J6<->J41 mapped.", "PCB Design CONFIRMED; Bench Stack UNVERIFIED"),
            ("External Peripherals (Camera, Antenna, PSU)", "Interfaces parameterized in edge/rtqi_edge/config_manager.py; UVC/CSI/UART ready.", "UNVERIFIED / MISSING (User Hardware TBD)"),
            ("Edge Application (edge/rtqi_edge/)", "15 modular Python 3.6.9-safe components + hat_sensors.py + main.py + 4 AI tools.", "Software-Tested (Mock/SQLite/AST); HW Not Executed"),
            ("Central Server & DB (server/app/)", "FastAPI app, 11 SQLAlchemy 2.0 tables, Alembic 0001, 27 API operations, RBAC, exports.", "Software-Tested (SQLite/TestClient/OpenAPI Parity)"),
            ("Web GIS Dashboard (dashboard/)", "HTML5/CSS3/ES6 SPA, Leaflet 1.9.4 + Cluster + Heat, Unlocated drawer, Bearer-blob images.", "Software-Tested (Static/DOM/JS Validation)"),
        ],
        col_widths=[2.1, 3.0, 1.9],
    )

    # =========================================================================
    # CHAPTER 4: PROJECT SCOPE
    # =========================================================================
    db.h1("4. Project Scope")
    db.h2("4.1 In-Scope Product Capabilities (v1.0)")
    db.bullets([
        ("Continuous Edge Road Monitoring: ", "Camera capture (USB UVC, MIPI CSI-2 GStreamer, folder replay, synthetic test feed), optional lens undistortion, road ROI cropping, letterboxing (640x640), and blur scoring."),
        ("AI Inference & Decoupled Severity: ", "Pluggable YOLOv8n/YOLO11n inference (TensorRT FP16, ONNX Runtime, Ultralytics, deterministic mock) plus SeverityEstimator decoupled from raw model confidence."),
        ("Two-Tier Tracking & Deduplication: ", "Edge IoU/centroid tracking with N-of-M temporal confirmation and cooldown suppression, followed by server-side non-blind entity association (PTH-YYYYMMDD-NNNN)."),
        ("Precision GNSS & Time Sync: ", "u-blox NEO-F10N-01B NMEA parsing (GGA/RMC/GSA) over /dev/ttyTHS1 at 38,400 baud, DS3231 RTC fallback, 1PPS hook, timestamp-aligned matching, and safe GPS-unavailable handling."),
        ("Immutable Evidence & Offline Sync: ", "Original/annotated/thumbnail JPEG generation with SHA-256 checksums, SQLite WAL outbox, exponential backoff retries, power-loss recovery, and FIFO completed-only pruning."),
        ("Central Server, RBAC & GIS Dashboard: ", "FastAPI REST API (/api/v1/*), 11-table database, 4-role RBAC, merge/split workflow, 10 KPI cards, Leaflet clustering/heatmap + Unlocated Potholes drawer, Chart.js analytics, and CSV/XLSX/PDF/ZIP exports."),
    ])
    db.h2("4.2 Explicit Scope Boundaries & Unverified Inputs")
    db.p(
        "To prevent scope creep and maintain strict engineering honesty, features requiring unverified physical hardware or future municipal enterprise integrations are cleanly isolated behind configuration seams:"
    )
    db.bullets([
        ("Camera Model & Intrinsics: ", "Exact sensor, USB UVC vs MIPI CSI-2 choice, resolution/FPS, FOV, mounting height/angle, and camera_matrix_k/dist_coeffs/H_road_plane are UNVERIFIED / MISSING."),
        ("GNSS Antenna & Coin Cell: ", "Exact L1/L5 antenna model/gain and whether a 3 V CR2032 cell is installed in BT1 are UNVERIFIED."),
        ("Power Selection & J5 Bridging: ", "Choice between 15 V USB-C PD (J4), 3S/4S DC battery (J3 XT30), or dual-supply J25+J3/J4—and load qualification of J5—are UNVERIFIED."),
        ("Trained AI Weights: ", "Custom municipal road dataset and trained .pt/.onnx/.engine weights are UNVERIFIED / MISSING; the codebase ships complete training/ONNX/TensorRT tooling and a deterministic mock backend."),
        ("Multi-Vehicle / Multi-Camera / Additional Defect Classes: ", "Data schemas already include device_id, camera_id, and extensible detection_class, while v1.0 focuses on single-camera pothole detection."),
    ])

    # =========================================================================
    # CHAPTER 5: SYSTEM REQUIREMENTS
    # =========================================================================
    db.h1("5. System Requirements")
    db.p(
        "Requirements are formally partitioned into Functional Requirements (FR-001 through FR-038), Non-Functional Requirements (NFR-001 through NFR-025), and Hardware Requirements (HR-001 through HR-013), synchronized with docs/SRS_HRS.md and the Requirement Traceability sheet in Deliverable B."
    )
    db.h2("5.1 Functional Requirements Summary (FR-001 – FR-038)")
    db.p("Table 7 catalogs all 38 functional requirements (FR-001 through FR-038) mapped to their primary implementation modules across edge/rtqi_edge/, server/app/routers/, server/app/services/, and dashboard/js/.")
    fr_rows = [
        ("FR-001", "Camera Capture", "Capture continuous frames (UVC, CSI GStreamer, folder, synthetic) with monotonic & UTC timestamps.", "edge/rtqi_edge/camera_manager.py"),
        ("FR-002", "Camera Fault Recovery", "Detect camera disconnect/timeout, update camera_status, reconnect via exponential backoff.", "edge/rtqi_edge/camera_manager.py"),
        ("FR-003", "Frame Preprocessing", "Optional undistortion, ROI crop, 640x640 letterbox, CLAHE, Laplacian blur score; preserve raw frame.", "edge/rtqi_edge/frame_processor.py"),
        ("FR-004", "AI Inference", "Run pothole object detection via tensorrt, onnx, ultralytics, or mock backend.", "edge/rtqi_edge/ai_inference.py"),
        ("FR-005", "Unique Event IDs", "Assign globally unique UUIDv4 event_id and idempotency_key to every accepted event.", "edge/rtqi_edge/event_manager.py"),
        ("FR-006", "Detection Validation", "Filter candidates by min_confidence, class whitelist, area bounds, and class-aware NMS.", "edge/rtqi_edge/detection_validator.py"),
        ("FR-007", "Decoupled Severity", "Estimate visual/calibrated/sensor-fused severity strictly decoupled from raw model confidence.", "edge/rtqi_edge/detection_validator.py"),
        ("FR-008", "Multi-Frame Tracking", "Associate detections across frames via IoU + centroid distance with persistent track_id.", "edge/rtqi_edge/detection_tracker.py"),
        ("FR-009", "Temporal Confirmation & Cooldown", "Enforce N-of-M confirmation (3/5) and cooldown (5.0 s) to emit 1 event per pothole pass.", "edge/rtqi_edge/detection_validator.py"),
        ("FR-010", "GNSS NMEA Parsing", "Parse checksum-verified GGA/RMC/GSA sentences from /dev/ttyTHS1 (38,400 8N1).", "edge/rtqi_edge/gps_manager.py"),
        ("FR-011", "Time Sync & RTC/1PPS", "Use monotonic ns helper, DS3231 RTC fallback (when OSF=0), and optional 1PPS monitoring.", "edge/rtqi_edge/time_sync.py"),
        ("FR-012", "Aligned Geolocation", "Match frame timestamp to GPS via exact_sync (<=0.25s), interpolated, or nearest_within_window.", "edge/rtqi_edge/gps_manager.py"),
        ("FR-013", "GPS-Unavailable Resilience", "Continue detection without GPS; store latitude=NULL, method='unavailable'; never fabricate coords.", "edge/rtqi_edge/gps_manager.py"),
        ("FR-014", "Multi-Variant Evidence", "Save unaltered original, annotated, and thumbnail JPEGs with unique UUIDv4 evidence_id.", "edge/rtqi_edge/evidence_manager.py"),
        ("FR-015", "Checksums & Metadata", "Compute SHA-256 checksum, byte size, pixel dims, and JSON metadata sidecar per file.", "edge/rtqi_edge/evidence_manager.py"),
        ("FR-016", "Original Immutability & Privacy", "Never overwrite original; apply optional privacy_blur_enabled only to derivatives.", "edge/rtqi_edge/evidence_manager.py"),
        ("FR-017", "SQLite WAL Persistence", "Persist events, evidence, GPS breadcrumbs, and sync logs atomically in SQLite WAL mode.", "edge/rtqi_edge/local_db.py"),
        ("FR-018", "Resilient Upload Worker", "Upload events, batch events, evidence, GPS batches, heartbeats with backoff + jitter.", "edge/rtqi_edge/upload_queue.py"),
        ("FR-019", "Two-Stage Sync State", "Transition event_synced -> completed ONLY when all linked evidence files reach completed.", "edge/rtqi_edge/upload_queue.py"),
        ("FR-020", "Safe FIFO Disk Pruning", "Above 80% / max_storage_mb, prune ONLY completed evidence images FIFO; keep unsynced data.", "edge/rtqi_edge/evidence_manager.py"),
        ("FR-021", "Device Authentication", "Authenticate devices via X-Device-ID + X-Device-Key (PBKDF2-SHA256 + hmac.compare_digest).", "server/app/security.py"),
        ("FR-022", "Idempotent Ingestion", "Enforce idempotency_key on event, batch, and GPS ingestion (201 created vs 200 duplicate_ignored).", "server/app/routers/detections.py"),
        ("FR-023", "Non-Blind Entity Association", "Associate within 8.0 m Haversine checking class, accuracy, and same-pass track_id separation.", "server/app/services/association.py"),
        ("FR-024", "Atomic Code & Auto-Model Reg", "Generate concurrency-safe PTH-YYYYMMDD-NNNN and auto-register unknown model_version_tag.", "server/app/services/association.py"),
        ("FR-025", "Evidence Upload Security", "Check 10 MiB cap, magic bytes + Pillow decode, Path.resolve() root, SHA-256, 200 retry / 409 conflict.", "server/app/services/evidence_store.py"),
        ("FR-026", "Edge Health Telemetry", "Collect CPU/GPU/RAM/temp/disk/camera/GPS/FPS/queue and send 30 s heartbeats.", "edge/rtqi_edge/health_monitor.py"),
        ("FR-027", "Offline Device Detection", "Flag devices offline when heartbeat age > HEARTBEAT_OFFLINE_THRESHOLD_SEC (120 s).", "server/app/routers/devices.py"),
        ("FR-028", "User & Device Admin", "Register devices, manage 4-role users, and query paginated System_Audit_Logs.", "server/app/routers/devices.py"),
        ("FR-029", "Dashboard Auth & 10 KPIs", "JWT login and real-time display of all 10 required fleet & pothole KPIs.", "dashboard/js/app.js"),
        ("FR-030", "Interactive Map & Unlocated", "Leaflet clustering, heatmap, status markers, filters, search, and separate Unlocated panel.", "dashboard/js/map.js"),
        ("FR-031", "Detail View & Bearer Blobs", "Fetch evidence via Authorization: Bearer -> URL.createObjectURL(blob); show GNSS & history.", "dashboard/js/pothole_detail.js"),
        ("FR-032", "RBAC Pothole Workflow", "Operator maintenance vs Reviewer verify/reject/merge/split with full status & audit logs.", "server/app/routers/potholes.py"),
        ("FR-033", "Original Evidence Guard", "Block overwriting originals; restrict original downloads to reviewer/admin by default.", "server/app/routers/detections.py"),
        ("FR-034", "Analytics Visualizations", "Render daily/monthly trends, device perf, confidence histogram, and geo density.", "dashboard/js/analytics.js"),
        ("FR-035", "Multi-Format Exports", "Export filtered CSV, XLSX, PDF report, and ZIP evidence archive + manifest.csv.", "server/app/services/exports.py"),
        ("FR-036", "Optional HAT Motion Context", "Read ISM330DHCX IMU (0x6B) & IIS2MDC mag (0x1E) over SPI0; attach imu_accel_z_peak_g.", "edge/rtqi_edge/hat_sensors.py"),
        ("FR-037", "Graceful Sensor Degradation", "Operate normally with imu_accel_z_peak_g=NULL when HAT SPI/I2C is absent or disabled.", "edge/rtqi_edge/hat_sensors.py"),
        ("FR-038", "Lazy/Injectable HW Imports", "Lazy-import Linux/Jetson libs so all edge modules test cleanly on Windows/CI.", "edge/rtqi_edge/hat_sensors.py"),
    ]
    db.add_table("Functional Requirements Summary (FR-001 to FR-038)", ["Req ID", "Capability", "Requirement Summary", "Primary File"], fr_rows, col_widths=[0.75, 1.55, 3.0, 1.7], font_size=8.0)

    db.h2("5.2 Non-Functional & Hardware Requirements Summary")
    db.p("Table 8 summarizes the non-functional requirements (NFR-001 through NFR-025) and hardware requirements (HR-001 through HR-013).")
    nfr_hr_rows = [
        ("NFR-001", "Performance", "Edge >=10 FPS (target >=15 FPS TRT FP16 640x640) and <=150 ms frame-to-event latency."),
        ("NFR-002", "Performance", "Server API reads <300 ms p95 up to 100,000 detection_events on PostgreSQL 15+."),
        ("NFR-003 / NFR-004", "Reliability", "100% event preservation offline; WAL crash recovery resets orphaned uploading -> retry_scheduled."),
        ("NFR-005 / NFR-006", "Availability", "Systemd auto-restart (5-10 s); /api/v1/system/health verifies DB + writable evidence root."),
        ("NFR-007 / NFR-008", "Scalability", "Support >=25 Jetsons and >=50 users; UUIDv4 PKs + spatial/temporal indexes across SQLite/PostgreSQL."),
        ("NFR-009 – NFR-012", "Security", "PBKDF2-SHA256 + hmac.compare_digest, JWT Bearer (no query tokens), TLS 1.2+, rate limiting, magic-byte/size/path checks."),
        ("NFR-013 – NFR-018", "Maintainability/Portability", "15 modular edge files (Python 3.6.9 AST-verified), Alembic + OpenAPI parity, zero-build ES6 UI w/ offline map fallback."),
        ("NFR-019 – NFR-025", "Integrity/Privacy/Observability", "SHA-256 verification, immutable originals, audit trails, privacy blur hook, secret redaction in logs."),
        ("HR-001 – HR-003", "Compute/Storage/HAT", "Jetson Nano 4GB B01 (JetPack 4.6.x), >=64GB UHS-I microSD [UNVERIFIED], RTQI_Jetson_HAT Rev2_Prod w/ M2.5 standoffs."),
        ("HR-004 – HR-008", "Sensors & Camera", "NEO-F10N-01B UART/1PPS, L1/L5 antenna [UNVERIFIED], DS3231 + CR2032 [UNVERIFIED], ISM330DHCX/IIS2MDC, Road Camera [UNVERIFIED]."),
        ("HR-009 – HR-013", "Power/Safety/Server/Net", "J3 >=12.5V or J4 15V PD (UVLO ~11.38V); J5 OPEN for bring-up; Dedicated Option A server; LAN/Wi-Fi/LTE link [UNVERIFIED]."),
    ]
    db.add_table("Non-Functional & Hardware Requirements Summary", ["Req ID(s)", "Category", "Target Specification"], nfr_hr_rows, col_widths=[1.3, 1.5, 4.2], font_size=8.5)

    # =========================================================================
    # CHAPTER 6: HARDWARE INVENTORY
    # =========================================================================
    db.h1("6. Hardware Inventory")
    db.p(
        "The hardware baseline combines the confirmed NVIDIA Jetson Nano 4 GB Developer Kit (P3449 B01 carrier) with the custom RTQI_Jetson_HAT Rev2_Prod PCB (92 assembled components in RTQI_Jetson_HAT_Rev2_Prod_BOM.csv plus 11 DNP/copper-pad designators = 103 total schematic designators) and external peripherals whose exact models remain unverified."
    )
    db.h2("6.1 Active ICs, Connectors, Protection & Mechanical Parts (Rev2_Prod)")
    db.p("Table 9 details the active ICs, connectors, MOSFETs, protection devices, LEDs, and magnetics populated on RTQI_Jetson_HAT Rev2_Prod.")
    hw_active = [
        ("U1", "NEO-F10N-01B", "u-blox", "Dual-band L1/L5 GNSS receiver (Flash, TCXO, SAW, LNA)", "3V3_GNSS, V_BCKP", "UART2 (/dev/ttyTHS1, 38400 8N1), 1PPS, RF", "CONFIRMED (FW UNVERIFIED)"),
        ("U2", "ISM330DHCXTR", "STMicroelectronics", "6-axis IMU (3D accel + 3D gyro) + I2C sensor hub master", "3V3_IMU", "SPI0 Mode 3 (/dev/spidev0.0), INT1/2, SHUB", "CONFIRMED"),
        ("U3", "IIS2MDCTR", "STMicroelectronics", "3-axis magnetometer behind U2 sensor hub", "3V3_IMU", "Aux I2C addr 0x1E (WHO_AM_I=0x40)", "CONFIRMED (Cal UNVERIFIED)"),
        ("U4", "DS3231SN#", "Analog Devices / Maxim", "Battery-backed precision RTC + temperature sensor", "3V3_SENS, BT1_POS", "Host I2C1 (/dev/i2c-1) addr 0x68, ~INT/SQW", "CONFIRMED"),
        ("U5, U9", "LM74700QDBVRQ1", "Texas Instruments", "Ideal-diode ORing & reverse-polarity controllers", "3.2–65 V", "Gate drive to Q1 (J3) and Q2 (J4)", "CONFIRMED"),
        ("Q1, Q2", "SQJA60EP-T1_GE3", "Vishay Siliconix", "60 V, 30 A N-Channel PowerPAK SO-8 MOSFETs", "Up to 60 V", "Switches V_FUSED / USBC_FUSED -> V_BUS", "CONFIRMED"),
        ("U6", "LM76005RNPR", "Texas Instruments", "3.5–60 V, 5 A synchronous buck regulator (V_BUS -> 5V_SYS)", "V_BUS (~11.38V UVLO) -> 5.00V", "400 kHz, PGOOD (TP6), L2 6.8 uH", "CONFIRMED (Load sag UNVERIFIED)"),
        ("U7", "TPS7A2033PDBVR", "Texas Instruments", "3.3 V, 300 mA ultra-low-noise LDO (5V_SYS -> 3V3_SENS)", "5.0 V -> 3.3 V", "Always enabled; supplies U4, U10, U11", "CONFIRMED"),
        ("U8", "CH224K", "WCH", "USB-C PD sink controller (R24=56 kOhm -> 15 V PD request)", "VDD via R22 1 kOhm", "CC1/CC2 on J4; PG drives orange LED D9", "CONFIRMED"),
        ("U10, U11", "TPS22917DBVR", "Texas Instruments", "High-side load switches (3V3_SENS -> 3V3_GNSS / 3V3_IMU)", "3.3 V", "Active-high ON (J6.11, J6.12), 100k PU", "CONFIRMED"),
        ("BT1", "3034TR", "Keystone Electronics", "20 mm coin-cell battery holder (CR2032)", "~3.0 V", "Direct to U4.VBAT; R11+D3 to U1.V_BCKP", "CONFIRMED (Cell UNVERIFIED)"),
        ("J1", "U.FL-R-SMT-1(10)", "Hirose", "50 Ohm GNSS RF receptacle with VCC_RF DC bias", "VCC_RF via R2/L1", "50 Ohm coax + DC bias", "CONFIRMED (Antenna UNVERIFIED)"),
        ("J2", "61300211121", "Wurth Elektronik", "2-pin GNSS SAFEBOOT_N header (leave OPEN normally)", "3.3 V", "Pin 1 SAFEBOOT_N, Pin 2 GND", "CONFIRMED"),
        ("J3", "XT30PW-M", "AMASS", "2-pin XT30 male DC battery input connector", ">11.4–28 V", "P=VBATT_IN, N=GND, F1 5A, D4 28V TVS", "CONFIRMED"),
        ("J4", "USB4105-GF-A", "GCT", "USB-C PD power-only receptacle (data pins open)", "15 V PD target", "VBUS, CC1, CC2, GND, F2 5A, D10 28V TVS", "CONFIRMED"),
        ("J5", "61300421121", "Wurth Elektronik", "2x2 5V SEL shunt header (5V_SYS <-> 5V_JETSON_HDR)", "5.0 V", "OPEN for bring-up; bridge 1-2 & 3-4 later", "CONFIRMED"),
        ("J6", "ESQ-120-44-G-D", "Samtec", "Bottom-mounted 40-pin receptacle mating Jetson J41", "5 V / 3.3 V", "I2C1, SPI0, UART2, GPIOs, GND", "CONFIRMED"),
        ("F1, F2", "0452005.MRL", "Littelfuse", "5 A Nano2 SMD fast-acting fuses (J3 and J4 inputs)", "125 V / 5 A", "Series overcurrent protection", "CONFIRMED"),
        ("D4, D10", "5.0SMDJ28CA", "Littelfuse", "Bidirectional 28 V standoff (45.4 V clamp) TVS diodes", "28 V standoff", "Input surge clamp on V_FUSED & USBC_FUSED", "CONFIRMED"),
        ("D1", "PESD0402-140", "Littelfuse", "Ultra-low-capacitance RF ESD protection diode", "14 V standoff", "Shunt ESD clamp on RF_ANT", "CONFIRMED"),
        ("D2, D3", "1N4148W-7-F", "Diodes Inc.", "100 V / 150 mA fast switching ORing diodes for V_BCKP", "3.3 V / 3.0 V", "Blocks back-charging CR2032 coin cell", "CONFIRMED"),
        ("D7, D8, D9", "LTST-C191KGKT/KFKT", "Lite-On", "Green 5V_SYS (D7), Green 3V3_SENS (D8), Orange PD_PG_N (D9)", "2 V LED + 1 kOhm", "Visual rail & PD contract indicators", "CONFIRMED"),
        ("L2, L1, FB1", "SRP7050TA-6R8M / LQG15HS47NJ02J / BLM18SG121TZ1D", "Bourns / Murata", "6.8 uH 5.5A buck inductor (L2), 47 nH RF choke (L1), 120 Ohm FB (FB1)", "Power / 3.3 V", "Buck filtering, RF bias, GNSS power filter", "CONFIRMED"),
    ]
    db.add_table(
        f"Active ICs, Connectors, Protection & Magnetics (From {len(bom_rows)}-Row Rev2_Prod BOM)",
        ["Ref", "MPN / Model", "Manufacturer", "Function", "Voltage", "Interface", "Status"],
        hw_active,
        col_widths=[0.65, 1.15, 0.9, 1.65, 0.75, 1.1, 0.8],
        font_size=7.8,
    )

    db.h2("6.2 Complete Passive Component Summary & External Peripherals")
    db.p(
        f"In addition to the 33 active/connector/inductor/diode/LED/fuse/holder/ferrite placements in Table 9, RTQI_Jetson_HAT_Rev2_Prod_BOM.csv contains 59 passive placements (24 assembled resistors + 35 capacitors), totaling {len(bom_rows)} assembled BOM placements (Quantity=1 each). Eleven schematic designators are intentionally DNP/unpopulated in Rev2_Prod: R26, R28 (0 Ohm rail bypasses) and TP1–TP9 (exposed copper test pads), yielding 103 total schematic designators. Table 10 lists the edge compute board, Central Local Server target, and external peripherals."
    )
    ext_rows = [
        ("Jetson Compute Unit", "NVIDIA Jetson Nano 4 GB Dev Kit (P3449 B01)", "Tegra X1 T210 (4x A57, 128-core Maxwell GPU), 4 GB LPDDR4, JetPack 4.6.6 / Python 3.6.9", "Design Target CONFIRMED; Bench serial/SD capacity UNVERIFIED"),
        ("EXT-CAM-01", "Road-Facing Camera", "USB 3.0 UVC (/dev/video*) PROBABLE or MIPI CSI-2; target >=720p/1080p @ >=30 FPS, <=2 ms shutter", "UNVERIFIED / MISSING"),
        ("EXT-ANT-01", "GNSS L1/L5 Antenna", "50 Ohm U.FL active antenna compatible with ~3.3 V VCC_RF bias (or DC-blocked passive)", "UNVERIFIED / MISSING"),
        ("EXT-PSU-01", "Primary PSU / Battery", "15 V PD power bank (e.g., PB2030IN) on J4 OR >=12.5 V 3S/4S/vehicle DC on J3 + 5V/4A J25 Jetson PSU", "UNVERIFIED / MISSING"),
        ("EXT-BAT-01", "CR2032 Coin Cell", "3 V 20 mm lithium coin cell for BT1 (DS3231 VBAT + NEO-F10N V_BCKP)", "UNVERIFIED (Fitted status unknown)"),
        ("EXT-MODEM-01", "Network Uplink", "Gigabit Ethernet (RJ45) at depot, USB Wi-Fi/4G LTE modem, or M.2 Key-E Wi-Fi module", "UNVERIFIED / MISSING"),
        ("Central Local Server", "Option A Mini-PC / Workstation", "x86_64/ARM64 >=4 cores, >=8 GB RAM, >=256 GB NVMe/SSD, Ubuntu 22.04/24.04 LTS", "Recommended Target"),
    ]
    db.add_table("Edge Compute, Central Server & External Peripherals", ["ID / Subsystem", "Component", "Key Parameters", "Verification Status"], ext_rows, col_widths=[1.2, 1.5, 2.8, 1.5], font_size=8.5)

    # =========================================================================
    # CHAPTER 7: PCB ANALYSIS
    # =========================================================================
    db.h1("7. PCB Analysis")
    db.h2("7.1 Physical Geometry, Stackup & Manufacturing Audit")
    db.bullets([
        ("Board Dimensions & Mounting: ", "4-layer Altium PCB (RTQI_Jetson_HAT.PcbDoc) measuring ~100 x 79 mm nominal GKO envelope with a ~62.7 x 43.5 mm upper-center notch for Jetson heatsink/carrier clearance and 4 unplated 2.743 mm mounting holes on an ~86 x 58 mm rectangle (compatible with M2.5 standoffs)."),
        ("Copper Stackup: ", "4 x 1.4 mil copper layers with 8 / 42 / 8 mil FR-4 dielectric cores (~1.62 mm finished thickness). Controlled 50 Ohm RF trace impedance on J1 RF_ANT is unverified by fab coupon."),
        ("Altium vs. KiCad Audit: ", "Native Altium DRC passed with 0 violations on 2026-12-17. The KiCad conversion (KiCad_Conversion/) exhibits 16 ERC items (power-pin classification + 1 wire end) and 340 DRC items (51 malformed courtyards, 46 starved thermals, 0 unrouted nets); never fabricate directly from the uncleaned KiCad export."),
        ("Critical V3 Sibling Variant Warning: ", "A 2-layer V3 HAT exists in sibling notes (docs/pi-to-jetson-migration.md). It differs on J6 pin 11 (IGN_SENSE vs GNSS_PWR_EN), pin 12 (NC vs IMU_PWR_EN), pins 33/36/37 (J7), J3/J4, and buck UVLO (7.95 V vs 11.38 V). Always confirm Rev2_Prod silkscreen before mating or running GPIO code."),
    ])
    db.h2("7.2 Circuit Block Reverse Engineering")
    db.bullets([
        ("Input Protection & Ideal-Diode ORing (J3, J4, U5/Q1, U9/Q2): ", "Both J3 (XT30) and J4 (USB-C) are protected by 5 A fuses (F1, F2) and 28 V bidirectional TVS diodes (D4, D10). LM74700-Q1 ideal diode controllers drive Vishay SQJA60EP 60 V 30 A MOSFETs onto shared V_BUS; whichever rail has higher voltage wins automatically (no battery charging path)."),
        ("USB-C PD Sink (U8 CH224K): ", "R24 (56 kOhm) on CFG1 requests 15 V PD over CC1/CC2. R22 (1 kOhm, 250 mW 1206) drops USBC_IN to internal ~3.3 V VDD (~137 mW at 15 V; modifying to 20 V would exceed 250 mW). J4 D+/D-/SBU pins are open—USB-C is power-only."),
        ("5 V Buck Regulator (U6 LM76005): ", "R14/R15 (95.3 kOhm / 24 kOhm) set output ~5.00 V (TP7) via L2 (6.8 uH) and 3x 47 uF ceramic caps (C21–C23). EN divider R12/R13 (845 kOhm / 100 kOhm) sets nominal rising UVLO to ~11.38 V (10.77–11.81 V IC tolerance), meaning 5 V USB sources cannot start the buck and a saggy 3S pack (<11.4 V) will fail to restart."),
        ("3.3 V LDO & Load Switches (U7, U10, U11): ", "TPS7A2033 (U7, 300 mA) produces 3V3_SENS (TP8). U10 (3V3_GNSS) and U11 (3V3_IMU) have 100 kOhm pull-ups (R25, R27) on ON so both sensor rails default ON when Jetson pins 11/12 are undriven."),
        ("GNSS, IMU/Mag & RTC (U1, U2, U3, U4): ", "U1 (NEO-F10N-01B) receives UART2 via 100 Ohm series resistors R3/R4 and outputs 1PPS via R1 (100 Ohm). U2 (ISM330DHCXTR) sits on SPI0 Mode 3 (CS pulled up via R7 100 kOhm) and acts as I2C master (SHUB_SCL/SDA with R5/R6 4.7 kOhm) to U3 (IIS2MDCTR @ 0x1E). U4 (DS3231SN# @ 0x68) sits on Jetson I2C1 with R9/R10 4.7 kOhm pull-ups and ~INT/SQW pulled up via R8 100 kOhm."),
    ])

    # =========================================================================
    # CHAPTER 8: PINOUT DOCUMENTATION
    # =========================================================================
    db.h1("8. Pinout Documentation")
    db.p(
        "Per Section 4.2 engineering rules, physical J6/J41 header pins MUST be explicitly distinguished from Tegra X1 (T210) SoC signal names and Linux sysfs GPIO offsets. Because the exact L4T R32.7.x kernel DTB/pinmux on the user's bench unit is UNVERIFIED, software MUST use Jetson.GPIO in GPIO.BOARD mode (physical pin numbers) or kernel device nodes (/dev/i2c-1, /dev/spidev0.0, /dev/ttyTHS1). All J41 pins use 3.3 V LVCMOS via carrier TI TXB0108/open-drain translators; never apply 5 V to any signal pin. Table 11 documents all 40 J6<->J41 pins, polarities, HAT pull-ups, and safe bench testing instructions."
    )
    pinout_rows = [
        ("1", "NC", "Carrier 3.3V (unused)", "Open", "—", "None", "3.3 V unused", "Unconnected on HAT", "CONFIRMED (NC)"),
        ("2", "5V_JETSON_HDR", "Carrier 5V_SYS", "Power In (if J5)", "—", "None", "5.0 V (2.5A/pin)", "J5 pins 2 & 4", "CONFIRMED route; load UNVERIFIED"),
        ("3", "I2C_SDA", "GEN2_I2C_SDA (/dev/i2c-1)", "I/O OD", "Active-Low", "R9 4.7k PU", "3.3 V", "U4.15 DS3231 (0x68)", "CONFIRMED (i2cdetect -y 1)"),
        ("4", "5V_JETSON_HDR", "Carrier 5V_SYS", "Power In (if J5)", "—", "None", "5.0 V (2.5A/pin)", "J5 pins 2 & 4", "CONFIRMED route; load UNVERIFIED"),
        ("5", "I2C_SCL", "GEN2_I2C_SCL (/dev/i2c-1)", "Out OD", "Active-Low", "R10 4.7k PU", "3.3 V", "U4.16 DS3231 (0x68)", "CONFIRMED"),
        ("6", "GND", "GND", "Ground", "—", "—", "0 V ref", "HAT GND plane", "CONFIRMED"),
        ("7", "RTC_INT_N", "AUD_MCLK / NVIDIA GPIO09 (T210 PBB.00, BCM alias 4, Linux sysfs 216 — confirm DT/pinmux)", "In", "Active-Low", "R8 100k PU", "3.3 V", "U4.3 ~INT/SQW", "CONFIRMED; set Input ONLY & check ~3.3V"),
        ("8", "GNSS_RX_HOST_TX", "UART2_TX (/dev/ttyTHS1)", "Out (TX)", "Idle-High", "R4 100 Ohm", "3.3 V", "U1.21 RXD", "CONFIRMED; stop nvgetty before TX"),
        ("9", "GND", "GND", "Ground", "—", "—", "0 V ref", "HAT GND plane", "CONFIRMED"),
        ("10", "GNSS_TX_HOST_RX", "UART2_RX (/dev/ttyTHS1)", "In (RX)", "Idle-High", "R3 100 Ohm", "3.3 V", "U1.20 TXD", "CONFIRMED; test via rtqi_hat.py gnss"),
        ("11", "GNSS_PWR_EN", "UART2_RTS / PG.02 (sysfs UNVERIFIED)", "Out (opt)", "Active-High", "R25 100k PU", "3.3 V", "U10.3 TPS22917 ON", "CONFIRMED; keep Hi-Z at bring-up"),
        ("12", "IMU_PWR_EN", "DAP4_SCLK / PJ.07 (sysfs UNVERIFIED)", "Out (opt)", "Active-High", "R27 100k PU", "3.3 V", "U11.3 TPS22917 ON", "CONFIRMED; keep Hi-Z at bring-up"),
        ("13", "NC", "SPI2_SCK", "Open", "—", "—", "—", "Unconnected", "CONFIRMED (NC)"),
        ("14", "GND", "GND", "Ground", "—", "—", "0 V ref", "HAT GND plane", "CONFIRMED"),
        ("15", "GNSS_RST_N", "LCD_TE / PY.02 (sysfs UNVERIFIED)", "Out (opt)", "Active-Low", "U1 int PU", "3.3 V", "U1.8 RESET_N", "CONFIRMED; keep Hi-Z at bring-up"),
        ("16", "NC", "SPI2_CS1", "Open", "—", "—", "—", "Unconnected", "CONFIRMED (NC)"),
        ("17", "NC", "Carrier 3.3V (unused)", "Open", "—", "None", "3.3 V unused", "Unconnected on HAT", "CONFIRMED (NC)"),
        ("18", "NC", "SPI2_CS0", "Open", "—", "—", "—", "Unconnected", "CONFIRMED (NC)"),
        ("19", "IMU_MOSI", "SPI1_MOSI (/dev/spidev0.0)", "Out", "SPI Mode 3", "None", "3.3 V", "U2.14 SDI", "CONFIRMED (Jetson-IO required)"),
        ("20", "GND", "GND", "Ground", "—", "—", "0 V ref", "HAT GND plane", "CONFIRMED"),
        ("21", "IMU_MISO", "SPI1_MISO (/dev/spidev0.0)", "In", "SPI Mode 3", "None", "3.3 V", "U2.1 SDO", "CONFIRMED (Jetson-IO required)"),
        ("22", "NC", "SPI2_MISO", "Open", "—", "—", "—", "Unconnected", "CONFIRMED (NC)"),
        ("23", "IMU_SCLK", "SPI1_SCK (/dev/spidev0.0)", "Out", "SPI Mode 3", "None", "3.3 V", "U2.13 SCLK", "CONFIRMED (Jetson-IO required)"),
        ("24", "IMU_CS_N", "SPI1_CS0 (/dev/spidev0.0)", "Out", "Active-Low", "R7 100k PU", "3.3 V", "U2.12 CS", "CONFIRMED (Jetson-IO required)"),
        ("25", "GND", "GND", "Ground", "—", "—", "0 V ref", "HAT GND plane", "CONFIRMED"),
        ("26", "NC", "SPI1_CS1", "Open", "—", "—", "—", "Unconnected", "CONFIRMED (NC)"),
        ("27", "NC", "I2C0_SDA (ID EEPROM)", "Open", "—", "—", "—", "Unconnected (no EEPROM)", "CONFIRMED (NC)"),
        ("28", "NC", "I2C0_SCL (ID EEPROM)", "Open", "—", "—", "—", "Unconnected (no EEPROM)", "CONFIRMED (NC)"),
        ("29", "IMU_INT1", "CAM_AF_EN / PS.05 (sysfs UNVERIFIED)", "In", "Active-High def", "None", "3.3 V", "U2.4 INT1, TP3", "CONFIRMED; set Input ONLY"),
        ("30", "GND", "GND", "Ground", "—", "—", "0 V ref", "HAT GND plane", "CONFIRMED"),
        ("31", "IMU_INT2", "GPIO_PZ0 / PZ.00 (sysfs UNVERIFIED)", "In", "Active-High def", "None", "3.3 V", "U2.9 INT2, TP4", "CONFIRMED; set Input ONLY"),
        ("32", "GNSS_1PPS", "LCD_BL_PWM / PV.00 (sysfs UNVERIFIED)", "In", "Rising-Edge", "R1 100 Ohm", "3.3 V", "U1.3 TIMEPULSE, TP1", "CONFIRMED; test via rtqi_hat.py pps"),
        ("33", "NC", "GPIO_PE6", "Open", "—", "—", "—", "Unconnected (V3 uses J7)", "CONFIRMED (NC)"),
        ("34", "GND", "GND", "Ground", "—", "—", "0 V ref", "HAT GND plane", "CONFIRMED"),
        ("35", "NC", "DAP4_FS", "Open", "—", "—", "—", "Unconnected", "CONFIRMED (NC)"),
        ("36", "NC", "UART2_CTS", "Open", "—", "—", "—", "Unconnected (V3 uses J7)", "CONFIRMED (NC)"),
        ("37", "NC", "SPI2_MOSI", "Open", "—", "—", "—", "Unconnected (V3 uses J7)", "CONFIRMED (NC)"),
        ("38", "NC", "DAP4_DIN", "Open", "—", "—", "—", "Unconnected", "CONFIRMED (NC)"),
        ("39", "GND", "GND", "Ground", "—", "—", "0 V ref", "HAT GND plane", "CONFIRMED"),
        ("40", "NC", "DAP4_DOUT", "Open", "—", "—", "—", "Unconnected", "CONFIRMED (NC)"),
    ]
    db.add_table(
        "Complete 40-Pin J6 <-> J41 Physical & Logical GPIO Pinout",
        ["Pin", "HAT Net", "Tegra T210 / Linux Node", "Dir", "Polarity", "HAT Pull", "Logic V", "Destination", "Verification & Safe Test"],
        pinout_rows,
        col_widths=[0.35, 0.95, 1.35, 0.55, 0.65, 0.65, 0.65, 0.9, 0.95],
        font_size=7.0,
    )

    # =========================================================================
    # CHAPTER 9: ELECTRICAL CONNECTIONS
    # =========================================================================
    db.h1("9. Electrical Connections")
    db.h2("9.1 System-Wide Connection Matrix")
    db.p("Table 12 maps every inter-board, power, RF, and peripheral electrical harness across the vehicle edge stack.")
    conn_rows = [
        ("Road Camera (EXT-CAM-01)", "USB-A / CSI ribbon", "Jetson Nano B01", "USB 3.0 Type-A / J13/J49", "Video frame stream (/dev/video*)", "5 V USB / MIPI", "UNVERIFIED / MISSING"),
        ("GNSS Antenna (EXT-ANT-01)", "U.FL / SMA pigtail", "RTQI_Jetson_HAT J1", "RF_ANT / GND shield", "L1/L5 RF + ~3.3V VCC_RF bias", "50 Ohm RF + 3.3V DC", "UNVERIFIED / MISSING"),
        ("DC Battery / Vehicle PSU", "XT30 female", "RTQI_Jetson_HAT J3", "P (VBATT_IN), N (GND)", "Primary DC input (>11.4 V)", "11.4–28 V DC", "CONFIRMED HAT input; PSU UNVERIFIED"),
        ("USB-C PD Bank", "USB-C cable", "RTQI_Jetson_HAT J4", "VBUS, CC1, CC2, GND", "15 V PD power-only (D+/D- open)", "15 V DC negotiated", "CONFIRMED HAT input; Bank UNVERIFIED"),
        ("Jetson Barrel PSU", "5.5x2.5mm barrel", "Jetson Nano B01 J25", "5 V / 4 A (J48 fitted)", "Independent Jetson supply", "5.0 V DC (>=4.75V)", "CONFIRMED carrier; PSU UNVERIFIED"),
        ("HAT 5V_SYS -> Jetson", "J5 pins 1, 3", "J5 pins 2, 4 -> J6.2/4", "5V_JETSON_HDR", "Optional single-supply rail", "5.0 V DC", "CONFIRMED route; LEAVE J5 OPEN"),
        ("RTQI_Jetson_HAT J6", "Bottom 40-pin", "Jetson Nano B01 J41", "40-pin header", "I2C1, SPI0, UART2, 1PPS, INT, EN", "3.3 V LVCMOS / GND", "CONFIRMED pinout; stack UNVERIFIED"),
        ("BT1 (CR2032)", "BT1_POS (2), GND (1)", "U4.14 (VBAT), U1.22", "Direct / R11+D3", "RTC & GNSS warm-start backup", "~3.0 V", "CONFIRMED trace; cell UNVERIFIED"),
    ]
    db.add_table("Complete Electrical Connection Matrix", ["Source", "Source Port", "Destination", "Dest Port", "Function", "Voltage/Logic", "Status"], conn_rows, col_widths=[1.05, 0.85, 1.05, 0.9, 1.25, 0.85, 1.05], font_size=7.8)

    db.h2("9.2 Mandatory Pre-Power-On Inspection Checklist")
    db.bullets([
        ("1. Board Identity: ", "Confirm silkscreen reads RTQI_Jetson_HAT Rev2_Prod (NOT 2-layer V3). Inspect U1, U2, U3, U4, U6, U8 solder joints."),
        ("2. Jumper State (J5 & J2): ", "Remove BOTH shunts on J5 (5V SEL) and confirm continuity meter reads OPEN between 1-2 and 3-4. Confirm J2 (SAFEBOOT_N) is OPEN."),
        ("3. Unmated Resistance Check: ", "Verify no shorts between J6.6 (GND) and TP5 (V_BUS), TP7 (5V_SYS), TP8 (3V3_SENS), J6.2/4, and J3.P."),
        ("4. Standalone HAT Power Test: ", "Apply 12.5 V (1 A current limit) at J3 OR 15 V PD at J4 (one source only). Confirm D7/D8 green LEDs light, TP7 ≈ 5.00 V, TP8 ≈ 3.30 V, and J6.2/4 = 0 V."),
        ("5. Mechanical Dry-Fit & Dual-Supply Bring-Up: ", "Power down completely, install M2.5 standoffs, align J6 pin 1 (square pad) with J41 pin 1, mate evenly, and power Jetson (J25 5V/4A) + HAT (J3/J4) simultaneously so neither board back-feeds an unpowered peer."),
    ])

    # =========================================================================
    # CHAPTER 10: HARDWARE ARCHITECTURE
    # =========================================================================
    db.h1("10. Hardware Architecture")
    db.p(
        "Figure 1 illustrates the physical hardware subsystems, power conversion hierarchy (dual ideal-diode ORing, LM76005 5 V buck, TPS7A2033 3.3 V LDO, TPS22917 load switches), and sensor buses. Figure 2 details the 40-pin J6<->J41 interconnect matrix, pin directions, pull-ups, and safe-isolation rules."
    )
    db.add_figure("02_physical_hardware_block.png", "Physical Hardware Block Diagram — NVIDIA Jetson Nano 4GB B01 + RTQI_Jetson_HAT Rev2_Prod")
    db.add_figure("03_pin_connection_diagram.png", "J6 <-> J41 40-Pin Connection Matrix, Polarities, Pull-Ups & Unverified Pin Safety")

    # =========================================================================
    # CHAPTER 11: SOFTWARE ARCHITECTURE
    # =========================================================================
    db.h1("11. Software Architecture")
    db.p(
        "The software platform is organized into five decoupled architectural layers: Layer A (Hardware & Edge Compute), Layer B (15-Module Edge Application), Layer C (Central Local Server & Database), Layer D (Web GIS Dashboard), and Layer E (Administration, Monitoring & Encrypted Backup). Figure 3 shows the overall 5-layer system topology, Figure 4 maps the concrete Python/JS modules, Figure 5 traces data transformations and SQLite/PostgreSQL flows, and Figure 6 depicts end-to-end execution sequences across normal, offline, and server-restart scenarios."
    )
    db.add_figure("01_overall_system_architecture.png", "Overall 5-Layer RTQI System Architecture")
    db.add_figure("04_software_module_diagram.png", "Software Component & Module Dependency Architecture (edge/, server/, dashboard/)")
    db.add_figure("05_data_flow_diagram.png", "End-to-End Data Flow, Offline Queue & Evidence Integrity Pipeline")
    db.add_figure("08_sequence_diagram.png", "End-to-End Execution Sequence (Normal Detection, Offline Outbox & Idempotent Recovery)")

    # =========================================================================
    # CHAPTER 12: TECHNOLOGY STACK
    # =========================================================================
    db.h1("12. Technology Stack")
    db.p("Table 13 compares the evaluated technology alternatives and documents the selected stack across all five architectural layers.")
    stack_rows = [
        ("Edge Runtime", "Python 3.6.9, C++, Rust", "Python 3.6.9+ (w/ C++/CUDA libs)", "Native to JetPack 4.6.6; fast 15-module design while OpenCV/TRT run in C++.", "Python 3.6.9", "Mandatory"),
        ("CV & Video Capture", "OpenCV+GStreamer, DeepStream, V4L2", "OpenCV (cv2) + GStreamer", "Unified UVC & CSI pipeline support without DeepStream XML graph lock-in.", "OpenCV 4.1.1+", "Mandatory"),
        ("AI Inference", "TensorRT, ONNX Runtime, Ultralytics, PyTorch", "TensorRT FP16 (prod) / ONNX (port) / Mock (CI)", "Maximizes 128-core Maxwell FPS on 4GB Nano; mock enables offline CI.", "ONNX opset 12 / TRT 8.2", "Mandatory"),
        ("Edge Local DB", "SQLite (WAL), TinyDB, JSON, MariaDB", "SQLite 3 (WAL mode)", "Embedded ACID relational store (distinct from MySQL); crash-safe, zero daemon.", "SQLite 3.22+", "Mandatory"),
        ("Edge Packaging", "Native systemd + venv vs Docker", "Native systemd + Python venv", "Saves 150–300 MB RAM on 4GB Nano; direct /dev/spidev0.0, i2c-1, ttyTHS1 access.", "systemd + venv", "Mandatory"),
        ("Backend API", "FastAPI, Flask, Django, Node.js", "FastAPI + Uvicorn + Pydantic v2", "Async-capable, auto OpenAPI 3.1, strict schema validation, unified Python stack.", "FastAPI >=0.115", "Mandatory"),
        ("Server Database", "PostgreSQL 15+, MySQL, SQLite", "PostgreSQL 15+ (Prod) / SQLite (Dev)", "Strong concurrency, spatial indexes, Alembic migrations; SQLite gives CI parity.", "PostgreSQL 15+ / SA 2.0", "Mandatory"),
        ("Web Frontend", "Vanilla HTML/CSS/ES6 vs React/Vite", "Vanilla HTML5/CSS3/ES6 + Leaflet + Chart.js", "Zero Node/npm build step; served statically at / by FastAPI.", "Leaflet 1.9.4 / Chart.js 4.4.4", "Mandatory"),
        ("Proxy & Transport", "Nginx + HTTPS REST vs MQTT/gRPC", "Nginx TLS 1.2+ + REST/HTTPS", "Synchronous ACKs drive SQLite event_synced->completed and multipart SHA-256.", "Nginx 1.18+", "Mandatory (Prod)"),
    ]
    db.add_table("Technology Decision Matrix", ["Layer/Role", "Options Evaluated", "Selected Technology", "Engineering Rationale", "Target Version", "Type"], stack_rows, col_widths=[0.95, 1.15, 1.35, 1.95, 0.85, 0.75], font_size=7.8)

    db.h2("12.1 Native vs. Docker Evaluation on Jetson Nano 4 GB")
    db.p(
        "Docker (nvidia-l4t) on Jetson Nano 4 GB B01 adds ~150–300 MB continuous daemon/overlay memory overhead, requires brittle --privileged or multi-device passthrough flags for /dev/spidev0.0, /dev/i2c-1, /dev/ttyTHS1, Jetson.GPIO, and nvarguscamerasrc, and faces L4T minor-tag mismatches on EOL JetPack 4.6.6. Native systemd + Python venv (--system-site-packages) is therefore selected for the Jetson edge node, whereas Docker remains optional only for the Central Local Server."
    )

    # =========================================================================
    # CHAPTER 13: AI/ML ARCHITECTURE
    # =========================================================================
    db.h1("13. AI/ML Architecture")
    db.h2("13.1 Dataset Preparation & Temporal Leakage Prevention (edge/tools/prepare_dataset.py)")
    db.p(
        "Pothole video recordings contain near-identical consecutive frames. Random frame-level splitting leaks visually identical frames across train/val/test sets and artificially inflates mAP. prepare_dataset.py enforces sequence-grouped splitting (grouping all frames by recording_id/sequence_id before allocating 70% train / 15% val / 15% test), validates YOLO bounding-box syntax [0..1], and logs dataset statistics."
    )
    db.h2("13.2 Preprocessing, Inference & Model Export")
    db.bullets([
        ("FrameProcessor (edge/rtqi_edge/frame_processor.py): ", "Applies optional cv2.undistort() when camera_matrix_k and dist_coeffs are provided (null by default), crops normalized road ROI [0.0, 0.30, 1.0, 1.0], performs aspect-preserving letterbox resize to 640x640 with (114,114,114) padding, optional CLAHE low-light enhancement, and Laplacian variance blur scoring (<50.0 flags is_blurry). Original frame stays untouched."),
        ("AIInferenceEngine (edge/rtqi_edge/ai_inference.py): ", "Supports tensorrt (Jetson prod), onnx (onnxruntime portable), ultralytics (workstation), and mock (deterministic CI testing)."),
        ("Training & Export (edge/tools/train_model.py, export_onnx.py): ", "Trains YOLOv8n/YOLO11n on workstation GPU, exports ONNX opset=12, generates target Jetson trtexec --fp16 build commands, and updates edge/models/model_manifest.yaml with SHA-256."),
    ])
    db.h2("13.3 Decoupled SeverityEstimator & Repeatable Evaluation")
    db.p(
        "Confidence measures classifier certainty, NOT physical hazard severity. SeverityEstimator in edge/rtqi_edge/detection_validator.py computes severity independently: when a calibrated 3x3 road-plane homography h_road_plane is configured, it projects bounding-box footprint to metric area (m^2) and fuses optional imu_accel_z_peak_g (severity_basis = 'calibrated_area' or 'sensor_fused'). Otherwise (default), it computes an uncalibrated visual heuristic from perspective-weighted ROI area and internal texture contrast (severity_basis = 'uncalibrated_visual')."
    )
    db.p(
        "edge/tools/evaluate_model.py provides repeatable offline evaluation computing Precision, Recall, F1, mAP@50, mAP@50:95, confusion matrix (TP/FP/FN), FPS, and mean/p95 inference latency (ms). Physical model weights are currently UNVERIFIED / MISSING until municipal training completes."
    )

    # =========================================================================
    # CHAPTER 14: GPS INTEGRATION
    # =========================================================================
    db.h1("14. GPS Integration")
    db.h2("14.1 NEO-F10N-01B Interface & NMEA Parsing (edge/rtqi_edge/gps_manager.py)")
    db.p(
        "Onboard u-blox NEO-F10N-01B (U1) connects to Jetson UART2 (/dev/ttyTHS1) at 38,400 baud 8N1 (requires nvgetty.service disabled). GPSManager parses checksum-verified NMEA-0183 sentences (GGA, RMC, GSA across GP/GN/GL/GA talkers), extracting latitude, longitude, altitude_m, gps_fix_status (no_fix, 2d_fix, 3d_fix, dgps, rtk_float, rtk_fixed, unavailable), satellites_used, hdop, speed_mps, heading_deg, and gps_timestamp_utc."
    )
    db.h2("14.2 Timestamp Synchronization & Location Assignment")
    db.bullets([
        ("Monotonic & RTC Hierarchy (edge/rtqi_edge/time_sync.py): ", "Elapsed intervals always use int(time.monotonic() * 1_000_000_000) (Python 3.6.9-safe). At boot without NTP, TimeSyncManager reads DS3231 (0x68) only if its Oscillator-Stop Flag (OSF bit) is 0. GNSS_1PPS (pin 32) provides optional 1 Hz alignment logging."),
        ("Timestamp-Aligned Matching: ", "For each detection capture_monotonic_ns, GPSManager searches its rolling buffer (default 300 samples, max_sync_age_sec=5.0): exact_sync (|dt| <= 0.25 s), linear interpolated between bracketing fixes, or nearest_within_window (<= 5.0 s)."),
        ("GPS Failure Policy: ", "When no valid fix exists within the validity window, the edge unit continues detecting, sets latitude=None, longitude=None, gps_fix_status='unavailable', location_assignment_method='unavailable', and NEVER fabricates coordinates."),
    ])

    # =========================================================================
    # CHAPTER 15: DETECTION TRACKING
    # =========================================================================
    db.h1("15. Detection Tracking")
    db.p(
        "To prevent a single pothole visible across 30 consecutive video frames from inflating database counts, the system separates short-term Detection_Events from long-term physical Pothole_Entities:"
    )
    db.bullets([
        ("Tier 1 — Edge Tracker & Validator (detection_tracker.py, detection_validator.py): ", "IoU (>=0.25) + normalized centroid distance (<=0.25) matching maintains persistent track_ids up to max_missed_frames=5. DetectionValidator enforces min_confidence=0.45, NMS IoU=0.45, temporal confirmation (min_consecutive_frames=3 within confirmation_window_frames=5), and spatial/temporal cooldown (cooldown_seconds=5.0), suppressing subsequent frames as duplicate_suppressed."),
        ("Tier 2 — Server Entity Association (server/app/services/association.py): ", "Incoming geo-located Detection_Events query active Pothole_Entities (merged_into_id IS NULL) within ASSOCIATION_RADIUS_M (8.0 m Haversine). Crucially, the algorithm NEVER merges solely on distance: it requires matching detection_class, acceptable location_accuracy_m (<=25.0 m), and rejects merging two distinct track_ids from the same device_id within SAME_PASS_TRACK_WINDOW_SEC (10.0 s) so side-by-side potholes stay separate. Unlocated events create unlocated Pothole_Entities."),
        ("Concurrency-Safe Pothole Code & Auto-Model Registration: ", "New Pothole_Entities receive PTH-YYYYMMDD-NNNN via a transactional MAX-sequence lookup with IntegrityError retry loop. Unknown model_version_tag strings auto-register a placeholder Model_Versions row so field events are never dropped."),
    ])

    # =========================================================================
    # CHAPTER 16: EVIDENCE MANAGEMENT
    # =========================================================================
    db.h1("16. Evidence Management")
    db.p(
        "For every confirmed Detection_Event, EvidenceManager (edge/rtqi_edge/evidence_manager.py) captures the highest-quality frame in the track and writes three JPEG artifacts (specified in Table 14) under <storage_dir>/YYYY/MM/DD/<event_id>/:"
    )
    db.add_table(
        "Evidence Image Variants & Integrity Specifications",
        ["Variant", "Purpose", "JPEG Quality", "Modifications / Privacy", "Server Immutability & Access"],
        [
            ("original", "Forensic & audit ground truth", "95", "Unaltered raw frame; zero overlays or blur.", "is_immutable=True; restricted to reviewer/admin by default."),
            ("annotated", "Dashboard & operator review", "85", "Bounding box, track/confidence HUD, optional privacy_blur_enabled (top 30% ROI).", "Readable by all authenticated roles via Bearer blob."),
            ("thumbnail", "Fast map popup & table preview", "75 (320x180 max)", "Resized derivative + optional privacy blur.", "Readable by all authenticated roles via Bearer blob."),
        ],
        col_widths=[0.85, 1.4, 0.9, 1.95, 1.9],
        font_size=8.2,
    )
    db.p(
        "Every artifact stores its SHA-256 checksum, pixel dimensions, file size, and JSON sidecar metadata. On upload, the central server verifies MAX_EVIDENCE_UPLOAD_BYTES (10 MiB), JPEG/PNG magic bytes, Pillow image decoding, Path.resolve() containment inside EVIDENCE_STORAGE_ROOT, and SHA-256 parity."
    )

    # =========================================================================
    # CHAPTER 17: JETSON APPLICATION
    # =========================================================================
    db.h1("17. Jetson Application")
    db.p(
        "All edge runtime files under edge/ are strictly compatible with stock JetPack 4.6.6 Python 3.6.9 (zero dataclasses, zero time.monotonic_ns(), zero datetime.fromisoformat(), zero PEP 585/604 syntax) and lazy-import Linux hardware libraries (spidev, smbus2, serial, Jetson.GPIO, cv2) so the entire application is testable on Windows/Linux CI hosts. On Jetson production nodes, systemd executes /opt/rtqi/venv/bin/python3 /opt/rtqi/edge/main.py --config /etc/rtqi-edge/edge.yaml with overrides from /etc/rtqi-edge/edge.env. Table 15 inventories every module in edge/rtqi_edge/."
    )
    edge_mods = [
        ("camera_manager.py", "Frame capture (UVC/CSI/folder/synthetic), disconnect detection, exponential backoff reconnect."),
        ("frame_processor.py", "Optional K/dist_coeffs undistortion, ROI crop, 640x640 letterbox, CLAHE, Laplacian blur score."),
        ("ai_inference.py", "Pluggable TensorRT, ONNX Runtime, Ultralytics, and deterministic mock object detector."),
        ("detection_tracker.py", "Multi-frame IoU + centroid association assigning persistent track_id values."),
        ("detection_validator.py", "Confidence/area/NMS filtering, N-of-M temporal confirmation, cooldown, decoupled SeverityEstimator."),
        ("gps_manager.py", "Checksum-verified NMEA parser, /dev/ttyTHS1 reader, rolling buffer, timestamp-aligned matching."),
        ("time_sync.py", "Python 3.6.9 monotonic ns helper, UTC ISO-8601 formatter, DS3231 RTC fallback, 1PPS hook."),
        ("evidence_manager.py", "Saves original/annotated/thumbnail JPEGs, SHA-256, JSON metadata, privacy blur, FIFO pruning."),
        ("event_manager.py", "Coordinates confirmed tracks, aligned GPS/IMU context, evidence bundle, atomic SQLite commit."),
        ("local_db.py", "SQLite WAL persistence (4 tables), atomic transactions, startup recovery of uploading rows."),
        ("upload_queue.py", "Background sync worker, exponential backoff + jitter, event_synced -> completed state machine."),
        ("server_client.py", "requests.Session HTTPS client sending X-Device-ID / X-Device-Key and canonical wire JSON."),
        ("health_monitor.py", "Collects CPU/GPU/RAM/temp/disk/camera/GPS/FPS/queue telemetry for 30 s heartbeats."),
        ("logging_manager.py", "Rotating JSON/text logger (10 MiB x 5 backups) with secret redaction."),
        ("config_manager.py", "Merges edge/config/edge.example.yaml with RTQI_* environment overrides and validates ranges."),
        ("hat_sensors.py", "Injectable driver for ISM330DHCX (0x6B), IIS2MDC (0x1E), DS3231 (0x68), 1PPS, plus MockHATProvider."),
    ]
    db.add_table("Edge Application Modules (edge/rtqi_edge/*.py + main.py)", ["Module File", "Responsibilities & Key Interfaces"], edge_mods, col_widths=[1.8, 5.2], font_size=8.2)

    db.h2("17.1 Concurrency Model")
    db.p(
        "To avoid IPC serialization overhead and RAM waste on the 4 GB Jetson Nano, edge/main.py uses three lightweight threads sharing bounded queues and thread-safe SQLite WAL connections: (1) Main Pipeline Thread (capture -> preprocess -> inference -> track -> validate -> evidence -> SQLite), (2) GPS & HAT Sensor Thread (serial NMEA polling + optional IMU Z-peak sampling), and (3) Background Sync & Health Thread (queued HTTP uploads, 30 s heartbeats, and FIFO storage checks)."
    )

    # =========================================================================
    # CHAPTER 18: LOCAL STORAGE
    # =========================================================================
    db.h1("18. Local Storage")
    db.p(
        "SQLite 3 is an embedded ACID relational database (NOT 'MySQL Lite'). edge/sql/init_edge.sql configures PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL; PRAGMA foreign_keys=ON; across four tables: edge_detection_events, edge_evidence_files, edge_gps_observations, and edge_sync_logs."
    )
    db.h2("18.1 Sync State Machine, Power-Loss Recovery & FIFO Pruning Invariants")
    db.bullets([
        ("Strict Two-Stage Sync State Machine: ", "edge_detection_events.sync_status transitions pending -> uploading -> event_synced (upon HTTP 200/201 ACK) -> completed ONLY when ALL linked edge_evidence_files rows reach upload_status='completed'."),
        ("Sudden Power-Loss Recovery: ", "On ignition cut, SQLite WAL preserves all committed transactions and rolls back incomplete writes cleanly. On restart, LocalDatabaseManager.recover_interrupted_uploads() resets any row stuck in uploading back to retry_scheduled while preserving retry_count, and retries idempotently via idempotency_key."),
        ("Completed-Only FIFO Pruning: ", "When evidence storage exceeds max_storage_mb (default 2048 MB) or high_watermark_pct (80%), EvidenceManager prunes ONLY local JPEG files whose edge_evidence_files.upload_status='completed' and parent edge_detection_events.sync_status='completed', oldest first. Pending, uploading, event_synced, retry_scheduled, and failed items are NEVER deleted."),
    ])

    # =========================================================================
    # CHAPTER 19: SERVER ARCHITECTURE
    # =========================================================================
    db.h1("19. Server Architecture")
    db.h2("19.1 Deployment Option A (Dedicated Server) vs. Option B (Co-Hosted on Jetson)")
    db.p("Table 16 compares Option A (dedicated Central Local Server, recommended) against Option B (co-hosted single-device demo).")
    db.add_table(
        "Central Local Server Deployment Comparison",
        ["Dimension", "Option A: Dedicated Mini-PC / Server (RECOMMENDED)", "Option B: Co-Hosted on Jetson Nano B01"],
        [
            ("Compute & AI Contention", "Dedicated x86_64/ARM64 CPU & NVMe; zero impact on edge FPS.", "Shares 4-core A57 & 4 GB LPDDR4 with TensorRT & camera capture."),
            ("Multi-Vehicle Scalability", "Supports 1–25+ Jetson vehicles with PostgreSQL 15+.", "Limited to single-device bench/portable demo only."),
            ("Availability & Storage", "Always-on office/depot server (>=256 GB SSD, UPS).", "Dashboard offline whenever vehicle ignition is off; microSD wear risk."),
            ("Recommendation", "Standard Production & Multi-Vehicle Architecture.", "Demo/bench fallback only."),
        ],
        col_widths=[1.4, 2.8, 2.8],
        font_size=8.5,
    )
    db.h2("19.2 FastAPI Backend Architecture (server/app/)")
    db.p(
        "Implemented with FastAPI, Pydantic v2, SQLAlchemy 2.0, and Uvicorn behind Nginx. Routers are modularized under server/app/routers/ (auth, devices, detections, potholes, analytics, exports, system) backed by services in server/app/services/ (association, evidence_store, analytics, exports, audit). Built-in sliding-window rate limiting protects login (20/60s), user APIs (300/60s), and device ingestion (600/60s)."
    )

    # =========================================================================
    # CHAPTER 20: DATABASE DESIGN
    # =========================================================================
    db.h1("20. Database Design")
    db.p(
        "All 11 central server tables use UUIDv4 String(36) primary keys and UTC DateTime(timezone=True) columns for transparent portability between SQLite (automated tests/dev) and PostgreSQL 15+ (production), managed by Alembic (server/alembic/versions/0001_initial_schema.py) and PostgreSQL DDL (server/sql/init_postgres.sql). Figure 7 presents the complete Entity-Relationship diagram, and Table 17 summarizes each table's primary key, foreign keys, and role."
    )
    db.add_figure("06_database_er_diagram.png", "Central Server 11-Table Database Entity-Relationship (ER) Diagram")

    db.add_table(
        "Central Server Database Entities (All 11 Tables)",
        ["Table Name", "Primary Key", "Key Columns & Relationships", "Purpose"],
        [
            ("devices", "id (UUIDv4)", "device_id (UNIQUE slug), api_key_hash, status, last_heartbeat_at", "Registered Jetson fleet & device auth"),
            ("model_versions", "id (UUIDv4)", "version_tag (UNIQUE), architecture, framework, mAP50, is_active", "AI model metadata & auto-registered tags"),
            ("users", "id (UUIDv4)", "username (UNIQUE), email (UNIQUE), password_hash, role, is_active", "Dashboard RBAC user accounts"),
            ("pothole_entities", "id (UUIDv4)", "pothole_code (PTH-YYYYMMDD-NNNN), lat/lon (NULLABLE), status, verification_status, primary_device_id FK, primary_evidence_id, merged_into_id FK", "Unique physical pothole lifecycle record"),
            ("detection_events", "id (UUIDv4)", "idempotency_key (UNIQUE), pothole_id FK, device_id FK, model_version_id FK, bbox, confidence, GPS quality, location_assignment_method", "Individual device observation"),
            ("detection_images", "id (UUIDv4)", "event_id FK, pothole_id FK, variant, storage_path, sha256_checksum, is_immutable, UQ(event_id, variant)", "Immutable original & derivative files"),
            ("gps_observations", "id (UUIDv4)", "idempotency_key (UNIQUE), device_id FK, observed_at, lat/lon, fix_status, hdop", "Device breadcrumb GNSS telemetry"),
            ("pothole_status_history", "id (UUIDv4)", "pothole_id FK, changed_by_user_id FK, previous/new status, verification, severity", "Immutable workflow transition audit"),
            ("device_health_logs", "id (UUIDv4)", "device_id FK, recorded_at, CPU/GPU/RAM/temp, disk, camera/GPS status, FPS, queue_size", "Time-series edge health telemetry"),
            ("system_audit_logs", "id (UUIDv4)", "actor_type, actor_id, action, resource_type, resource_id, details_json, ip_address", "Security & administrative audit trail"),
            ("upload_synchronization_logs", "id (UUIDv4)", "device_id FK, event_id, evidence_id, idempotency_key, operation, sync_status, http_status", "Idempotency & ingestion debug log"),
        ],
        col_widths=[1.35, 0.85, 2.9, 1.9],
        font_size=7.8,
    )

    # =========================================================================
    # CHAPTER 21: API SPECIFICATIONS
    # =========================================================================
    db.h1("21. API Specifications")
    db.p(
        f"The Central Server exposes {len(openapi_rows)} versioned REST operations under /api/v1/* (extracted directly from server/openapi.json, which is verified in sync with FastAPI app.openapi(), and listed in Table 18). Endpoints are implemented across server/app/routers/ (auth.py, devices.py, detections.py, potholes.py, analytics.py, exports.py, system.py) and backed by server/app/services/ (association.py, evidence_store.py, analytics.py, exports.py, audit.py)."
    )
    api_table_rows = []
    auth_map = {
        "/api/v1/auth/login": "Public (Rate-limited)",
        "/api/v1/system/health": "Public",
        "/api/v1/users": "Admin JWT",
        "/api/v1/users/{user_id}": "Admin JWT",
        "/api/v1/devices/register": "Admin JWT / Bootstrap",
        "/api/v1/devices/heartbeat": "Device (X-Device-ID/Key)",
        "/api/v1/detection-events": "Device (POST) / User JWT (GET)",
        "/api/v1/detection-events/batch": "Device (X-Device-ID/Key)",
        "/api/v1/detection-events/{event_id}/evidence": "Device (X-Device-ID/Key)",
        "/api/v1/gps-observations": "Device (X-Device-ID/Key)",
        "/api/v1/potholes/{pothole_id}/status": "Operator/Reviewer/Admin JWT",
        "/api/v1/potholes/merge": "Reviewer/Admin JWT",
        "/api/v1/potholes/{pothole_id}/split": "Reviewer/Admin JWT",
        "/api/v1/audit-logs": "Admin/Reviewer JWT",
    }
    for method, path, summary in openapi_rows:
        if path == "/api/v1/detection-events":
            auth = "Device Headers" if method == "POST" else "User JWT"
        else:
            auth = auth_map.get(path, "User JWT")
        api_table_rows.append((method, path, auth, summary))
    db.add_table(f"REST API Endpoints ({len(api_table_rows)} Operations from server/openapi.json)", ["Method", "Path", "Authentication", "Summary"], api_table_rows, col_widths=[0.65, 2.35, 1.4, 2.6], font_size=7.8)

    db.code_block(
        '{\n  "event_id": "550e8400-e29b-41d4-a716-446655440000",\n'
        '  "idempotency_key": "7a9e8400-e29b-41d4-a716-446655440001",\n'
        '  "device_id": "jetson-nano-b01-001",\n'
        '  "camera_id": "cam-front-01",\n'
        '  "frame_id": 42, "track_id": 3,\n'
        '  "detection_class": "pothole", "confidence": 0.89,\n'
        '  "bbox_x1": 0.35, "bbox_y1": 0.52, "bbox_x2": 0.58, "bbox_y2": 0.74,\n'
        '  "frame_width": 1280, "frame_height": 720,\n'
        '  "captured_at_utc": "2026-12-19T10:15:30.123456Z",\n'
        '  "capture_monotonic_ns": 123456789000,\n'
        '  "model_version": "yolov8n-pothole-v1.0.0",\n'
        '  "detection_status": "confirmed",\n'
        '  "estimated_visual_severity": "medium", "severity_score": 0.54,\n'
        '  "severity_basis": "uncalibrated_visual",\n'
        '  "latitude": 13.5553, "longitude": 80.0267, "altitude_m": 18.4,\n'
        '  "gps_fix_status": "3d_fix", "hdop": 0.9, "satellites_used": 14,\n'
        '  "speed_mps": 9.8, "heading_deg": 182.5,\n'
        '  "gps_timestamp_utc": "2026-12-19T10:15:30.000000Z",\n'
        '  "location_accuracy_m": 2.25, "location_assignment_method": "exact_sync",\n'
        '  "imu_accel_z_peak_g": 1.42\n}',
        caption="Canonical Event Wire Payload (POST /api/v1/detection-events & /batch)",
    )

    # =========================================================================
    # CHAPTER 22: DASHBOARD DESIGN
    # =========================================================================
    db.h1("22. Dashboard Design")
    db.p(
        "Because Node.js/npm is unnecessary for a municipal internal web UI, dashboard/ implements a responsive Vanilla HTML5 + CSS3 + ES6 Modules SPA mounted directly at / by FastAPI StaticFiles:"
    )
    db.bullets([
        ("10 Summary KPI Cards (dashboard/js/app.js): ", "total_unique_potholes, total_detection_events, verified_potholes, unverified_potholes, resolved_potholes, new_detections, active_devices, offline_devices, pending_uploads, and evidence_count."),
        ("Bearer-Blob Evidence Viewer (dashboard/js/api.js, pothole_detail.js): ", "Images are NEVER loaded via query-string JWTs. Every image requests GET /api/v1/evidence/{id}/file via fetch() with Authorization: Bearer <token> and binds URL.createObjectURL(blob), revoking object URLs on modal close."),
        ("Role-Gated Workflows: ", "viewer (read-only, annotated/thumbnail only), operator (open/in_progress/resolved/reopened + remarks/maintenance_notes), reviewer (verify/reject/dispute, verified_physical_severity, merge/split, original evidence, audit logs), admin (user management & device registration)."),
        ("Analytics & Exports (dashboard/js/analytics.js): ", "Chart.js 4.4.4 daily/monthly trends, device performance, verified vs unverified, resolved vs unresolved, repeat observations, confidence histogram, plus authenticated CSV, XLSX, PDF, and ZIP+manifest.csv downloads."),
    ])

    # =========================================================================
    # CHAPTER 23: GIS INTEGRATION
    # =========================================================================
    db.h1("23. GIS Integration")
    db.p(
        "dashboard/js/map.js integrates Leaflet 1.9.4, Leaflet.markercluster 1.5.3, and Leaflet.heat 0.2.0 over OpenStreetMap tiles with full support for municipal road inspection:"
    )
    db.bullets([
        ("Filtering & Search: ", "Supports date range, geographic bbox, device_id, status, verification_status, confidence threshold, severity (when available), map-bounds filtering, and search by pothole_code / UUID / lat,lon coordinates."),
        ("Unlocated Pothole Isolation: ", "Pothole_Entities with latitude === null || longitude === null (created during GPS tunnel/outage intervals) are strictly excluded from Leaflet marker/heatmap plotting and displayed in a dedicated Unlocated Potholes drawer/toggle for manual triage or merging."),
        ("Offline Map Resilience: ", "When tile.openstreetmap.org is unreachable on an isolated municipal LAN, map.js automatically renders an offline coordinate grid/canvas basemap so markers, clusters, and popups remain operational."),
    ])

    # =========================================================================
    # CHAPTER 24: SECURITY
    # =========================================================================
    db.h1("24. Security")
    db.p("Table 19 defines the 4-role RBAC permission matrix enforced by FastAPI dependencies across all /api/v1/* routes and mirrored in dashboard/js/pothole_detail.js.")
    db.add_table(
        "4-Role RBAC Matrix",
        ["Capability / Endpoint Group", "viewer", "operator", "reviewer", "admin"],
        [
            ("View Dashboard, Map, Analytics, Exports, Health", "Allow", "Allow", "Allow", "Allow"),
            ("Download annotated / thumbnail Evidence", "Allow", "Allow", "Allow", "Allow"),
            ("Download original Evidence (default policy)", "Deny (403)", "Deny (403)", "Allow", "Allow"),
            ("Update Maintenance Status (open/in_progress/resolved/reopened)", "Deny (403)", "Allow", "Allow", "Allow"),
            ("Verify / Reject / Set Physical Severity / Merge / Split", "Deny (403)", "Deny (403)", "Allow", "Allow"),
            ("View System Audit Logs", "Deny (403)", "Deny (403)", "Allow", "Allow"),
            ("Create/Update Users & Register Devices", "Deny (403)", "Deny (403)", "Deny (403)", "Allow"),
        ],
        col_widths=[3.0, 1.0, 1.0, 1.0, 1.0],
        font_size=8.5,
    )
    db.h2("24.1 Physical-Access Vehicle Threat Model & Backup Encryption")
    db.bullets([
        ("Vehicle Physical Tampering / SD Card Theft: ", "Mitigated by lockable enclosure, disabling TTY/GUI auto-login, storing DEVICE_API_KEY in chmod 600 root-owned env files (optional LUKS/ecryptfs on /var/lib/rtqi), scoping X-Device-Key strictly to write-only ingestion for a single device_id, and instant admin key revocation."),
        ("Credential & Upload Hardening: ", "PBKDF2-SHA256 password/key hashing (hashlib.pbkdf2_hmac) + hmac.compare_digest; HS256 JWT Bearer headers (lifetime governed by JWT_ACCESS_TOKEN_EXPIRE_MINUTES=480); sliding-window rate limiting (429 + Retry-After); 10 MiB cap + magic-byte/Pillow decode + Path.resolve() containment."),
        ("Backup Encryption & Privacy: ", "server/scripts/backup_db.sh archives pg_dump/sqlite3 + EVIDENCE_STORAGE_ROOT and encrypts via openssl enc -aes-256-cbc -salt -pbkdf2 into .tar.gz.enc + .sha256; edge EvidenceManager provides privacy_blur_enabled on derivatives."),
    ])

    # =========================================================================
    # CHAPTER 25: INSTALLATION
    # =========================================================================
    db.h1("25. Installation")
    db.p(
        "Complete Section 18 Installation Guides A through G are maintained in docs/PROJECT_EXECUTION_GUIDE.md and summarized in Table 20 with verified repository paths and systemd/Nginx configurations."
    )
    install_summary = [
        ("Guide A: Jetson Edge Node", "Jetson Nano 4GB B01, JetPack 4.6.6, Python 3.6.9", "Disable nvgetty.service; enable SPI0 via jetson-io.py; usermod dialout/i2c/spi/gpio/video; run edge/scripts/install_jetson.sh (/opt/rtqi/venv/bin/python3); configure /etc/rtqi-edge/edge.yaml & /etc/rtqi-edge/edge.env; enable edge/systemd/rtqi-edge.service."),
        ("Guide B: Central Server", "Ubuntu 22.04/24.04 LTS (>=4 cores, >=8 GB RAM)", "Install python3-venv, postgresql, nginx, ufw, openssl; set UTC timezone; provision /opt/rtqi and /var/lib/rtqi/evidence."),
        ("Guide C: Database Setup", "PostgreSQL 15+ (Prod) / SQLite (Dev)", "Create rtqi_user & rtqi_db; run server/sql/init_postgres.sql; execute alembic upgrade head inside server/."),
        ("Guide D: FastAPI Backend", "Python 3.10+, server/requirements.txt", "Create venv, install server/requirements.txt, populate server/.env, run python -m app.cli seed-admin, enable server/systemd/rtqi-server.service (127.0.0.1:8000)."),
        ("Guide E: Web Frontend", "dashboard/ (zero Node/npm)", "Place dashboard/ adjacent to server/ (auto-mounted at / by FastAPI StaticFiles)."),
        ("Guide F: Map & Charts", "Leaflet 1.9.4, Cluster, Heat, Chart.js 4.4.4", "Verify CDN or local vendor loading; confirm offline grid fallback and Bearer-blob evidence rendering."),
        ("Guide G: Network & Nginx TLS", "Nginx 1.18+, OpenSSL/CA, ufw", "Deploy server/deploy/nginx.conf.example with TLS 1.2/1.3, client_max_body_size 12M, HSTS, X-Frame-Options; allow 22/443 in ufw; install CA cert on Jetson."),
    ]
    db.add_table("Section 18 Installation Guides A–G Overview", ["Guide", "Target & Stack", "Key Provisioning Steps & Verification"], install_summary, col_widths=[1.4, 1.8, 3.8], font_size=8.2)

    # =========================================================================
    # CHAPTER 26: IMPLEMENTATION ROADMAP
    # =========================================================================
    db.h1("26. Implementation Roadmap")
    db.p(
        "Project delivery follows the 14 dependency-gated stages from Planning/plan-prompt.md Section 19 and docs/ROADMAP_AND_STATUS.md, detailed in Table 21. Software stages (1–3, 6 tooling, 7–12) are implemented and software-tested (69 pytest passed), whereas hardware stages (4, 5, 13, 14) remain Blocked / Not Executed on Hardware until bench/vehicle trials occur."
    )
    roadmap_rows = [
        ("Stage 1", "Discovery", "Phase 0 inventory, BOM, J6<->J41 pinout, risks", "Implemented (Docs)", "Bench hardware pending"),
        ("Stage 2", "Requirements", "SRS/HRS (FR/NFR/HR), Use Cases, RTM", "Implemented", "Stage 1"),
        ("Stage 3", "Architecture", "5-layer design, stack, 8 .mmd/.drawio/.png diagrams", "Implemented", "Stage 2"),
        ("Stage 4", "Hardware Integration", "Pre-power checks, rails, I2C/SPI/UART/1PPS, camera", "Blocked (Not Executed)", "Physical Jetson + HAT + PSU"),
        ("Stage 5", "Jetson Environment", "JetPack 4.6.6, nvgetty off, Jetson-IO SPI0, venv", "Blocked (Not Executed)", "Stage 4"),
        ("Stage 6", "AI Model", "Dataset prep, training, ONNX/TRT tools, eval script", "Tooling Tested / Weights Missing", "Labeled road dataset + GPU"),
        ("Stage 7", "Edge Application", "15 Python 3.6.9-safe modules + hat_sensors + main.py", "Implemented & SW Tested", "Stage 3"),
        ("Stage 8", "Local Storage", "SQLite WAL outbox, backoff, crash recovery, FIFO prune", "Implemented & SW Tested", "Stage 7"),
        ("Stage 9", "Server & Database", "FastAPI core, 11 tables, Alembic, RBAC, storage guard", "Implemented & SW Tested", "Stage 3"),
        ("Stage 10", "APIs", "27 REST ops, idempotency, association, exports, OpenAPI", "Implemented & SW Tested", "Stage 9"),
        ("Stage 11", "Dashboard", "Leaflet map, unlocated panel, Bearer-blob, Chart.js", "Implemented & SW Tested", "Stage 10"),
        ("Stage 12", "Integration", "Automated E2E suite + Master DOCX/XLSX (Gate 1)", "Tested (69 Passed, 6 HW Skipped)", "Stages 7–11 + M6"),
        ("Stage 13", "Field Trials", "Vehicle mounting, calibration, speed/weather road trials", "Not Started (HW Required)", "Stages 4, 5, 6, 12"),
        ("Stage 14", "Production Deployment", "TLS hardening, encrypted backups, fleet monitoring", "Not Started", "Stage 13"),
    ]
    db.add_table("14-Stage Implementation Roadmap & Status Summary", ["Stage", "Name", "Core Scope", "Current Status", "Blocking Dependency"], roadmap_rows, col_widths=[0.65, 1.25, 2.35, 1.4, 1.35], font_size=8.0)

    # =========================================================================
    # CHAPTER 27: TESTING
    # =========================================================================
    db.h1("27. Testing")
    db.p(
        "Quality control strictly separates software-verified automated tests (executed via pytest on synthetic/mock/TestClient/SQLite fixtures: 69 passed, 6 hardware-only skipped) from physical hardware and field tests (explicitly flagged Not Executed on Hardware), as summarized in Table 22."
    )
    test_matrix = [
        ("Edge Python 3.6.9 AST & Banned-Stdlib", "Software Automated", "AST parse all edge/**/*.py; forbid dataclasses, monotonic_ns, fromisoformat, PEP 585/604.", "PASS (18 edge AST tests)"),
        ("Edge 15-Module Unit & Sync Tests", "Software Automated", "Camera backoff, FrameProcessor, SeverityEstimator, tracker cooldown, NMEA, SQLite WAL, FIFO prune, crash recovery.", "PASS (17 edge unit/DB tests)"),
        ("Server Schema, Alembic & OpenAPI Parity", "Software Automated", "11-table schema creation, Alembic upgrade head, server/openapi.json == app.openapi().", "PASS (2 schema/parity tests)"),
        ("Server API, RBAC, Security & Exports", "Software Automated", "4-role RBAC, rate limiter, magic-byte/path-traversal, SHA-256 retry/409, merge/split, CSV/XLSX/PDF/ZIP.", "PASS (6 API/RBAC/export tests)"),
        ("Dashboard Static & E2E Pipeline", "Software Automated", "DOM element IDs, Bearer-blob fetch, unlocated map exclusion, edge-to-server E2E roundtrip.", "PASS (10 UI/E2E tests)"),
        ("Deliverables Quality Checks", "Software Automated", "Verify 34 DOCX chapters, TOC XML, 8 PNGs, 29 XLSX sheets, formulas, BOM count, filters.", "PASS (11 diagram/doc tests + 5 shared)"),
        ("HAT Power Rails & Thermal Load", "Physical Hardware", "J3/J4 bring-up, TP5/TP7/TP8 voltages, J6.2/4 loaded sag (>=4.75V) & L2/U6 thermals.", "Not Executed on Hardware (Skipped)"),
        ("HAT Sensors, Camera & Road Field Trials", "Physical Hardware", "DS3231, ISM330DHCX, IIS2MDC, NEO-F10N NMEA/1PPS, camera FPS/blur, 20–60 km/h vehicle drives.", "Not Executed on Hardware (Skipped)"),
    ]
    db.add_table("Verification & Testing Matrix (Software vs. Hardware Separation)", ["Test Suite / Category", "Execution Mode", "Scope & Acceptance Criteria", "Execution Status"], test_matrix, col_widths=[1.65, 1.15, 2.85, 1.35], font_size=8.0)

    # =========================================================================
    # CHAPTER 28: TROUBLESHOOTING
    # =========================================================================
    db.h1("28. Troubleshooting")
    db.p("Table 23 provides a symptom-to-resolution diagnostic playbook covering HAT power, Jetson kernel buses, edge SQLite sync, server API conflicts, and dashboard image rendering.")
    ts_rows = [
        ("HAT 5V_SYS (TP7) reads 0 V", "Input <11.38 V UVLO (e.g. 5V USB bank) or J3/J4 fuse blown.", "Supply >=12.5 V at J3 or verified 15 V PD at J4; check F1/F2 and TP5."),
        ("/dev/spidev0.0 missing on Jetson", "Jetson-IO SPI0 DT overlay not enabled or reboot skipped.", "Run sudo /opt/nvidia/jetson-io/jetson-io.py, enable spi1, save & reboot."),
        ("/dev/ttyTHS1 garbled or busy", "nvgetty.service owns UART2 console.", "Run sudo systemctl disable --now nvgetty.service; verify dialout group."),
        ("Evidence upload returns 409 Conflict", "Same (event_id, variant) uploaded with mismatched evidence_id or SHA-256.", "Inspect edge_evidence_files checksum and server detection_images row."),
        ("Dashboard shows broken images", "Browser blocking or missing Authorization: Bearer header.", "Confirm dashboard/js/api.js uses fetch() Bearer -> URL.createObjectURL(blob)."),
        ("Unlocated potholes missing on map", "gps_fix_status='unavailable' -> latitude/longitude are NULL.", "Expected behavior; open Unlocated Potholes drawer to inspect/triage."),
        ("Edge queue stalled after reboot", "Sudden power loss left rows in 'uploading' state.", "Verify LocalDatabaseManager.recover_interrupted_uploads() runs at startup."),
    ]
    db.add_table("System Diagnostic & Troubleshooting Playbook", ["Symptom", "Root Cause", "Corrective Action"], ts_rows, col_widths=[1.75, 2.35, 2.9], font_size=8.2)

    # =========================================================================
    # CHAPTER 29: DEPLOYMENT
    # =========================================================================
    db.h1("29. Deployment")
    db.p(
        "Production deployment separates the vehicle-mounted Jetson edge node (native systemd service rtqi-edge.service over HTTPS/TLS 1.2+ via LAN/Wi-Fi/4G LTE) from the depot/office Central Local Server (Nginx reverse proxy -> Uvicorn FastAPI -> PostgreSQL 15+ and /var/lib/rtqi/evidence). Figure 8 illustrates the full network, firewall, systemd, and backup topology."
    )
    db.add_figure("07_deployment_architecture.png", "Production Deployment & Network Security Architecture")

    # =========================================================================
    # CHAPTER 30: MAINTENANCE
    # =========================================================================
    db.h1("30. Maintenance")
    db.p("Table 24 establishes the recurring operational, backup, hardware, and AI evaluation maintenance cadence.")
    maint_rows = [
        ("Daily (Automated)", "Central Server", "Execute server/scripts/backup_db.sh (pg_dump/sqlite3 + EVIDENCE_STORAGE_ROOT) encrypted via openssl enc -aes-256-cbc -salt -pbkdf2; copy off-host.", "Non-empty .tar.gz.enc + .sha256 archive; backups >30d pruned."),
        ("Weekly", "Fleet Health", "Inspect GET /api/v1/devices for offline units (>120s), SoC temp >75 C, high upload_queue_size, or GPS faults.", "Zero unresolved overheating/offline vehicles."),
        ("Weekly", "Data Hygiene", "Triage unverified potholes & Unlocated Potholes drawer; verify df -h storage headroom (<75%).", "Bounded verification backlog & disk margin."),
        ("Monthly", "Security & Restore", "Audit System_Audit_Logs, apply OS security patches, run restore_db.sh drill on staging DB.", "Restore drill passes; zero anomalous audit logs."),
        ("Monthly", "Edge Hardware", "Clean camera lens, check bracket torque, J1 coax strain, J5 OPEN state, CR2032 (DS3231 OSF==0).", "Clean optics, tight mounts, OSF==0."),
        ("Quarterly", "AI & Secrets", "Run evaluate_model.py on verified/rejected field samples; retrain/recompile TRT engine; rotate JWT/API keys.", "New Model_Versions entry & benchmark logged."),
    ]
    db.add_table("Regular System Maintenance Schedule (Section 21)", ["Cadence", "Subsystem", "Maintenance Activity", "Verification Target"], maint_rows, col_widths=[1.05, 1.1, 3.05, 1.8], font_size=8.2)

    # =========================================================================
    # CHAPTER 31: FUTURE ENHANCEMENTS
    # =========================================================================
    db.h1("31. Future Enhancements")
    db.bullets([
        ("Multi-Vehicle & Multi-Camera Fleet: ", "Database foreign keys and device_id/camera_id contracts already support scaling to 25+ municipal survey vehicles and side/rear cameras."),
        ("Expanded Road Defect Taxonomy: ", "Extend detection_class enum from 'pothole' to 'crack' (alligator/longitudinal), 'surface_damage', and 'manhole_depression' via updated Model_Versions."),
        ("Calibrated Stereo/Depth & Full IMU Sensor Fusion: ", "Fuse calibrated road-plane homography H_road_plane, stereo/LiDAR depth, and 9-axis ISM330DHCX+IIS2MDC orientation for quantitative physical severity."),
        ("Municipal GIS & Cloud Mirroring: ", "Integrate PostGIS road-segment snapping, historical road-condition comparison heatmaps, automated work-order webhooks, and optional cloud synchronization."),
    ])

    # =========================================================================
    # CHAPTER 32: GLOSSARY
    # =========================================================================
    db.h1("32. Glossary")
    db.p("Table 25 defines standard hardware, GNSS, computer vision, and software terms used throughout this documentation.")
    glossary_rows = [
        ("Detection_Event", "Individual pothole observation emitted by an edge device for one pass of a tracked defect."),
        ("Pothole_Entity", "Unique physical pothole record (PTH-YYYYMMDD-NNNN) aggregating one or more Detection_Events."),
        ("WAL (Write-Ahead Log)", "SQLite journaling mode enabling concurrent readers/writers and crash-safe recovery."),
        ("Idempotency Key", "Client-generated UUIDv4 preventing duplicate DB records when network retries replay requests."),
        ("1PPS / TIMEPULSE", "One-Pulse-Per-Second hardware timing signal from u-blox NEO-F10N-01B to J6 pin 32."),
        ("OSF", "DS3231 Oscillator-Stop Flag (register 0x0F bit 7); indicates whether RTC time was lost."),
        ("UVLO", "Under-Voltage Lockout threshold (~11.38 V rising on LM76005 V_BUS)."),
        ("DNP", "Do Not Populate — schematic designator omitted from BOM assembly (R26, R28, TP1–TP9)."),
        ("RBAC", "Role-Based Access Control (viewer < operator < reviewer < admin)."),
        ("SeverityEstimator", "Edge module computing visual/calibrated/fused severity decoupled from model confidence."),
    ]
    db.add_table("Technical Glossary", ["Term", "Definition"], glossary_rows, col_widths=[1.8, 5.2], font_size=8.5)

    # =========================================================================
    # CHAPTER 33: REFERENCES
    # =========================================================================
    db.h1("33. References")
    db.bullets([
        ("Repository Authoritative Specs: ", "SPEC.md, Planning/plan-prompt.md, docs/PHASE0_HARDWARE_DISCOVERY.md, docs/SRS_HRS.md, docs/SYSTEM_ARCHITECTURE.md, docs/ROADMAP_AND_STATUS.md, docs/PROJECT_EXECUTION_GUIDE.md."),
        ("Hardware & CAD Sources: ", "Jetson_HAT/RTQI_Jetson_HAT.PrjPcb, KiCad_Conversion/Outputs/RTQI_Jetson_HAT_Rev2_Prod_BOM.csv, KiCad_Conversion/Verification/schematic-netlist.xml, docs/hardware-review.md, docs/jetson-bringup.md."),
        ("IC & Platform Datasheets: ", "NVIDIA Jetson Nano Developer Kit (P3449 B01) & JetPack 4.6.6; u-blox NEO-F10N (UBX-23002117); ST ISM330DHCX & IIS2MDC; Analog Devices DS3231; TI LM76005, LM74700-Q1, TPS7A20, TPS22917; WCH CH224K."),
        ("Software Libraries: ", "FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, PyJWT, OpenCV, ONNX Runtime, TensorRT, Leaflet 1.9.4, Chart.js 4.4.4."),
    ])

    # =========================================================================
    # CHAPTER 34: APPENDICES
    # =========================================================================
    db.h1("34. Appendices")
    db.h2("Appendix A: Unverified Hardware & Confirmation Checklist")
    db.bullets([
        ("Camera Selection: ", "Confirm exact make/model, USB UVC vs MIPI CSI-2, native resolution/FPS, FOV, mounting height, tilt angle, and calibration matrix."),
        ("GNSS Antenna & Coin Cell: ", "Confirm 50 Ohm L1/L5 active antenna model/bias compatibility on J1 and whether CR2032 is installed in BT1."),
        ("Power Architecture: ", "Confirm primary power supply (15 V PD bank vs 3S/4S battery vs vehicle 12 V) and whether J5 remains open or is qualified for bridging."),
        ("Jetson Unit & Network: ", "Record physical Jetson serial, microSD size/endurance, L4T build, /sys/kernel/debug/gpio offsets, and LAN/Wi-Fi/LTE transport."),
    ])
    db.h2("Appendix B: Sample Edge YAML Configuration & Server Environment Template")
    db.code_block(
        "device_id: jetson-nano-b01-001\n"
        "camera:\n  camera_id: cam-front-01\n  source_type: usb_uvc\n  width: 1280\n  height: 720\n  fps: 15.0\n"
        "preprocess:\n  camera_matrix_k: null  # UNVERIFIED\n  roi_normalized: [0.0, 0.30, 1.0, 1.0]\n  target_size: [640, 640]\n"
        "gps:\n  mode: uart\n  port: /dev/ttyTHS1\n  baudrate: 38400\n  max_sync_age_sec: 5.0\n"
        "evidence:\n  storage_dir: ./data/evidence\n  jpeg_quality_original: 95\n  high_watermark_pct: 80.0\n  privacy_blur_enabled: false\n",
        caption="Excerpt from edge/config/edge.example.yaml (/etc/rtqi-edge/edge.yaml)",
    )
    db.code_block(
        "RTQI_DEVICE_ID=jetson-nano-b01-001\n"
        "RTQI_SERVER_BASE_URL=http://192.168.1.100:8000/api/v1\n"
        "RTQI_DEVICE_API_KEY=replace-with-device-api-key\n"
        "RTQI_CAMERA_SOURCE=usb_uvc\n"
        "RTQI_GPS_PORT=/dev/ttyTHS1\n"
        "RTQI_GPS_BAUDRATE=38400\n",
        caption="Excerpt from edge/.env.example (/etc/rtqi-edge/edge.env; executed via /opt/rtqi/venv/bin/python3)",
    )
    db.code_block(
        "DATABASE_URL=postgresql+psycopg2://rtqi_user:CHANGE_STRONG_PASSWORD@127.0.0.1:5432/rtqi_db\n"
        "EVIDENCE_STORAGE_ROOT=/var/lib/rtqi/evidence\n"
        "JWT_ACCESS_TOKEN_EXPIRE_MINUTES=480\n"
        "ASSOCIATION_RADIUS_M=8.0\n"
        "SAME_PASS_TRACK_WINDOW_SEC=10.0\n"
        "HEARTBEAT_OFFLINE_THRESHOLD_SEC=120\n"
        "MAX_EVIDENCE_UPLOAD_BYTES=10485760\n"
        "ALLOW_VIEWER_ORIGINAL_EVIDENCE=false\n",
        caption="Excerpt from server/.env.example",
    )

    db.doc.save(str(OUT_DOCX))
    print(f"Successfully generated {OUT_DOCX} ({OUT_DOCX.stat().st_size:,} bytes)")
    return OUT_DOCX


if __name__ == "__main__":
    build_document()

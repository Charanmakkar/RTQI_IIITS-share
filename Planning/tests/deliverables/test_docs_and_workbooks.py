"""Quality checks for M1 markdown documentation and M6 DOCX / XLSX deliverables."""

import json
from pathlib import Path
import re
import zipfile

from docx import Document
from openpyxl import load_workbook

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DOCS_DIR = REPO_ROOT / "docs"
DELIVERABLES_DIR = REPO_ROOT / "deliverables"

DOCX_34_SECTIONS = [
    "Cover Page",
    "Document Control and Revision History",
    "Executive Summary",
    "Project Scope",
    "System Requirements",
    "Hardware Inventory",
    "PCB Analysis",
    "Pinout Documentation",
    "Electrical Connections",
    "Hardware Architecture",
    "Software Architecture",
    "Technology Stack",
    "AI/ML Architecture",
    "GPS Integration",
    "Detection Tracking",
    "Evidence Management",
    "Jetson Application",
    "Local Storage",
    "Server Architecture",
    "Database Design",
    "API Specifications",
    "Dashboard Design",
    "GIS Integration",
    "Security",
    "Installation",
    "Implementation Roadmap",
    "Testing",
    "Troubleshooting",
    "Deployment",
    "Maintenance",
    "Future Enhancements",
    "Glossary",
    "References",
    "Appendices",
]

XLSX_29_SHEETS = [
    "Project Overview",
    "Scope and Requirements",
    "Hardware BOM",
    "Hardware Inventory",
    "PCB Components",
    "PCB Pinout",
    "Jetson Pin Mapping",
    "Sensor Connections",
    "Wiring Matrix",
    "Power Budget",
    "Software Requirements",
    "Technology Stack",
    "Python Dependencies",
    "Model Configuration",
    "AI Evaluation",
    "GPS Configuration",
    "Project Directory",
    "Database Schema",
    "API Specifications",
    "Device Configuration",
    "Implementation Roadmap",
    "Milestone Tracker",
    "Test Cases",
    "Test Results",
    "Risk Register",
    "Troubleshooting",
    "Maintenance Schedule",
    "Configuration Parameters",
    "Requirement Traceability",
]


def test_m1_docs_exist_with_required_sections_and_uncertainty_flags():
    required_files = {
        "PHASE0_HARDWARE_DISCOVERY.md": [
            "Platform & PCB Identification",
            "Hardware Inventory",
            "Pinout Table",
            "Hardware Connection Plan",
            "Discovery Output",
            "UNVERIFIED",
        ],
        "SRS_HRS.md": [
            "Functional Requirements",
            "Non-Functional Requirements",
            "Hardware Requirements",
            "Requirement Traceability Matrix",
            "FR-001",
            "NFR-001",
            "HR-001",
        ],
        "SYSTEM_ARCHITECTURE.md": [
            "Five-Layer System Architecture",
            "Technology Decision Matrix",
            "Camera & Computer Vision",
            "AI Model Development",
            "GPS, Time Synchronization",
            "Evidence Management",
            "Offline-First Sync",
            "Central Server",
            "Threat Model",
        ],
        "ROADMAP_AND_STATUS.md": [
            "Stage 1",
            "Stage 14",
            "Project Status Register",
            "Engineering Decision Log",
            "Unresolved Issues",
        ],
        "PROJECT_EXECUTION_GUIDE.md": [
            "Installation Guides",
            "NVIDIA Jetson",
            "PostgreSQL",
            "Systemd",
            "Backup",
            "Maintenance Schedule",
        ],
    }

    for fname, markers in required_files.items():
        fpath = DOCS_DIR / fname
        assert fpath.is_file(), f"Missing M1 doc: {fpath}"
        text = fpath.read_text(encoding="utf-8")
        assert len(text) > 1000, f"M1 doc unexpectedly short: {fname}"
        for marker in markers:
            assert marker.lower() in text.lower(), f"Missing '{marker}' in {fname}"

    # Verify uncertainty / anti-fabrication rules in Phase 0 discovery
    p0_text = (DOCS_DIR / "PHASE0_HARDWARE_DISCOVERY.md").read_text(encoding="utf-8")
    assert "Rev2_Prod" in p0_text
    assert "NEO-F10N-01B" in p0_text
    assert "ISM330DHCX" in p0_text
    assert "IIS2MDC" in p0_text
    assert "DS3231" in p0_text
    assert "UNVERIFIED" in p0_text
    # Physical Jetson & camera calibration must not be fabricated as confirmed
    assert re.search(r"camera.*(unverified|missing)", p0_text, re.IGNORECASE | re.DOTALL)


def test_master_docx_sections_toc_summary_table_and_images():
    docx_path = DELIVERABLES_DIR / "Pothole_Detection_System_Engineering_Documentation.docx"
    assert docx_path.is_file(), f"Missing M6 DOCX deliverable: {docx_path}"

    doc = Document(str(docx_path))

    # 1. Verify all 34 Section 24A titles appear directly in Heading 1 paragraphs (not just summary table)
    full_text = "\n".join(p.text for p in doc.paragraphs)
    heading1_texts = [
        p.text.strip().lower()
        for p in doc.paragraphs
        if p.style and p.style.name == "Heading 1"
    ]
    assert len(heading1_texts) >= 34, f"Expected >= 34 Heading 1 paragraphs, found {len(heading1_texts)}"
    missing_h1 = [
        s for s in DOCX_34_SECTIONS if not any(s.lower() in h1 for h1 in heading1_texts)
    ]
    assert not missing_h1, f"DOCX missing Heading 1 sections: {missing_h1}"

    # Verify inline prose references to Table 1..Table 25 and Figure 1..Figure 8
    missing_tables = [i for i in range(1, 26) if not re.search(rf"\bTable\s+{i}\b", full_text)]
    assert not missing_tables, f"DOCX missing inline references for Tables: {missing_tables}"
    missing_figures = [i for i in range(1, 9) if not re.search(rf"\bFigure\s+{i}\b", full_text)]
    assert not missing_figures, f"DOCX missing inline references for Figures: {missing_figures}"

    # 2. Verify Word TOC XML field and updateFields=true
    with zipfile.ZipFile(docx_path, "r") as zf:
        doc_xml = zf.read("word/document.xml").decode("utf-8", errors="ignore")
        settings_xml = zf.read("word/settings.xml").decode("utf-8", errors="ignore")
        footer_xml = "".join(
            zf.read(name).decode("utf-8", errors="ignore")
            for name in zf.namelist()
            if name.startswith("word/footer") and name.endswith(".xml")
        )
        header_xml = "".join(
            zf.read(name).decode("utf-8", errors="ignore")
            for name in zf.namelist()
            if name.startswith("word/header") and name.endswith(".xml")
        )

    assert "TOC" in doc_xml, "DOCX missing Word TOC field XML"
    assert "updateFields" in settings_xml, "DOCX missing w:updateFields in settings.xml"
    assert "PAGE" in (footer_xml + header_xml + doc_xml), "DOCX missing page numbering field"

    # 3. Verify programmatic summary table covering all 34 sections exists
    assert len(doc.tables) >= 2, "Expected multiple styled tables including Document Structure summary"
    has_34_row_summary_table = any(len(tbl.rows) >= 34 for tbl in doc.tables)
    assert has_34_row_summary_table, "Expected programmatic 34-section Document Structure summary table"

    # 4. Verify >= 8 embedded diagram images
    assert len(doc.inline_shapes) >= 8, f"Expected >= 8 embedded images in DOCX, found {len(doc.inline_shapes)}"


def test_master_xlsx_29_sheets_panes_filters_validations_and_formulas():
    xlsx_path = DELIVERABLES_DIR / "Pothole_Detection_System_Technical_Workbook.xlsx"
    assert xlsx_path.is_file(), f"Missing M6 XLSX deliverable: {xlsx_path}"

    wb = load_workbook(str(xlsx_path), data_only=False)
    assert wb.sheetnames == XLSX_29_SHEETS, (
        f"Worksheet mismatch.\nExpected: {XLSX_29_SHEETS}\nActual:   {wb.sheetnames}"
    )

    sheets_with_frozen_panes = 0
    sheets_with_autofilter = 0
    total_validations = 0
    formula_cells = 0
    hyperlink_count = 0
    excel_error_literals = ("#REF!", "#NAME?", "#VALUE!", "#DIV/0!", "#N/A", "#NUM!")
    valid_sheets = set(wb.sheetnames)

    for name in XLSX_29_SHEETS:
        ws = wb[name]
        assert ws.max_row >= 2, f"Sheet '{name}' appears empty"
        if ws.freeze_panes:
            sheets_with_frozen_panes += 1
        if ws.auto_filter and ws.auto_filter.ref:
            sheets_with_autofilter += 1
        total_validations += len(ws.data_validations.dataValidation)

        # Verify non-zero column widths are configured
        configured_widths = [
            dim.width for dim in ws.column_dimensions.values() if dim.width and dim.width > 0
        ]
        assert len(configured_widths) >= 1, f"Sheet '{name}' missing explicit non-zero column widths"

        for row in ws.iter_rows(values_only=False):
            for cell in row:
                val = cell.value
                is_formula = cell.data_type == "f"
                if is_formula:
                    assert isinstance(val, str), f"Formula cell {name}!{cell.coordinate} has non-string value {val!r}"
                    assert not val.startswith("=="), (
                        f"Broken '==' formula in {name}!{cell.coordinate}: {val!r}"
                    )
                    for err_lit in excel_error_literals:
                        assert err_lit not in val, (
                            f"Excel error literal {err_lit} in formula {name}!{cell.coordinate}: {val!r}"
                        )
                    if "HYPERLINK(" in val.upper():
                        hyperlink_count += 1
                        m = re.search(r'HYPERLINK\(\s*"#([^!"]+)!', val, re.IGNORECASE)
                        assert m is not None, f"Invalid HYPERLINK target in {name}!{cell.coordinate}: {val!r}"
                        target_sheet = m.group(1).strip("'")
                        assert target_sheet in valid_sheets, (
                            f"HYPERLINK target sheet '{target_sheet}' missing in {name}!{cell.coordinate}"
                        )
                    formula_cells += 1

    assert sheets_with_frozen_panes >= 20, f"Too few frozen panes: {sheets_with_frozen_panes}"
    assert sheets_with_autofilter >= 15, f"Too few auto-filters: {sheets_with_autofilter}"
    assert total_validations >= 3, f"Expected dropdown data validations, found {total_validations}"
    assert formula_cells >= 10, f"Expected live Excel formulas, found {formula_cells}"
    assert hyperlink_count >= 1, "Expected at least one validated HYPERLINK formula"

    # Python Dependencies!C5:C7 (==3.6, ==0.4.3, ==3.5) must be string cells, NOT formulas
    py_deps = wb["Python Dependencies"]
    for coord, expected_pin in (("C5", "==3.6"), ("C6", "==0.4.3"), ("C7", "==3.5")):
        cell = py_deps[coord]
        assert cell.value == expected_pin, f"Expected Python Dependencies!{coord} == {expected_pin!r}, got {cell.value!r}"
        assert cell.data_type == "s", f"Python Dependencies!{coord} must have data_type == 's', got {cell.data_type!r}"

    # Hardware BOM: 92 assembled + 11 DNP rows (103 schematic designators)
    bom_ws = wb["Hardware BOM"]
    assembled_rows = 0
    dnp_rows = 0
    for row in bom_ws.iter_rows(min_row=5, values_only=True):
        state = row[7]
        if state == "Assembled":
            assembled_rows += 1
        elif state == "DNP / Omitted":
            dnp_rows += 1
    assert assembled_rows == 92, f"Expected 92 Assembled BOM rows, found {assembled_rows}"
    assert dnp_rows == 11, f"Expected 11 DNP BOM rows, found {dnp_rows}"
    assert assembled_rows + dnp_rows == 103

    # API Specifications covers all 27 operations from server/openapi.json
    openapi = json.loads((REPO_ROOT / "server" / "openapi.json").read_text(encoding="utf-8"))
    expected_ops = {
        (method.upper(), path)
        for path, methods in openapi["paths"].items()
        for method in methods
        if method.lower() in ("get", "post", "put", "patch", "delete")
    }
    assert len(expected_ops) == 27
    api_ws = wb["API Specifications"]
    actual_ops = {
        (str(row[0]).strip().upper(), str(row[1]).strip())
        for row in api_ws.iter_rows(min_row=5, values_only=True)
        if row[0] and row[1]
    }
    assert expected_ops == actual_ops, (
        f"API Specifications mismatch: missing={expected_ops - actual_ops}, extra={actual_ops - expected_ops}"
    )

    # Database Schema covers all 15 tables (11 server + 4 edge)
    expected_tables = {
        "devices",
        "model_versions",
        "users",
        "pothole_entities",
        "detection_events",
        "detection_images",
        "gps_observations",
        "pothole_status_history",
        "device_health_logs",
        "system_audit_logs",
        "upload_synchronization_logs",
        "edge_detection_events",
        "edge_evidence_files",
        "edge_gps_observations",
        "edge_sync_logs",
    }
    db_ws = wb["Database Schema"]
    actual_tables = {
        str(row[1]).strip()
        for row in db_ws.iter_rows(min_row=5, values_only=True)
        if row[1]
    }
    assert expected_tables == actual_tables, (
        f"Database Schema mismatch: missing={expected_tables - actual_tables}, extra={actual_tables - expected_tables}"
    )

"""Filtered export generators: CSV, XLSX (openpyxl), PDF (reportlab), and ZIP (images + manifest.csv)."""

from __future__ import annotations

import csv
import io
import zipfile
from datetime import datetime, timezone
from typing import List, Optional, Tuple

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..config import Settings, get_settings
from ..models import DetectionEvent, DetectionImage, PotholeEntity
from .association import ensure_utc
from .evidence_store import resolve_safe_storage_path


def query_filtered_potholes(
    db: Session,
    *,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    area_zone: Optional[str] = None,
    device_id: Optional[str] = None,
    status: Optional[str] = None,
    verification_status: Optional[str] = None,
    severity: Optional[str] = None,
) -> List[PotholeEntity]:
    q = db.query(PotholeEntity).filter(PotholeEntity.merged_into_id.is_(None))
    if date_from is not None:
        q = q.filter(PotholeEntity.last_observed_at >= ensure_utc(date_from))
    if date_to is not None:
        q = q.filter(PotholeEntity.first_observed_at <= ensure_utc(date_to))
    if area_zone:
        q = q.filter(PotholeEntity.area_zone == area_zone)
    if device_id:
        q = q.filter(PotholeEntity.primary_device_id == device_id)
    if status:
        q = q.filter(PotholeEntity.status == status)
    if verification_status:
        q = q.filter(PotholeEntity.verification_status == verification_status)
    if severity:
        q = q.filter(
            or_(
                PotholeEntity.verified_physical_severity == severity,
                (
                    (PotholeEntity.verified_physical_severity == "unknown")
                    & (PotholeEntity.estimated_visual_severity == severity)
                ),
            )
        )
    return q.order_by(PotholeEntity.last_observed_at.desc()).all()


def _effective_severity(p: PotholeEntity) -> str:
    if p.verified_physical_severity and p.verified_physical_severity != "unknown":
        return p.verified_physical_severity
    return p.estimated_visual_severity


def _iso(dt: Optional[datetime]) -> str:
    if dt is None:
        return ""
    return ensure_utc(dt).isoformat()


def _gather_evidence_by_pothole(
    db: Session, pothole_ids: List[str]
) -> Tuple[dict, List[DetectionImage]]:
    if not pothole_ids:
        return {}, []
    images = (
        db.query(DetectionImage)
        .filter(DetectionImage.pothole_id.in_(pothole_ids))
        .order_by(DetectionImage.uploaded_at.asc())
        .all()
    )
    by_pothole: dict = {}
    for img in images:
        if img.pothole_id:
            by_pothole.setdefault(img.pothole_id, []).append(img)
    return by_pothole, images


def generate_csv_export(
    db: Session,
    **filters,
) -> bytes:
    potholes = query_filtered_potholes(db, **filters)
    p_ids = [p.id for p in potholes]
    by_pothole, _ = _gather_evidence_by_pothole(db, p_ids)

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "pothole_id",
            "pothole_code",
            "status",
            "verification_status",
            "effective_severity",
            "estimated_visual_severity",
            "verified_physical_severity",
            "severity_basis",
            "latitude",
            "longitude",
            "location_accuracy_m",
            "area_zone",
            "road_segment",
            "max_confidence",
            "observation_count",
            "primary_device_id",
            "first_observed_at",
            "last_observed_at",
            "primary_evidence_id",
            "evidence_ids",
            "evidence_storage_paths",
            "remarks",
        ]
    )
    for p in potholes:
        imgs = by_pothole.get(p.id, [])
        writer.writerow(
            [
                p.id,
                p.pothole_code,
                p.status,
                p.verification_status,
                _effective_severity(p),
                p.estimated_visual_severity,
                p.verified_physical_severity,
                p.severity_basis,
                p.latitude if p.latitude is not None else "",
                p.longitude if p.longitude is not None else "",
                p.location_accuracy_m if p.location_accuracy_m is not None else "",
                p.area_zone or "",
                p.road_segment or "",
                round(p.max_confidence, 4),
                p.observation_count,
                p.primary_device_id,
                _iso(p.first_observed_at),
                _iso(p.last_observed_at),
                p.primary_evidence_id or "",
                ";".join(i.id for i in imgs),
                ";".join(i.storage_path for i in imgs),
                p.remarks or "",
            ]
        )
    return buf.getvalue().encode("utf-8")


def generate_xlsx_export(
    db: Session,
    **filters,
) -> bytes:
    potholes = query_filtered_potholes(db, **filters)
    p_ids = [p.id for p in potholes]
    by_pothole, _ = _gather_evidence_by_pothole(db, p_ids)
    events = (
        db.query(DetectionEvent)
        .filter(DetectionEvent.pothole_id.in_(p_ids))
        .order_by(DetectionEvent.captured_at.desc())
        .all()
        if p_ids
        else []
    )

    wb = Workbook()
    header_fill = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    # Sheet 1: Potholes
    ws_p = wb.active
    ws_p.title = "Potholes"
    p_headers = [
        "Pothole Code",
        "Pothole ID",
        "Status",
        "Verification",
        "Severity",
        "Severity Basis",
        "Latitude",
        "Longitude",
        "Accuracy (m)",
        "Area Zone",
        "Road Segment",
        "Max Confidence",
        "Observations",
        "Primary Device",
        "First Observed UTC",
        "Last Observed UTC",
        "Primary Evidence ID",
        "Evidence Paths",
    ]
    ws_p.append(p_headers)
    for col_idx in range(1, len(p_headers) + 1):
        cell = ws_p.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    for p in potholes:
        imgs = by_pothole.get(p.id, [])
        ws_p.append(
            [
                p.pothole_code,
                p.id,
                p.status,
                p.verification_status,
                _effective_severity(p),
                p.severity_basis,
                p.latitude,
                p.longitude,
                p.location_accuracy_m,
                p.area_zone or "",
                p.road_segment or "",
                round(p.max_confidence, 4),
                p.observation_count,
                p.primary_device_id,
                _iso(p.first_observed_at),
                _iso(p.last_observed_at),
                p.primary_evidence_id or "",
                "; ".join(i.storage_path for i in imgs),
            ]
        )

    ws_p.freeze_panes = "A2"

    # Sheet 2: Detection Events
    ws_e = wb.create_sheet("Detection Events")
    e_headers = [
        "Event ID",
        "Pothole ID",
        "Device ID",
        "Model Version",
        "Track ID",
        "Class",
        "Confidence",
        "Severity",
        "Latitude",
        "Longitude",
        "GPS Fix",
        "Speed (m/s)",
        "Heading (deg)",
        "Captured At UTC",
    ]
    ws_e.append(e_headers)
    for col_idx in range(1, len(e_headers) + 1):
        cell = ws_e.cell(row=1, column=col_idx)
        cell.fill = header_fill
        cell.font = header_font

    for ev in events:
        ws_e.append(
            [
                ev.id,
                ev.pothole_id or "",
                ev.device_id,
                ev.model_version_tag,
                ev.track_id,
                ev.detection_class,
                round(ev.confidence, 4),
                ev.estimated_visual_severity,
                ev.latitude,
                ev.longitude,
                ev.gps_fix_status,
                ev.speed_mps,
                ev.heading_deg,
                _iso(ev.captured_at),
            ]
        )
    ws_e.freeze_panes = "A2"

    # Sheet 3: Summary
    ws_s = wb.create_sheet("Summary")
    ws_s.append(["Metric", "Value"])
    ws_s.cell(row=1, column=1).fill = header_fill
    ws_s.cell(row=1, column=1).font = header_font
    ws_s.cell(row=1, column=2).fill = header_fill
    ws_s.cell(row=1, column=2).font = header_font
    ws_s.append(["Generated At UTC", datetime.now(timezone.utc).isoformat()])
    ws_s.append(["Total Filtered Potholes", len(potholes)])
    ws_s.append(["Total Linked Detection Events", len(events)])
    ws_s.append(
        [
            "Verified Potholes",
            sum(1 for p in potholes if p.verification_status == "verified"),
        ]
    )
    ws_s.append(["Resolved Potholes", sum(1 for p in potholes if p.status == "resolved")])

    for sheet in (ws_p, ws_e, ws_s):
        for col in sheet.columns:
            max_len = max((len(str(c.value or "")) for c in col), default=10)
            sheet.column_dimensions[col[0].column_letter].width = min(42, max(12, max_len + 3))

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def generate_pdf_export(
    db: Session,
    **filters,
) -> bytes:
    potholes = query_filtered_potholes(db, **filters)
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=24,
        rightMargin=24,
        topMargin=24,
        bottomMargin=24,
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph("RTQI Pothole Detection & Maintenance Report", styles["Title"]),
        Paragraph(
            f"Generated UTC: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')} | "
            f"Filtered Potholes: {len(potholes)}",
            styles["Normal"],
        ),
        Spacer(1, 12),
    ]

    summary_rows = [
        ["Total Potholes", "Verified", "Unverified", "Resolved", "High/Critical"],
        [
            str(len(potholes)),
            str(sum(1 for p in potholes if p.verification_status == "verified")),
            str(sum(1 for p in potholes if p.verification_status == "unverified")),
            str(sum(1 for p in potholes if p.status == "resolved")),
            str(
                sum(
                    1
                    for p in potholes
                    if _effective_severity(p) in ("high", "critical")
                )
            ),
        ],
    ]
    summary_table = Table(summary_rows, colWidths=[120, 120, 120, 120, 120])
    summary_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F4E78")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
            ]
        )
    )
    story.append(summary_table)
    story.append(Spacer(1, 16))

    table_data = [
        [
            "Code",
            "Status",
            "Verification",
            "Severity",
            "Latitude",
            "Longitude",
            "Conf",
            "Obs",
            "Device",
            "Last Observed",
        ]
    ]
    for p in potholes[:200]:
        table_data.append(
            [
                p.pothole_code,
                p.status,
                p.verification_status,
                _effective_severity(p),
                f"{p.latitude:.6f}" if p.latitude is not None else "N/A",
                f"{p.longitude:.6f}" if p.longitude is not None else "N/A",
                f"{p.max_confidence:.2f}",
                str(p.observation_count),
                p.primary_device_id[:20],
                ensure_utc(p.last_observed_at).strftime("%Y-%m-%d %H:%M"),
            ]
        )

    detail_table = Table(table_data, repeatRows=1)
    detail_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B5B84")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.lightgrey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
            ]
        )
    )
    story.append(detail_table)
    doc.build(story)
    return buf.getvalue()


def generate_images_zip_export(
    db: Session,
    *,
    settings: Optional[Settings] = None,
    include_original: Optional[bool] = None,
    **filters,
) -> bytes:
    cfg = settings or get_settings()
    allow_original = (
        cfg.ALLOW_VIEWER_ORIGINAL_EVIDENCE
        if include_original is None
        else include_original
    )
    potholes = query_filtered_potholes(db, **filters)
    pothole_map = {p.id: p for p in potholes}
    _, images = _gather_evidence_by_pothole(db, list(pothole_map.keys()))
    if not allow_original:
        images = [img for img in images if img.variant != "original"]

    manifest_buf = io.StringIO()
    writer = csv.writer(manifest_buf)
    writer.writerow(
        [
            "pothole_id",
            "pothole_code",
            "latitude",
            "longitude",
            "event_id",
            "evidence_id",
            "variant",
            "file_in_zip",
            "sha256_checksum",
            "uploaded_at",
        ]
    )

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for img in images:
            p = pothole_map.get(img.pothole_id or "")
            zip_member = f"images/{img.storage_path}"
            disk_path = resolve_safe_storage_path(img.storage_path, cfg)
            if disk_path.is_file():
                zf.write(disk_path, arcname=zip_member)
                stored_ref = zip_member
            else:
                stored_ref = f"MISSING:{zip_member}"

            writer.writerow(
                [
                    p.id if p else "",
                    p.pothole_code if p else "",
                    p.latitude if (p and p.latitude is not None) else "",
                    p.longitude if (p and p.longitude is not None) else "",
                    img.event_id,
                    img.id,
                    img.variant,
                    stored_ref,
                    img.sha256_checksum,
                    _iso(img.uploaded_at),
                ]
            )
        zf.writestr("manifest.csv", manifest_buf.getvalue().encode("utf-8"))

    return zip_buf.getvalue()

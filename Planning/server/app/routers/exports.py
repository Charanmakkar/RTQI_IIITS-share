"""Filtered export routes: CSV, XLSX, PDF, and evidence images ZIP."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import User
from ..security import get_current_user, rate_limit_api
from ..services.exports import (
    generate_csv_export,
    generate_images_zip_export,
    generate_pdf_export,
    generate_xlsx_export,
)

router = APIRouter(prefix="/exports", tags=["exports"])


@router.get("/csv", dependencies=[Depends(rate_limit_api)])
def export_csv(
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    area_zone: Optional[str] = Query(default=None),
    device_id: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    verification_status: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    content = generate_csv_export(
        db,
        date_from=date_from,
        date_to=date_to,
        area_zone=area_zone,
        device_id=device_id,
        status=status,
        verification_status=verification_status,
        severity=severity,
    )
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="rtqi_potholes.csv"'},
    )


@router.get("/xlsx", dependencies=[Depends(rate_limit_api)])
def export_xlsx(
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    area_zone: Optional[str] = Query(default=None),
    device_id: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    verification_status: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    content = generate_xlsx_export(
        db,
        date_from=date_from,
        date_to=date_to,
        area_zone=area_zone,
        device_id=device_id,
        status=status,
        verification_status=verification_status,
        severity=severity,
    )
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="rtqi_potholes.xlsx"'},
    )


@router.get("/pdf", dependencies=[Depends(rate_limit_api)])
def export_pdf(
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    area_zone: Optional[str] = Query(default=None),
    device_id: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    verification_status: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    content = generate_pdf_export(
        db,
        date_from=date_from,
        date_to=date_to,
        area_zone=area_zone,
        device_id=device_id,
        status=status,
        verification_status=verification_status,
        severity=severity,
    )
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="rtqi_potholes_report.pdf"'},
    )


@router.get("/images", dependencies=[Depends(rate_limit_api)])
def export_images_zip(
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    area_zone: Optional[str] = Query(default=None),
    device_id: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    verification_status: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    cfg = get_settings()
    include_original = cfg.ALLOW_VIEWER_ORIGINAL_EVIDENCE or (
        current_user.role in ("reviewer", "admin")
    )
    content = generate_images_zip_export(
        db,
        settings=cfg,
        include_original=include_original,
        date_from=date_from,
        date_to=date_to,
        area_zone=area_zone,
        device_id=device_id,
        status=status,
        verification_status=verification_status,
        severity=severity,
    )
    return Response(
        content=content,
        media_type="application/zip",
        headers={"Content-Disposition": 'attachment; filename="rtqi_evidence_images.zip"'},
    )

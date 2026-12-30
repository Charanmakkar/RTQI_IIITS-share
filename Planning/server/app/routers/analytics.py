"""Analytics summary and geo-distribution routes."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from ..schemas import AnalyticsSummaryResponse, GeoDistributionResponse
from ..security import get_current_user, rate_limit_api
from ..services.analytics import compute_analytics_summary, compute_geo_distribution

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get(
    "/summary",
    response_model=AnalyticsSummaryResponse,
    dependencies=[Depends(rate_limit_api)],
)
def analytics_summary(
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    area_zone: Optional[str] = Query(default=None),
    device_id: Optional[str] = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AnalyticsSummaryResponse:
    data = compute_analytics_summary(
        db,
        date_from=date_from,
        date_to=date_to,
        area_zone=area_zone,
        device_id=device_id,
    )
    return AnalyticsSummaryResponse(**data)


@router.get(
    "/geo-distribution",
    response_model=GeoDistributionResponse,
    dependencies=[Depends(rate_limit_api)],
)
def analytics_geo_distribution(
    date_from: Optional[datetime] = Query(default=None),
    date_to: Optional[datetime] = Query(default=None),
    area_zone: Optional[str] = Query(default=None),
    device_id: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    verification_status: Optional[str] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    _user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> GeoDistributionResponse:
    data = compute_geo_distribution(
        db,
        date_from=date_from,
        date_to=date_to,
        area_zone=area_zone,
        device_id=device_id,
        status=status,
        verification_status=verification_status,
        severity=severity,
    )
    return GeoDistributionResponse(**data)

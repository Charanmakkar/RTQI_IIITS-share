"""Analytics KPIs, time-series trends, device performance, and geo-distribution."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from ..config import Settings, get_settings
from ..models import (
    DetectionEvent,
    DetectionImage,
    Device,
    DeviceHealthLog,
    PotholeEntity,
)
from .association import ensure_utc


def is_device_offline(
    last_heartbeat_at: Optional[datetime],
    now: datetime,
    threshold_sec: int,
) -> bool:
    if last_heartbeat_at is None:
        return True
    hb = ensure_utc(last_heartbeat_at)
    return (now - hb).total_seconds() > threshold_sec


def _effective_severity(p: PotholeEntity) -> str:
    if p.verified_physical_severity and p.verified_physical_severity != "unknown":
        return p.verified_physical_severity
    return p.estimated_visual_severity or "unknown"


def compute_analytics_summary(
    db: Session,
    *,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    area_zone: Optional[str] = None,
    device_id: Optional[str] = None,
    settings: Optional[Settings] = None,
) -> dict:
    cfg = settings or get_settings()
    now = datetime.now(timezone.utc)
    threshold_sec = cfg.HEARTBEAT_OFFLINE_THRESHOLD_SEC

    # Base non-merged pothole query
    pothole_q = db.query(PotholeEntity).filter(PotholeEntity.merged_into_id.is_(None))
    if date_from is not None:
        pothole_q = pothole_q.filter(
            PotholeEntity.last_observed_at >= ensure_utc(date_from)
        )
    if date_to is not None:
        pothole_q = pothole_q.filter(
            PotholeEntity.first_observed_at <= ensure_utc(date_to)
        )
    if area_zone:
        pothole_q = pothole_q.filter(PotholeEntity.area_zone == area_zone)
    if device_id:
        pothole_q = pothole_q.filter(PotholeEntity.primary_device_id == device_id)

    potholes = pothole_q.all()
    pothole_ids = {p.id for p in potholes}

    event_q = db.query(DetectionEvent)
    if date_from is not None:
        event_q = event_q.filter(DetectionEvent.captured_at >= ensure_utc(date_from))
    if date_to is not None:
        event_q = event_q.filter(DetectionEvent.captured_at <= ensure_utc(date_to))
    if device_id:
        event_q = event_q.filter(DetectionEvent.device_id == device_id)
    if area_zone:
        if pothole_ids:
            event_q = event_q.filter(DetectionEvent.pothole_id.in_(pothole_ids))
        else:
            event_q = event_q.filter(DetectionEvent.id == "__none__")

    events = event_q.all()

    total_unique_potholes = len(potholes)
    total_detection_events = len(events)
    verified_potholes = sum(1 for p in potholes if p.verification_status == "verified")
    unverified_potholes = sum(
        1 for p in potholes if p.verification_status == "unverified"
    )
    rejected_potholes = sum(1 for p in potholes if p.verification_status == "rejected")
    disputed_potholes = sum(1 for p in potholes if p.verification_status == "disputed")
    resolved_potholes = sum(1 for p in potholes if p.status == "resolved")
    new_potholes = sum(1 for p in potholes if p.status == "new")

    recent_cutoff = ensure_utc(date_from) if date_from is not None else (now - timedelta(hours=24))
    new_detections = sum(
        1 for ev in events if ensure_utc(ev.captured_at) >= recent_cutoff
    )

    devices = db.query(Device).all()
    active_devices = 0
    offline_devices = 0
    latest_health_by_device: Dict[str, DeviceHealthLog] = {}
    for dev in devices:
        if is_device_offline(dev.last_heartbeat_at, now, threshold_sec):
            offline_devices += 1
        else:
            active_devices += 1
        latest_row = (
            db.query(DeviceHealthLog)
            .filter(DeviceHealthLog.device_id == dev.device_id)
            .order_by(DeviceHealthLog.recorded_at.desc())
            .first()
        )
        if latest_row is not None:
            latest_health_by_device[dev.device_id] = latest_row

    # pending_uploads: sum across all devices of each device's latest upload_queue_size
    pending_uploads = sum(
        max(0, int(h.upload_queue_size)) for h in latest_health_by_device.values()
    )

    if area_zone or device_id or date_from or date_to:
        ev_ids = {ev.id for ev in events}
        if ev_ids:
            evidence_count = (
                db.query(func.count(DetectionImage.id))
                .filter(DetectionImage.event_id.in_(ev_ids))
                .scalar()
                or 0
            )
        else:
            evidence_count = 0
    else:
        evidence_count = db.query(func.count(DetectionImage.id)).scalar() or 0

    # Daily & Monthly series
    daily_events: Dict[str, int] = defaultdict(int)
    daily_potholes: Dict[str, set] = defaultdict(set)
    monthly_events: Dict[str, int] = defaultdict(int)
    monthly_potholes: Dict[str, set] = defaultdict(set)

    for ev in events:
        dt = ensure_utc(ev.captured_at)
        d_key = dt.strftime("%Y-%m-%d")
        m_key = dt.strftime("%Y-%m")
        daily_events[d_key] += 1
        monthly_events[m_key] += 1
        if ev.pothole_id:
            daily_potholes[d_key].add(ev.pothole_id)
            monthly_potholes[m_key].add(ev.pothole_id)

    daily_counts = [
        {"date": d, "events": daily_events[d], "potholes": len(daily_potholes[d])}
        for d in sorted(daily_events.keys())
    ]
    monthly_trends = [
        {"month": m, "events": monthly_events[m], "potholes": len(monthly_potholes[m])}
        for m in sorted(monthly_events.keys())
    ]

    # Device performance
    events_by_dev: Dict[str, List[DetectionEvent]] = defaultdict(list)
    for ev in events:
        events_by_dev[ev.device_id].append(ev)

    device_performance = []
    for dev in sorted(devices, key=lambda d: d.device_id):
        dev_events = events_by_dev.get(dev.device_id, [])
        avg_conf = (
            round(sum(e.confidence for e in dev_events) / len(dev_events), 4)
            if dev_events
            else None
        )
        hl = latest_health_by_device.get(dev.device_id)
        device_performance.append(
            {
                "device_id": dev.device_id,
                "name": dev.name,
                "status": dev.status,
                "is_offline": is_device_offline(
                    dev.last_heartbeat_at, now, threshold_sec
                ),
                "event_count": len(dev_events),
                "avg_confidence": avg_conf,
                "last_heartbeat_at": dev.last_heartbeat_at,
                "upload_queue_size": hl.upload_queue_size if hl else 0,
            }
        )

    # Confidence histogram (5 bins)
    bins = [
        ("0.0-0.2", 0.0, 0.2),
        ("0.2-0.4", 0.2, 0.4),
        ("0.4-0.6", 0.4, 0.6),
        ("0.6-0.8", 0.6, 0.8),
        ("0.8-1.0", 0.8, 1.01),
    ]
    confidence_histogram = []
    for label, lo, hi in bins:
        cnt = sum(1 for ev in events if lo <= ev.confidence < hi)
        confidence_histogram.append({"bucket": label, "count": cnt})

    # Repeat observations (top 20 with observation_count > 1)
    repeat_list = sorted(
        [p for p in potholes if p.observation_count > 1],
        key=lambda p: p.observation_count,
        reverse=True,
    )[:20]
    repeat_observations = [
        {
            "pothole_id": p.id,
            "pothole_code": p.pothole_code,
            "observation_count": p.observation_count,
            "status": p.status,
            "area_zone": p.area_zone,
        }
        for p in repeat_list
    ]

    # Area-wise stats
    area_groups: Dict[str, List[PotholeEntity]] = defaultdict(list)
    for p in potholes:
        area_groups[p.area_zone or "Unassigned"].append(p)
    area_stats = []
    for zone_name in sorted(area_groups.keys()):
        group = area_groups[zone_name]
        area_stats.append(
            {
                "area_zone": zone_name,
                "total_potholes": len(group),
                "verified": sum(1 for p in group if p.verification_status == "verified"),
                "resolved": sum(1 for p in group if p.status == "resolved"),
                "high_critical": sum(
                    1 for p in group if _effective_severity(p) in ("high", "critical")
                ),
            }
        )

    return {
        "total_unique_potholes": total_unique_potholes,
        "total_detection_events": total_detection_events,
        "verified_potholes": verified_potholes,
        "unverified_potholes": unverified_potholes,
        "resolved_potholes": resolved_potholes,
        "new_detections": new_detections,
        "new_potholes": new_potholes,
        "active_devices": active_devices,
        "offline_devices": offline_devices,
        "pending_uploads": pending_uploads,
        "evidence_count": int(evidence_count),
        "daily_counts": daily_counts,
        "monthly_trends": monthly_trends,
        "device_performance": device_performance,
        "confidence_histogram": confidence_histogram,
        "repeat_observations": repeat_observations,
        "verified_vs_unverified": {
            "verified": verified_potholes,
            "unverified": unverified_potholes,
            "rejected": rejected_potholes,
            "disputed": disputed_potholes,
        },
        "resolved_vs_unresolved": {
            "resolved": resolved_potholes,
            "unresolved": max(0, total_unique_potholes - resolved_potholes),
        },
        "area_stats": area_stats,
    }


def compute_geo_distribution(
    db: Session,
    *,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    area_zone: Optional[str] = None,
    device_id: Optional[str] = None,
    status: Optional[str] = None,
    verification_status: Optional[str] = None,
    severity: Optional[str] = None,
) -> dict:
    q = db.query(PotholeEntity).filter(
        PotholeEntity.merged_into_id.is_(None),
        PotholeEntity.latitude.is_not(None),
        PotholeEntity.longitude.is_not(None),
    )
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

    potholes = q.all()
    sev_weight = {"unknown": 0.4, "low": 0.5, "medium": 0.7, "high": 0.9, "critical": 1.0}

    points = []
    area_buckets: Dict[str, List[PotholeEntity]] = defaultdict(list)

    for p in potholes:
        eff_sev = _effective_severity(p)
        if severity and eff_sev != severity:
            continue
        assert p.latitude is not None and p.longitude is not None
        weight = min(
            1.0,
            sev_weight.get(eff_sev, 0.5) * (1.0 + 0.1 * max(0, p.observation_count - 1)),
        )
        points.append(
            {
                "pothole_id": p.id,
                "pothole_code": p.pothole_code,
                "latitude": p.latitude,
                "longitude": p.longitude,
                "weight": round(weight, 3),
                "status": p.status,
                "verification_status": p.verification_status,
                "severity": eff_sev,
                "observation_count": p.observation_count,
            }
        )
        area_buckets[p.area_zone or "Unassigned"].append(p)

    areas = []
    for zone_name in sorted(area_buckets.keys()):
        grp = area_buckets[zone_name]
        lats = [g.latitude for g in grp if g.latitude is not None]
        lons = [g.longitude for g in grp if g.longitude is not None]
        areas.append(
            {
                "area_zone": zone_name,
                "count": len(grp),
                "center_lat": round(sum(lats) / len(lats), 6) if lats else None,
                "center_lon": round(sum(lons) / len(lons), 6) if lons else None,
            }
        )

    return {"points": points, "areas": areas}

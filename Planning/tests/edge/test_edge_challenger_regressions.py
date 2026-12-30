"""Regression tests authored from empirical Challenger boundary probes."""

import pytest

from rtqi_edge.gps_manager import GPSFix, NMEAParser
from rtqi_edge.time_sync import TimeSyncManager
from tools.prepare_dataset import sequence_grouped_split


def _nmea(body: str) -> str:
    csum = 0
    for ch in body:
        csum ^= ord(ch)
    return f"${body}*{csum:02X}"


def test_prepare_dataset_sequence_grouped_split_preserves_nonempty_test_split():
    """5 equal-sized sequences with 0.7/0.2/0.1 split must not starve test split."""
    records = []
    for seq in ("roadA", "roadB", "roadC", "roadD", "roadE"):
        for idx in range(4):
            records.append(
                {
                    "image_path": f"{seq}_frame_{idx:06d}.jpg",
                    "sequence_id": seq,
                }
            )
    splits = sequence_grouped_split(records, train_ratio=0.7, val_ratio=0.2, test_ratio=0.1, seed=42)
    train_seqs = {r["sequence_id"] for r in splits["train"]}
    val_seqs = {r["sequence_id"] for r in splits["val"]}
    test_seqs = {r["sequence_id"] for r in splits["test"]}

    assert train_seqs and val_seqs and test_seqs, (
        f"Expected non-empty train/val/test splits for 5 sequences, got "
        f"train={len(train_seqs)} val={len(val_seqs)} test={len(test_seqs)}"
    )
    assert train_seqs.isdisjoint(val_seqs)
    assert train_seqs.isdisjoint(test_seqs)
    assert val_seqs.isdisjoint(test_seqs)


def test_gps_fix_preserves_explicit_zero_monotonic_ns():
    """Explicit observed_monotonic_ns=0 must not be overwritten via truthy `or monotonic_ns()`."""
    fix = GPSFix(
        observed_at_utc="2026-12-19T00:00:00.000000Z",
        observed_monotonic_ns=0,
        latitude=13.5558,
        longitude=80.0267,
        fix_status="3d_fix",
    )
    assert fix.observed_monotonic_ns == 0

    tsm = TimeSyncManager(exact_sync_tolerance_sec=0.25, max_sync_age_sec=5.0)
    assigned = tsm.assign_location(100_000_000, [fix])
    assert assigned.location_assignment_method == "exact_sync"
    assert assigned.latitude == pytest.approx(13.5558)


def test_nmea_parser_rejects_corrupt_nonempty_utc_time():
    """GGA sentence with valid checksum but invalid UTC hour/minute (e.g. 250000.00) must be rejected."""
    parser = NMEAParser()
    corrupt_gga = _nmea("GPGGA,250000.00,1333.3480,N,08001.6020,E,1,10,0.9,15.0,M,0.0,M,,")
    assert parser.parse_sentence(corrupt_gga) is None

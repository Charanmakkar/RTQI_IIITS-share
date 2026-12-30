"""Device Health Monitor: collects Jetson/host CPU, GPU, RAM, thermal, disk, and pipeline metrics."""

import glob
import logging
import os
import shutil
from typing import Any, Dict, Optional, Tuple

from rtqi_edge import utc_now_iso

logger = logging.getLogger("rtqi_edge.health_monitor")


class DeviceHealthMonitor(object):
    """Gathers system telemetry and builds canonical SPEC.md Section 2.6.1 heartbeat payloads."""

    def __init__(
        self,
        device_id,
        software_version="1.0.0",
        model_version="yolov8n-pothole-v1.0.0",
        storage_path=".",
    ):
        # type: (str, str, str, str) -> None
        self.device_id = device_id
        self.software_version = software_version
        self.model_version = model_version
        self.storage_path = storage_path
        self._prev_proc_stat = None  # type: Optional[Tuple[int, int]]

    def _read_cpu_usage_pct(self):
        # type: () -> Optional[float]
        if os.path.exists("/proc/stat"):
            try:
                with open("/proc/stat", "r", encoding="utf-8") as f:
                    first = f.readline().strip().split()
                if len(first) >= 5 and first[0] == "cpu":
                    vals = [int(x) for x in first[1:8]]
                    idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
                    total = sum(vals)
                    if self._prev_proc_stat is not None:
                        prev_idle, prev_total = self._prev_proc_stat
                        d_total = total - prev_total
                        d_idle = idle - prev_idle
                        self._prev_proc_stat = (idle, total)
                        if d_total > 0:
                            return round((1.0 - float(d_idle) / float(d_total)) * 100.0, 2)
                    self._prev_proc_stat = (idle, total)
            except Exception:
                pass
        try:
            import psutil  # type: ignore

            return round(float(psutil.cpu_percent(interval=None)), 2)
        except Exception:
            return None

    @staticmethod
    def _read_ram_usage_pct():
        # type: () -> Optional[float]
        if os.path.exists("/proc/meminfo"):
            try:
                mem = {}
                with open("/proc/meminfo", "r", encoding="utf-8") as f:
                    for line in f:
                        parts = line.split(":")
                        if len(parts) == 2:
                            key = parts[0].strip()
                            val = int(parts[1].strip().split()[0])
                            mem[key] = val
                total = mem.get("MemTotal", 0)
                avail = mem.get("MemAvailable", mem.get("MemFree", 0))
                if total > 0:
                    return round(((total - avail) / float(total)) * 100.0, 2)
            except Exception:
                pass
        try:
            import psutil  # type: ignore

            return round(float(psutil.virtual_memory().percent), 2)
        except Exception:
            return None

    @staticmethod
    def _read_gpu_usage_pct():
        # type: () -> Optional[float]
        for path in ("/sys/devices/gpu.0/load", "/sys/devices/platform/gpu.0/load"):
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        raw = int(f.read().strip())
                    # Tegra GPU load is scaled 0..1000
                    return round(min(100.0, max(0.0, raw / 10.0)), 2)
                except Exception:
                    pass
        return None

    @staticmethod
    def _read_temperature_c():
        # type: () -> Optional[float]
        temps = []
        for path in sorted(glob.glob("/sys/devices/virtual/thermal/thermal_zone*/temp")):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    val = float(f.read().strip())
                if val > 200.0:
                    val = val / 1000.0
                if -20.0 <= val <= 150.0:
                    temps.append(val)
            except Exception:
                pass
        if temps:
            return round(max(temps), 2)
        return None

    def _read_storage_mb(self):
        # type: () -> Tuple[Optional[float], Optional[float]]
        target = self.storage_path if os.path.exists(self.storage_path) else "."
        try:
            usage = shutil.disk_usage(target)
            free_mb = round(usage.free / (1024.0 * 1024.0), 2)
            total_mb = round(usage.total / (1024.0 * 1024.0), 2)
            return free_mb, total_mb
        except OSError:
            return None, None

    def build_heartbeat_payload(
        self,
        camera_status="online",
        gps_status="unavailable",
        gps_fix_status=None,
        gps_satellites=None,
        gps_hdop=None,
        inference_fps=None,
        inference_latency_ms=None,
        detection_count_total=0,
        upload_queue_size=0,
        last_sync_at_utc=None,
    ):
        # type: (str, str, Optional[str], Optional[int], Optional[float], Optional[float], Optional[float], int, int, Optional[str]) -> Dict[str, Any]
        """Build exact POST /api/v1/devices/heartbeat JSON payload (SPEC Section 2.6.1)."""
        free_mb, total_mb = self._read_storage_mb()
        return {
            "device_id": self.device_id,
            "recorded_at_utc": utc_now_iso(),
            "cpu_usage_pct": self._read_cpu_usage_pct(),
            "gpu_usage_pct": self._read_gpu_usage_pct(),
            "ram_usage_pct": self._read_ram_usage_pct(),
            "temperature_c": self._read_temperature_c(),
            "storage_free_mb": free_mb,
            "storage_total_mb": total_mb,
            "camera_status": camera_status,
            "gps_status": gps_status,
            "gps_fix_status": gps_fix_status,
            "gps_satellites": gps_satellites,
            "gps_hdop": gps_hdop,
            "inference_fps": inference_fps,
            "inference_latency_ms": inference_latency_ms,
            "detection_count_total": int(detection_count_total),
            "upload_queue_size": int(upload_queue_size),
            "software_version": self.software_version,
            "model_version": self.model_version,
            "last_sync_at_utc": last_sync_at_utc,
        }

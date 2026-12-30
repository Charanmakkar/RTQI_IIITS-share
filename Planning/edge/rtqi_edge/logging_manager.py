"""Structured rotating file and console logging for RTQI Edge."""

import json
import logging
import logging.handlers
import os
import sys
from typing import Any, Dict, Optional

from rtqi_edge import utc_now_iso


class JsonLogFormatter(logging.Formatter):
    """Formats log records as single-line JSON with UTC timestamps."""

    def format(self, record):
        # type: (logging.LogRecord) -> str
        payload = {
            "timestamp_utc": utc_now_iso(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }  # type: Dict[str, Any]
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        extra_fields = getattr(record, "extra_fields", None)
        if isinstance(extra_fields, dict):
            for key, value in extra_fields.items():
                if key not in payload:
                    payload[key] = value
        return json.dumps(payload, default=str)


class PlainUtcFormatter(logging.Formatter):
    """Human-readable console/file formatter with UTC timestamp."""

    def format(self, record):
        # type: (logging.LogRecord) -> str
        ts = utc_now_iso()
        base = "{} [{}] {}: {}".format(ts, record.levelname, record.name, record.getMessage())
        if record.exc_info:
            base = "{}\n{}".format(base, self.formatException(record.exc_info))
        return base


class LoggingManager(object):
    """Configures root/package loggers with rotating file and console handlers."""

    def __init__(
        self,
        log_dir="./logs",
        log_file="rtqi_edge.log",
        level="INFO",
        max_bytes=10485760,
        backup_count=5,
        json_format=True,
        enable_console=True,
    ):
        # type: (str, str, str, int, int, bool, bool) -> None
        self.log_dir = log_dir
        self.log_file = log_file
        self.level_name = str(level).upper()
        self.max_bytes = int(max_bytes)
        self.backup_count = int(backup_count)
        self.json_format = bool(json_format)
        self.enable_console = bool(enable_console)
        self._configured = False
        self._logger_name = "rtqi_edge"
        self._handlers = []  # type: list

    def configure(self, logger_name="rtqi_edge"):
        # type: (str) -> logging.Logger
        """Initialize handlers on the target logger without duplicating handlers."""
        self.close()
        self._logger_name = logger_name
        logger = logging.getLogger(logger_name)
        numeric_level = getattr(logging, self.level_name, logging.INFO)
        logger.setLevel(numeric_level)
        logger.propagate = False

        formatter = JsonLogFormatter() if self.json_format else PlainUtcFormatter()

        if self.log_dir and self.log_file:
            os.makedirs(self.log_dir, exist_ok=True)
            file_path = os.path.join(self.log_dir, self.log_file)
            file_handler = logging.handlers.RotatingFileHandler(
                file_path,
                maxBytes=max(1024, self.max_bytes),
                backupCount=max(1, self.backup_count),
                encoding="utf-8",
            )
            file_handler.setLevel(numeric_level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
            self._handlers.append(file_handler)

        if self.enable_console:
            stream_handler = logging.StreamHandler(sys.stdout)
            stream_handler.setLevel(numeric_level)
            stream_handler.setFormatter(PlainUtcFormatter())
            logger.addHandler(stream_handler)
            self._handlers.append(stream_handler)

        self._configured = True
        return logger

    def get_logger(self, name="rtqi_edge"):
        # type: (str) -> logging.Logger
        if not self._configured:
            self.configure("rtqi_edge")
        return logging.getLogger(name)

    def close(self):
        # type: () -> None
        logger = logging.getLogger(self._logger_name)
        for handler in list(self._handlers):
            try:
                logger.removeHandler(handler)
            except Exception:
                pass
            try:
                handler.close()
            except Exception:
                pass
        self._handlers = []
        self._configured = False

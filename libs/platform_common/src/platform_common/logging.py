"""Structured logging utilities compatible with Google Cloud Logging.

In GCP (Cloud Run, Vertex AI, GKE), writing single-line JSON to stdout with a
`severity` field allows Cloud Logging to automatically parse log levels,
structured labels, and trace context without extra sidecar agents.
"""

from __future__ import annotations

import json
import os
import sys
from typing import Any

from loguru import logger

# Map Loguru level names to Google Cloud Logging LogSeverity values.
_GCP_SEVERITY_MAP: dict[str, str] = {
    "TRACE": "DEBUG",
    "DEBUG": "DEBUG",
    "INFO": "INFO",
    "SUCCESS": "INFO",
    "WARNING": "WARNING",
    "ERROR": "ERROR",
    "CRITICAL": "CRITICAL",
}


def format_cloud_logging_record(
    record: dict[str, Any],
    service_name: str,
) -> str:
    """Serialize a Loguru record into a Cloud Logging JSON line."""
    level_name = record["level"].name
    payload: dict[str, Any] = {
        "severity": _GCP_SEVERITY_MAP.get(level_name, "DEFAULT"),
        "message": record["message"],
        "timestamp": record["time"].isoformat(),
        "service": service_name,
        "logger": record["name"],
        "function": record["function"],
        "line": record["line"],
    }

    extra = record.get("extra") or {}
    if extra:
        payload["extra"] = extra

    if record.get("exception") is not None:
        exc = record["exception"]
        payload["exception"] = {
            "type": exc.type.__name__ if exc.type else None,
            "value": str(exc.value) if exc.value else None,
        }

    return json.dumps(payload, default=str) + "\n"


def configure_logging(
    service_name: str = "shipping-ai-gcp",
    log_level: str | None = None,
    json_logs: bool | None = None,
) -> None:
    """Configure Loguru for local development or Google Cloud Logging.

    Args:
        service_name: Logical service identifier emitted in JSON log entries.
        log_level: Minimum log level (defaults to LOG_LEVEL env var or INFO).
        json_logs: Emit Cloud Logging JSON lines when True. Defaults to True
            when LOG_FORMAT=json or K_SERVICE (Cloud Run) is set.
    """
    resolved_level = (log_level or os.getenv("LOG_LEVEL", "INFO")).upper()
    if json_logs is None:
        json_logs = os.getenv("LOG_FORMAT", "").lower() == "json" or bool(
            os.getenv("K_SERVICE")
        )

    logger.remove()
    if json_logs:
        logger.add(
            lambda message: sys.stdout.write(
                format_cloud_logging_record(message.record, service_name=service_name)
            ),
            level=resolved_level,
            backtrace=False,
            diagnose=False,
        )
    else:
        logger.add(
            sys.stderr,
            level=resolved_level,
            format=(
                "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
                "<level>{level: <8}</level> | "
                f"<cyan>{service_name}</cyan> | "
                "<cyan>{name}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>"
            ),
        )

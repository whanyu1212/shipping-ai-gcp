"""Tests for Cloud Logging structured log formatting and configuration."""

from __future__ import annotations

import datetime
import json
from types import SimpleNamespace

from loguru import logger

from platform_common.logging import configure_logging, format_cloud_logging_record


def _make_record(
    level_name: str = "INFO",
    message: str = "hello",
    extra: dict | None = None,
    exception: object | None = None,
) -> dict:
    return {
        "level": SimpleNamespace(name=level_name),
        "message": message,
        "time": datetime.datetime(2026, 12, 24, 12, 0, 0, tzinfo=datetime.timezone.utc),
        "name": "test.module",
        "function": "test_fn",
        "line": 42,
        "extra": extra or {},
        "exception": exception,
    }


def test_format_cloud_logging_record_maps_severity_and_metadata():
    raw = format_cloud_logging_record(
        _make_record(
            level_name="SUCCESS", message="model promoted", extra={"rmse": 210.5}
        ),
        service_name="rental-api",
    )
    payload = json.loads(raw)

    assert payload["severity"] == "INFO"
    assert payload["message"] == "model promoted"
    assert payload["service"] == "rental-api"
    assert payload["extra"] == {"rmse": 210.5}
    assert payload["line"] == 42
    assert raw.endswith("\n")


def test_format_cloud_logging_record_includes_exception_info():
    exc = SimpleNamespace(type=ValueError, value=ValueError("bad input"))
    raw = format_cloud_logging_record(
        _make_record(level_name="ERROR", message="boom", exception=exc),
        service_name="rental-api",
    )
    payload = json.loads(raw)

    assert payload["severity"] == "ERROR"
    assert payload["exception"] == {"type": "ValueError", "value": "bad input"}


def test_configure_logging_json_mode_writes_json_to_stdout(capsys):
    configure_logging(service_name="unit-test-svc", log_level="INFO", json_logs=True)
    logger.bind(request_id="req-123").info("serving request")

    captured = capsys.readouterr()
    payload = json.loads(captured.out.strip())
    assert payload["severity"] == "INFO"
    assert payload["service"] == "unit-test-svc"
    assert payload["message"] == "serving request"
    assert payload["extra"] == {"request_id": "req-123"}


def test_configure_logging_detects_cloud_run_env(monkeypatch, capsys):
    monkeypatch.setenv("K_SERVICE", "rental-prediction-api")
    monkeypatch.delenv("LOG_FORMAT", raising=False)

    configure_logging(service_name="rental-prediction-api", log_level="WARNING")
    logger.info("filtered out")
    logger.warning("slow prediction")

    captured = capsys.readouterr()
    lines = [line for line in captured.out.splitlines() if line.strip()]
    assert len(lines) == 1
    payload = json.loads(lines[0])
    assert payload["severity"] == "WARNING"
    assert payload["message"] == "slow prediction"

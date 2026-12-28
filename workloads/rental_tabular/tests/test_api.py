"""API integration tests for rental_prediction FastAPI service."""

from __future__ import annotations

import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from rental_prediction.api import main as api_main
from rental_prediction.api.predictor import PredictionService
from rental_prediction.config.settings import ServingSettings
from rental_prediction.utils.model_registry import GCSModelRegistry


class _DummyRegressor:
    """Deterministic stub model for fast API contract tests."""

    def __init__(self, bias: float = 500.0):
        self.bias = bias

    def predict(self, X):
        arr = np.asarray(X, dtype=float)
        return self.bias + arr[:, 0] * 10.0


@pytest.fixture()
def loaded_api_client(tmp_path, monkeypatch):
    registry_dir = tmp_path / "models"
    baseline_file = tmp_path / "production_baseline.json"

    service = PredictionService(
        model_registry_path=str(registry_dir),
        use_production_baseline=True,
        baseline_path=str(baseline_file),
    )
    service.registry.save_model(
        _DummyRegressor(),
        model_name="xgboost",
        version="20261224_000001",
    )
    baseline_file.write_text(
        json.dumps(
            {
                "name": "xgboost",
                "model_class": "XGBoostModel",
                "test_rmse": 215.4,
                "test_r2": 0.84,
                "trained_at": "2026-12-24T00:00:01",
            }
        )
    )

    monkeypatch.setattr(api_main, "prediction_service", service)
    monkeypatch.setattr(
        api_main, "serving_settings", ServingSettings(enable_reload_endpoint=False)
    )
    with TestClient(api_main.app) as client:
        yield client


def test_root_and_health_when_loaded(loaded_api_client):
    root_resp = loaded_api_client.get("/")
    assert root_resp.status_code == 200
    assert root_resp.json()["status"] == "running"

    health_resp = loaded_api_client.get("/health")
    assert health_resp.status_code == 200
    body = health_resp.json()
    assert body["status"] == "healthy"
    assert body["model_loaded"] is True
    assert body["model_info"]["model_name"] == "xgboost"

    live_resp = loaded_api_client.get("/health/live")
    assert live_resp.status_code == 200
    assert live_resp.json()["status"] == "alive"

    ready_resp = loaded_api_client.get("/health/ready")
    assert ready_resp.status_code == 200
    assert ready_resp.json()["model_loaded"] is True


def test_model_info_and_reload_gate(loaded_api_client, monkeypatch):
    info_resp = loaded_api_client.get("/model/info")
    assert info_resp.status_code == 200
    assert info_resp.json()["test_rmse"] == pytest.approx(215.4)

    # Disabled by default for public Cloud Run safety
    blocked_resp = loaded_api_client.post("/model/reload")
    assert blocked_resp.status_code == 403

    monkeypatch.setattr(
        api_main, "serving_settings", ServingSettings(enable_reload_endpoint=True)
    )
    reload_resp = loaded_api_client.post("/model/reload")
    assert reload_resp.status_code == 200
    assert reload_resp.json()["status"] == "success"


def test_predict_single_and_batch(loaded_api_client):
    apartment = {
        "area": 85.5,
        "rooms": 3,
        "construction_year": 2010,
        "balcony": "yes",
        "parking": "yes",
        "furnished": "no",
        "garage": "no",
        "storage": "yes",
        "garden": "Present (50 m2)",
    }
    single_resp = loaded_api_client.post("/predict", json={"features": apartment})
    assert single_resp.status_code == 200
    assert single_resp.json()["predicted_rent"] == pytest.approx(1355.0)
    assert single_resp.json()["model_name"] == "xgboost"

    batch_resp = loaded_api_client.post(
        "/predict/batch",
        json={"apartments": [apartment, {**apartment, "area": 100.0, "balcony": "no"}]},
    )
    assert batch_resp.status_code == 200
    assert batch_resp.json()["count"] == 2
    assert batch_resp.json()["predictions"] == pytest.approx([1355.0, 1500.0])


def test_predict_returns_503_when_model_unloaded(tmp_path, monkeypatch):
    empty_service = PredictionService(
        model_registry_path=str(tmp_path / "empty_models"),
        use_production_baseline=True,
        baseline_path=str(tmp_path / "missing_baseline.json"),
    )
    monkeypatch.setattr(api_main, "prediction_service", empty_service)

    with TestClient(api_main.app) as client:
        live = client.get("/health/live")
        assert live.status_code == 200

        ready = client.get("/health/ready")
        assert ready.status_code == 503

        health = client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "unhealthy"

        pred = client.post(
            "/predict",
            json={
                "features": {
                    "area": 80.0,
                    "rooms": 2,
                    "construction_year": 2005,
                    "balcony": "yes",
                    "parking": "no",
                    "furnished": "no",
                    "garage": "no",
                    "storage": "no",
                    "garden": "Not present",
                }
            },
        )
        assert pred.status_code == 503


def test_prediction_service_loads_from_gcs_registry(monkeypatch, fake_gcs_client):
    gcs_registry = GCSModelRegistry(
        bucket_name="prod-artifacts",
        prefix="rental_tabular",
        client=fake_gcs_client,
    )
    gcs_registry.save_model(
        _DummyRegressor(),
        model_name="xgboost",
        version="20261228_120000",
        metadata={"test_rmse": 199.5, "test_r2": 0.87},
    )
    gcs_registry.save_production_baseline(
        {
            "name": "xgboost",
            "version": "20261228_120000",
            "model_class": "XGBoostModel",
            "test_rmse": 199.5,
            "test_r2": 0.87,
            "trained_at": "2026-12-28T12:00:00",
        }
    )

    service = PredictionService(registry=gcs_registry, use_production_baseline=True)
    monkeypatch.setattr(api_main, "prediction_service", service)

    with TestClient(api_main.app) as client:
        ready = client.get("/health/ready")
        assert ready.status_code == 200
        assert ready.json()["model_info"]["version"] == "20261228_120000"

        pred = client.post(
            "/predict",
            json={
                "features": {
                    "area": 90.0,
                    "rooms": 3,
                    "construction_year": 2015,
                    "balcony": "yes",
                    "parking": "yes",
                    "furnished": "no",
                    "garage": "no",
                    "storage": "yes",
                    "garden": "Not present",
                }
            },
        )
        assert pred.status_code == 200
        assert pred.json()["predicted_rent"] == pytest.approx(1400.0)
        assert pred.json()["model_version"] == "20261228_120000"


def test_failed_reload_preserves_previous_model_and_metadata(fake_gcs_client):
    gcs_registry = GCSModelRegistry(
        bucket_name="prod-artifacts",
        prefix="rental_tabular",
        client=fake_gcs_client,
    )
    gcs_registry.save_model(
        _DummyRegressor(bias=500.0),
        model_name="xgboost",
        version="v1",
    )
    gcs_registry.save_production_baseline({"name": "xgboost", "version": "v1"})

    service = PredictionService(registry=gcs_registry, use_production_baseline=True)
    service.load_model()
    assert service.get_model_info()["version"] == "v1"

    # Point baseline at a non-existent v2 artifact; reload must fail atomically
    gcs_registry.save_production_baseline({"name": "xgboost", "version": "v2_missing"})
    with pytest.raises(FileNotFoundError):
        service.load_model()

    # Both model and metadata stay on v1
    assert service.is_ready()
    assert service.get_model_info()["version"] == "v1"


def test_registry_baseline_takes_precedence_over_legacy_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    legacy_dir = tmp_path / "registry"
    legacy_dir.mkdir()
    (legacy_dir / "production_baseline.json").write_text(
        json.dumps({"name": "legacy_model", "version": "old"})
    )

    models_dir = tmp_path / "models"
    service = PredictionService(
        model_registry_path=str(models_dir), use_production_baseline=True
    )
    service.registry.save_model(
        _DummyRegressor(bias=700.0), model_name="xgboost", version="v2"
    )
    service.registry.save_production_baseline(
        {"name": "xgboost", "version": "v2", "test_rmse": 180.0, "test_r2": 0.9}
    )

    service.load_model()
    assert service.get_model_info()["model_name"] == "xgboost"
    assert service.get_model_info()["version"] == "v2"


def test_from_settings_reads_env_and_nested_trainer_metrics(tmp_path, monkeypatch):
    models_dir = tmp_path / "models"
    monkeypatch.setenv("MODEL_REGISTRY_URI", str(models_dir))
    monkeypatch.setenv("MODEL_NAME", "xgboost")
    monkeypatch.setenv("MODEL_VERSION", "v1")

    service = PredictionService.from_settings()
    service.registry.save_model(
        _DummyRegressor(),
        model_name="xgboost",
        version="v1",
        metadata={"metrics": {"test_rmse": 142.3, "test_r2": 0.91}},
    )
    service.load_model()

    info = service.get_model_info()
    assert info["model_name"] == "xgboost"
    assert info["version"] == "v1"
    assert info["test_rmse"] == pytest.approx(142.3)
    assert info["test_r2"] == pytest.approx(0.91)

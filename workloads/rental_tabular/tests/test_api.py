"""API integration tests for rental_prediction FastAPI service."""

from __future__ import annotations

import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from rental_prediction.api import main as api_main
from rental_prediction.api.predictor import PredictionService


class _DummyRegressor:
    """Deterministic stub model for fast API contract tests."""

    def predict(self, X):
        arr = np.asarray(X, dtype=float)
        # Base rent proportional to first column (area) so output is predictable
        return 500.0 + arr[:, 0] * 10.0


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


def test_model_info_and_reload(loaded_api_client):
    info_resp = loaded_api_client.get("/model/info")
    assert info_resp.status_code == 200
    assert info_resp.json()["test_rmse"] == pytest.approx(215.4)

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

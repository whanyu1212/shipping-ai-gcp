"""Tests for tabular models and local/GCS ModelRegistry backends."""

from __future__ import annotations

import numpy as np
import pytest

from rental_prediction.models import LightGBMModel, XGBoostModel
from rental_prediction.utils.model_registry import (
    GCSModelRegistry,
    LocalModelRegistry,
    ModelRegistry,
    ModelRegistryProtocol,
    build_model_registry,
    parse_gcs_uri,
)


@pytest.fixture()
def synthetic_regression_data():
    rng = np.random.default_rng(42)
    X = rng.normal(size=(120, 6))
    weights = np.array([250.0, 120.0, -40.0, 80.0, 30.0, 15.0])
    y = 1000.0 + X @ weights + rng.normal(scale=10.0, size=120)
    return X[:96], y[:96], X[96:], y[96:]


@pytest.mark.parametrize(
    ("model_cls", "params"),
    [
        (XGBoostModel, {"n_estimators": 20, "max_depth": 3, "random_state": 42}),
        (
            LightGBMModel,
            {"n_estimators": 20, "max_depth": 3, "random_state": 42, "verbose": -1},
        ),
    ],
)
def test_models_train_predict_and_evaluate(model_cls, params, synthetic_regression_data):
    X_train, y_train, X_test, y_test = synthetic_regression_data
    model = model_cls(model_params=params)
    model.train(X_train, y_train)

    preds = model.predict(X_test)
    rmse, r2 = model.evaluate(X_test, y_test)

    assert preds.shape == (len(X_test),)
    assert rmse > 0
    assert r2 > 0.5


def test_model_registry_saves_loads_and_lists_versions(
    tmp_path, synthetic_regression_data
):
    X_train, y_train, X_test, _ = synthetic_regression_data
    model = XGBoostModel(
        model_params={"n_estimators": 10, "max_depth": 3, "random_state": 42}
    )
    model.train(X_train, y_train)

    registry = ModelRegistry(registry_path=tmp_path)
    v1 = registry.save_model(
        model,
        model_name="xgboost",
        version="20260101_000001",
        metadata={"test_rmse": 120.5},
    )
    v2 = registry.save_model(
        model,
        model_name="xgboost",
        version="20260102_000001",
        metadata={"test_rmse": 110.2},
    )

    assert registry.list_models() == ["xgboost"]
    assert registry.list_versions("xgboost") == [v1, v2]

    loaded_model = registry.load_model("xgboost")
    loaded_meta = registry.load_metadata("xgboost")
    assert loaded_meta["version"] == v2
    assert loaded_meta["test_rmse"] == 110.2
    np.testing.assert_allclose(loaded_model.predict(X_test), model.predict(X_test))


def test_model_registry_raises_when_missing(tmp_path):
    registry = ModelRegistry(registry_path=tmp_path)
    with pytest.raises(FileNotFoundError):
        registry.load_model("nonexistent")


@pytest.mark.parametrize("model_cls", [XGBoostModel, LightGBMModel])
def test_models_optimize_runs_with_lazy_optuna_import(
    model_cls, synthetic_regression_data
):
    X_train, y_train, X_val, y_val = synthetic_regression_data
    model = model_cls()

    best_params = model.optimize(X_train, y_train, X_val, y_val, n_trials=1)

    assert isinstance(best_params, dict)
    assert "n_estimators" in best_params
    assert best_params == model.best_params
    assert model.predict(X_val).shape == (len(X_val),)


@pytest.mark.parametrize(
    ("uri", "expected"),
    [
        ("gs://my-bucket", ("my-bucket", "")),
        ("gs://my-bucket/", ("my-bucket", "")),
        ("gs://my-bucket/rental_tabular", ("my-bucket", "rental_tabular")),
        ("gs://my-bucket/a/b/", ("my-bucket", "a/b")),
    ],
)
def test_parse_gcs_uri_valid(uri, expected):
    assert parse_gcs_uri(uri) == expected


@pytest.mark.parametrize(
    "bad_uri",
    ["s3://bucket/path", "gs://", "gs:///", "gs:///bucket/prefix"],
)
def test_parse_gcs_uri_rejects_invalid(bad_uri):
    with pytest.raises(ValueError):
        parse_gcs_uri(bad_uri)


def test_build_model_registry_selects_backend(tmp_path, fake_gcs_client):
    gcs_reg = build_model_registry(
        "gs://ml-artifacts/rental_tabular", client=fake_gcs_client
    )
    local_reg = build_model_registry(tmp_path)

    assert isinstance(gcs_reg, GCSModelRegistry)
    assert isinstance(gcs_reg, ModelRegistryProtocol)
    assert isinstance(local_reg, LocalModelRegistry)
    assert isinstance(local_reg, ModelRegistryProtocol)


@pytest.mark.parametrize("prefix", ["", "rental_tabular"])
def test_gcs_registry_round_trip_and_baseline(
    prefix, synthetic_regression_data, fake_gcs_client
):
    X_train, y_train, X_test, _ = synthetic_regression_data
    model = XGBoostModel(
        model_params={"n_estimators": 10, "max_depth": 3, "random_state": 42}
    )
    model.train(X_train, y_train)

    registry = GCSModelRegistry(
        bucket_name="test-ml-artifacts",
        prefix=prefix,
        client=fake_gcs_client,
    )

    v1 = registry.save_model(
        model,
        model_name="xgboost",
        version="20261224_000001",
        metadata={"test_rmse": 150.0},
    )
    v2 = registry.save_model(
        model,
        model_name="xgboost",
        version="20261228_000001",
        metadata={"test_rmse": 120.5},
    )
    # Stray metadata-only partial upload must be ignored by list_models/list_versions
    stray_blob = (
        f"{prefix}/xgboost/20261229_999999/metadata.json"
        if prefix
        else "xgboost/20261229_999999/metadata.json"
    )
    fake_gcs_client.bucket("test-ml-artifacts").blob(stray_blob).upload_from_string("{}")

    registry.save_production_baseline(
        {"name": "xgboost", "version": v2, "test_rmse": 120.5}
    )

    assert registry.list_models() == ["xgboost"]
    assert registry.list_versions("xgboost") == [v1, v2]
    assert registry.load_production_baseline()["version"] == v2

    loaded_model = registry.load_model("xgboost")
    loaded_meta = registry.load_metadata("xgboost")
    assert loaded_meta["version"] == v2
    assert loaded_meta["test_rmse"] == 120.5
    np.testing.assert_allclose(loaded_model.predict(X_test), model.predict(X_test))


def test_gcs_registry_maps_not_found_to_file_not_found(fake_gcs_client):
    registry = GCSModelRegistry(
        bucket_name="empty-bucket",
        prefix="rental_tabular",
        client=fake_gcs_client,
    )
    with pytest.raises(FileNotFoundError):
        registry.load_model("missing")
    with pytest.raises(FileNotFoundError):
        registry.load_model("xgboost", version="missing_v")
    with pytest.raises(FileNotFoundError):
        registry.load_production_baseline()

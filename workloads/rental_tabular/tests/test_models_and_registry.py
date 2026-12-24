"""Tests for tabular models and local ModelRegistry."""

from __future__ import annotations

import numpy as np
import pytest

from rental_prediction.models import LightGBMModel, XGBoostModel
from rental_prediction.utils.model_registry import ModelRegistry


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
    assert model.best_params == best_params
    assert model.predict(X_val).shape == (len(X_val),)

"""Prediction service for loading models and making predictions."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
from loguru import logger

from rental_prediction.config.settings import ServingSettings
from rental_prediction.preprocessor.data_preprocessor import DataPreprocessor
from rental_prediction.utils.model_registry import (
    LocalModelRegistry,
    ModelRegistryProtocol,
    build_model_registry,
)


class PredictionService:
    """Service for loading models from a local or GCS registry and making predictions."""

    def __init__(
        self,
        model_registry_path: str = "models",
        use_production_baseline: bool = True,
        baseline_path: Optional[str] = None,
        model_name: Optional[str] = None,
        model_version: Optional[str] = None,
        registry: Optional[ModelRegistryProtocol] = None,
    ):
        """Initialize prediction service.

        Args:
            model_registry_path: Local directory path or ``gs://bucket/prefix`` URI.
            use_production_baseline: If True (and ``model_name`` not set), load
                model selection from ``production_baseline.json``.
            baseline_path: Optional explicit local path to ``production_baseline.json``.
            model_name: Optional explicit model name to load (bypasses baseline file).
            model_version: Optional explicit model version to load.
            registry: Optional pre-built ``ModelRegistryProtocol`` implementation.
        """
        self.registry: ModelRegistryProtocol = (
            registry
            if registry is not None
            else build_model_registry(model_registry_path)
        )
        self.preprocessor = DataPreprocessor()
        self.model = None
        self.model_metadata: Optional[Dict[str, Any]] = None
        self.use_production_baseline = use_production_baseline
        self.baseline_path = Path(baseline_path) if baseline_path else None
        self.explicit_model_name = model_name
        self.explicit_model_version = model_version

    @classmethod
    def from_settings(
        cls, settings: Optional[ServingSettings] = None
    ) -> PredictionService:
        """Build a PredictionService from environment-backed ServingSettings."""
        cfg = settings or ServingSettings()
        return cls(
            model_registry_path=cfg.model_registry_uri,
            use_production_baseline=cfg.use_production_baseline,
            baseline_path=cfg.baseline_path,
            model_name=cfg.model_name,
            model_version=cfg.model_version,
        )

    def _load_baseline_metadata(self) -> Dict[str, Any]:
        """Load production baseline metadata from explicit local path or the registry.

        Precedence:
        1. Explicit ``baseline_path`` if configured.
        2. ``production_baseline.json`` inside the configured registry (GCS or local).
        3. Legacy ``registry/production_baseline.json`` fallback for local dev only.
        """
        if self.baseline_path is not None:
            if not self.baseline_path.exists():
                raise FileNotFoundError(
                    f"Production baseline not found at {self.baseline_path}"
                )
            with open(self.baseline_path, "r") as f:
                return json.load(f)

        try:
            return self.registry.load_production_baseline()
        except FileNotFoundError:
            if isinstance(self.registry, LocalModelRegistry):
                legacy_baseline = Path("registry/production_baseline.json")
                if legacy_baseline.exists():
                    with open(legacy_baseline, "r") as f:
                        return json.load(f)
            raise

    def load_model(self) -> None:
        """Atomically load model and metadata from the configured registry.

        On failure, any previously loaded model and metadata remain intact so
        serving never observes a mismatched model/metadata pair.
        """
        try:
            if self.explicit_model_name:
                logger.info(
                    f"Loading configured model: {self.explicit_model_name} "
                    f"(version={self.explicit_model_version or 'latest'})"
                )
                loaded_model = self.registry.load_model(
                    self.explicit_model_name, version=self.explicit_model_version
                )
                try:
                    loaded_metadata = self.registry.load_metadata(
                        self.explicit_model_name, version=self.explicit_model_version
                    )
                except FileNotFoundError:
                    loaded_metadata = {
                        "name": self.explicit_model_name,
                        "version": self.explicit_model_version or "latest",
                    }
            elif self.use_production_baseline:
                loaded_metadata = self._load_baseline_metadata()
                model_name = loaded_metadata["name"]
                model_version = loaded_metadata.get("version")
                logger.info(
                    f"Loading production model: {model_name} "
                    f"(version={model_version or 'latest'})"
                )
                loaded_model = self.registry.load_model(
                    model_name, version=model_version
                )
            else:
                models = self.registry.list_models()
                if not models:
                    raise FileNotFoundError("No models found in registry")

                model_name = models[0]
                loaded_model = self.registry.load_model(model_name)
                loaded_metadata = self.registry.load_metadata(model_name)

            # Commit both attributes together only after all I/O succeeds.
            self.model = loaded_model
            self.model_metadata = loaded_metadata
            logger.info("Model loaded successfully")

        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            raise

    def predict_single(self, features: Dict[str, Any]) -> float:
        """Make prediction for a single apartment."""
        if not self.is_ready():
            raise RuntimeError("Model not loaded. Call load_model() first.")

        df = pd.DataFrame([features])
        processed = self.preprocessor.process(df)
        prediction = self.model.predict(processed.values)
        return float(prediction[0])

    def predict_batch(self, apartments: List[Dict[str, Any]]) -> List[float]:
        """Make predictions for multiple apartments."""
        if not self.is_ready():
            raise RuntimeError("Model not loaded. Call load_model() first.")

        df = pd.DataFrame(apartments)
        processed = self.preprocessor.process(df)
        predictions = self.model.predict(processed.values)
        return predictions.tolist()

    def get_model_info(self) -> Dict[str, Any]:
        """Get information about the currently loaded model."""
        if self.model is None or self.model_metadata is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")

        nested_metrics = self.model_metadata.get("metrics") or {}
        test_rmse = self.model_metadata.get(
            "test_rmse", nested_metrics.get("test_rmse", 0.0)
        )
        test_r2 = self.model_metadata.get("test_r2", nested_metrics.get("test_r2", 0.0))

        return {
            "model_name": (
                self.model_metadata.get("name")
                or self.model_metadata.get("model_name")
                or "unknown"
            ),
            "model_class": (
                self.model_metadata.get("model_class")
                or self.model_metadata.get("model_type")
                or type(self.model).__name__
            ),
            "version": (
                self.model_metadata.get("version")
                or self.model_metadata.get("trained_at")
                or "unknown"
            ),
            "test_rmse": float(test_rmse),
            "test_r2": float(test_r2),
            "trained_at": (
                self.model_metadata.get("trained_at")
                or self.model_metadata.get("saved_at")
                or "unknown"
            ),
            "available_features": [
                "area",
                "rooms",
                "construction_year",
                "balcony",
                "parking",
                "furnished",
                "garage",
                "storage",
                "garden",
            ],
        }

    def is_ready(self) -> bool:
        """Check if both model and metadata are loaded and ready to serve."""
        return self.model is not None and self.model_metadata is not None

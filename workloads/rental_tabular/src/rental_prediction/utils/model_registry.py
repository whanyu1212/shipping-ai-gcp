"""Model registry interfaces and storage backends (local filesystem & GCS).

Provides a ``ModelRegistryProtocol`` so training pipelines and serving APIs
can swap between local disk (dev/CI) and Google Cloud Storage (Cloud Run)
without baking model binaries into container images.
"""

from __future__ import annotations

import json
import pickle
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable

from loguru import logger


@runtime_checkable
class ModelRegistryProtocol(Protocol):
    """Pluggable storage contract for versioned model artifacts."""

    def save_model(
        self,
        model: Any,
        model_name: str,
        version: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str: ...

    def load_model(self, model_name: str, version: Optional[str] = None) -> Any: ...

    def load_metadata(
        self, model_name: str, version: Optional[str] = None
    ) -> Dict[str, Any]: ...

    def list_models(self) -> List[str]: ...

    def list_versions(self, model_name: str) -> List[str]: ...

    def save_production_baseline(self, baseline: Dict[str, Any]) -> None: ...

    def load_production_baseline(self) -> Dict[str, Any]: ...


def parse_gcs_uri(uri: str) -> tuple[str, str]:
    """Parse ``gs://bucket[/prefix]`` into ``(bucket_name, normalized_prefix)``."""
    if not uri.startswith("gs://"):
        raise ValueError(f"Expected a gs:// URI, got: {uri!r}")

    remainder = uri[len("gs://") :]
    if not remainder or remainder.startswith("/"):
        raise ValueError(f"Missing bucket name in GCS URI: {uri!r}")

    parts = remainder.rstrip("/").split("/", 1)
    bucket_name = parts[0]
    if not bucket_name:
        raise ValueError(f"Missing bucket name in GCS URI: {uri!r}")
    prefix = parts[1].strip("/") if len(parts) > 1 else ""
    return bucket_name, prefix


def _is_gcs_not_found(exc: Exception) -> bool:
    """Return True if ``exc`` represents a missing GCS object."""
    if isinstance(exc, FileNotFoundError):
        return True
    try:
        from google.api_core.exceptions import NotFound

        return isinstance(exc, NotFound)
    except ImportError:
        return False


class LocalModelRegistry:
    """Local filesystem model registry for development and unit tests."""

    def __init__(self, registry_path: Optional[Path] = None):
        self.registry_path = Path(registry_path) if registry_path else Path("models")
        self.registry_path.mkdir(parents=True, exist_ok=True)

    def _get_model_dir(self, model_name: str, version: str) -> Path:
        return self.registry_path / model_name / version

    def _generate_version(self) -> str:
        return datetime.now().strftime("%Y%m%d_%H%M%S")

    def save_model(
        self,
        model: Any,
        model_name: str,
        version: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        if version is None:
            version = self._generate_version()

        model_dir = self._get_model_dir(model_name, version)
        model_dir.mkdir(parents=True, exist_ok=True)

        model_path = model_dir / "model.pkl"
        with open(model_path, "wb") as f:
            pickle.dump(model, f)

        enriched_metadata = dict(metadata or {})
        enriched_metadata.update(
            {
                "model_name": model_name,
                "version": version,
                "saved_at": datetime.now().isoformat(),
                "model_type": type(model).__name__,
            }
        )

        metadata_path = model_dir / "metadata.json"
        with open(metadata_path, "w") as f:
            json.dump(enriched_metadata, f, indent=2)

        logger.info(f"Saved model {model_name} version {version} to {model_dir}")
        return version

    def load_model(self, model_name: str, version: Optional[str] = None) -> Any:
        resolved_version = self._resolve_version(model_name, version)
        model_path = self._get_model_dir(model_name, resolved_version) / "model.pkl"

        if not model_path.exists():
            raise FileNotFoundError(
                f"Model not found: {model_name} version {resolved_version}"
            )

        with open(model_path, "rb") as f:
            model = pickle.load(f)

        logger.info(f"Loaded model {model_name} version {resolved_version}")
        return model

    def load_metadata(
        self, model_name: str, version: Optional[str] = None
    ) -> Dict[str, Any]:
        resolved_version = self._resolve_version(model_name, version)
        metadata_path = (
            self._get_model_dir(model_name, resolved_version) / "metadata.json"
        )

        if not metadata_path.exists():
            raise FileNotFoundError(
                f"Metadata not found for {model_name} v{resolved_version}"
            )

        with open(metadata_path, "r") as f:
            return json.load(f)

    def list_models(self) -> List[str]:
        if not self.registry_path.exists():
            return []

        return sorted(d.name for d in self.registry_path.iterdir() if d.is_dir())

    def list_versions(self, model_name: str) -> List[str]:
        model_path = self.registry_path / model_name
        if not model_path.exists():
            return []

        return sorted(v.name for v in model_path.iterdir() if v.is_dir())

    def save_production_baseline(self, baseline: Dict[str, Any]) -> None:
        baseline_path = self.registry_path / "production_baseline.json"
        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        with open(baseline_path, "w") as f:
            json.dump(baseline, f, indent=2)
        logger.info(f"Saved production baseline to {baseline_path}")

    def load_production_baseline(self) -> Dict[str, Any]:
        baseline_path = self.registry_path / "production_baseline.json"
        if not baseline_path.exists():
            raise FileNotFoundError(f"Production baseline not found at {baseline_path}")
        with open(baseline_path, "r") as f:
            return json.load(f)

    def _resolve_version(self, model_name: str, version: Optional[str]) -> str:
        if version is not None:
            return version
        versions = self.list_versions(model_name)
        if not versions:
            raise FileNotFoundError(f"No versions found for model: {model_name}")
        return versions[-1]

    def register_to_mlflow(
        self, model: Any, model_name: str, run_id: Optional[str] = None, **kwargs
    ) -> None:
        """Register model to MLflow model registry (lazy import for lean serving)."""
        import mlflow

        if run_id is None and not mlflow.active_run():
            raise ValueError(
                "No active MLflow run. Either start a run or provide run_id"
            )

        mlflow.sklearn.log_model(
            model,
            artifact_path="model",
            registered_model_name=model_name,
            **kwargs,
        )

        logger.info(f"Registered model {model_name} to MLflow registry")


class GCSModelRegistry:
    """Google Cloud Storage-backed model registry for decoupled Cloud Run serving.

    Object layout inside the bucket:
        <prefix>/<model_name>/<version>/model.pkl
        <prefix>/<model_name>/<version>/metadata.json
        <prefix>/production_baseline.json
    """

    def __init__(
        self,
        bucket_name: str,
        prefix: str = "",
        client: Optional[Any] = None,
    ):
        if not bucket_name:
            raise ValueError("bucket_name must be non-empty")
        self.bucket_name = bucket_name
        self.prefix = prefix.strip("/")
        self._client = client

    @property
    def client(self) -> Any:
        if self._client is None:
            from google.cloud import storage

            self._client = storage.Client()
        return self._client

    def _bucket(self) -> Any:
        return self.client.bucket(self.bucket_name)

    def _blob_name(self, *parts: str) -> str:
        segments = [self.prefix] if self.prefix else []
        segments.extend(part.strip("/") for part in parts if part)
        return "/".join(segments)

    def _download_bytes(self, blob_name: str, label: str) -> bytes:
        """Download a blob in a single RPC and normalize missing objects to FileNotFoundError."""
        blob = self._bucket().blob(blob_name)
        try:
            return blob.download_as_bytes()
        except Exception as exc:
            if _is_gcs_not_found(exc):
                raise FileNotFoundError(
                    f"{label} not found at gs://{self.bucket_name}/{blob_name}"
                ) from exc
            raise

    def _generate_version(self) -> str:
        return datetime.now().strftime("%Y%m%d_%H%M%S")

    def _resolve_version(self, model_name: str, version: Optional[str]) -> str:
        if version is not None:
            return version
        versions = self.list_versions(model_name)
        if not versions:
            raise FileNotFoundError(
                f"No versions found for model '{model_name}' in gs://{self.bucket_name}/{self.prefix}"
            )
        return versions[-1]

    def save_model(
        self,
        model: Any,
        model_name: str,
        version: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        if version is None:
            version = self._generate_version()

        bucket = self._bucket()
        model_blob_name = self._blob_name(model_name, version, "model.pkl")
        bucket.blob(model_blob_name).upload_from_string(
            pickle.dumps(model),
            content_type="application/octet-stream",
        )

        enriched_metadata = dict(metadata or {})
        enriched_metadata.update(
            {
                "model_name": model_name,
                "version": version,
                "saved_at": datetime.now().isoformat(),
                "model_type": type(model).__name__,
            }
        )
        metadata_blob_name = self._blob_name(model_name, version, "metadata.json")
        bucket.blob(metadata_blob_name).upload_from_string(
            json.dumps(enriched_metadata, indent=2),
            content_type="application/json",
        )

        logger.info(
            f"Saved model {model_name} version {version} to gs://{self.bucket_name}/{model_blob_name}"
        )
        return version

    def load_model(self, model_name: str, version: Optional[str] = None) -> Any:
        resolved_version = self._resolve_version(model_name, version)
        blob_name = self._blob_name(model_name, resolved_version, "model.pkl")
        raw = self._download_bytes(blob_name, label="Model")
        model = pickle.loads(raw)
        logger.info(
            f"Loaded model {model_name} version {resolved_version} from gs://{self.bucket_name}/{blob_name}"
        )
        return model

    def load_metadata(
        self, model_name: str, version: Optional[str] = None
    ) -> Dict[str, Any]:
        resolved_version = self._resolve_version(model_name, version)
        blob_name = self._blob_name(model_name, resolved_version, "metadata.json")
        raw = self._download_bytes(blob_name, label="Metadata")
        return json.loads(raw.decode("utf-8"))

    def list_models(self) -> List[str]:
        search_prefix = f"{self.prefix}/" if self.prefix else ""
        models: set[str] = set()
        for blob in self.client.list_blobs(self.bucket_name, prefix=search_prefix):
            relative = blob.name[len(search_prefix) :]
            parts = relative.split("/")
            # Require a complete <model_name>/<version>/model.pkl artifact
            if len(parts) == 3 and parts[0] and parts[1] and parts[2] == "model.pkl":
                models.add(parts[0])
        return sorted(models)

    def list_versions(self, model_name: str) -> List[str]:
        search_prefix = f"{self._blob_name(model_name)}/"
        versions: set[str] = set()
        for blob in self.client.list_blobs(self.bucket_name, prefix=search_prefix):
            relative = blob.name[len(search_prefix) :]
            parts = relative.split("/")
            # Ignore metadata-only or stray blobs; only list versions with model.pkl
            if len(parts) == 2 and parts[0] and parts[1] == "model.pkl":
                versions.add(parts[0])
        return sorted(versions)

    def save_production_baseline(self, baseline: Dict[str, Any]) -> None:
        blob_name = self._blob_name("production_baseline.json")
        self._bucket().blob(blob_name).upload_from_string(
            json.dumps(baseline, indent=2),
            content_type="application/json",
        )
        logger.info(f"Saved production baseline to gs://{self.bucket_name}/{blob_name}")

    def load_production_baseline(self) -> Dict[str, Any]:
        blob_name = self._blob_name("production_baseline.json")
        raw = self._download_bytes(blob_name, label="Production baseline")
        return json.loads(raw.decode("utf-8"))


def build_model_registry(
    uri: str | Path, client: Optional[Any] = None
) -> ModelRegistryProtocol:
    """Create a local or GCS model registry based on the URI scheme."""
    uri_str = str(uri)
    if uri_str.startswith("gs://"):
        bucket_name, prefix = parse_gcs_uri(uri_str)
        return GCSModelRegistry(bucket_name=bucket_name, prefix=prefix, client=client)
    return LocalModelRegistry(registry_path=Path(uri_str))


# Backwards-compatible alias for existing scripts and tests
ModelRegistry = LocalModelRegistry

from typing import Optional

from pydantic import DirectoryPath
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Environment-specific settings loaded from .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    model_path: DirectoryPath
    model_name: str
    log_level: str
    rent_apart_table_name: str


class ServingSettings(BaseSettings):
    """Serving runtime configuration loaded from environment variables.

    Supports both local filesystem paths (default for dev/tests) and GCS URIs
    (e.g., ``MODEL_REGISTRY_URI=gs://my-bucket/rental_tabular`` on Cloud Run).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    model_registry_uri: str = "models"
    use_production_baseline: bool = True
    baseline_path: Optional[str] = None
    model_name: Optional[str] = None
    model_version: Optional[str] = None
    enable_reload_endpoint: bool = False
    log_level: str = "INFO"

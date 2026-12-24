# Multi-stage serving build for workloads/rental_tabular
# Build from repository root:
#   docker build -f workloads/rental_tabular/Dockerfile -t rental-prediction-api .

FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Copy workspace manifests first for layer caching
COPY pyproject.toml uv.lock .python-version README.md ./
COPY libs/platform_common/pyproject.toml ./libs/platform_common/pyproject.toml
COPY workloads/rental_tabular/pyproject.toml ./workloads/rental_tabular/pyproject.toml

# Copy workspace package sources
COPY libs/platform_common/src/ ./libs/platform_common/src/
COPY workloads/rental_tabular/src/ ./workloads/rental_tabular/src/

# Install ONLY serving dependencies (excludes training/mlflow/optuna/notebooks/dev)
RUN uv sync --frozen --no-dev --package rental-prediction --extra serving

FROM python:3.12-slim

# System dependency required by LightGBM
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY --from=builder /app/.venv /app/.venv
COPY libs/platform_common/src/ /app/libs/platform_common/src/
COPY workloads/rental_tabular/src/ /app/workloads/rental_tabular/src/
# Temporary until PR 2 decouples artifacts via GCS / Vertex AI Model Registry
COPY workloads/rental_tabular/registry/ /app/registry/
COPY workloads/rental_tabular/models/ /app/models/

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONUNBUFFERED=1
ENV LOG_FORMAT=json

RUN useradd -m -u 1000 apiuser && \
    chown -R apiuser:apiuser /app

USER apiuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; r = requests.get('http://localhost:8000/health', timeout=5); r.raise_for_status()"

CMD ["uvicorn", "rental_prediction.api.main:app", "--host", "0.0.0.0", "--port", "8000"]

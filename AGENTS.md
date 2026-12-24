# AGENTS.md

Repository guidelines, architecture conventions, and common commands for **`shipping-ai-gcp`**.

## Project Overview

`shipping-ai-gcp` is a 4-pillar GCP production ML & LLM engineering monorepo:
- `infra/` *(PR 2+)* — Reusable Terraform modules and 3 blast-radius/cost-isolated stacks (`01-foundation`, `02-rental-tabular`, `03-llm-system`).
- `libs/` — Thin CPU-only shared Python libraries (`libs/platform_common/`).
- `workloads/` — Vertically sliced deployable workloads:
  - `workloads/rental_tabular/` — Classical tabular ML (Pandera validation, Chain-of-Responsibility preprocessing, XGBoost/LightGBM, MLflow/Optuna training, FastAPI serving).
  - `workloads/llm_system/` *(PR 4–6)* — Listing-to-Rent LLM gateway, automated eval harness, vLLM GPU serving, and LoRA SFT + GRPO post-training.
- `docs/` — Plain Markdown with YAML frontmatter (Astro Content Collections compatible) including `roadmap.md` and `docs/adr/`.

## Python Workspace & Dependency Rules

- Managed via a **root `uv` workspace** (`pyproject.toml`) for CPU packages (`libs/*`, `workloads/rental_tabular`).
- Keep serving images lean: `workloads/rental_tabular/pyproject.toml` splits optional extras into `serving`, `training`, and `notebooks`. Never add top-level imports of `mlflow`, `optuna`, `matplotlib`, or `google-cloud-bigquery` in serving modules (`api/`, `models/`, `utils/model_registry.py`); import training-only libraries lazily inside training/optimization methods.
- Keep future GPU/CUDA workloads (`post_training/`, `vllm`) **outside** the root `uv.lock` with standalone `pyproject.toml` and CUDA base images.

## Common Commands

```bash
# Sync entire CPU workspace + dev tools
make sync              # uv sync --all-extras

# Lint & format (Ruff)
make lint              # uv run ruff check libs workloads && uv run ruff format --check libs workloads
make format            # auto-fix and format

# Test suite (pytest across libs/ and workloads/)
make test              # uv run pytest -v
make test-cov          # pytest with coverage

# Rental tabular workload
make serve-rental      # uvicorn rental_prediction.api.main:app --reload
make train-rental      # runs workloads/rental_tabular/scripts/train_orchestrator.py
make docker-rental     # docker build -f workloads/rental_tabular/Dockerfile .
```

## Architecture & Coding Conventions

1. **Protocol over ABC for pluggable I/O** (`DataLoader`, upcoming `ModelRegistry` GCS/Vertex backends).
2. **Pydantic v2** for configs and API schemas; **Pandera** (`import pandera.pandas as pa`) for DataFrame schema validation.
3. **Structured Cloud Logging**: Use `platform_common.logging.configure_logging(service_name=...)` so Cloud Run / GCP environments automatically emit single-line JSON with `severity` fields.
4. **GitOps & ADRs**: Land each roadmap milestone on a feature branch + PR, keep CI path-filtered, and record major GCP trade-offs in `docs/adr/`.

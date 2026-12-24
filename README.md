# shipping-ai-gcp

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A production-oriented **MLOps, LLMOps, and Google Cloud Architecture** monorepo covering classical tabular ML, LLM serving/evaluation/post-training, and GCP platform engineering (Terraform, Workload Identity Federation, Cloud Run, Vertex AI, and observability).

## Architecture & Domain: Listing-to-Rent AI

```mermaid
flowchart LR
    U["Unstructured Rental Listing"] --> GW["LLM Gateway (Cloud Run)"]
    GW -->|"Fast Path"| VLLM["Self-Hosted Fine-Tuned LLM (vLLM on Cloud Run GPU)"]
    GW -->|"Fallback"| GEM["Vertex AI Managed LLM"]
    GW -->|"IAM-Authenticated Call"| TAB["Rental Tabular API (Cloud Run)"]
    TAB --> REG["GCS / Vertex AI Model Registry"]
    VLLM --> REG
```

## Monorepo Layout

```text
shipping-ai-gcp/
├── .github/workflows/           # Path-filtered CI/CD (lint, pytest, training, Cloud Run)
├── docs/                        # Astro-ready Markdown docs, roadmap & ADRs
│   ├── index.md
│   ├── roadmap.md
│   └── adr/0001-monorepo-architecture.md
├── libs/
│   └── platform_common/         # Shared CPU-only utilities (Cloud Logging JSON logger)
├── workloads/
│   └── rental_tabular/          # Tabular rent prediction (Pandera, XGBoost/LightGBM, FastAPI)
│       ├── src/rental_prediction/
│       ├── scripts/
│       ├── tests/
│       ├── data/                # Local dev/CI sample fixture
│       ├── notebooks/           # EDA & KFP v2 prototype
│       ├── Dockerfile           # Lean serving-only container image
│       └── pyproject.toml       # Split extras: [serving], [training], [notebooks]
├── Makefile                     # Standardized dev commands
├── pyproject.toml               # Root uv workspace + Ruff + Pytest config
└── docker-compose.yml           # Local stack (Rental API + MLflow UI)
```

*(Upcoming in PR 2–6: `infra/terraform/` with 3 layered stacks and `workloads/llm_system/` for evals, vLLM GPU serving, and LoRA/GRPO post-training — see [docs/roadmap.md](docs/roadmap.md).)*

## Quick Start

### Prerequisites
- Python 3.12 (pinned in `.python-version`)
- [uv](https://docs.astral.sh/uv/)

### Install & Verify
```bash
# Install all CPU workspace packages & dev tools
make sync

# Run Ruff lint + format checks
make lint

# Run unit & API integration tests
make test
```

### Run the Rental Tabular Workload
```bash
# Train models locally
make train-rental

# Serve FastAPI locally (http://localhost:8000/docs)
make serve-rental

# Build the lean serving Docker image from repo root
make docker-rental
```

## Documentation & Roadmap

- [Platform Overview](docs/index.md)
- [6-PR Build & Certification Roadmap (GCP PCA + PMLE + LLMOps)](docs/roadmap.md)
- [ADR 0001: Monorepo Architecture & Dependency Isolation](docs/adr/0001-monorepo-architecture.md)
- [AI Assistant Guidelines](.claude/CLAUDE.md)

## License

MIT — see [LICENSE](LICENSE).

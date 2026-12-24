---
title: "ADR 0001: Monorepo Architecture & Dependency Isolation"
description: "Why shipping-ai-gcp uses a 4-pillar monorepo, hybrid uv workspace, and 3-stack Terraform layout."
order: 10
tags:
  - adr
  - monorepo
  - uv
  - terraform
---

# ADR 0001: Monorepo Architecture & Dependency Isolation

- **Status:** Accepted
- **Date:** 2026-12-24

## Context

This repository started as a single-service tabular ML demo (`rental_prediction`) with all source code, data, notebooks, and dev dependencies (`matplotlib`, `ipykernel`, `black`, `flake8`, `mlflow`, `optuna`) mixed into a single root `pyproject.toml` and `Dockerfile`.

We are expanding the repository into a cohesive GCP production engineering platform covering:
1. Shared GCP infrastructure and security foundations (IAM, WIF, Artifact Registry, GCS, monitoring, FinOps).
2. Classical tabular MLOps (`rental_tabular`).
3. Modern LLM serving, evaluation, and post-training (`llm_system`) tied to the same rental domain.
4. A plain-Markdown learning and architecture log consumable by a pure Astro site.

## Decision

### 1. Four-Pillar Top-Level Layout
Organize the repository into four top-level concerns:
- `infra/` — Terraform modules and layered stacks.
- `libs/` — Thin, CPU-only internal Python packages (`platform_common`).
- `workloads/` — Vertically sliced deployable AI/ML systems (`rental_tabular/`, later `llm_system/`).
- `docs/` — Plain Markdown with YAML frontmatter (Astro Content Collections compatible).

### 2. Hybrid Python Dependency Strategy (`uv` Workspace + Isolated GPU Packages)
- Use a **root `uv` workspace** for all CPU packages (`libs/platform_common`, `workloads/rental_tabular`, and later `workloads/llm_system/gateway` + `evals`).
- Split `rental-prediction` dependencies into explicit optional extras (`serving`, `training`, `notebooks`) and defer `mlflow`/`optuna` imports so serving containers (`--package rental-prediction --extra serving --no-dev`) exclude heavy training, tracking, and plotting libraries.
- Keep **GPU-heavy workloads** (future `post_training/` and `vllm` serving containers) **outside** the root `uv.lock` with standalone `pyproject.toml` / CUDA base images so CUDA/PyTorch/vLLM wheels never break local CPU installs or CI.

### 3. Three-Stack Terraform State Isolation *(implemented in PR 2 & PR 5)*
Split Terraform state by blast radius and cost profile:
- `01-foundation` — Always-on, low/zero-cost platform primitives (APIs, GitHub WIF, IAM, Artifact Registry, GCS, Secret Manager, budget alerts).
- `02-rental-tabular` — Scale-to-zero Cloud Run API, Vertex AI Pipelines schedule, SLO alerts.
- `03-llm-system` — On-demand GPU serving/training infra that can be torn down cleanly with `terraform destroy` without touching core IAM or storage.

### 4. Modern Python Tooling
Replace `black` + `isort` + `flake8` + `docformatter` with `ruff` (lint + format), enforce `pytest` + coverage in path-filtered GitHub Actions CI, and standardize common workflows in a root `Makefile`.

## Consequences

- **Positive:** Smaller, faster serving Docker images; zero cross-contamination between CPU services and GPU training stacks; reusable GCP platform modules; clean path-filtered CI/CD; easy blast-radius and GPU cost control.
- **Trade-offs:** Slightly deeper directory paths (`workloads/rental_tabular/...`) and Docker builds run from the repository root (`docker build -f workloads/rental_tabular/Dockerfile .`) so containers can install workspace member packages like `platform_common`.

---
title: "Build & Certification Roadmap"
description: "Incremental 6-PR plan mapping hands-on GCP engineering milestones to PCA (SA), PMLE, and LLMOps skills."
order: 2
tags:
  - roadmap
  - gcp-pca
  - gcp-pmle
  - llmops
---

# Build & Certification Roadmap

Each milestone lands as a focused PR with tests, CI checks, and an Architecture Decision Record (ADR) capturing the GCP service trade-offs tested on **Professional Cloud Architect (PCA)** and **Professional Machine Learning Engineer (PMLE)**.

| PR | Scope | Core GCP SA / MLE / LLMOps Competencies | Status |
|---|---|---|---|
| **PR 1** | **Monorepo Foundation & Python Hygiene** — 4-pillar layout (`infra/`, `libs/`, `workloads/`, `docs/`), root `uv` workspace, separated `serving` vs `training` deps, `libs/platform_common` Cloud Logging, `ruff`, `pytest`, path-filtered CI | Monorepo CI/CD, lean serving containers, test automation, ADRs | In Progress |
| **PR 2** | **GCP Foundations & Safe Serving** — Terraform (`01-foundation` + `02-rental-tabular`), GitHub **Workload Identity Federation (WIF)** replacing `GCP_SA_KEY`, least-privilege IAM, GCS-backed `ModelRegistry`, thin serving Docker image (zero baked models), Cloud Run canary rollouts (`--no-traffic` → smoke test → traffic split), billing budget alerts | IAM/WIF, Terraform remote state, FinOps, Cloud Run canary & probes, Cloud Logging | Planned |
| **PR 3** | **Vertex AI MLOps Pipeline & Monitoring** — Graduate `kfp_example.ipynb` to containerized KFP v2 Vertex AI Pipelines, BigQuery ingestion, Vertex AI Custom Training + Vizier, conditional blessing into Vertex AI Model Registry (`champion`/`challenger`), Vertex AI Model Monitoring (skew & drift), Pub/Sub/Scheduler retraining triggers, Vertex Endpoint vs Cloud Run comparison | Vertex AI Pipelines, Model Registry, BigQuery ML/data, Feature skew & drift, Serving trade-offs | Planned |
| **PR 4** | **LLM Eval Harness & Managed Baseline** — `workloads/llm_system/evals/`, golden rental-listing dataset, Vertex AI Gemini baseline, deterministic schema + numeric accuracy metrics + judge scoring, CI regression gate | Evals-first LLMOps, structured outputs, Vertex AI GenAI, CI quality gates | Planned |
| **PR 5** | **LLM Gateway, vLLM Serving & Benchmarks** — `gateway/` (extraction + IAM-authed service-to-service call to `rental_tabular` + fallback router + OpenTelemetry) + `03-llm-system` Terraform + vLLM on Cloud Run GPU (L4 / RTX PRO 6000) + TTFT/TPOT/cost benchmarks | Service-to-service IAM, vLLM, KV/prefix caching, quantization, GPU autoscaling, OTel | Planned |
| **PR 6** | **Eval-Driven Post-Training** — Isolated GPU training job (LoRA SFT + GRPO verifiable rewards on GCP L4 / Cloud Run GPU Job or Vertex Custom Training Spot) → register adapter → hot-swap into vLLM → publish accuracy/latency/cost comparison vs frontier baseline | Distillation, LoRA/QLoRA SFT, GRPO/RLVR, Vertex Custom Training, serving economics | Planned |
| **Docs PR** | **Pure Astro Documentation Site** — Custom Astro Content Collections site consuming `docs/` directly and deploying automatically to GitHub Pages | Docs-as-code, automated static publishing | Planned |

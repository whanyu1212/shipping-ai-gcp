---
title: "Shipping AI on GCP"
description: "Production MLOps, LLMOps, and Cloud Architecture monorepo on Google Cloud Platform."
order: 1
tags:
  - gcp
  - architecture
  - mlops
  - llmops
---

# Shipping AI on GCP

`shipping-ai-gcp` is a production-oriented monorepo demonstrating end-to-end **Classical MLOps**, **LLMOps (evals, serving, and post-training)**, and **Google Cloud Architecture (IaC, IAM/WIF, networking, reliability, and FinOps)**.

## End-to-End Domain: Listing-to-Rent AI

Both ML tracks work together in a single domain:

```mermaid
flowchart LR
    U["Messy Rental Listing Text"] --> GW["LLM Gateway (Cloud Run)"]
    GW -->|"Fast Path"| VLLM["Self-Hosted Fine-Tuned LLM (vLLM on Cloud Run GPU)"]
    GW -->|"Fallback / Hard Cases"| GEM["Vertex AI Managed LLM"]
    GW -->|"IAM-Authenticated Call"| TAB["Rental Tabular API (Cloud Run)"]
    TAB -->|"Artifact URI"| REG["GCS / Vertex AI Model Registry"]
    VLLM -->|"LoRA Adapter"| REG
```

- **`workloads/rental_tabular/`** — Classical tabular ML (Pandera validation, XGBoost/LightGBM, Vertex AI Pipelines KFP v2, Cloud Run canary serving, Vertex AI Model Monitoring).
- **`workloads/llm_system/`** *(PR 4–6)* — LLM feature extraction & tool-calling gateway, automated eval regression suite, vLLM GPU serving benchmarks, and LoRA SFT + GRPO post-training on GCP GPUs.
- **`infra/terraform/`** *(PR 2+)* — Reusable GCP Terraform modules split across 3 cost- and blast-radius-isolated stacks (`01-foundation`, `02-rental-tabular`, `03-llm-system`).
- **`libs/platform_common/`** — Thin CPU-only shared utilities (Google Cloud Logging JSON formatter, observability helpers).

## Navigation

- [6-PR Build & Certification Roadmap](./roadmap.md)
- [GCP ML Engineer & Cloud Architect Tech Stack](./cert-notes/gcp-mle-sa-tech-stack.md)
- [Terraform Operations Guide](./terraform-operations.md)
- [ADR 0001: Monorepo Architecture & Dependency Isolation](./adr/0001-monorepo-architecture.md)
- [ADR 0002: Keyless WIF, Decoupled GCS Artifacts & Canary Cloud Run Serving](./adr/0002-wif-gcs-and-canary-serving.md)

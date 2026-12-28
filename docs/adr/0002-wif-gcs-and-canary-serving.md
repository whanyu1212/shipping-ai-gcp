---
title: "ADR 0002: Keyless WIF, Decoupled GCS Artifacts & Canary Cloud Run Serving"
description: "Why PR 2 replaces static GCP service account keys and baked model containers with Terraform IaC, Workload Identity Federation, GCS-backed model loading, and Cloud Run canary rollouts."
order: 11
tags:
  - adr
  - gcp-pca
  - gcp-pmle
  - terraform
  - iam
  - cloud-run
---

# ADR 0002: Keyless WIF, Decoupled GCS Artifacts & Canary Cloud Run Serving

- **Status:** Accepted
- **Date:** 2026-12-28

## Context

Prior to PR 2, deploying `workloads/rental_tabular` to Cloud Run had four production risks:
1. **Static credential risk:** `.github/workflows/deploy.yml` authenticated with a long-lived JSON key stored in `secrets.GCP_SA_KEY`.
2. **Imperative "ClickOps" infrastructure:** Artifact Registry creation, IAM roles, and Cloud Run service flags lived in ad-hoc shell commands inside CI rather than versioned Infrastructure as Code.
3. **Coupled code & model artifacts:** `workloads/rental_tabular/Dockerfile` ran `COPY workloads/rental_tabular/models/` and `COPY workloads/rental_tabular/registry/`, forcing container rebuilds whenever model weights changed and bloating image layers.
4. **All-or-nothing deployments & weak probes:** `gcloud run deploy` immediately routed 100% of live traffic to the newest revision, while `/health` returned HTTP `200` even when no model was loaded.

## Decision

### 1. Layered Terraform IaC (`01-foundation` + `02-rental-tabular`)
Provision GCP resources with reusable Terraform modules under `infra/terraform/modules/` (`wif_github`, `artifact_registry`, `gcs_bucket`, `cloud_run_service`, `budget_alert`) composed into blast-radius-isolated stacks:
- `01-foundation` owns APIs, GitHub WIF, least-privilege deployer/runtime service accounts, Artifact Registry (with cleanup policies), a versioned GCS model artifacts bucket (with noncurrent lifecycle rules), Secret Manager, and an optional Cloud Billing budget alert.
- `02-rental-tabular` consumes `01-foundation` outputs via `terraform_remote_state` and provisions the Cloud Run v2 service shell + Cloud Monitoring 5xx alert policy.

### 2. Workload Identity Federation (WIF) & Least-Privilege IAM
Replace `GCP_SA_KEY` with GitHub OIDC Workload Identity Federation scoped by `attribute_condition = "assertion.repository == 'whanyu1212/shipping-ai-gcp'"` and per-service-account Git ref restrictions:
- `github-deployer` is bound strictly to `refs/heads/main` (`attribute.repository_ref`) and receives only `roles/artifactregistry.writer` (repo-scoped), `roles/run.developer`, and `roles/iam.serviceAccountUser` **scoped strictly to `rental-tabular-runtime`** (not project-wide, and no write access to GCS model artifacts).
- `terraform-planner` is a separate read-only SA (`roles/viewer` + `roles/iam.securityReviewer`) used for PR `terraform plan -lock=false` checks so pull requests never touch privileged deploy identities or write to remote state.
- `rental-tabular-runtime` receives only `roles/storage.objectViewer` on the artifacts bucket, `roles/secretmanager.secretAccessor` on its own secret, and log/metric writer roles.

### 3. Protocol-Backed `GCSModelRegistry` & Zero-Baked-Model Containers
- Refactor `ModelRegistry` into `ModelRegistryProtocol` with `LocalModelRegistry` (dev/tests) and `GCSModelRegistry` (`gs://bucket/prefix`), selected via `MODEL_REGISTRY_URI` (`ServingSettings`).
- Strip `COPY models/` and `COPY registry/` out of `workloads/rental_tabular/Dockerfile` so container images contain only code and lean serving dependencies.

### 4. Separation of Probes & Canary Rollouts
- Split health endpoints into `/health/live` (process liveness, always `200`) and `/health/ready` (model readiness, `200` when loaded, `503` when unloaded) wired into Cloud Run startup/liveness probes.
- In `02-rental-tabular`, configure `lifecycle { ignore_changes = [template[0].containers[0].image, traffic, ...] }` so Terraform owns the service shell while GitHub Actions owns revisions and traffic splits:
  1. Deploy tagged revision with `--no-traffic --tag canary`.
  2. Smoke-test `GET /health/ready` and `POST /predict` against the tagged canary URL.
  3. Shift initial canary percentage (default `10%`), then promote to `100%` (or keep split for observation when `auto_promote=false`).

## Consequences

- **Positive:** Zero static GCP keys to rotate or leak; reproducible IAM/GCS/Cloud Run config; faster, immutable serving containers decoupled from model weights; failed revisions receive **0%** production traffic; FinOps guardrails via Artifact Registry cleanup, GCS noncurrent expiration, and billing budgets.
- **Trade-offs:**
  - Cloud Run cold starts fetch `model.pkl` from GCS at startup (mitigated by `startup_cpu_boost = true`, regional co-location of GCS bucket and Cloud Run in `us-central1`, and the `/health/ready` startup probe).
  - Pre-existing manually created resources (`ml-models`, `rental-prediction-api`) require a one-time `terraform import` documented in [Terraform Operations Guide](../terraform-operations.md).

---
title: "Terraform Operations Guide"
description: "Practical day-1 bootstrap and day-2 operations guide for managing shipping-ai-gcp GCP stacks with Terraform."
order: 3
tags:
  - terraform
  - gcp-pca
  - operations
  - runbook
---

# Terraform Operations Guide

This runbook covers how to bootstrap, inspect, apply, import, and safely tear down GCP infrastructure in `infra/terraform/`.

## 1. Quick Mental Model & Stack Map

Terraform compares your `.tf` files against what currently exists in GCP (tracked in a remote **state** file in GCS) and computes a minimal diff before changing anything:

- `terraform init` — downloads the Google provider plugin and connects to the remote GCS state backend.
- `terraform plan` — read-only dry run showing `+ create`, `~ update`, `- destroy`, and `-/+ replace`.
- `terraform apply` — executes the planned changes against GCP.
- `terraform destroy` — removes every resource managed by **that stack only**.

### Stack isolation (apply in order, destroy in reverse)

| Stack | Path | Purpose | Cost profile | Safe to `destroy`? |
|---|---|---|---|---|
| **01-foundation** | `infra/terraform/stacks/01-foundation` | APIs, GitHub WIF, IAM SAs, Artifact Registry, GCS artifacts bucket, Secret Manager, billing budget | ~Free / pennies | **No** — shared platform primitives |
| **02-rental-tabular** | `infra/terraform/stacks/02-rental-tabular` | Cloud Run service shell (`rental-prediction-api`), probes, 5xx alert policy | Scale-to-zero (`min_instances = 0`) | Yes (re-apply anytime) |
| **03-llm-system** *(PR 5)* | `infra/terraform/stacks/03-llm-system` | On-demand Cloud Run GPU (L4 / RTX PRO 6000) for vLLM serving | High when running | **Yes — designed to tear down after benchmarks** |

---

## 2. One-Time Local & GCP Bootstrap

### 2.1 Verify tools and authenticate locally

```bash
terraform -version          # >= 1.7.0
gcloud config set project fleet-anagram-244304

# Grants Terraform local Application Default Credentials (ADC)
gcloud auth application-default login
```

### 2.2 Create the remote Terraform state bucket (one-time)

Terraform needs a dedicated GCS bucket to store `.tfstate` files with versioning enabled (so you can recover state if anything goes wrong). Run this once per GCP project:

```bash
PROJECT_ID="fleet-anagram-244304"
REGION="us-central1"
TFSTATE_BUCKET="${PROJECT_ID}-tfstate"

gcloud storage buckets create "gs://${TFSTATE_BUCKET}" \
  --project="${PROJECT_ID}" \
  --location="${REGION}" \
  --uniform-bucket-level-access \
  --public-access-prevention

gcloud storage buckets update "gs://${TFSTATE_BUCKET}" --versioning
```

### 2.3 Create local gitignored config files per stack

Never commit `backend.hcl` or `terraform.tfvars` (both are in `.gitignore`). Copy from the `.example` templates:

```bash
for stack in 01-foundation 02-rental-tabular; do
  cp "infra/terraform/stacks/${stack}/backend.hcl.example" \
     "infra/terraform/stacks/${stack}/backend.hcl"
  cp "infra/terraform/stacks/${stack}/terraform.tfvars.example" \
     "infra/terraform/stacks/${stack}/terraform.tfvars"
done
```

*(Optional)* To enable the monthly billing budget alert in `01-foundation/terraform.tfvars`, look up your billing account ID via `gcloud billing accounts list` and set `billing_account_id`.

---

## 3. First-Time Apply & Day-to-Day Workflow

Always review the `plan` diff before applying, especially watching for **`-/+` (destroy and recreate)** on stateful resources like GCS buckets.

### 3.1 Apply `01-foundation` first

```bash
# Local format & static validation (from repo root, no GCP calls needed)
make tf-fmt
make tf-validate

# Plan & apply foundation resources (APIs, WIF, SAs, Artifact Registry, GCS bucket)
cd infra/terraform/stacks/01-foundation
terraform init -backend-config=backend.hcl
terraform plan -out=tfplan
terraform apply tfplan
rm -f tfplan
```

### 3.2 Bootstrap initial model artifact & container image (fresh project only)

Because `02-rental-tabular` deploys `rental-prediction-api:latest` with a `/health/ready` startup probe that requires a loaded model from GCS, a **fresh project** must seed the initial model and push the initial container image **before** applying `02-rental-tabular`:

```bash
# Run from repo root
BUCKET=$(cd infra/terraform/stacks/01-foundation && terraform output -raw artifacts_bucket_name)
AR_URL=$(cd infra/terraform/stacks/01-foundation && terraform output -raw artifact_registry_url)

# 1. Train & upload initial model + production_baseline.json to GCS
uv run python workloads/rental_tabular/scripts/train_orchestrator.py \
  --model-type both \
  --n-trials 20 \
  --data-path workloads/rental_tabular/data/rent_apartments.csv \
  --registry-path "gs://${BUCKET}/rental_tabular" \
  --promote-baseline

# 2. Build & push the initial lean serving image to Artifact Registry
gcloud auth configure-docker us-central1-docker.pkg.dev --quiet
docker build -f workloads/rental_tabular/Dockerfile -t "${AR_URL}/rental-prediction-api:latest" .
docker push "${AR_URL}/rental-prediction-api:latest"
```

*(Optional)* Pin `model_name` and `model_version` from `artifacts/training_report.json` in `02-rental-tabular/terraform.tfvars` so the initial Cloud Run revision is pinned from day one (all subsequent CI rollouts automatically resolve and pin `MODEL_NAME` + `MODEL_VERSION` per revision).

### 3.3 Apply `02-rental-tabular`

```bash
cd infra/terraform/stacks/02-rental-tabular
terraform init -backend-config=backend.hcl
terraform plan -out=tfplan
terraform apply tfplan
rm -f tfplan
```

### Reading a `terraform plan` diff
- `+` **create** — new resource will be created in GCP.
- `~` **update in-place** — safe modification without replacing the resource.
- `-` **destroy** — resource will be deleted.
- `-/+` **replace** — resource will be destroyed and recreated (pause and double-check before typing `yes` on buckets, Artifact Registry, or WIF pools!).

---

## 4. Importing Pre-Existing GCP Resources

If you already deployed to `fleet-anagram-244304` before PR 2, GCP already has an Artifact Registry repo (`ml-models`) and a Cloud Run service (`rental-prediction-api`). Importing tells Terraform *"adopt this existing GCP resource into state instead of trying to create a duplicate."*

### In `01-foundation` (Artifact Registry `ml-models`)

```bash
cd infra/terraform/stacks/01-foundation
terraform init -backend-config=backend.hcl
terraform import module.artifact_registry.google_artifact_registry_repository.this \
  projects/fleet-anagram-244304/locations/us-central1/repositories/ml-models

# Verify plan shows only expected updates (e.g., adding cleanup policies/labels)
terraform plan
```

### In `02-rental-tabular` (Cloud Run `rental-prediction-api`)

```bash
cd infra/terraform/stacks/02-rental-tabular
terraform init -backend-config=backend.hcl
terraform import module.rental_api.google_cloud_run_v2_service.this \
  projects/fleet-anagram-244304/locations/us-central1/services/rental-prediction-api

terraform plan
```

---

## 5. Connecting Terraform Outputs to GitHub Actions (WIF)

After applying `01-foundation`, read its outputs:

```bash
cd infra/terraform/stacks/01-foundation
terraform output
```

Add these **Repository Variables** in GitHub (`Settings → Secrets and variables → Actions → Variables`):

| GitHub Variable | Value from `terraform output` |
|---|---|
| `GCP_PROJECT_ID` | `fleet-anagram-244304` |
| `GCP_REGION` | `us-central1` |
| `GCP_WIF_PROVIDER` | `wif_provider_name` |
| `GCP_DEPLOYER_SA` | `deployer_sa_email` *(scoped strictly to `refs/heads/main`)* |
| `GCP_TF_PLANNER_SA` | `terraform_planner_sa_email` *(optional: read-only PR plans)* |
| `GCP_TFSTATE_BUCKET` | `fleet-anagram-244304-tfstate` *(optional: read-only PR plans)* |
| `GCP_BILLING_ACCOUNT_ID` | Your billing account ID *(optional, if budget alert is enabled in `01-foundation`)* |

Then **delete the legacy `GCP_SA_KEY` secret** in GitHub Secrets and disable/delete the old key in GCP IAM.

### Triggering model updates safely

When you train and upload a new candidate model with `train_orchestrator.py --registry-path "gs://${BUCKET}/rental_tabular" --promote-baseline`, existing Cloud Run revisions remain pinned to their previously verified `MODEL_NAME` and `MODEL_VERSION`. Trigger `Deploy Rental API to Cloud Run (WIF + Canary)` (or pass explicit `model_name`/`model_version` inputs) to deploy a new canary revision pinned to the candidate artifact, run authenticated `/health/ready` + `/predict` smoke tests at 0% traffic, and promote or roll back code and model atomically.

### Optional: enabling read-only PR `terraform plan` in CI

`.github/workflows/infra-terraform.yml` always runs `fmt` and `validate` on PRs with zero credentials. `01-foundation` provisions a dedicated read-only `terraform-planner` SA (`roles/viewer` + `roles/iam.securityReviewer`). To enable live PR `terraform plan -lock=false` previews, grant that SA **read-only** `roles/storage.objectViewer` on your bootstrap `tfstate` bucket (never `objectAdmin`—PRs must not be able to overwrite state):

```bash
PLANNER_SA=$(cd infra/terraform/stacks/01-foundation && terraform output -raw terraform_planner_sa_email)
gcloud storage buckets add-iam-policy-binding "gs://fleet-anagram-244304-tfstate" \
  --member="serviceAccount:${PLANNER_SA}" \
  --role="roles/storage.objectViewer"
```

Then set `GCP_TF_PLANNER_SA` and `GCP_TFSTATE_BUCKET` (plus `GCP_BILLING_ACCOUNT_ID` if you enabled the budget alert) in GitHub Repository Variables.

---

## 6. How Terraform and CI Coexist on Cloud Run

`02-rental-tabular` deliberately configures:

```hcl
lifecycle {
  ignore_changes = [
    template[0].containers[0].image,
    template[0].containers[0].env,
    traffic,
    client,
    client_version,
  ]
}
```

- **Terraform owns the service shell:** runtime SA, memory/CPU limits, scaling bounds, `/health/ready` + `/health/live` probes, base `MODEL_REGISTRY_URI`, IAM invokers (including `github-deployer` for private smoke tests), and 5xx alert policies.
- **GitHub Actions (`deploy.yml`) owns releases:** building immutable SHA images, resolving and pinning `MODEL_NAME` + `MODEL_VERSION` per revision, deploying `--no-traffic --tag canary`, running IAM-authenticated smoke tests, tagging `:latest` only after verification, and shifting traffic.

This avoids the classic CI/Terraform tug-of-war where `terraform apply` accidentally reverts a newer Cloud Run image or overrides a live canary traffic split.

---

## 7. Safe Teardown & Cost Control

To tear down a workload stack without touching core IAM, WIF, or GCS artifacts:

```bash
cd infra/terraform/stacks/02-rental-tabular
terraform destroy
```

Never run `terraform destroy` inside `01-foundation` unless you intend to decommission the entire GCP environment (the artifacts bucket sets `force_destroy = false` as an extra safeguard against deleting versioned models).

---

## 8. Troubleshooting Cheat Sheet

| Error | Cause & Fix |
|---|---|
| `Error 409: resource already exists` | Resource was created manually before Terraform. Run `terraform import` (Section 4). |
| `Error acquiring the state lock` | A previous `apply` crashed mid-run or another run is active. Confirm no other run is active, then run `terraform force-unlock <LOCK_ID>`. |
| `Error 403: API ... has not been used in project` | Newly enabled GCP APIs take ~30–60s to propagate. Wait a minute and re-run `terraform apply`. |
| `Could not find default credentials` | Local ADC expired. Run `gcloud auth application-default login`. |
| Provider lockfile hash mismatch on Linux CI | Refresh cross-platform hashes: `terraform providers lock -platform=darwin_arm64 -platform=linux_amd64`. |

# Terraform Infrastructure (`infra/terraform/`)

GCP Infrastructure as Code organized into reusable `modules/` and blast-radius/cost-isolated `stacks/`.

```text
infra/terraform/
├── modules/
│   ├── artifact_registry/    # Docker Artifact Registry + cleanup policies
│   ├── budget_alert/         # Cloud Billing monthly budget alert
│   ├── cloud_run_service/    # Cloud Run v2 service shell + probes + IAM
│   ├── gcs_bucket/           # Versioned GCS bucket + lifecycle rules
│   └── wif_github/           # GitHub Actions OIDC Workload Identity Federation
└── stacks/
    ├── 01-foundation/        # APIs, WIF, least-privilege SAs, AR, GCS, Secret Manager, budget
    └── 02-rental-tabular/    # Cloud Run service (rental-prediction-api) + 5xx alert policy
```

## Quick Commands

```bash
# Format & static validation (from repo root, no GCP credentials required)
make tf-fmt
make tf-validate

# Plan & apply a stack (after one-time bootstrap)
cd infra/terraform/stacks/01-foundation
terraform init -backend-config=backend.hcl
terraform plan -out=tfplan
terraform apply tfplan
```

For full step-by-step bootstrap, `terraform import` for existing resources, GitHub WIF variable wiring, and troubleshooting, see [docs/terraform-operations.md](../../docs/terraform-operations.md).

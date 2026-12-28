locals {
  common_labels = {
    managed_by = "terraform"
    stack      = "01-foundation"
    project    = "shipping-ai-gcp"
  }

  required_apis = toset([
    "artifactregistry.googleapis.com",
    "billingbudgets.googleapis.com",
    "iam.googleapis.com",
    "iamcredentials.googleapis.com",
    "logging.googleapis.com",
    "monitoring.googleapis.com",
    "run.googleapis.com",
    "secretmanager.googleapis.com",
    "storage.googleapis.com",
    "sts.googleapis.com",
  ])

  artifacts_bucket_name = coalesce(var.artifacts_bucket_name, "${var.project_id}-ml-artifacts")
}

data "google_project" "current" {
  project_id = var.project_id
}

resource "google_project_service" "required" {
  for_each = local.required_apis

  project            = var.project_id
  service            = each.value
  disable_on_destroy = false
}

# ---------------------------------------------------------------------------
# Dedicated Service Accounts (Least Privilege & Separation of Duties)
# ---------------------------------------------------------------------------

resource "google_service_account" "github_deployer" {
  project      = var.project_id
  account_id   = "github-deployer"
  display_name = "GitHub Actions CI/CD Deployer (main only)"
  description  = "Impersonated via WIF from refs/heads/main only to push images and roll out Cloud Run revisions"

  depends_on = [google_project_service.required]
}

resource "google_service_account" "terraform_planner" {
  project      = var.project_id
  account_id   = "terraform-planner"
  display_name = "GitHub Actions Terraform PR Planner (read-only)"
  description  = "Read-only SA impersonated via WIF on PRs to run terraform plan -lock=false"

  depends_on = [google_project_service.required]
}

resource "google_service_account" "rental_runtime" {
  project      = var.project_id
  account_id   = "rental-tabular-runtime"
  display_name = "Rental Tabular Cloud Run Runtime"
  description  = "Least-privilege runtime identity for the rental-prediction-api Cloud Run service"

  depends_on = [google_project_service.required]
}

# ---------------------------------------------------------------------------
# Workload Identity Federation (replaces static GCP_SA_KEY secrets)
# ---------------------------------------------------------------------------

module "wif_github" {
  source = "../../modules/wif_github"

  project_id        = var.project_id
  github_repository = var.github_repository
  service_account_bindings = {
    deployer = {
      service_account_id = google_service_account.github_deployer.name
      allowed_ref        = "refs/heads/main"
    }
    tf_planner = {
      service_account_id = google_service_account.terraform_planner.name
      allowed_ref        = null
    }
  }

  depends_on = [google_project_service.required]
}

# ---------------------------------------------------------------------------
# Artifact Registry & Versioned GCS Artifacts Bucket
# ---------------------------------------------------------------------------

module "artifact_registry" {
  source = "../../modules/artifact_registry"

  project_id    = var.project_id
  region        = var.region
  repository_id = var.artifact_registry_repo_id
  labels        = local.common_labels

  depends_on = [google_project_service.required]
}

module "artifacts_bucket" {
  source = "../../modules/gcs_bucket"

  project_id  = var.project_id
  bucket_name = local.artifacts_bucket_name
  location    = upper(var.region)
  labels      = local.common_labels

  depends_on = [google_project_service.required]
}

# ---------------------------------------------------------------------------
# Secret Manager Placeholder (runtime config/API keys without git secrets)
# ---------------------------------------------------------------------------

resource "google_secret_manager_secret" "rental_api_config" {
  project   = var.project_id
  secret_id = "rental-api-config"
  labels    = local.common_labels

  replication {
    auto {}
  }

  depends_on = [google_project_service.required]
}

# ---------------------------------------------------------------------------
# Scoped IAM Bindings
# ---------------------------------------------------------------------------

# Deployer SA (refs/heads/main only): push images to ml-models repo only
resource "google_artifact_registry_repository_iam_member" "deployer_ar_writer" {
  project    = var.project_id
  location   = var.region
  repository = module.artifact_registry.repository_id
  role       = "roles/artifactregistry.writer"
  member     = "serviceAccount:${google_service_account.github_deployer.email}"
}

# Deployer SA: read-only access to artifacts bucket so deploy.yml can resolve & pin
# model_name/model_version from production_baseline.json onto each immutable revision
resource "google_storage_bucket_iam_member" "deployer_artifacts_viewer" {
  bucket = module.artifacts_bucket.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.github_deployer.email}"
}

# Deployer SA: deploy Cloud Run revisions & update traffic splits
resource "google_project_iam_member" "deployer_run_developer" {
  project = var.project_id
  role    = "roles/run.developer"
  member  = "serviceAccount:${google_service_account.github_deployer.email}"
}

# Deployer SA: may attach ONLY the rental runtime SA to Cloud Run revisions (not project-wide)
resource "google_service_account_iam_member" "deployer_act_as_rental_runtime" {
  service_account_id = google_service_account.rental_runtime.name
  role               = "roles/iam.serviceAccountUser"
  member             = "serviceAccount:${google_service_account.github_deployer.email}"
}

# Terraform Planner SA (read-only PR plans): inspect resources & IAM policies without write access
resource "google_project_iam_member" "planner_viewer" {
  project = var.project_id
  role    = "roles/viewer"
  member  = "serviceAccount:${google_service_account.terraform_planner.email}"
}

resource "google_project_iam_member" "planner_security_reviewer" {
  project = var.project_id
  role    = "roles/iam.securityReviewer"
  member  = "serviceAccount:${google_service_account.terraform_planner.email}"
}

# Runtime SA: read-only access to model artifacts bucket
resource "google_storage_bucket_iam_member" "rental_runtime_artifacts_viewer" {
  bucket = module.artifacts_bucket.name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.rental_runtime.email}"
}

# Runtime SA: read its own Secret Manager secret
resource "google_secret_manager_secret_iam_member" "rental_runtime_secret_accessor" {
  project   = var.project_id
  secret_id = google_secret_manager_secret.rental_api_config.secret_id
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.rental_runtime.email}"
}

# Runtime SA: emit structured logs & metrics
resource "google_project_iam_member" "rental_runtime_log_writer" {
  project = var.project_id
  role    = "roles/logging.logWriter"
  member  = "serviceAccount:${google_service_account.rental_runtime.email}"
}

resource "google_project_iam_member" "rental_runtime_metric_writer" {
  project = var.project_id
  role    = "roles/monitoring.metricWriter"
  member  = "serviceAccount:${google_service_account.rental_runtime.email}"
}

# ---------------------------------------------------------------------------
# FinOps: Billing Budget Alert (enabled when billing_account_id is provided)
# ---------------------------------------------------------------------------

module "budget_alert" {
  count  = var.billing_account_id != "" ? 1 : 0
  source = "../../modules/budget_alert"

  billing_account_id       = var.billing_account_id
  project_number           = data.google_project.current.number
  monthly_budget_amount    = var.monthly_budget_amount
  currency_code            = var.currency_code
  notification_channel_ids = var.notification_channel_ids

  depends_on = [google_project_service.required]
}

data "terraform_remote_state" "foundation" {
  backend = "gcs"

  config = {
    bucket = var.tfstate_bucket
    prefix = var.foundation_state_prefix
  }
}

locals {
  common_labels = {
    managed_by = "terraform"
    stack      = "02-rental-tabular"
    workload   = "rental-tabular"
  }

  artifact_registry_url   = data.terraform_remote_state.foundation.outputs.artifact_registry_url
  artifacts_bucket_name   = data.terraform_remote_state.foundation.outputs.artifacts_bucket_name
  deployer_sa_email       = data.terraform_remote_state.foundation.outputs.deployer_sa_email
  rental_runtime_sa_email = data.terraform_remote_state.foundation.outputs.rental_runtime_sa_email
  initial_image           = coalesce(var.initial_image, "${local.artifact_registry_url}/${var.service_name}:latest")

  base_env_vars = {
    PYTHONUNBUFFERED   = "1"
    LOG_FORMAT         = "json"
    LOG_LEVEL          = var.log_level
    MODEL_REGISTRY_URI = "gs://${local.artifacts_bucket_name}/${var.model_registry_prefix}"
  }

  pinned_model_env_vars = merge(
    var.model_name != "" ? { MODEL_NAME = var.model_name } : {},
    var.model_version != "" ? { MODEL_VERSION = var.model_version } : {},
  )
}

module "rental_api" {
  source = "../../modules/cloud_run_service"

  project_id            = var.project_id
  region                = var.region
  service_name          = var.service_name
  image                 = local.initial_image
  service_account_email = local.rental_runtime_sa_email
  min_instances         = var.min_instances
  max_instances         = var.max_instances
  allow_unauthenticated = var.allow_unauthenticated
  # Always allow github-deployer to invoke the service so authenticated canary smoke tests
  # succeed even when allow_unauthenticated = false.
  invoker_members     = distinct(concat(var.invoker_members, ["serviceAccount:${local.deployer_sa_email}"]))
  startup_probe_path  = "/health/ready"
  liveness_probe_path = "/health/live"
  labels              = local.common_labels
  env_vars            = merge(local.base_env_vars, local.pinned_model_env_vars)
}

resource "google_monitoring_alert_policy" "rental_api_5xx" {
  project      = var.project_id
  display_name = "Cloud Run 5xx Spike - ${var.service_name}"
  combiner     = "OR"

  conditions {
    display_name = "5xx responses > 5 in 5m"

    condition_threshold {
      filter          = "resource.type = \"cloud_run_revision\" AND resource.labels.service_name = \"${module.rental_api.service_name}\" AND metric.type = \"run.googleapis.com/request_count\" AND metric.labels.response_code_class = \"5xx\""
      duration        = "0s"
      comparison      = "COMPARISON_GT"
      threshold_value = 5

      aggregations {
        alignment_period     = "300s"
        per_series_aligner   = "ALIGN_SUM"
        cross_series_reducer = "REDUCE_SUM"
      }

      trigger {
        count = 1
      }
    }
  }

  notification_channels = var.notification_channel_ids

  documentation {
    mime_type = "text/markdown"
    content   = "Cloud Run service `${module.rental_api.service_name}` emitted >5 HTTP 5xx responses over a 5-minute window. Inspect Cloud Logging (`severity>=ERROR`) and recent canary revisions."
  }
}

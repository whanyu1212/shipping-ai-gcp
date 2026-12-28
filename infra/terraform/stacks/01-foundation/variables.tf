variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "Default GCP region for regional resources"
  type        = string
  default     = "us-central1"
}

variable "github_repository" {
  description = "GitHub repository allowed to authenticate via WIF (owner/repo)"
  type        = string
  default     = "whanyu1212/shipping-ai-gcp"
}

variable "artifact_registry_repo_id" {
  description = "Docker Artifact Registry repository ID"
  type        = string
  default     = "ml-models"
}

variable "artifacts_bucket_name" {
  description = "Optional globally unique GCS bucket name for ML artifacts (defaults to <project_id>-ml-artifacts)"
  type        = string
  default     = null
}

variable "billing_account_id" {
  description = "Optional GCP Billing Account ID (012345-6789AB-CDEF01). Leave empty to skip budget alert creation."
  type        = string
  default     = ""
}

variable "monthly_budget_amount" {
  description = "Monthly budget alert threshold in currency_code units"
  type        = number
  default     = 50
}

variable "currency_code" {
  description = "ISO-4217 currency code for billing budget"
  type        = string
  default     = "USD"
}

variable "notification_channel_ids" {
  description = "Optional Cloud Monitoring notification channels for budget alerts"
  type        = list(string)
  default     = []
}

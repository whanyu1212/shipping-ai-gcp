variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "GCP region for Cloud Run"
  type        = string
  default     = "us-central1"
}

variable "tfstate_bucket" {
  description = "GCS bucket storing Terraform remote state (used to read 01-foundation outputs)"
  type        = string
}

variable "foundation_state_prefix" {
  description = "GCS state prefix for 01-foundation stack"
  type        = string
  default     = "terraform/state/01-foundation"
}

variable "service_name" {
  description = "Cloud Run service name"
  type        = string
  default     = "rental-prediction-api"
}

variable "initial_image" {
  description = "Initial container image URI (defaults to <artifact_registry_url>/rental-prediction-api:latest)"
  type        = string
  default     = null
}

variable "model_registry_prefix" {
  description = "Prefix inside the artifacts bucket where rental_tabular models are stored"
  type        = string
  default     = "rental_tabular"
}

variable "model_name" {
  description = "Optional pinned model name for initial revision (subsequent revisions pinned by deploy.yml)"
  type        = string
  default     = ""
}

variable "model_version" {
  description = "Optional pinned model version for initial revision (subsequent revisions pinned by deploy.yml)"
  type        = string
  default     = ""
}

variable "log_level" {
  description = "Application log level"
  type        = string
  default     = "INFO"
}

variable "min_instances" {
  description = "Minimum warm Cloud Run instances (0 = scale to zero)"
  type        = number
  default     = 0
}

variable "max_instances" {
  description = "Maximum autoscaled Cloud Run instances"
  type        = number
  default     = 5
}

variable "allow_unauthenticated" {
  description = "Allow public HTTP invocation (set false in PR 5 once fronted by IAM-authed LLM Gateway)"
  type        = bool
  default     = true
}

variable "invoker_members" {
  description = "Additional IAM principals allowed to invoke the Cloud Run service"
  type        = list(string)
  default     = []
}

variable "notification_channel_ids" {
  description = "Optional Cloud Monitoring notification channel resource names for 5xx alerts"
  type        = list(string)
  default     = []
}

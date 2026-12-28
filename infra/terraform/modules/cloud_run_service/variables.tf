variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "Cloud Run region"
  type        = string
}

variable "service_name" {
  description = "Cloud Run service name"
  type        = string
}

variable "image" {
  description = "Initial container image URI (subsequent rollouts managed by CI canary workflow)"
  type        = string
}

variable "service_account_email" {
  description = "Dedicated runtime service account email"
  type        = string
}

variable "container_port" {
  description = "Port exposed by the container"
  type        = number
  default     = 8000
}

variable "cpu" {
  description = "CPU limit per instance"
  type        = string
  default     = "2"
}

variable "memory" {
  description = "Memory limit per instance"
  type        = string
  default     = "2Gi"
}

variable "cpu_idle" {
  description = "Throttle CPU outside request handling (request-based billing)"
  type        = bool
  default     = true
}

variable "startup_cpu_boost" {
  description = "Allocate extra CPU during container startup to reduce cold starts"
  type        = bool
  default     = true
}

variable "min_instances" {
  description = "Minimum warm instances (0 enables scale-to-zero)"
  type        = number
  default     = 0
}

variable "max_instances" {
  description = "Maximum autoscaled instances"
  type        = number
  default     = 5
}

variable "concurrency" {
  description = "Maximum concurrent requests per container instance"
  type        = number
  default     = 40
}

variable "timeout_seconds" {
  description = "Request timeout in seconds"
  type        = number
  default     = 60
}

variable "env_vars" {
  description = "Plaintext environment variables passed to the container"
  type        = map(string)
  default     = {}
}

variable "startup_probe_path" {
  description = "HTTP path for Cloud Run startup probe (must return 2xx only when model is ready)"
  type        = string
  default     = "/health/ready"
}

variable "startup_probe_initial_delay_seconds" {
  description = "Seconds to wait before first startup probe"
  type        = number
  default     = 5
}

variable "liveness_probe_path" {
  description = "HTTP path for Cloud Run liveness probe"
  type        = string
  default     = "/health/live"
}

variable "ingress" {
  description = "Cloud Run ingress setting"
  type        = string
  default     = "INGRESS_TRAFFIC_ALL"
}

variable "allow_unauthenticated" {
  description = "Grant roles/run.invoker to allUsers (set false for IAM-authenticated internal services)"
  type        = bool
  default     = false
}

variable "invoker_members" {
  description = "IAM members granted roles/run.invoker (e.g., serviceAccount:llm-gateway@...)"
  type        = list(string)
  default     = []
}

variable "deletion_protection" {
  description = "Protect service against accidental terraform destroy"
  type        = bool
  default     = false
}

variable "labels" {
  description = "Labels applied to the Cloud Run service"
  type        = map(string)
  default     = {}
}

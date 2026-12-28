variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "region" {
  description = "Artifact Registry location/region"
  type        = string
}

variable "repository_id" {
  description = "Artifact Registry repository ID"
  type        = string
}

variable "description" {
  description = "Human-readable description of the repository"
  type        = string
  default     = "Docker container images for shipping-ai-gcp workloads"
}

variable "untagged_retention_days" {
  description = "Days before untagged image manifests are deleted"
  type        = number
  default     = 14
}

variable "keep_recent_count" {
  description = "Minimum number of most recent versions to keep per package"
  type        = number
  default     = 10
}

variable "labels" {
  description = "Labels applied to the repository"
  type        = map(string)
  default     = {}
}

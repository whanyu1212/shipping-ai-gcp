variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "pool_id" {
  description = "Workload Identity Pool ID (4-32 lowercase alphanumeric/hyphens)"
  type        = string
  default     = "github-actions-pool"
}

variable "pool_display_name" {
  description = "Human-readable display name for the Workload Identity Pool"
  type        = string
  default     = "GitHub Actions Pool"
}

variable "provider_id" {
  description = "Workload Identity Provider ID within the pool"
  type        = string
  default     = "github-oidc"
}

variable "github_repository" {
  description = "GitHub repository allowed to impersonate service accounts (format: owner/repo)"
  type        = string
}

variable "service_account_bindings" {
  description = "Map of WIF impersonation bindings. Set allowed_ref (e.g. refs/heads/main) to restrict privileged SAs to a specific Git ref; set null only for read-only PR SAs."
  type = map(object({
    service_account_id = string
    allowed_ref        = optional(string)
  }))
}

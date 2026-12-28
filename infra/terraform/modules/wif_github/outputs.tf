output "pool_name" {
  description = "Full resource name of the Workload Identity Pool"
  value       = google_iam_workload_identity_pool.this.name
}

output "provider_name" {
  description = "Full resource name of the OIDC Provider (pass to google-github-actions/auth workload_identity_provider)"
  value       = google_iam_workload_identity_pool_provider.github.name
}

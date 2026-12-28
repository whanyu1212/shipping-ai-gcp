output "wif_provider_name" {
  description = "Full WIF provider resource name — store in GitHub repo variable GCP_WIF_PROVIDER"
  value       = module.wif_github.provider_name
}

output "deployer_sa_email" {
  description = "GitHub Actions deployer SA email (refs/heads/main only) — store in GitHub repo variable GCP_DEPLOYER_SA"
  value       = google_service_account.github_deployer.email
}

output "terraform_planner_sa_email" {
  description = "Read-only Terraform PR planner SA email — store in GitHub repo variable GCP_TF_PLANNER_SA"
  value       = google_service_account.terraform_planner.email
}

output "rental_runtime_sa_email" {
  description = "Least-privilege runtime SA email for workloads/rental_tabular"
  value       = google_service_account.rental_runtime.email
}

output "artifact_registry_url" {
  description = "Docker Artifact Registry base URL"
  value       = module.artifact_registry.repository_url
}

output "artifacts_bucket_name" {
  description = "Versioned GCS bucket name for ML model artifacts"
  value       = module.artifacts_bucket.name
}

output "artifacts_bucket_url" {
  description = "GCS URI for ML model artifacts bucket"
  value       = module.artifacts_bucket.url
}

output "repository_id" {
  description = "Artifact Registry repository ID"
  value       = google_artifact_registry_repository.this.repository_id
}

output "name" {
  description = "Full resource name of the Artifact Registry repository"
  value       = google_artifact_registry_repository.this.name
}

output "repository_url" {
  description = "Docker registry base URL (e.g., us-central1-docker.pkg.dev/project/repo)"
  value       = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.this.repository_id}"
}

output "service_name" {
  description = "Cloud Run service name"
  value       = google_cloud_run_v2_service.this.name
}

output "service_uri" {
  description = "HTTPS endpoint URL of the Cloud Run service"
  value       = google_cloud_run_v2_service.this.uri
}

output "service_id" {
  description = "Full resource ID of the Cloud Run service"
  value       = google_cloud_run_v2_service.this.id
}

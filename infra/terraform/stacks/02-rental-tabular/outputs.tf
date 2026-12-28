output "service_name" {
  description = "Cloud Run service name"
  value       = module.rental_api.service_name
}

output "service_uri" {
  description = "Cloud Run HTTPS endpoint URL"
  value       = module.rental_api.service_uri
}

output "model_registry_uri" {
  description = "Configured GCS Model Registry URI"
  value       = "gs://${local.artifacts_bucket_name}/${var.model_registry_prefix}"
}

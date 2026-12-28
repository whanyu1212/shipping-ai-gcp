output "name" {
  description = "GCS bucket name"
  value       = google_storage_bucket.this.name
}

output "url" {
  description = "GCS bucket URI (gs://...)"
  value       = google_storage_bucket.this.url
}

output "self_link" {
  description = "Self link of the GCS bucket"
  value       = google_storage_bucket.this.self_link
}

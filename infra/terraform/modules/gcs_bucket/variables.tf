variable "project_id" {
  description = "GCP project ID"
  type        = string
}

variable "bucket_name" {
  description = "Globally unique GCS bucket name"
  type        = string
}

variable "location" {
  description = "Bucket region or multi-region (e.g., US-CENTRAL1)"
  type        = string
}

variable "storage_class" {
  description = "GCS storage class"
  type        = string
  default     = "STANDARD"
}

variable "enable_versioning" {
  description = "Enable object versioning for model artifact reproducibility and rollback"
  type        = bool
  default     = true
}

variable "noncurrent_version_retention_days" {
  description = "Days to retain noncurrent object versions before deletion"
  type        = number
  default     = 30
}

variable "num_newer_versions" {
  description = "Minimum number of newer versions before noncurrent versions are eligible for deletion"
  type        = number
  default     = 5
}

variable "force_destroy" {
  description = "Allow Terraform destroy on non-empty buckets (keep false for production)"
  type        = bool
  default     = false
}

variable "labels" {
  description = "Labels applied to the bucket"
  type        = map(string)
  default     = {}
}

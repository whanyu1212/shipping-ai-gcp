variable "billing_account_id" {
  description = "GCP Cloud Billing Account ID (format: 012345-6789AB-CDEF01)"
  type        = string
}

variable "project_number" {
  description = "Numeric GCP project number to scope the budget alert"
  type        = string
}

variable "display_name" {
  description = "Display name for the Cloud Billing budget"
  type        = string
  default     = "shipping-ai-gcp-monthly-budget"
}

variable "monthly_budget_amount" {
  description = "Monthly budget cap in whole currency units"
  type        = number
  default     = 50
}

variable "currency_code" {
  description = "ISO-4217 currency code"
  type        = string
  default     = "USD"
}

variable "threshold_percents" {
  description = "Fractional spend thresholds that trigger alerts (e.g., 0.5 = 50%)"
  type        = list(number)
  default     = [0.5, 0.9, 1.0]
}

variable "notification_channel_ids" {
  description = "Optional Cloud Monitoring notification channel resource names"
  type        = list(string)
  default     = []
}

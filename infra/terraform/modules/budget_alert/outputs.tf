output "budget_id" {
  description = "Cloud Billing budget resource ID"
  value       = google_billing_budget.this.id
}

output "budget_name" {
  description = "Cloud Billing budget resource name"
  value       = google_billing_budget.this.name
}

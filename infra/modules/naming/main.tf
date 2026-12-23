variable "environment" {
  type = string
}

output "deployment_name" {
  value = "campusshuttle-${var.environment}"
}

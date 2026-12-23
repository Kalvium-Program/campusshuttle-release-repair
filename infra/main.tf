terraform {
  required_version = ">= 1.9, < 2.0"
}

variable "environment" {
  type = string
}

module "naming" {
  source      = "./modules/naming"
  environment = "dev"
}

output "deployment_name" {
  value = module.naming.deployment_name
}

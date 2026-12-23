run "staging_uses_input" {
  command = plan

  variables {
    environment = "staging"
  }

  assert {
    condition     = output.deployment_name == "campusshuttle-staging"
    error_message = "The staging plan must use the staging input."
  }
}

run "production_uses_input" {
  command = plan

  variables {
    environment = "production"
  }

  assert {
    condition     = output.deployment_name == "campusshuttle-production"
    error_message = "The production plan must use the production input."
  }
}

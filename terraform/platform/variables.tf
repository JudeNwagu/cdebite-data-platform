variable "aws_region" {
  description = "AWS region for CDEBite infrastructure."

  type    = string
  default = "eu-central-1"
}

variable "project_name" {
  description = "CDEBite project identifier."

  type    = string
  default = "cdebite"

  validation {
    condition     = can(regex("^[a-z0-9-]+$", var.project_name))
    error_message = "Project name must contain only lowercase letters, numbers, and hyphens."
  }
}



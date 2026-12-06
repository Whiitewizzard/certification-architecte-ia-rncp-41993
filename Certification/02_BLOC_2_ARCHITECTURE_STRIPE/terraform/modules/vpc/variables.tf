variable "project" {
  description = "Project name prefix"
  type        = string
}

variable "environment" {
  description = "Environment (dev/staging/prod)"
  type        = string
}

variable "cidr_block" {
  description = "CIDR block for the VPC"
  type        = string
  default     = "10.42.0.0/16"
}

variable "azs" {
  description = "List of 3 availability zones (Multi-AZ requirement)"
  type        = list(string)

  validation {
    condition     = length(var.azs) == 3
    error_message = "VPC requires exactly 3 AZs for Multi-AZ resilience."
  }
}

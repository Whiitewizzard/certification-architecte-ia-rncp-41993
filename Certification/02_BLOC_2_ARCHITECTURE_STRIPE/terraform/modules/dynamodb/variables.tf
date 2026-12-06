variable "project" {
  type        = string
  description = "Project name prefix"
}

variable "environment" {
  type        = string
  description = "Environment"
}

variable "table_name" {
  type        = string
  description = "Table name suffix (full name = project-environment-table_name)"
  default     = "fraud-features"
}

variable "enable_pitr" {
  type        = bool
  description = "Enable Point-In-Time Recovery (recommended for prod)"
  default     = true
}

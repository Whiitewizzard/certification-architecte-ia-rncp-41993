variable "project" {
  type        = string
  description = "Project name prefix"
}

variable "environment" {
  type        = string
  description = "Environment"
}

variable "vpc_id" {
  type        = string
  description = "VPC ID where Aurora is deployed"
}

variable "subnet_ids" {
  type        = list(string)
  description = "Database subnet IDs (3 AZs required)"

  validation {
    condition     = length(var.subnet_ids) >= 3
    error_message = "Aurora Multi-AZ requires at least 3 subnets in 3 different AZs."
  }
}

variable "allowed_cidr_blocks" {
  type        = list(string)
  description = "CIDR blocks allowed to connect to Aurora (typically private app subnets)"
}

variable "instance_class" {
  type        = string
  description = "DB instance class"
  default     = "db.r6g.2xlarge"
}

variable "replica_count" {
  type        = number
  description = "Number of read replicas (writer is additional)"
  default     = 2
}

variable "database_name" {
  type        = string
  description = "Initial database name"
  default     = "fraud_ledger"
}

variable "master_username" {
  type        = string
  description = "Master DB username"
  default     = "stripe_admin"
}

variable "backup_retention_days" {
  type        = number
  description = "Automated backup retention (days)"
  default     = 7
}

variable "engine_version" {
  type        = string
  description = "Aurora PostgreSQL engine version"
  default     = "15.4"
}

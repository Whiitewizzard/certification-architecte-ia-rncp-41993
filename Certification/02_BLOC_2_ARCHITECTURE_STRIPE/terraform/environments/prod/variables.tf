# ============================================================
# Project-level variables
# ============================================================

variable "project" {
  description = "Project identifier (used as resource name prefix + tag)"
  type        = string
  default     = "stripe-ai"
}

variable "environment" {
  description = "Deployment environment (dev / staging / prod)"
  type        = string
  default     = "prod"
}

variable "owner" {
  description = "Team or person responsible for these resources"
  type        = string
  default     = "platform-team"
}

variable "aws_region" {
  description = "AWS region for primary deployment (data residency EU)"
  type        = string
  default     = "eu-west-3"

  validation {
    condition     = contains(["eu-west-3", "eu-central-1", "eu-west-1"], var.aws_region)
    error_message = "aws_region must be an EU region for GDPR compliance."
  }
}

# ============================================================
# Networking
# ============================================================

variable "vpc_cidr" {
  description = "CIDR block for the main VPC"
  type        = string
  default     = "10.42.0.0/16"
}

variable "availability_zones" {
  description = "List of 3 AZs for Multi-AZ resilience"
  type        = list(string)
  default     = ["eu-west-3a", "eu-west-3b", "eu-west-3c"]

  validation {
    condition     = length(var.availability_zones) == 3
    error_message = "Multi-AZ resilience requires exactly 3 availability zones."
  }
}

# ============================================================
# Aurora
# ============================================================

variable "aurora_instance_class" {
  description = "Instance class for Aurora writer + replicas"
  type        = string
  default     = "db.r6g.2xlarge"
}

variable "aurora_replica_count" {
  description = "Number of Aurora read replicas (writer is additional)"
  type        = number
  default     = 2
}

# ============================================================
# Lambda (fraud scoring)
# ============================================================

variable "lambda_memory_mb" {
  description = "Memory allocated to the fraud scoring Lambda function (MB)"
  type        = number
  default     = 512
}

variable "lambda_provisioned_concurrency" {
  description = "Pre-warmed Lambda executors to guarantee p99 < 100ms"
  type        = number
  default     = 50
}

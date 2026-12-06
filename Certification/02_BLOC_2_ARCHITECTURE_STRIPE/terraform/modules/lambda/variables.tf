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
  description = "VPC ID (Lambda runs in VPC to access Aurora privately)"
}

variable "subnet_ids" {
  type        = list(string)
  description = "Private subnet IDs where Lambda ENIs are attached"
}

variable "dynamodb_table_name" {
  type        = string
  description = "DynamoDB feature store table name (passed as env var)"
}

variable "dynamodb_table_arn" {
  type        = string
  description = "DynamoDB table ARN (used in IAM policy)"
}

variable "s3_lake_bucket_arn" {
  type        = string
  description = "S3 Data Lake bucket ARN (used in IAM policy)"
}

variable "memory_mb" {
  type        = number
  description = "Memory allocation in MB (128-10240)"
  default     = 512

  validation {
    condition     = var.memory_mb >= 128 && var.memory_mb <= 10240
    error_message = "Lambda memory must be between 128 and 10240 MB."
  }
}

variable "timeout_sec" {
  type        = number
  description = "Function timeout in seconds (max 900)"
  default     = 10
}

variable "provisioned_concurrency" {
  type        = number
  description = "Number of pre-warmed executors (0 = disabled)"
  default     = 50
}

variable "runtime" {
  type        = string
  description = "Lambda runtime"
  default     = "python3.12"
}

variable "architecture" {
  type        = string
  description = "CPU architecture (arm64 = Graviton, -20% cost)"
  default     = "arm64"

  validation {
    condition     = contains(["arm64", "x86_64"], var.architecture)
    error_message = "architecture must be arm64 or x86_64."
  }
}

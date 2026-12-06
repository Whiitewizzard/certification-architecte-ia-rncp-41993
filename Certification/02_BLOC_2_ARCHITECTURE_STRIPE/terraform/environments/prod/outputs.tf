# ============================================================
# Root outputs — exposed for operators + downstream integrations
# ============================================================

output "vpc_id" {
  description = "ID of the main VPC"
  value       = module.vpc.vpc_id
}

output "aurora_cluster_endpoint" {
  description = "Aurora writer endpoint (DNS)"
  value       = module.aurora.cluster_endpoint
  sensitive   = false
}

output "aurora_reader_endpoint" {
  description = "Aurora read-only replicas endpoint (load-balanced DNS)"
  value       = module.aurora.reader_endpoint
}

output "dynamodb_table_name" {
  description = "DynamoDB feature store table name"
  value       = module.dynamodb.table_name
}

output "s3_lake_bucket_name" {
  description = "S3 Data Lake bucket name (versioned + Object Lock)"
  value       = module.s3_lake.bucket_name
}

output "lambda_function_name" {
  description = "Fraud scoring Lambda function name"
  value       = module.lambda.function_name
}

output "lambda_function_arn" {
  description = "Fraud scoring Lambda function ARN (invoke via API Gateway)"
  value       = module.lambda.function_arn
}

output "iam_lambda_role_arn" {
  description = "IAM role assumed by the fraud scoring Lambda"
  value       = module.iam.lambda_execution_role_arn
}

output "table_name" {
  description = "DynamoDB fraud features table name"
  value       = aws_dynamodb_table.features.name
}

output "table_arn" {
  description = "DynamoDB table ARN"
  value       = aws_dynamodb_table.features.arn
}

output "stream_arn" {
  description = "DynamoDB stream ARN (for Lambda trigger)"
  value       = aws_dynamodb_table.features.stream_arn
}

output "kms_key_arn" {
  description = "ARN of the KMS CMK encrypting the table"
  value       = aws_kms_key.dynamodb.arn
}

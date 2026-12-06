output "function_name" {
  description = "Fraud scoring Lambda function name"
  value       = aws_lambda_function.fraud_scoring.function_name
}

output "function_arn" {
  description = "Lambda function ARN (unqualified)"
  value       = aws_lambda_function.fraud_scoring.arn
}

output "alias_arn" {
  description = "Alias 'live' ARN (invoke via this for stable PC targeting)"
  value       = aws_lambda_alias.live.arn
}

output "role_arn" {
  description = "IAM role ARN assumed by the function"
  value       = aws_iam_role.lambda.arn
}

output "log_group_name" {
  description = "CloudWatch log group name"
  value       = aws_cloudwatch_log_group.lambda.name
}

output "lambda_execution_role_arn" {
  description = "ARN of the Lambda execution role for fraud scoring"
  value       = aws_iam_role.lambda_execution.arn
}

output "lambda_execution_role_name" {
  description = "Name of the Lambda execution role"
  value       = aws_iam_role.lambda_execution.name
}

output "cluster_endpoint" {
  description = "Aurora cluster writer endpoint (DNS)"
  value       = aws_rds_cluster.aurora.endpoint
}

output "reader_endpoint" {
  description = "Aurora cluster reader endpoint (load-balanced across replicas)"
  value       = aws_rds_cluster.aurora.reader_endpoint
}

output "cluster_identifier" {
  description = "Aurora cluster identifier"
  value       = aws_rds_cluster.aurora.cluster_identifier
}

output "database_name" {
  description = "Initial database name"
  value       = aws_rds_cluster.aurora.database_name
}

output "master_secret_arn" {
  description = "ARN of the Secrets Manager secret storing the master credentials"
  value       = aws_secretsmanager_secret.master.arn
  sensitive   = true
}

output "kms_key_arn" {
  description = "ARN of the KMS CMK encrypting Aurora data"
  value       = aws_kms_key.aurora.arn
}

output "security_group_id" {
  description = "Aurora security group ID"
  value       = aws_security_group.aurora.id
}

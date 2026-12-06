output "bucket_name" {
  description = "Data Lake bucket name"
  value       = aws_s3_bucket.lake.id
}

output "bucket_arn" {
  description = "Data Lake bucket ARN"
  value       = aws_s3_bucket.lake.arn
}

output "logs_bucket_name" {
  description = "Access logs bucket name"
  value       = aws_s3_bucket.logs.id
}

output "kms_key_arn" {
  description = "ARN of the KMS CMK encrypting the Data Lake"
  value       = aws_kms_key.s3.arn
}

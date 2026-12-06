# Module `iam`

Baseline IAM roles & policies.

## Current scope

- `lambda_execution` role for the fraud scoring Lambda (basic exec + VPC access + X-Ray trace)

## Extension points

Not implemented in this MVP but typical production additions:
- `aurora_monitoring` role (RDS Enhanced Monitoring)
- `sagemaker_training` role (S3 read + ECR pull + CloudWatch write)
- `ec2_bastion` role (SSM Session Manager, no SSH keys)
- Permissions boundary attached to all developer-created roles
- SCP (Service Control Policies) at the AWS Organization level

## Principle

**One role per service, scoped to the exact actions it needs.** No `*:*`, ever.

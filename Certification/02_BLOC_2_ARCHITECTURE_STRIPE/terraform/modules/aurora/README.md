# Module `aurora`

Aurora PostgreSQL Multi-AZ cluster for the OLTP ledger.

## Design

- **1 writer + N read replicas** (default 2) across 3 AZs → failover < 60s, RPO = 0
- **KMS CMK encryption at-rest** (customer-managed, rotated annually)
- **Master password in Secrets Manager** (not in Terraform state — the lifecycle `ignore_changes` lets a rotation Lambda replace it)
- **IAM database authentication** enabled (passwordless app connections possible)
- **Performance Insights + Enhanced Monitoring** for observability
- **Deletion protection ON** in prod (set to `false` manually for cleanup)

## Compliance

- PCI-DSS: encryption at-rest + in-transit (TLS), audit logs to CloudWatch, Secrets Manager rotation
- GDPR: EU region only (enforced upstream), crypto-shredding via KMS key disable

## Trade-offs

- `db.r6g.2xlarge` × 3 instances ≈ $1 650 / month (OnDemand). Reserved Instances 3y = -40%.
- Backup retention 7 days (minimum for PCI-DSS). Snapshot export to S3 for longer archives.

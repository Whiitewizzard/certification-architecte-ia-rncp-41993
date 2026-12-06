# Module `s3-lake`

S3 Data Lake with tiered storage, Object Lock, versioning.

## Design

- **Lifecycle policy** : Standard → Standard-IA at 30d → Glacier Deep Archive at 90d
- **Object Lock COMPLIANCE mode** — 7 years retention, immutable even by root (audit WORM)
- **Versioning** enabled with 90-day non-current version expiry
- **CMK encryption** with bucket keys enabled (reduces KMS calls by ~95%)
- **Separate access logs bucket** (same project, no self-logging infinite loop)
- **Public access fully blocked** at account + bucket level

## Compliance

- PCI-DSS § 10 : audit log immutability via Object Lock
- GDPR : crypto-shredding via KMS key disable (purges all encrypted content effectively)
- EU AI Act : 7-year retention of model decisions for explainability requests

## Cost

- ~ $420 / month for 50 TB total (10 TB Standard + 20 TB IA + 20 TB Glacier DA)
- Object Lock has no additional storage cost but blocks `terraform destroy` (expected behaviour for compliance)

# Module `lambda`

Fraud scoring Lambda function — the critical path of the platform.

## Design

- **Runtime** Python 3.12 on **Arm64 Graviton** (-20% vs x86 for same perf)
- **Memory** 512 MB (profiling actual = p99 at ~180 MB)
- **VPC** attached to private app subnets to reach Aurora privately (no internet)
- **Provisioned Concurrency 50** on `live` alias to guarantee p99 < 100 ms
- **X-Ray** active tracing for distributed observability
- **CloudWatch log group** explicit with 30-day retention (vs default 14d from the service)

## IAM scope (least privilege)

- `dynamodb:GetItem` / `BatchGetItem` / `Query` on fraud features table **only**
- `s3:PutObject` on `audit/*` prefix of Data Lake **only** (for SHAP log immutability)
- `xray:PutTraceSegments` for observability

No `s3:Get*`, no `dynamodb:PutItem`, no wildcard — if the function is compromised, blast radius stays minimal.

## Deploy pattern

The function is published (`publish = true`), creating an immutable version. The `live` alias always points to the latest published version; Provisioned Concurrency attaches to the alias so a `terraform apply` of a new version keeps PC warm without downtime.

For canary deploys use `aws_lambda_alias` `routing_config` block (not included here, add in production).

## Cost

~ $6 400 / month at 13 Mrd invocations, 50 ms × 512 MB × Arm. Main FinOps levers:
- Batching 10 tx per invocation → -90% requests
- Memory reduction to 256 MB if profiling allows → -50% compute

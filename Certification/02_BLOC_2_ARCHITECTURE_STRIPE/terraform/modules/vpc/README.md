# Module `vpc`

Networking foundation for the Stripe AI platform.

## Design

- **3 AZ layout** for AZ-level fault tolerance (eu-west-3a/b/c)
- **3 subnet tiers**:
  - `public/`  (/24) — ALB, NAT GW, bastion if any
  - `private/` (/20) — Lambda, ECS, EC2 (compute layer)
  - `database/` (/24) — Aurora, ElastiCache (isolated, no 0.0.0.0/0 route)
- **1 NAT Gateway per AZ** for AZ-fault isolation (vs single NAT = single point of failure)
- **VPC Flow Logs → CloudWatch** (90-day retention) required for GuardDuty + PCI-DSS audit

## CIDR plan (default 10.42.0.0/16)

| Tier | AZ-a | AZ-b | AZ-c |
|---|---|---|---|
| public | 10.42.0.0/24 | 10.42.1.0/24 | 10.42.2.0/24 |
| private | 10.42.16.0/20 | 10.42.32.0/20 | 10.42.48.0/20 |
| database | 10.42.10.0/24 | 10.42.11.0/24 | 10.42.12.0/24 |

## Trade-offs

- 3 NAT GW = ~$100/month vs 1 NAT ~$33/month, but a single NAT is a single AZ dependency.
- Flow Logs to CloudWatch adds ~$5-15/month depending on traffic — needed for compliance.

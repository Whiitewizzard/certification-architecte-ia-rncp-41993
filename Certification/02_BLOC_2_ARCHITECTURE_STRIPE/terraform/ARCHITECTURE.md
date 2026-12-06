# Architecture — Stripe AI Infrastructure

Document d'architecture détaillant les choix de design, les trade-offs et le lien avec les livrables de certification Jedha Bloc 2.

---

## 🎯 Contexte

- **Workload** : scoring de fraude temps réel pour les transactions Stripe
- **Volumétrie** : 5 000 tx/s en moyenne, 50 000 tx/s en pic (Black Friday)
- **SLA** : latence p99 < 100 ms sur l'inference
- **Contraintes réglementaires** : PCI-DSS niveau 1, GDPR, EU AI Act (haut risque), DORA

---

## 🧩 Architecture logique

![Architecture logique](./docs/stripe_logical.png)

### 3 mondes de données

| Monde | Service AWS | Pattern d'accès |
|---|---|---|
| **OLTP** | Aurora PostgreSQL | ACID multi-lignes, 5k-50k tx/s |
| **OLAP** | Redshift Serverless (hors scope MVP IaC) | Agrégations BI, 100 Go actifs |
| **Lake / ML** | S3 + EMR + SageMaker | Scan batch, 2 To/mois ingestion |

### 2 pipelines IA (séparation stricte training / inference)

- **Inference temps réel** : API Gateway → Lambda (PC 50) → DynamoDB (features) → décision
- **Training batch** : S3 → GPU SageMaker (hebdo) → Model Registry → déploiement

---

## 🏗️ Architecture physique AWS

![Architecture physique](./docs/stripe_physical.png)

### Région primaire : `eu-west-3` (Paris)

**Subnets publics** (`/24` × 3 AZ) : CloudFront + WAF + Shield Advanced (hors scope MVP IaC), API Gateway.

**Subnets privés app** (`/20` × 3 AZ) : Lambda (VPC-attached), ECS/EC2 futures extensions.

**Subnets database** (`/24` × 3 AZ) : Aurora Multi-AZ, aucune route 0.0.0.0/0, isolation stricte.

**NAT Gateways** : 1 par AZ (fault isolation) — pas de single NAT GW.

### Région DR : `eu-central-1` (Frankfurt) — hors scope MVP IaC

- Aurora Global Database (réplication async < 1 s)
- S3 Cross-Region Replication
- DynamoDB Global Tables
- Route 53 health checks pour basculement DNS

---

## 🔐 Souveraineté & chiffrement

| Mesure | Implémentation Terraform |
|---|---|
| **Régions UE strict** | Validation sur `var.aws_region` dans `environments/prod/variables.tf` |
| **KMS Customer Managed** | 3 CMK dédiées (Aurora, DynamoDB, S3) + rotation automatique annuelle |
| **Bucket policies** | S3 public access block au niveau bucket (dans `modules/s3-lake`) |
| **Object Lock WORM** | 7 ans en mode COMPLIANCE (impossible à lever même par root) |
| **Secrets Manager** | Master password Aurora généré + chiffré CMK |
| **IAM moindre privilège** | 1 rôle par service, actions scopées à l'ARN exact |
| **VPC Flow Logs** | Activés sur le VPC, 90 jours de rétention CloudWatch |

---

## ⚡ Résilience à 3 niveaux

### AZ-level

- Aurora Multi-AZ (3 instances sur 3 AZ) → failover automatique < 60 s, RPO = 0
- NAT Gateway 1 par AZ → pas de SPOF réseau
- Database subnets dans 3 AZ distinctes

### Region-level (hors scope MVP IaC, prévu en Phase 2)

- Aurora Global Database → RPO < 1 s cross-region
- S3 CRR vers Frankfurt → RPO < 15 min
- DynamoDB Global Tables → multi-master
- RTO cible : 15 min via Route 53 health checks

### Application-level

- Lambda scale automatique 0 → 10 000 exécutions concurrentes
- Provisioned Concurrency 50 → p99 < 100 ms garanti
- DynamoDB On-Demand → absorption automatique des pics

---

## 💰 Choix FinOps intégrés

- **Lambda Arm64 (Graviton)** par défaut → -20 % vs x86
- **Aurora Reserved Instances 3 ans** possibles → -40 % (à activer après validation 1 mois d'OnDemand)
- **S3 Lifecycle automatique** → tiering Standard → IA → Glacier Deep Archive à 30 j / 90 j
- **DynamoDB On-Demand** → pas de surprovisioning, pay-per-request
- **Bucket Keys S3** activées → -95 % sur les appels KMS

Voir [Stripe_Step6_Security_Cost.docx](../Stripe_Step6_Security_Cost.docx) section D pour les leviers FinOps détaillés (-37 % de potentiel total).

---

## 🌱 Choix GreenOps intégrés

- **Région eu-west-3 Paris** → 85 % énergies bas carbone (mix RTE 2023)
- **Lambda Arm64** → ~ 2× efficience énergétique vs x86
- **S3 Lifecycle Glacier Deep Archive** à 90 j → -95 % énergie storage sur data cold
- **Aurora Enhanced Monitoring** + Performance Insights → base pour right-sizing hebdomadaire via AWS Compute Optimizer

---

## 🚧 Scope MVP (actuel) vs Phase 2 (hors scope)

| Composant | MVP IaC | Phase 2 |
|---|---|---|
| VPC + réseau | ✅ | — |
| IAM baseline | ✅ | + Permissions Boundaries + SCP |
| Aurora Multi-AZ | ✅ | + Aurora Global DB (DR) |
| DynamoDB | ✅ | + Global Tables (DR) |
| S3 Data Lake | ✅ | + CRR vers Frankfurt |
| Lambda fraud scoring | ✅ | + API Gateway + Lambda layer modèle |
| CloudFront + WAF + Shield | ❌ | ✅ |
| SageMaker Training + Inference | ❌ | ✅ (modules séparés) |
| Kinesis Streams + Firehose | ❌ | ✅ |
| EMR Serverless + Glue | ❌ | ✅ |
| Route 53 + ACM | ❌ | ✅ |

Le MVP couvre les **6 modules critiques** demandés dans la certification Bloc 2. Les composants Phase 2 sont documentés mais pas automatisés — ce choix est assumé pour la cert (scope lisible en 3h de code vs 2 semaines pour le full).

---

## 📚 Références croisées

- [sizing_table.md](../sizing_table.md) — spécifications techniques Tasks 1-6
- [Stripe_Step6_Security_Cost.docx](../Stripe_Step6_Security_Cost.docx) — analyse complète coûts + compliance
- [Pitch Deck](../Pitch/Stripe_Pitch_Deck_10slides.pptx) — présentation jury 5 min

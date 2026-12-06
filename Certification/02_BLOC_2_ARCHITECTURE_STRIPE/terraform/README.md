# Stripe AI Infrastructure — Terraform

Infrastructure as Code (IaC) pour la plateforme de **fraud scoring temps réel** de Stripe, livrée dans le cadre de la **certification Jedha RNCP 41993 — Architecte IA (Bloc 2)**.

Déploie en ~ 15 min un socle AWS **production-grade** en région `eu-west-3` (Paris) : VPC Multi-AZ, Aurora PostgreSQL, DynamoDB feature store, S3 Data Lake WORM, Lambda fraud scoring Graviton avec Provisioned Concurrency, et IAM baseline.

> 📄 Documentation complémentaire : voir [ARCHITECTURE.md](./ARCHITECTURE.md) pour le détail des choix de design.

---

## 🏗️ Architecture déployée

```
┌─────────────────────────────────────────────────────────────┐
│                    AWS Region : eu-west-3                    │
│                                                              │
│  ┌─────────┐   ┌──────────┐   ┌───────────┐   ┌──────────┐  │
│  │   VPC   │──▶│  Lambda  │──▶│ DynamoDB  │   │ S3 Lake  │  │
│  │ 3 AZ    │   │ Graviton │   │ On-Demand │   │ Object   │  │
│  │ 3 NAT   │   │ PC=50    │   │ Streams   │   │ Lock 7y  │  │
│  └─────────┘   └──────────┘   └───────────┘   └──────────┘  │
│                      │                                       │
│                      ▼                                       │
│                ┌──────────┐                                  │
│                │  Aurora  │                                  │
│                │ Multi-AZ │                                  │
│                │ KMS CMK  │                                  │
│                └──────────┘                                  │
│                                                              │
│  IAM : 1 rôle par service, moindre privilège, MFA           │
└─────────────────────────────────────────────────────────────┘
```

| Module | Rôle | Ressources clés |
|---|---|---|
| [`vpc/`](./modules/vpc/) | Réseau isolé 3-AZ | VPC, 9 subnets (public/private/db), 3 NAT GW, Flow Logs |
| [`iam/`](./modules/iam/) | Baseline rôles | Rôle Lambda, assume-role policies |
| [`aurora/`](./modules/aurora/) | OLTP PostgreSQL | Cluster Multi-AZ, KMS CMK, Secrets Manager, Performance Insights |
| [`dynamodb/`](./modules/dynamodb/) | Feature store ML | Table On-Demand, Streams, PITR, TTL |
| [`s3-lake/`](./modules/s3-lake/) | Data Lake WORM | Lifecycle Standard→IA→Glacier, Object Lock 7y, CMK |
| [`lambda/`](./modules/lambda/) | Fraud scoring | Python 3.12 Arm64, PC 50, X-Ray, VPC-attached |

---

## 📋 Prérequis

- **Terraform** `>= 1.9.0` ([install guide](https://developer.hashicorp.com/terraform/install))
- **AWS CLI v2** configuré ([install guide](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html))
- **Credentials AWS** avec permissions pour créer : VPC, RDS, DynamoDB, S3, Lambda, IAM, KMS, Secrets Manager, CloudWatch
- **Compte AWS** dans une région EU (data residency GDPR)
- (Optionnel) **make** pour les commandes raccourcies — voir [Makefile](./Makefile)

### Vérifier l'install

```bash
terraform version    # expected: Terraform v1.9.x
aws sts get-caller-identity   # expected: your account ID + user ARN
```

---

## 🚀 Démarrage rapide

### 1. Cloner le repo

```bash
git clone https://github.com/Whiitewizzard/stripe-architecture-terraform.git
cd stripe-architecture-terraform
```

### 2. Configurer les variables

```bash
cd environments/prod
cp terraform.tfvars.example terraform.tfvars
# Édite terraform.tfvars si tu veux changer la région, les tailles d'instance, etc.
```

### 3. Initialiser Terraform

```bash
terraform init
# Télécharge les providers (aws, random, archive)
# Prépare les modules locaux
```

### 4. Prévisualiser ce qui sera créé (sans toucher à AWS)

```bash
terraform plan -out=plan.out
```

### 5. Appliquer (créer les ressources — ⚠️ COÛT)

```bash
terraform apply plan.out
# ~ 15 min pour tout provisionner (Aurora est le plus long : ~ 10 min)
```

### 6. Récupérer les endpoints

```bash
terraform output
# aurora_cluster_endpoint = "stripe-ai-prod-aurora.cluster-xyz.eu-west-3.rds.amazonaws.com"
# dynamodb_table_name     = "stripe-ai-prod-fraud-features"
# ...
```

### 7. Détruire (⚠️ non-réversible)

```bash
# Désactive d'abord deletion_protection sur Aurora :
# modules/aurora/main.tf → deletion_protection = false
terraform apply   # pour appliquer le changement
terraform destroy  # pour tout détruire
# ⚠️ S3 Object Lock bloquera la destruction des buckets du Data Lake (comportement attendu, c'est de la conformité PCI-DSS).
```

### Alternative : via Makefile

```bash
make help     # liste des targets
make init     # terraform init
make plan     # terraform plan
make apply    # terraform apply (avec confirmation)
make destroy  # terraform destroy (avec confirmation)
```

---

## 💰 Coût estimé

Ce stack déployé **tourne environ 480 €/jour** si laissé actif (OnDemand) :

| Service | Coût mensuel |
|---|---|
| Aurora PostgreSQL (3× `db.r6g.2xlarge` Multi-AZ) | ~ 3 100 € |
| Lambda (13 Mrd invocations + PC 50) | ~ 7 650 € |
| DynamoDB On-Demand (10 Mrd reads + 500M writes) | ~ 1 160 € |
| NAT Gateways (3× AZ) | ~ 100 € |
| S3 Data Lake (50 TB tiered) | ~ 385 € |
| Divers (KMS, Secrets Manager, CloudWatch, etc.) | ~ 150 € |
| **Total mensuel approx.** | **~ 12 545 €** |

> ⚠️ **Pour un test uniquement**, utilise `terraform plan` sans `apply`, ou commence par un sous-ensemble (ex. ne garde que VPC + IAM + S3) pour un coût < 10 €/mois.

Voir [sizing_table.md](../sizing_table.md) Task 6 pour l'analyse FinOps complète + leviers d'optim (-37% possibles).

---

## 🔐 Sécurité & conformité

Les choix d'infrastructure respectent par défaut :

- **PCI-DSS v4.0 niveau 1** : chiffrement at-rest CMK, TLS 1.3 in-transit, isolation réseau VPC, audit logs CloudTrail-ready
- **GDPR / RGPD** : region EU uniquement (validation Terraform), bucket policies interdisant transferts hors UE
- **EU AI Act (haut risque)** : S3 Object Lock pour la traçabilité des décisions ML sur 7 ans
- **DORA** : Multi-AZ pour la résilience financière, backups automatiques, Secrets Manager rotation

Zéro ressource publique par défaut. Toute dérogation nécessite un merge PR + approbation.

---

## 🤖 CI/CD

[![Terraform CI](https://github.com/Whiitewizzard/stripe-architecture-terraform/actions/workflows/terraform-plan.yml/badge.svg)](https://github.com/Whiitewizzard/stripe-architecture-terraform/actions/workflows/terraform-plan.yml)

Le pipeline GitHub Actions ([`.github/workflows/terraform-plan.yml`](./.github/workflows/terraform-plan.yml)) exécute à chaque PR :

1. **`terraform fmt`** — vérifie le formatage
2. **`terraform init`** — télécharge providers + modules
3. **`terraform validate`** — vérifie la syntaxe HCL
4. **`terraform plan`** — simule le changement (en commentaire PR)
5. **`tflint`** — lint rules AWS best practices

Pour un vrai `plan` contre AWS, remplacer les credentials fake par l'OIDC via `aws-actions/configure-aws-credentials`.

---

## 📂 Structure du repo

```
.
├── environments/
│   └── prod/                # Composition racine (prod)
│       ├── main.tf          # Orchestre les 6 modules
│       ├── variables.tf
│       ├── outputs.tf
│       ├── versions.tf      # Provider versions (pinned)
│       ├── backend.tf       # Backend remote S3 (commenté)
│       └── terraform.tfvars.example
├── modules/
│   ├── vpc/                 # Réseau 3-AZ
│   ├── iam/                 # Rôles baseline
│   ├── aurora/              # OLTP PostgreSQL Multi-AZ
│   ├── dynamodb/            # Feature store
│   ├── s3-lake/             # Data Lake WORM
│   └── lambda/              # Fraud scoring Lambda
│       └── lambda_src/
│           └── handler.py   # Placeholder Python
├── docs/                    # Documents additionnels
├── .github/workflows/
│   └── terraform-plan.yml   # CI
├── .gitignore
├── LICENSE
├── Makefile
├── README.md                # ce fichier
└── ARCHITECTURE.md          # choix de design détaillés
```

---

## 📚 Références

- **Pitch oral** : [Stripe_Pitch_Deck_10slides.pptx](../Pitch/Stripe_Pitch_Deck_10slides.pptx)
- **Analyse coûts & compliance** : [Stripe_Step6_Security_Cost.docx](../Stripe_Step6_Security_Cost.docx)
- **AWS Pricing Calculator** (preuve) : [Share link](https://calculator.aws/#/estimate?id=d572da359a8474f2d8faf1029b54f0bbbfa6bbf5)
- **Vidéo démo** : [Stripe_IaC_Video_Script.md](./docs/Stripe_IaC_Video_Script.md)

---

## 📝 Licence

MIT © 2026 Arnaud Hoarau — projet pédagogique Jedha RNCP 41993.
Non endossé par Stripe. Voir [LICENSE](./LICENSE).

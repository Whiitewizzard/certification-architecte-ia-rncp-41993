# Bloc 2 — AI Data Architecture Design and Deployment

**Cas d'étude : Stripe — Architecture cloud souveraine pour le fraud scoring**

Candidat : **Arnaud Hoarau**
Certification : **Jedha — RNCP 41993 Architecte en Intelligence Artificielle (Niveau 7)**
Soutenance : **Décembre 2026** (5 min présentation + 15 min Q&A)

---

## 🎯 Résumé exécutif

Architecture data et calcul conçue pour le système anti-fraude de Stripe en région Europe, dimensionnée pour **5 000 à 50 000 transactions par seconde** (pic Black Friday), avec un SLA de latence **p99 inférieur à 100 millisecondes**. Déploiement **AWS eu-west-3 Paris** avec disaster recovery warm standby à **eu-central-1 Frankfurt**.

### Chiffres clés

| Indicateur | Valeur |
|---|---|
| Coût mensuel actuel | **20 500 €/mois** (246 000 €/an) |
| Potentiel optimisé | **12 900 €/mois** (−37 % via 5 leviers FinOps) |
| Latence p99 | **< 100 ms** (SLA business) |
| Résilience | RPO 5 min / RTO 15 min (mesuré 12 min) |
| Empreinte carbone | **−50 %** vs us-east-1 |
| Compliance | PCI-DSS v4.0 niveau 1 · RGPD · EU AI Act · DORA · ISO 27001 |

### Principe structurant

**3 mondes de données** (OLTP Aurora, OLAP Redshift, Lake S3) reliés par **2 chemins IA strictement séparés** (inférence temps réel, training batch hebdomadaire).

---

## 📁 Structure des livrables

```
final/
├── 00_Executive_Summary.docx + .pdf         # Synthèse ~5 pages
├── 01_Architecture_Logique.drawio.png + .xml     # Schéma logique 7 étages (Draw.IO)
├── 01b_Architecture_Physique.drawio.xml     # Schéma physique AWS (VPC, 3 AZ, DR Frankfurt)
├── 02_OLTP_ERD.drawio.png + .xml            # ERD Aurora PostgreSQL · 12 tables
├── 03_OLAP_Schema.drawio.png + .xml         # Star Schema Redshift · 3 faits × 8 dims
├── 04_NoSQL_Model.drawio.png + .xml         # DynamoDB · 5 tables + access patterns
├── 05_Data_Pipeline_Architecture.docx + .pdf     # Pipeline 5 étages (ingestion → consommation)
├── 06_Security_Compliance_Plan.docx + .pdf       # Sécurité 3 couches + 5 cadres + FinOps
├── 07_ML_Integration_Strategy.docx + .pdf        # 2 chemins IA + MLflow + AI Ethics Review
├── 08_SQL_NoSQL_Queries.docx + .pdf              # 17 requêtes OLTP/OLAP/NoSQL (documentation)
├── 09_Presentation_Stripe.pptx + .pdf       # Deck 7 slides (5 min soutenance)
├── 08a_Queries.sql                          # 11 requêtes PostgreSQL exécutables (6 OLTP + 5 OLAP)
├── 08b_Queries_DynamoDB.py                  # 6 requêtes DynamoDB exécutables (boto3 + PartiQL)
├── 10_Estimation_AWS_Pricing/               # AWS Pricing Calculator (PDF + CSV + JSON)
└── README.md                                # Ce fichier
```

---

## 📋 Détail des livrables

### 00 — Executive Summary

Synthèse de 5 pages présentant l'architecture, les 3 arbitrages techniques clés (Lambda vs ECS · Aurora vs DynamoDB · pgvector vs service dédié), les 3 niveaux de résilience, et le coût mensuel optimisé.

### 01 — Architecture Logique

Schéma en 7 étages produit sur Draw.IO : Ingestion → OLTP → OLAP → Data Lake NoSQL → Training path → Inference path → Monitoring transverse. 4 types de flux colorés (streaming, CDC, batch, flux applicatif).

### 02 — OLTP ERD (Aurora PostgreSQL)

Modèle Entity-Relationship complet des **12 tables** du ledger financier : customers, accounts, payment_methods, balances, transactions (append-only, partition mensuelle), idempotency_keys (anti double-débit TTL 24h), charges, refunds, disputes, fraud_scores avec embedding `pgvector VECTOR(128) HNSW` pour similarity search (tenu jusqu'à 50 millions de vecteurs, bascule Weaviate au-delà), payouts, webhook_deliveries.

### 03 — OLAP Star Schema (Redshift Serverless)

Modèle dimensionnel **3 faits × 8 dimensions** :
- **Faits** : `fact_transactions`, `fact_fraud_decisions`, `fact_chargebacks`
- **Dimensions** : customer, merchant, date, time, currency, payment_method, fraud_reason, model_version
- **SCD Type 2** sur `dim_customer`, `dim_merchant`, `dim_currency` (FX quotidien)
- Alimenté en **CDC via AWS DMS depuis Aurora** (micro-batches 5 min)

### 04 — NoSQL Model (DynamoDB)

**5 tables** en Single-Table Design :
- `features_online` (principale) : lookup < 10 ms pour l'inférence
- `inference_cache`, `3ds_challenges` (caches ambre avec TTL)
- `device_fingerprints`, `clickstream_events` (contexte comportemental)

Panneau latéral documente **10 access patterns** avec latences cibles.

### 05 — Data Pipeline Architecture

Pipeline en **5 étages** : Ingestion (5 sources) → Transport (CDC AWS DMS + Kinesis) → Transformation (Data Lake S3 Medallion Bronze/Silver/Gold) → Stockage (Aurora + Redshift + DynamoDB + S3) → Consommation.

Orchestration **Airflow MWAA** (batch nocturne) + **EventBridge** (événementiel). Traçabilité **OpenLineage v1** pour DORA Article 15.

### 06 — Security, Compliance & Analyse des Coûts

- **Sécurité en 3 couches** : périmètre (Shield + WAF + CloudFront), identité/chiffrement (KMS CMK Stripe-importées + IAM + Secrets Manager), détection/audit (CloudTrail + GuardDuty + Object Lock WORM 7 ans)
- **5 cadres réglementaires** : PCI-DSS v4.0 niveau 1, RGPD, EU AI Act (Article 27), DORA, ISO 27001
- **Analyse coûts** : AWS Pricing Calculator (share link public), top 5 drivers, 5 leviers FinOps chiffrés (−37 %)
- **GreenOps** : méthodologie scope 2, mix RTE eu-west-3 à 45 g CO₂/kWh

### 07 — ML Integration Strategy

Stratégie d'intégration des modèles ML :
- Séparation stricte des **2 chemins** (inférence temps réel vs training batch hebdo GPU g5.xlarge)
- Feature stores **online (DynamoDB)** et **offline (S3 Parquet)**
- **Model Registry** SageMaker + MLflow + Weights & Biases
- **AI Ethics Review humaine** (EU AI Act Article 27) : 5 rôles, revue à chaque promotion `@champion`
- **Fallback rule-based** activable en 60 s (couvre 85 % des cas)
- **Drift monitoring Evidently AI** : PSI > 0,20 → bascule automatique sur fallback

### 08 — SQL / NoSQL Queries

**17 requêtes concrètes** validant les 3 mondes de données :
- **6 requêtes OLTP** : idempotency, balance, pgvector similarity, update post-scoring, vélocité anti-fraude, chargeback rate
- **5 requêtes OLAP** : volume CFO, precision/recall modèle, top chargebacks, drift detection, comparaison SCD2 Black Friday
- **6 requêtes NoSQL** : lookup features, batch re-scoring, timeline customer, 3DS complete conditional, PartiQL, scan audit

### Présentation

**Deck de 7 slides** calibré pour 5 minutes de soutenance, charte Stripe (fond blanc, navy `#0A122A`, accent violet `#635BFF`, Montserrat).

---

## 🏆 Compétences RNCP 41993 Bloc 2 couvertes

| Compétence | Livrable principal |
|---|---|
| Concevoir architecture data multi-sources | 01, 02, 03, 04, 05 |
| Modéliser OLTP, OLAP et NoSQL | 02, 03, 04, 08 |
| Dimensionner le compute (temps réel + batch) | 05, 07, pptx |
| Garantir sécurité et compliance | 06 |
| Industrialiser (IaC Terraform) | 06 (section IaC), code `terraform/` externe |
| Intégrer ML et gouvernance IA | 07 |
| Optimiser coûts et impact carbone | 06 (FinOps + GreenOps) |

---

## 🛠️ Stack technique

**Cloud** : AWS (eu-west-3 Paris primaire, eu-central-1 Frankfurt DR)
**Compute** : Lambda (Provisioned Concurrency 50, Graviton Arm), SageMaker (training GPU g5.xlarge Spot)
**Data** : Aurora PostgreSQL Multi-AZ avec `pgvector` HNSW, Redshift Serverless, DynamoDB On-Demand avec Streams, S3 Medallion (Bronze/Silver/Gold)
**Streaming** : Kinesis Data Streams, Kinesis Firehose, AWS DMS Serverless
**Orchestration** : Amazon MWAA (Airflow), EventBridge, Step Functions
**ML** : SageMaker Model Registry, MLflow, Weights & Biases, Evidently AI
**Sécurité** : KMS CMK (importées par Stripe), Shield Advanced, WAF OWASP, GuardDuty, CloudTrail, Object Lock WORM 7 ans
**IaC** : Terraform (6 modules production-grade) — déploiement complet en 40 minutes depuis un compte vierge
**CI/CD** : GitHub Actions (terraform fmt + validate + plan à chaque PR)

---

## 📎 Annexes externes (non incluses dans ce dossier `final/`)

- **Code Terraform complet** : `../terraform/` (6 modules + docs)
- **Estimation AWS Pricing Calculator** : `10_Estimation_AWS_Pricing/` (PDF + CSV + JSON)
- **Pitch oral + Q&A préparées** : `../Pitch/` (script 5 min, 14 Q&A pour 15 min jury)

---

## 📌 Lien soutenance

- Format épreuve : 5 min présentation + 15 min Q&A (20 min total)
- Référentiel : RNCP 41993 Architecte en Intelligence Artificielle
- Organisme certificateur : Jedha Bootcamp (France Compétences)

---

*Dernière mise à jour : Décembre 2026*

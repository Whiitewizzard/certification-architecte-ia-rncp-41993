# Certification Architecte en Intelligence Artificielle (RNCP 41993 — Niveau 7)

Dépôt officiel des livrables et projets techniques présentés dans le cadre de la certification professionnelle d'**Architecte en Intelligence Artificielle (RNCP 41993 — Niveau 7 / Bac+5)** délivrée par **Jedha Bootcamp** (France Compétences).

* **Candidat :** Arnaud HOARAU
* **Soutenance :** 10 décembre 2026

---

## Vue d'ensemble des 4 Blocs de Compétences

Ce dépôt centralise les travaux d'ingénierie, architectures, codes sources et livrables officiels répartis selon les **4 blocs du référentiel RNCP 41993** :

| Bloc | Intitulé officiel | Cas d'étude / Projet | Format Soutenance | Emplacement / Dépôt |
| :---: | :--- | :--- | :---: | :--- |
| **Bloc 1** | Concevoir et piloter la gouvernance des données et des systèmes d'IA | **Spotify** (Framework Gouvernance Data & IA, DMBOK · Gartner EIM · RGPD · EU AI Act) | 15 min + 15 min Q&A | [`Certification/01_BLOC_1_GOUVERNANCE_SPOTIFY/`](./Certification/01_BLOC_1_GOUVERNANCE_SPOTIFY/) |
| **Bloc 2** | Concevoir et déployer l'infrastructure de données et de calcul pour l'IA | **Stripe** (Architecture AWS Souveraine `eu-west-3` · inférence `p99 < 100 ms`) | 5 min + 15 min Q&A | [`Certification/02_BLOC_2_ARCHITECTURE_STRIPE/`](./Certification/02_BLOC_2_ARCHITECTURE_STRIPE/) & [Dépôt `stripe-architecture-terraform`](https://github.com/Whiitewizzard/stripe-architecture-terraform) |
| **Bloc 3** | Concevoir et mettre en œuvre des pipelines de données pour l'IA | **Fraud Detection** (Streaming Kafka · Batch Airflow · MLflow Registry · Pandera) | 5 min + 15 min Q&A | [`Certification/03_BLOC_3_PIPELINE_FRAUD_DETECTION/`](./Certification/03_BLOC_3_PIPELINE_FRAUD_DETECTION/) & [Dépôt `fraud-detection-pipeline`](https://github.com/Whiitewizzard/fraud-detection-pipeline) |
| **Bloc 4** | Concevoir et piloter l'industrialisation et le déploiement de solutions d'IA | **CliNER-MLOps** (Qwen 2.5 7B QLoRA · RAG BioBERT · Drift Wasserstein · FinOps Auto-Kill) | 5 min + 10 min Q&A | [`Certification/04_BLOC_4_MLOPS_CLINER/`](./Certification/04_BLOC_4_MLOPS_CLINER/) & [Dépôt `cliner-mlops`](https://github.com/Whiitewizzard/cliner-mlops) |

---

## 1. Bloc 1 — Gouvernance des Données et des Systèmes d'IA (Spotify)

* **Objectif :** Concevoir un framework complet de gouvernance des données et de l'IA pour Spotify, acteur mondial du streaming audio opérant dans **180 pays** auprès de **450 millions d'utilisateurs actifs**, en réponse directe à la sanction IMY juin 2023 (**5 M€** pour défaut de réponse aux DSAR). Faire passer la maturité data du groupe de **2,4 à 3,5 sur 5** en **18 mois**, pour un budget de **3,1 M€** et un ROI prudent estimé à **12 M€** (facteur 4).
* **Composants clés :**
  * **Diagnostic de maturité croisé Gartner EIM & DMBOK (DAMA) sur 10 dimensions :** profil global **2,4 / 5** (entre *Reactive* et *Proactive*), déséquilibré (tech `3/5`, pilotage et conformité `2/5`), cible **3,5 / 5** à 18 mois. Trois chantiers prioritaires lancés dès M1 : automatisation des DSAR, création d'un Governance Committee coprésidé CDO+Head of AI, Model Cards obligatoires en production.
  * **Framework 9 principes · 4 cadres · 6 rôles :** 9 principes de gouvernance dont un neuvième **AI Ethics** (explicabilité + détection de biais), matrice unique couvrant **4 cadres réglementaires** (RGPD, CCPA, PCI-DSS, EU AI Act) avec 80 % d'exigences communes et **DPDPA Inde** inclus en anticipation, 6 rôles clés dont deux nouveaux spécifiques à l'IA : **Model Owner** et **AI Risk Owner**.
  * **Organisation CoE Hybride (Hub & Spoke) & Matrice RACI :** hub central léger de **3 ETP** qui édicte les règles et outille, **6 Data Stewards fédérés** dans les Tribes produit (Marketing, Curation, Engineering, Ads, Podcast, Payment). Matrice RACI sur **10 décisions critiques** (1 A unique et ≥ 1 R par décision).
  * **Roadmap 18 mois à paliers décisionnels & Pilote DSAR 12 semaines :** 3 phases de 6 mois (socle catalogue → qualité métadonnées → gouvernance IA EU AI Act), pilote DSAR en 12 semaines avec SLA cible **< 15 jours** (vs 30 j légaux) et taux d'automatisation **≥ 70 %**. Stack DMBOK en 3 vagues : **OneTrust + Collibra** (0-90 j), **Talend DQ + OpenLineage/Marquez** (90-180 j), **Reltio + MLflow + Fiddler AI** (6-12 mois).
* **Livrables :** dossier maître consolidé Word/PDF (80+ pages), diagnostic Gartner/DMBOK, plan de gouvernance détaillé, schéma Hub & Spoke, matrice RACI et checklist conformité sous Excel, plan d'implémentation 18 mois et deck exécutif 10 slides (15 min soutenance).
* **Accès :** [`Certification/01_BLOC_1_GOUVERNANCE_SPOTIFY/Livrables/`](./Certification/01_BLOC_1_GOUVERNANCE_SPOTIFY/Livrables/) (synthèse : [`01_BLOC_1_GOUVERNANCE_SPOTIFY/README.md`](./Certification/01_BLOC_1_GOUVERNANCE_SPOTIFY/README.md))

---

## 2. Bloc 2 — Infrastructure de Données et de Calcul pour l'IA (Stripe)

* **Objectif :** Concevoir une architecture Cloud souveraine sur **AWS Paris (`eu-west-3`)** pour le système anti-fraude de Stripe, dimensionnée pour **5 000 à 50 000 transactions par seconde** (pic Black Friday) avec un SLA de latence d'inférence **`p99 < 100 ms`**, Disaster Recovery warm standby à **Frankfurt (`eu-central-1`)** (RPO 5 min / RTO 15 min mesuré 12 min), coût mensuel optimisé de **20 500 € → 12 900 €** (−37 % via 5 leviers FinOps).
* **Composants clés :**
  * **OLTP Aurora PostgreSQL Multi-AZ (3NF ACID) :** ledger financier en **12 tables** (customers, accounts, payment_methods, balances, transactions append-only partitionnées mensuel, idempotency_keys TTL 24h, charges, refunds, disputes, fraud_scores avec `pgvector VECTOR(128) HNSW` jusqu'à 50 M vecteurs puis bascule Weaviate, payouts, webhook_deliveries).
  * **OLAP Redshift Serverless (Star Schema) :** **3 faits × 8 dimensions** (`fact_transactions`, `fact_fraud_decisions`, `fact_chargebacks` × customer, merchant, date, time, currency, payment_method, fraud_reason, model_version), **SCD Type 2** sur dim_customer / dim_merchant / dim_currency, alimenté en **CDC AWS DMS** depuis Aurora en micro-batches 5 min.
  * **NoSQL DynamoDB (Single-Table Design) :** **5 tables** (`features_online` lookup `< 10 ms` pour l'inférence, `inference_cache`, `3ds_challenges` avec TTL, `device_fingerprints`, `clickstream_events`) documentées sur **10 access patterns**.
  * **Pipeline 5 étages & 2 chemins IA :** ingestion (5 sources) → transport (DMS + Kinesis) → transformation (S3 Medallion `Bronze/Silver/Gold`) → stockage → consommation, orchestrés par **MWAA (Airflow)** + **EventBridge**, traçabilité **OpenLineage v1** (DORA Article 15). Séparation stricte **inférence temps réel** (DynamoDB features online + Lambda Provisioned Concurrency 50 Graviton ARM) vs **training batch hebdo GPU** (SageMaker g5.xlarge Spot), avec **AI Ethics Review humaine** à chaque promotion `@champion` (EU AI Act Article 27) et fallback rule-based activable en 60 s couvrant 85 % des cas.
  * **Sécurité 3 couches, 5 cadres & FinOps/GreenOps :** périmètre (**Shield + WAF + CloudFront**), identité/chiffrement (**KMS CMK Stripe-importées + IAM + Secrets Manager**), détection/audit (**CloudTrail + GuardDuty + Object Lock WORM 7 ans**). Conformité **PCI-DSS v4.0 Level 1 · RGPD · EU AI Act · DORA · ISO 27001**. GreenOps méthodo scope 2, mix RTE eu-west-3 à `45 g CO₂/kWh` (empreinte carbone **−50 %** vs us-east-1).
* **Livrables :** Executive Summary, schémas Draw.IO (logique 7 étages, physique AWS, OLTP ERD, Star Schema OLAP, NoSQL Single-Table), Data Pipeline Architecture, Security & Compliance Plan, ML Integration Strategy, **17 requêtes SQL/NoSQL** (6 OLTP + 5 OLAP + 6 DynamoDB), deck 7 slides (5 min soutenance), estimation AWS Pricing Calculator (PDF + CSV + JSON) et **6 modules Terraform production-grade** déployables depuis un compte vierge en 40 minutes.
* **Accès :** [`Certification/02_BLOC_2_ARCHITECTURE_STRIPE/Livrables/`](./Certification/02_BLOC_2_ARCHITECTURE_STRIPE/Livrables/) · code IaC : [`Certification/02_BLOC_2_ARCHITECTURE_STRIPE/terraform/`](./Certification/02_BLOC_2_ARCHITECTURE_STRIPE/terraform/) (synthèse : [`02_BLOC_2_ARCHITECTURE_STRIPE/README.md`](./Certification/02_BLOC_2_ARCHITECTURE_STRIPE/README.md))

---

## 3. Bloc 3 — Pipelines de Données Temps Réel & Batch pour l'IA (Fraud Detection)

* **Objectif :** Concevoir et mettre en œuvre un pipeline hybride de détection de fraude bancaire conciliant **streaming temps réel sub-500 ms** (**Apache Kafka · Confluent Cloud**) et **batch quotidien** (**Apache Airflow 2.10**), gouverné par **MLflow Model Registry** avec promotion par alias `@champion`, qualité des données garantie en amont par **Pandera (23 règles)** et **conformité RGPD stricte** (deux niveaux de pseudonymisation SHA-256 salée pour conservation LCB-FT). Scénario cible : **1 million de transactions par jour** dans une banque européenne, enjeu annuel de **1,2 Md€ de pertes frauduleuses**.
* **Composants clés :**
  * **Ingestion Streaming & Quality Gate Pandera (C1, C2, C4) :** `producer.py` et `consumer.py` sur **confluent-kafka**, topic `transactions` à 3 partitions / rétention 7 j. Validation stricte en entrée via **Pandera `DataFrameSchema`** (23 règles) bloquant les anomalies (montants négatifs, GPS hors bornes, codes marchands invalides).
  * **MLOps, MLflow Model Registry & Scoring temps réel (C2, C7) :** feature engineering partagé `01_train/schemas.py` (montant, distance géodésique, densité urbaine, catégorie marchand, heure UTC), pipeline Scikit-Learn **RandomForest Classifier** entraîné sur les **555 719 transactions réelles du dataset Sparkov (`fraudTest.csv`)**, enregistré en `fraud_detector@champion` dans MLflow. Scoring consommateur en moins de 500 ms, drop PII, INSERT prédiction dans Neon PostgreSQL `fraud_predictions` (zéro PII).
  * **Sécurité RGPD Privacy-by-Design & Alerting SMTP (C5) :** **pseudonymisation SHA-256 salée** (`SECRET_SALT` par `.env`) sur deux niveaux (audit LCB-FT dans `transactions_log` et scoring strictement sans PII), notification Gmail TLS dès `proba > FRAUD_THRESHOLD`, persistance sur **Neon PostgreSQL SSL**.
  * **Batch Airflow quotidien & Reporting matinal (C3, C6) :** DAG `daily_fraud_report` cron **`0 7 * * *` (7 h UTC)**, 5 tâches séquentielles (extract → compute_aggregates → upload_csv_to_s3 → build_email_html → send_summary). Chiffrage AWS Pricing Calculator pour la cible 1 M tx/jour : **324 $/mois** (3 886 $/an), détail des arbitrages (Neon vs RDS, Confluent Basic vs MSK, Fargate vs MWAA) documenté dans le rapport d'architecture.
* **Livrables & Code :** code source embarqué dans le dossier (`01_train/`, `02_pipeline_streaming/`, `03_batch_airflow/dags/`, `04_database/`, `docker-compose.yml`, `run_full_demo.py`, `sample_fraud_data.csv` extrait stratifié 2 000 lignes), schéma d'architecture PNG, rapport d'architecture technique PDF, support de soutenance PPTX/PDF (10 slides), guide démo vidéo et **23 captures d'écran** de preuves (Kafka UI, MLflow Registry, Neon, Airflow, Gmail alerting).
* **Démo vidéo publique (~8 min — Google Drive) :** https://drive.google.com/file/d/1qfeTTp7G0lMidoYo4CDOKgdufFSIR7rL/view?usp=drive_link
* **Accès :** [`Certification/03_BLOC_3_PIPELINE_FRAUD_DETECTION/`](./Certification/03_BLOC_3_PIPELINE_FRAUD_DETECTION/) · dépôt applicatif complet : [`github.com/Whiitewizzard/fraud-detection-pipeline`](https://github.com/Whiitewizzard/fraud-detection-pipeline) (synthèse : [`03_BLOC_3_PIPELINE_FRAUD_DETECTION/README.md`](./Certification/03_BLOC_3_PIPELINE_FRAUD_DETECTION/README.md))

---

## 4. Bloc 4 — Industrialisation, Déploiement & MLOps (CliNER-MLOps)

* **Objectif :** Industrialiser en production une plateforme Cloud hybride d'extraction automatique d'entités cliniques (**Clinical Named Entity Recognition & RAG**) depuis les protocoles d'essais de ClinicalTrials.gov, avec détection de dérive non supervisée, réentraînement continu **QLoRA** et gouvernance **FinOps Auto-Kill double verrou**.
* **Dépôt GitHub dédié (code applicatif, Terraform & CI/CD) :** **[github.com/Whiitewizzard/cliner-mlops](https://github.com/Whiitewizzard/cliner-mlops)**
* **Composants clés :**
  * **Dataset CHIA & Architecture RAG hybride :** benchmark médical **CHIA** (*Columbia University, Nature Scientific Data 2020*, **1 000 études, 12 409 critères, 41 000 entités**). Encodeur **BioBERT figé 768d** indexé sous **Supabase pgvector HNSW** (Top-5 chunks NER / Top-15 chatbot RAG). Génératif **Qwen 2.5 7B Instruct** fine-tuné **QLoRA 4-bit NF4** (`r=16, α=32`, adaptateur **84 Mo vs 15 Go**, **−99,4 %** de poids), loss `1.450 → 0.284`, **F1 strict `58,3 %`**, **précision `63 %`** (plafond humain inter-annotateurs CHIA `65-70 %`). Inférence **vLLM PagedAttention** et cache sémantique SQL `clinical_ner_cache`.
  * **Déploiement Cloud hybride, IaC Terraform & CI/CD GitHub Actions :** Frontend **Streamlit sur Render** (scale-to-zero, 0 € au repos), Backend FastAPI (7 endpoints Swagger `/docs`) et moteur GPU sur **AWS EC2 g4dn.xlarge (NVIDIA Tesla T4)** provisionné à la demande via **Boto3**, Data Lake **AWS S3 `eu-west-3`**, **MLflow Model Registry sur Google Cloud Run** (scale-to-zero), le tout provisionné par **Terraform** (`main.tf`, `variables.tf`, `outputs.tf`, `schema.sql`). Pipeline CI/CD à 3 workflows (`ci_mlops.yml` avec lint Flake8 + 5 tests PyTest + builds Docker, `weekly_mlops_pipeline.yml`, `deploy_ec2_autokill.yml`).
  * **Monitoring Drift Wasserstein, Rollback MLflow & FinOps Auto-Kill :** surveillance non supervisée par **distance de Wasserstein `W₁ > 0,08`** sur embeddings BioBERT, rapport HTML/JSON **Evidently AI**, journalisation **XML d'audit RGPD** archivée automatiquement, Rollback Zero-Downtime par alias **`@champion` / `@challenger`** sur MLflow Registry. **Auto-Kill EC2 double verrou** : `try/finally` Python + `if: always()` côté GitHub Actions, garantissant **0,18 $ par session** vs 400 $/mois si GPU allumé en continu (**−99,9 %** de coût).
* **Livrables :** schéma d'architecture PNG, rapport dataset & prétraitement, documentation API (7 endpoints FastAPI), Model Card complète de l'adaptateur `Elicopter6/qwen-7b-chia-ner`, support de soutenance 7 slides PPTX/PDF, 2 vidéos démo (3 min 52 s courte et 11 min 16 s longue) hébergées sur Google Drive, fiche détaillée du dépôt code.
* **Application & MLflow en production :**
  * Streamlit : https://cliner-mlops.onrender.com/
  * MLflow Registry : https://mlflow-cliner-mlops-1054740171053.europe-west9.run.app
  * HuggingFace Model Card : https://huggingface.co/Elicopter6/qwen-7b-chia-ner
* **Accès :** [`Certification/04_BLOC_4_MLOPS_CLINER/`](./Certification/04_BLOC_4_MLOPS_CLINER/) (synthèse : [`04_BLOC_4_MLOPS_CLINER/README.md`](./Certification/04_BLOC_4_MLOPS_CLINER/README.md))

---

## Structure du Dépôt

```text
Certification_RNCP/
├── README.md                                        # Ce document (présentation des 4 blocs RNCP 41993)
├── LIENS_GITHUB_ET_DEMO.txt                         # Tous les liens GitHub, démos vidéo et apps en production
├── .gitignore
└── Certification/
    ├── 01_BLOC_1_GOUVERNANCE_SPOTIFY/
    │   ├── Livrables/                               # Dossier maître Word/PDF, grilles Gartner/DMBOK/RACI/Checklist Excel, deck 10 slides PPTX
    │   └── README.md                                # Synthèse du framework de gouvernance Spotify
    │
    ├── 02_BLOC_2_ARCHITECTURE_STRIPE/
    │   ├── Livrables/                               # 10 rapports techniques PDF, schémas Draw.IO, queries SQL/DynamoDB, deck 7 slides PPTX, estimation AWS Pricing
    │   ├── terraform/                               # 6 modules IaC production-grade (AWS eu-west-3)
    │   └── README.md                                # Synthèse de l'architecture AWS souveraine Stripe
    │
    ├── 03_BLOC_3_PIPELINE_FRAUD_DETECTION/
    │   ├── Livrables/                               # Deck 10 slides PPTX, rapport architecture PDF, schéma data lineage, 23 screenshots, estimation AWS, démo vidéo
    │   ├── 01_train/                                # train.py (RandomForest + MLflow), schemas.py (Pandera 23 règles), notebook feature engineering
    │   ├── 02_pipeline_streaming/                   # producer.py, consumer.py, injecteurs démo, utilitaire check_db
    │   ├── 03_batch_airflow/                        # DAG daily_fraud_report (cron 0 7 * * *) + rapport audit matinal
    │   ├── 04_database/                             # schema.sql Neon PostgreSQL (fraud_predictions + transactions_log)
    │   ├── docker-compose.yml                       # Orchestration Kafka + Kafka UI + MLflow + Airflow + Airflow-db
    │   ├── run_full_demo.py                         # Démonstrateur bout-en-bout (5 transactions scénarisées)
    │   ├── sample_fraud_data.csv                    # Extrait stratifié du dataset Sparkov (2 000 lignes dont 50 fraudes)
    │   ├── .env.example
    │   └── README.md                                # Documentation technique complète du Bloc 3
    │
    └── 04_BLOC_4_MLOPS_CLINER/
        ├── Livrables/                               # Rapport dataset, doc API, Model Card, deck 7 slides PPTX/PDF, liens vidéo & GitHub, schéma architecture
        └── README.md                                # Synthèse MLOps et renvoi vers github.com/Whiitewizzard/cliner-mlops
```

---

## Format de l'Épreuve Orale (RNCP 41993)

L'examen final se déroule sous la forme d'une soutenance orale séquentielle continue couvrant les 4 blocs de compétences :

* **Bloc 1 (Gouvernance — Spotify) :** 15 min de présentation + 15 min de questions / réponses *(30 min)*
* **Bloc 2 (Architecture — Stripe) :** 5 min de présentation + 15 min de questions / réponses *(20 min — conception)*
* **Bloc 3 (Pipelines — Fraud Detection) :** 5 min de présentation + 15 min de questions / réponses *(20 min — pipeline déployé)*
* **Bloc 4 (MLOps — CliNER-MLOps) :** 5 min de présentation + 10 min de questions / réponses *(15 min — application & MLOps en production)*

Session évaluée : **85 minutes** de contenu (créneau Discord Jedha : 90 minutes), 10 décembre 2026 à 17:00.

---

## Contact

* **Candidat :** Arnaud HOARAU
* **Email :** arnaudhoarau0@gmail.com
* **GitHub :** [Whiitewizzard](https://github.com/Whiitewizzard)
* **HuggingFace :** [Elicopter6](https://huggingface.co/Elicopter6)
* **Dépôt certification complète :** [certification-architecte-ia-rncp-41993](https://github.com/Whiitewizzard/certification-architecte-ia-rncp-41993)

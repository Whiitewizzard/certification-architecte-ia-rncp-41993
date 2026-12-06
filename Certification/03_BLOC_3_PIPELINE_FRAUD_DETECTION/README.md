# Bloc 3 — Fraud Detection Pipeline

Projet de certification **RNCP 41993 — Architecte en Intelligence Artificielle** (Jedha Bootcamp · France Compétences).

**Candidat** : Arnaud Hoarau
**Bloc** : 3 — *Concevoir et mettre en œuvre des pipelines de données pour l'IA*
**Soutenance** : 5 min de présentation + 15 min de questions / réponses

---

## Résumé du projet

Pipeline hybride de détection de fraude bancaire qui concilie :

- **Streaming temps réel** sur **Apache Kafka** pour le scoring à la volée (latence < 500 ms)
- **Batch quotidien** via **Apache Airflow 2.10** pour l'audit et le reporting matinal
- **Model Registry MLflow** avec gouvernance par alias `@champion`
- **Qualité des données** par **Pandera** (23 règles) en amont du scoring
- **Conformité RGPD** stricte, deux niveaux de pseudonymisation SHA-256 salée pour conservation LCB-FT

Scénario métier cible : détection en temps réel sur **1 million de transactions par jour** dans une banque européenne, avec un enjeu annuel de **1,2 Md€ de pertes frauduleuses**.

---

## Compétences couvertes du référentiel RNCP 41993 Bloc 3

| Compétence | Réalisation | Fichier(s) |
|---|---|---|
| **C1** Concevoir les flux (batch, streaming, ETL / ELT) | Kafka + Airflow dual | `02_pipeline_streaming/`, `03_batch_airflow/` |
| **C2** Structurer les transformations (feature engineering) | Features partagées train / serve | `01_train/` |
| **C3** Industrialiser et orchestrer (Airflow) | DAG `daily_fraud_report` à 7 h UTC | `03_batch_airflow/dags/daily_fraud_report_dag.py` |
| **C4** Qualité des données (tests, anomalies) | Pandera 23 règles + rejet batch | `01_train/schemas.py` |
| **C5** Sécurité & conformité (RGPD, chiffrement) | Pseudonymisation SHA-256 salée + TLS + .env | `02_pipeline_streaming/consumer.py` |
| **C6** Supervision des performances et des coûts | Estimation AWS 324 $/mois | `Livrables/Estimation_AWS/` |
| **C7** Traçabilité (data lineage) | Schéma lineage + MLflow Registry | `Livrables/schema_data_lineage_fraud.png` |

---

## Organisation du dépôt

```
03_BLOC_3_PIPELINE_FRAUD_DETECTION/
├── README.md                              # Ce fichier
│
├── Livrables/                             # Supports jury
│   ├── Bloc3_Pitch_Confluent_Dark.pptx    # Support de présentation (10 slides)
│   ├── Bloc3_Pitch_Confluent_Dark.pdf
│   ├── RAPPORT_ARCHITECTURE_TECHNIQUE_PIPELINE.pdf
│   ├── schema_data_lineage_fraud.png      # Schéma d'architecture bout-en-bout
│   ├── LIEN_DEMO_VIDEO.md / .pdf          # Lien vidéo démo
│   ├── LIENS_GITHUB_ET_DEMO.txt           # Liens GitHub + Google Drive
│   ├── README.md
│   ├── Estimation_AWS/                    # Chiffrage production 324 $/mois
│   │   ├── aws_pricing_estimate.pdf
│   │   ├── aws_pricing_estimate.csv
│   │   └── aws_pricing_estimate.json
│   └── Screenshots/                       # 23 captures de preuves (Kafka UI, MLflow…)
│
├── 01_train/                              # Entraînement et validation du modèle
│   ├── train.py                           # RandomForest + logging MLflow
│   ├── schemas.py                         # Schéma Pandera (23 règles, partagé consumer)
│   └── notebooks/
│       └── feature_engineering.ipynb      # Exploration des features (C2)
│
├── 02_pipeline_streaming/                 # Scoring temps réel (Kafka)
│   ├── producer.py                        # Ingestion API HuggingFace → topic Kafka
│   ├── consumer.py                        # Transformation + scoring + alerte + pseudonymisation
│   ├── inject_fraud.py                    # Injection manuelle d'une fraude (démo)
│   ├── inject_bad_tx.py                   # Injection d'une tx corrompue (démo Pandera)
│   └── check_db.py                        # Utilitaire d'état de la base Neon
│
├── 03_batch_airflow/                      # Reporting quotidien
│   ├── dags/
│   │   └── daily_fraud_report_dag.py      # DAG 5 tâches, cron 0 7 * * *
│   └── RAPPORT_AUDIT_MATINAL.md
│
├── 04_database/
│   └── schema.sql                         # `fraud_predictions` + `transactions_log`
│
├── docker-compose.yml                     # Kafka + Kafka UI + MLflow + Airflow + Airflow-db
├── run_full_demo.py                       # Démonstrateur bout en bout (5 tx scénarisées)
├── sample_fraud_data.csv                  # Extrait stratifié fraudTest.csv (2000 lignes, 2.5% fraudes)
└── .env.example                           # Template des secrets (DATABASE_URI, SECRET_SALT…)
```

> Le code complet du pipeline (`Makefile`, `conda.yaml`, `requirements.txt`, config MLflow, dossier `docs/`) vit dans le dépôt applicatif dédié : [`Whiitewizzard/fraud-detection-pipeline`](https://github.com/Whiitewizzard/fraud-detection-pipeline). Ce dossier `03_BLOC_3_...` embarque uniquement les livrables jury et un sous-ensemble représentatif du code pour la soutenance.

---

## Démarrage rapide

### Prérequis
- Docker Desktop
- conda (Miniforge / Miniconda)
- Un compte Neon (gratuit) pour la base Postgres
- Un App Password Gmail (pour l'alerting SMTP)

### Installation

```bash
# Cloner le dépôt applicatif complet
git clone https://github.com/Whiitewizzard/fraud-detection-pipeline.git
cd fraud-detection-pipeline

# Créer l'environnement conda (fichier dans le dépôt applicatif)
conda env create -f conda.yaml
conda activate fraud-pipeline

# Copier le template .env et remplir les secrets
cp .env.example .env
```

### Lancer l'infrastructure

```bash
docker compose up -d
```

5 à 6 containers démarrent : `fraud-kafka`, `fraud-kafka-ui`, `fraud-mlflow`, `fraud-airflow`, `fraud-airflow-db`.

- MLflow UI → <http://localhost:4000>
- Airflow UI → <http://localhost:8081> (admin / admin)
- Kafka UI → <http://localhost:8085>

### Entraîner le modèle

```bash
python 01_train/train.py
```

Le modèle est enregistré dans MLflow Model Registry sous `fraud_detector@champion`.

### Lancer le pipeline temps réel

```bash
# Terminal 1 : producer (ingestion API HF)
python 02_pipeline_streaming/producer.py

# Terminal 2 : consumer (scoring + alerting + pseudonymisation)
python 02_pipeline_streaming/consumer.py
```

### Démo scénarisée en un coup

```bash
python run_full_demo.py              # 5 transactions scénarisées
python run_full_demo.py --step 4     # OU une seule étape (ici fraude critique)
```

### Démo rapide sans ingestion API

Un sample stratifié du dataset d'origine (2 000 lignes dont 50 fraudes, 517 Ko) est fourni à la racine : `sample_fraud_data.csv`. Il permet de rejouer `train.py` ou d'injecter des transactions sans télécharger les 144 Mo du `fraudTest.csv` Sparkov complet.

---

## Démo vidéo

Capture d'écran de l'infrastructure en production : voir `Livrables/LIEN_DEMO_VIDEO.md` pour le lien d'hébergement (environ 8 min, trop lourd pour GitHub).

---

## Architecture synthétique

```
API HuggingFace temps réel
         │
         ▼
  producer.py (Extract)
         │
         ▼
   Kafka topic "transactions"   (3 partitions · rétention 7j)
         │
         ▼
  consumer.py (Transform + Load + Alert)
         │
         ├─> Pandera validation (23 règles)
         ├─> Pseudonymisation SHA-256 salée → transactions_log (audit LCB-FT)
         ├─> PII drop → Feature engineering → Scoring MLflow @champion
         ├─> INSERT prédiction → fraud_predictions (zéro PII)
         └─> SMTP Gmail si proba > FRAUD_THRESHOLD

En parallèle, Airflow "daily_fraud_report" tourne chaque matin à 7h UTC :
  extract → compute_aggregates → upload_csv_to_s3 → build_email_html → send_summary
```

Schéma complet avec data lineage bout-en-bout : `Livrables/schema_data_lineage_fraud.png`.

---

## Chiffrage production

Scénario cible : **1 million de transactions par jour**, 12 tx/s en moyenne.

**Total mensuel estimé : 324 $/mois** (3 886 $/an).

Détail des arbitrages (RDS vs Neon Scale, Confluent Basic vs MSK, Fargate vs MWAA, EC2 vs Lambda) dans le rapport `Livrables/RAPPORT_ARCHITECTURE_TECHNIQUE_PIPELINE.pdf`.

Source officielle : AWS Pricing Calculator. PDF + CSV + JSON dans `Livrables/Estimation_AWS/`.

---

## Contact

Arnaud Hoarau · Certification RNCP 41993 Architecte en Intelligence Artificielle · Décembre 2026.

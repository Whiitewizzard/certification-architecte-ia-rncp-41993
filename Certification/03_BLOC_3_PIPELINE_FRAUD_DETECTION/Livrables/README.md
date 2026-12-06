# Livrables — Bloc 3 Fraud Detection Pipeline

Inventaire des pièces de soutenance pour la certification RNCP 41993 Bloc 3.

---

## 📄 Supports de soutenance

| Fichier | Description | Durée / taille |
|---|---|---|
| `Bloc3_Pitch_Confluent_Dark.pptx` | **Support de présentation** — 10 slides · charte Confluent (navy + bleu électrique) · format 16:9 widescreen | 10 slides |

---

## 🎥 Vidéo de démonstration

| Fichier | Description |
|---|---|
| `LIEN_VIDEO_DEMO.md` | Lien d'hébergement externe de la vidéo (Google Drive) — ~8 min, 644 Mo, résolution Retina. Pas versionnée dans le repo pour éviter de dépasser la limite GitHub de 100 Mo par fichier. |

---

## 🏛 Schéma d'architecture

| Fichier | Description |
|---|---|
| `data_lineage.drawio.png` | **Schéma data lineage bout-en-bout** · parcours complet source → transformation → stockage → sortie · identifie les PII supprimées / pseudonymisées · exporté depuis draw.io (source XML dans `docs/`) |

---

## 💰 Chiffrage AWS production

Dossier `Estimation_AWS/` — scénario cible 1 million de transactions / jour :

| Fichier | Description |
|---|---|
| `aws_pricing_estimate.pdf` | Export PDF officiel du AWS Pricing Calculator · 324 $/mois |
| `aws_pricing_estimate.csv` | Export brut tabulaire des 6 services (EC2, RDS, S3, Fargate, CloudWatch, Data Transfer) |
| `aws_pricing_estimate.json` | Export machine-readable |

**Lien public et partageable du devis** : voir section 5 du document `docs/MONITORING.md`.

---

## 📸 Captures d'écran

Dossier `Screenshots/` — 23 captures numérotées qui prouvent le fonctionnement de chaque brique :

| # | Preuve |
|---|---|
| 01 | Infra Docker up (`docker compose ps`) |
| 02 | Docker Desktop containers |
| 03 | Producer Kafka publiant |
| 04 | Consumer qualité (compteur `[QUALITÉ]`) |
| 05 | `make check` → stats Neon |
| 06 | MLflow run overview |
| 07 | MLflow logged model |
| 08 | MLflow metrics (6 charts) |
| 09 | MLflow Model Registry (4 versions) |
| 10 | Airflow DAG details |
| 11 | Airflow DAG graph |
| 12 | Consumer Pandera rejection (6 violations) |
| 13 | Airflow DAGs list |
| 14 | Neon branch overview |
| 15 | Neon table `fraud_predictions` |
| 16 | Email daily report |
| 17 | S3 bucket `fraud-reports-arnaud` |
| 18 | S3 bucket MLflow artifacts |
| 19 | AWS Pricing Calculator summary |
| 20 | Confluent Cloud pricing (justif Kafka Basic) |
| 21 | Neon pricing (justif Launch 15 $/mois) |
| 22 | Email d'alerte fraude temps réel |
| 23 | Neon table `transactions_log` avec pseudonymisation |

---

## 🧭 Comment le jury utilise ces livrables

1. **Lire le PPTX Dark** en parallèle de la soutenance orale
2. **Visionner la vidéo** pour voir l'infrastructure fonctionner (lien dans `LIEN_VIDEO_DEMO.md`)
3. **Consulter le `data_lineage.drawio.png`** pour comprendre l'archi complète
4. **Vérifier le chiffrage AWS** via l'URL publique ou les exports
5. **Parcourir les captures** du dossier `Screenshots/` pour voir chaque brique en fonctionnement

Le code source complet est dans les dossiers frères (`01_train/`, `02_pipeline_streaming/`, etc.).

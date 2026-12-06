# Rapport d'audit matinal — DAG `daily_fraud_report`

**Projet :** Fraud Detection Pipeline (`fraud-detection-pipeline`)
**Compétences couvertes :** C3 (ingestion batch) & C5 (alerting + audit) du référentiel Jedha RNCP 41993 Bloc 3
**Auteur :** Arnaud Hoarau · Décembre 2026

---

## 1. Rôle du batch matinal

Le streaming Kafka couvre l'alerting en temps réel. Le batch matinal, lui, répond au second besoin business du brief :

> *« Check all payments and frauds from previous day »*

Chaque matin à **7 h UTC**, un DAG Apache Airflow se réveille, extrait les transactions scorées la veille, produit un rapport synthétique et l'envoie par email aux parties prenantes. Le rapport est aussi archivé sur AWS S3 pour l'audit réglementaire.

---

## 2. Planification et composition du DAG

### Déclenchement

- **Nom du DAG :** `daily_fraud_report`
- **Schedule Airflow :** `0 7 * * *` (cron) → tous les jours à **7 h UTC**, soit 8 h Paris en hiver / 9 h en été
- **Fenêtre analysée :** J-1 calendaire complet, de 00:00 à 23:59 UTC

### Enchaînement des 5 tâches

Le DAG déclare un graphe linéaire en 5 étapes :

| # | Tâche | Rôle | Techno |
|---|---|---|---|
| 1 | `extract_predictions_j_minus_1` | Lit la table Neon `fraud_predictions` sur la fenêtre J-1 | PostgresHook |
| 2 | `compute_aggregates` | Calcule les agrégats du jour (nombre de transactions, fraudes détectées, taux, top marchands) | Python |
| 3 | `upload_csv_to_s3` | Pousse le CSV du jour dans `s3://fraud-reports-arnaud/daily/{ds}/fraud_predictions.csv` | boto3 |
| 4 | `build_email_html` | Construit le résumé HTML stylisé avec KPIs et tableaux | Python |
| 5 | `send_summary_email` | Envoie l'email via Gmail SMTP TLS (fallback Mailpit en dev) | EmailOperator |

---

## 3. Contenu du rapport par email

Chaque email contient :

- **En-tête** : date de la fenêtre analysée (J-1), horodatage d'exécution.
- **4 KPIs principaux** : nombre total de transactions, nombre de fraudes détectées, taux de fraude, temps médian de détection.
- **Top 5 marchands** à risque de la journée, avec montants et proba moyenne.
- **Top 5 catégories** de dépense suspectes.
- **Lien direct** vers le CSV complet sur S3 pour exploration.
- **Pied de page** : identifiants d'exécution Airflow et version du modèle MLflow utilisée.

---

## 4. Persistance et traçabilité

### Fichiers produits

| Fichier | Localisation | Durée de rétention |
|---|---|---|
| `fraud_predictions.csv` | `s3://fraud-reports-arnaud/daily/{ds}/` | Illimitée (archivage légal 7 ans) |
| Email HTML | Boîte Gmail destinataire | Rétention standard boîte mail |
| Logs d'exécution | Airflow `fraud-airflow` | Rotation 30 jours |

### Traçabilité OpenLineage

Chaque exécution du DAG émet un événement conforme **OpenLineage v1** journalisé dans `data_lake/lineage/openlineage_events.jsonl`, permettant de répondre à un auditeur sur :

- La source exacte des données (fenêtre Neon `fraud_predictions`).
- La transformation appliquée (agrégats + filtres).
- La destination (bucket S3 + boîte mail).

---

## 5. Gestion des erreurs et alerting opérationnel

### Politique de retry

- **retries** : 2 tentatives avec `retry_delay` = 5 minutes
- **catchup** : `False` (on ne rattrape pas les jours ratés pour éviter la double-facturation d'un email)
- **email_on_failure** : activé pour notifier immédiatement l'administrateur

### Scénarios de panne gérés

| Panne | Comportement |
|---|---|
| Neon PostgreSQL inaccessible | Retry automatique après 5 min, puis échec propre avec email d'alerte |
| Bucket S3 saturé ou credentials invalides | Upload échoue, l'email de rapport est quand même envoyé avec un flag `S3_UPLOAD_FAILED` |
| Gmail SMTP indisponible | Bascule sur Mailpit local (en dev) ou alerte Slack via webhook (en prod cible) |
| Fenêtre J-1 vide (aucune transaction) | DAG produit un rapport de type « journée calme », pas d'erreur |

---

## 6. Mapping avec le référentiel Jedha Bloc 3

| Compétence | Preuve dans ce DAG |
|---|---|
| **C3 — Ingestion batch** | Planification cron `0 7 * * *`, fenêtre J-1 déterministe, idempotence sur la clé `ds` Airflow |
| **C5 — Alerting & audit** | Envoi email quotidien, CSV archivé 7 ans sur S3, événements OpenLineage pour auditeur |

Les deux compétences sont donc couvertes de manière conjointe et documentée par ce seul DAG.

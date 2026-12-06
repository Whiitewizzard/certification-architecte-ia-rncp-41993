# CliNER-MLOps — Livrable Bloc 4

**Candidat :** Arnaud Hoarau
**Certification :** RNCP 41993 Niveau 7 — Architecte en Intelligence Artificielle
**Organisme :** Jedha Bootcamp
**Bloc 4 :** Industrialisation, déploiement cloud hybride, continuous training LoRA & gouvernance FinOps
**Date de dépôt :** décembre 2026

---

## 🎯 Résumé du projet

**CliNER-MLOps** industrialise un pipeline complet d'extraction d'entités cliniques (NER) sur les protocoles d'essais cliniques de ClinicalTrials.gov, à partir d'un adaptateur LoRA Qwen 2.5 7B fine-tuné sur le benchmark CHIA (Nature Scientific Data 2020).

Le Bloc 4 couvre spécifiquement :

- **Déploiement cloud hybride** : Front-end Streamlit (Render scale-to-zero) · Backend FastAPI + vLLM (AWS EC2 g4dn.xlarge on-demand) · MLflow Model Registry (Google Cloud Run scale-to-zero) · Data Lake AWS S3 + Supabase pgvector
- **CI/CD** : GitHub Actions avec lint flake8, 5 tests PyTest, builds Docker
- **Monitoring de drift non supervisé** : distance de Wasserstein W₁ (seuil 0,08) + Evidently AI (5 métriques Kolmogorov-Smirnov)
- **Continuous training automatique** : orchestrateur Python → réveil EC2 Boto3 → QLoRA 20 min → push S3 → log MLflow → **auto-kill FinOps garanti** (`try/finally` + `if: always()`)
- **Gouvernance FinOps** : coût moyen par session de réentraînement **0,18 $** vs 400 $/mois si GPU en continu (**-99,9 %**)
- **Journalisation RGPD/HDS** : logs applicatifs rotatifs + journal XML d'audit

### Métriques clés

- **F1 strict (exact-match CHIA)** : 58,3 %
- **Précision strict** : 63,0 %
- **Accord inter-annotateurs humains CHIA** : 65-70 % (plafond)
- **Latence d'inférence** : < 3 s (vLLM PagedAttention) · cache hit : 0,01 s
- **Taille adaptateur LoRA** : 84 Mo (vs 15 Go modèle complet, **-99,4 %**)

---

## 📂 Sommaire du livrable

Les fichiers sont numérotés dans l'ordre de lecture recommandé :

| # | Fichier | Description |
|---|---|---|
| **00** | `00-README.md` | Le présent document — point d'entrée du livrable |
| **01** | `01-SCHEMA_ARCHITECTURE_MLOPS_CLINER.png` | Vue d'ensemble visuelle de l'architecture cloud hybride |
| **02** | `02-RAPPORT_DATASET_ET_PRETRAITEMENT.pdf` + `.docx` | Choix des données CHIA, pipeline sans fuite, transformation RAG BioBERT & évaluation QLoRA |
| **03** | `03-DOCUMENTATION_API_CLINER.pdf` + `.docx` | Documentation des 7 endpoints FastAPI (inférence NER, RAG, santé, observabilité, audit RGPD) |
| **04** | `04-MODEL_CARD.pdf` + `.docx` | Model card complète de l'adaptateur `Elicopter6/qwen-7b-chia-ner` (licence, biais, usage, empreinte carbone) |
| **05** | `05-PRESENTATION_cliner-mlops.pptx` + `.pdf` | Support de soutenance orale (7 slides, 5 min) |
| **06** | `06-LIEN_VIDEO_DEMO.md` | 2 liens Google Drive : démo courte (3:52) + démo longue (11:16) |
| **07** | `07-LIENS_GITHUB_ET_DEMO.txt` | Liens vers le code source, l'application en production et le MLflow Registry |

### Dossiers annexes

- **`deploiement_et_cicd/`** — code source complet du Bloc 4 : Dockerfile, API FastAPI, scripts MLOps (`run_pipeline.py`, `monitoring_evidently.py`, `finetune_lora.py`), workflows GitHub Actions, Terraform, tests PyTest, MLflow runs
- **`_sources/`** — sources markdown des documents (pour édition future) — pas destiné à la lecture jury
- **`_assets/`** — ressources partagées (logos, images)

---

## 🔗 Ressources en ligne du projet

- **Application en production** (Render, scale-to-zero, 0 €) → [cliner-mlops.onrender.com](https://cliner-mlops.onrender.com/)
- **MLflow Model Registry** (Google Cloud Run, scale-to-zero) → [mlflow-cliner-mlops-1054740171053.europe-west9.run.app](https://mlflow-cliner-mlops-1054740171053.europe-west9.run.app)
- **Dépôt GitHub du code source** → [github.com/Whiitewizzard/cliner-mlops](https://github.com/Whiitewizzard/cliner-mlops)
- **Pipelines CI/CD GitHub Actions** → [github.com/Whiitewizzard/cliner-mlops/actions](https://github.com/Whiitewizzard/cliner-mlops/actions)
- **Adaptateur LoRA sur Hugging Face** → [huggingface.co/Elicopter6/qwen-7b-chia-ner](https://huggingface.co/Elicopter6/qwen-7b-chia-ner)

---

## 🎓 Contexte certification & équipe

Le projet **CliNER-MLOps** a été développé en équipe de 4 ingénieurs durant le cursus "Architecte en IA" du Jedha Bootcamp, sous la supervision technique de **Christopher Gilleron** pour la phase de fine-tuning :

- **Arnaud Hoarau**
- **Patrick Mouliom**
- **Karim Atebata**
- **Jérémie Becker**

---

## 📬 Contact

- **Email** : arnaudhoarau0@gmail.com
- **GitHub** : [Whiitewizzard](https://github.com/Whiitewizzard)
- **Hugging Face** : [Elicopter6](https://huggingface.co/Elicopter6)

---

**Pour la soutenance orale** : le support `05-PRESENTATION_cliner-mlops.pptx` est le fil conducteur (5 min, 7 slides). Les documents `02`, `03` et `04` approfondissent les aspects techniques mentionnés à l'oral. La vidéo `06` et les liens `07` permettent au jury de vérifier le fonctionnement réel du système en production.

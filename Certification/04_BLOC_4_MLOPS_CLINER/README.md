# Bloc 4 — CliNER-MLOps : Industrialisation, Déploiement & MLOps

**Candidat :** Arnaud Hoarau · RNCP 41993 Niveau 7 — Architecte en Intelligence Artificielle
**Bloc 4 :** Industrialiser un modèle d'IA, le déployer et le superviser en production
**Projet :** CliNER-MLOps (Clinical Named Entity Recognition — Qwen 2.5 7B QLoRA + RAG BioBERT)

---

## Organisation du dossier

```
04_BLOC_4_MLOPS_CLINER/
├── README.md                                        # Ce fichier
└── Livrables/                                       # Livrables jury (point d'entrée)
    ├── 00-README.md                                 # Sommaire du livrable
    ├── 01-SCHEMA_ARCHITECTURE_MLOPS_CLINER.png      # Schéma d'architecture globale
    ├── 02-RAPPORT_DATASET_ET_PRETRAITEMENT.docx/.pdf  # Dataset CHIA + pipeline + eval QLoRA
    ├── 03-DOCUMENTATION_API_CLINER.docx/.pdf        # Doc des 7 endpoints FastAPI
    ├── 04-MODEL_CARD.docx/.pdf                      # Fiche modèle Elicopter6/qwen-7b-chia-ner
    ├── 05-PRESENTATION_cliner-mlops.pptx/.pdf       # Support soutenance (7 slides)
    ├── 06-LIEN_VIDEO_DEMO.md                        # Liens Google Drive des 2 vidéos
    ├── 07-LIENS_GITHUB_ET_DEMO.txt                  # Liens GitHub + MLflow + Render + HuggingFace
    ├── 08-LIEN_REPO_GITHUB_CLINER_MLOPS.docx/.pdf   # Fiche détaillée du dépôt code
    └── _assets/                                     # Polices Orbitron + Satoshi, logos
```

> Le code applicatif complet (Dockerfile, FastAPI, Terraform IaC, 3 workflows GitHub Actions, 5 tests PyTest, MLflow runs, Model Card source) vit dans le dépôt dédié : [`Whiitewizzard/cliner-mlops`](https://github.com/Whiitewizzard/cliner-mlops). Ce dossier `04_BLOC_4_...` embarque uniquement les livrables jury.

---

## Contexte du projet

Ma mission dans le Bloc 4 : industrialiser le pipeline **CliNER-MLOps** qui extrait automatiquement des entités cliniques (maladies, médicaments, critères d'éligibilité) depuis les protocoles d'essais cliniques de ClinicalTrials.gov.

Le modèle de base est un adaptateur **LoRA (QLoRA 4-bit NF4)** fine-tuné sur **Qwen 2.5 7B Instruct**, entraîné sur le benchmark **CHIA** (Columbia University, *Nature Scientific Data* 2020). L'adaptateur pèse **84 Mo** contre 15 Go pour le modèle complet, soit **−99,4 %** de poids.

Les résultats mesurés sur CHIA :
- **F1 strict : 58,3 %** (exact-match sur les frontières d'entités)
- **Précision : 63 %**
- **Loss finale : 0,284**
- **Accord inter-annotateurs humains CHIA : 65-70 %** (plafond)

---

## Stack technique du Bloc 4

### Déploiement cloud hybride

- **Front-end Streamlit** sur **Render** (scale-to-zero, 0 € au repos)
- **Backend GPU FastAPI + vLLM** sur **AWS EC2 g4dn.xlarge** (NVIDIA Tesla T4), provisionné à la demande via **Boto3**
- **MLflow Model Registry** sur **Google Cloud Run** (scale-to-zero)
- **Data Lake AWS S3** (`eu-west-3`, bucket `fraud-bloc3-mlflow-rncp41993`)
- **Cache sémantique Supabase pgvector** (filtrage BioBERT Top-5)
- **Infrastructure as Code** : **Terraform** (`main.tf`, `variables.tf`, `outputs.tf`, `schema.sql`)

### CI/CD

- **GitHub Actions** avec 3 workflows :
  - `ci_mlops.yml` — lint Flake8, 5 tests PyTest, builds Docker
  - `weekly_mlops_pipeline.yml` — supervision drift + réentraînement automatique
  - `deploy_ec2_autokill.yml` — réveil EC2 à la demande avec auto-kill FinOps

### Observabilité & gouvernance

- **Monitoring drift non supervisé** : distance de **Wasserstein W₁** sur embeddings BioBERT (seuil `W₁ > 0,08`)
- **Rapports Evidently AI** (HTML)
- **Journalisation XML d'audit RGPD** archivée automatiquement
- **Model Card HuggingFace** sur `Elicopter6/qwen-7b-chia-ner` (licence Apache 2.0)
- **Promotion `@champion` / `@challenger`** dans MLflow Registry

### Gouvernance FinOps — innovation Bloc 4

- **Instance EC2 g4dn.xlarge éteinte par défaut** (zéro euro au repos)
- Réveil automatique quand `W₁ > 0,08`, QLoRA 20 min, push S3, log MLflow
- **Auto-kill garanti par double verrou** : `try/finally` en Python + `if: always()` côté GitHub Actions
- **Coût moyen par session de réentraînement : 0,18 $** vs 400 $/mois si GPU allumé en continu
- **−99,9 % de coût** vs baseline cluster permanent

---

## Point d'entrée des livrables jury

Tous les livrables à destination du jury sont dans `Livrables/`, numérotés dans l'ordre de lecture recommandé :

| # | Livrable | Format |
|---|---|---|
| **00** | `00-README.md` — sommaire du livrable | md |
| **01** | `01-SCHEMA_ARCHITECTURE_MLOPS_CLINER.png` — schéma d'architecture globale | png |
| **02** | `02-RAPPORT_DATASET_ET_PRETRAITEMENT` — dataset CHIA + pipeline + évaluation QLoRA | docx + pdf |
| **03** | `03-DOCUMENTATION_API_CLINER` — documentation des 7 endpoints FastAPI | docx + pdf |
| **04** | `04-MODEL_CARD` — fiche modèle complète de l'adaptateur `Elicopter6/qwen-7b-chia-ner` | docx + pdf |
| **05** | `05-PRESENTATION_cliner-mlops` — support de soutenance (7 slides) | pptx + pdf |
| **06** | `06-LIEN_VIDEO_DEMO.md` — liens Google Drive des 2 vidéos (3:52 et 11:16) | md |
| **07** | `07-LIENS_GITHUB_ET_DEMO.txt` — liens GitHub + MLflow + Render + HuggingFace | txt |
| **08** | `08-LIEN_REPO_GITHUB_CLINER_MLOPS` — fiche détaillée du dépôt code | docx + pdf |

Plus :
- **`_assets/`** — ressources partagées (polices Orbitron + Satoshi, logos)

---

## Mapping des compétences RNCP 41993 Bloc 4

| Compétence | Mise en œuvre |
|---|---|
| **Industrialisation d'un modèle d'IA** | Adaptateur LoRA 84 Mo versionné sur S3 + HuggingFace + MLflow Registry |
| **Déploiement cloud hybride** | Front Render + Backend EC2 + MLflow Cloud Run |
| **Supervision du drift** | Wasserstein W₁ non supervisé + Evidently AI (seuil 0,08) |
| **Continuous training automatique** | Orchestrateur `run_pipeline.py` : réveil EC2 → QLoRA 20 min → push S3 → log MLflow → auto-kill |
| **CI/CD** | 3 workflows GitHub Actions + 5 tests PyTest + lint Flake8 + builds Docker |
| **Gouvernance FinOps** | Auto-kill double verrou, coût 0,18 $/session vs 400 $/mois, −99,9 % |
| **Conformité RGPD / HDS** | Journal XML d'audit archivé automatiquement |
| **Rollback zero-downtime** | Alias `@champion` + `@challenger` dans MLflow Registry |

---

## Liens en production

- **Application Streamlit** : [cliner-mlops.onrender.com](https://cliner-mlops.onrender.com/)
- **MLflow Model Registry** : [mlflow-cliner-mlops-1054740171053.europe-west9.run.app](https://mlflow-cliner-mlops-1054740171053.europe-west9.run.app)
- **Dépôt GitHub applicatif** : [github.com/Whiitewizzard/cliner-mlops](https://github.com/Whiitewizzard/cliner-mlops)
- **HuggingFace Model Card** : [huggingface.co/Elicopter6/qwen-7b-chia-ner](https://huggingface.co/Elicopter6/qwen-7b-chia-ner)
- **Démo vidéo courte** (3:52) : lien Google Drive dans `Livrables/06-LIEN_VIDEO_DEMO.md`
- **Démo vidéo longue** (11:16) : lien Google Drive dans le même fichier

Les 2 fichiers `.mov` originaux (275 Mo + 817 Mo) ne sont pas versionnés sur GitHub (limite 100 Mo). Ils sont hébergés sur Google Drive.

---

## Contact

- **Email :** arnaudhoarau0@gmail.com
- **GitHub :** [Whiitewizzard](https://github.com/Whiitewizzard)
- **HuggingFace :** [Elicopter6](https://huggingface.co/Elicopter6)
- **Dépôt applicatif :** [cliner-mlops](https://github.com/Whiitewizzard/cliner-mlops)
- **Dépôt certification complète :** [certification-architecte-ia-rncp-41993](https://github.com/Whiitewizzard/certification-architecte-ia-rncp-41993)

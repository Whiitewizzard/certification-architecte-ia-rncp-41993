# 🎥 Démonstration vidéo — Bloc 4 CliNER-MLOps

## Pourquoi un lien et pas un fichier directement dans le livrable ?

Les deux vidéos pèsent plusieurs centaines de Mo (capture Retina 3456×2234 + audio).
Le portail Jedha limite le dépôt à **100 Mo par ZIP** et GitHub à **100 Mo par fichier versionné**.

J'ai donc choisi de les héberger sur **Google Drive**, à l'image de la plupart des candidats Jedha.

---

## 📺 Deux versions au choix

### 🎯 Version synthétique (~3 min 52 s) — démo de l'app en production

👉 **[VOIR LA VIDÉO COURTE SUR GOOGLE DRIVE](https://drive.google.com/file/d/1a9N53I1Kc2z6wXRObIQRz9jZP8PRf7qu/view?usp=sharing)**

Format compact, aligné sur la pratique courante Jedha. Démonstration focalisée sur l'application CliNER-MLOps en condition réelle d'utilisation :

- Recherche sur ClinicalTrials.gov avec filtres combinés (Maladie / Sex / Intervention Type)
- Extraction NER par l'adaptateur Qwen-7B QLoRA sur breast cancer : Celecoxib, Tamoxifen, Estrogen, Exemestane, placebo…
- Chatbot RAG médical avec citation systématique des NCT IDs sources

---

### 🏗 Version complète (~11 min 16 s) — démo + industrialisation MLOps intégrale

👉 **[VOIR LA VIDÉO LONGUE SUR GOOGLE DRIVE](https://drive.google.com/file/d/1TU2khvy8EnJvQqRFsk82a_ciY4j7j-U_/view?usp=sharing)**

Version étendue qui déroule l'intégralité des compétences du Bloc 4 (industrialisation, supervision, traçabilité). Inclut la **version courte** puis enchaîne sur les quatre piliers techniques de la couche MLOps :

1. **GitHub `cliner-mlops`** — code source complet, 3 workflows CI/CD (`ci_mlops.yml`, `weekly_mlops_pipeline.yml`, `deploy_ec2_autokill.yml`), 5 tests PyTest, manifests Terraform, Dockerfiles
2. **Hugging Face `Elicopter6/qwen-7b-chia-ner`** — model card HF-standard : licence Apache 2.0, dataset CHIA de Nature 2020, impact carbone, citation BibTeX, snippet d'utilisation Python
3. **Pipeline MLOps en live dry-run** : détection de dérive Wasserstein (W₁ = 0.0949, seuil 0.08), rapport Evidently AI, simulation du réveil EC2 g4dn.xlarge via Boto3, fine-tuning QLoRA simulé (loss 0.284, F1 CHIA 58,3 %, précision 63 %), enregistrement dans MLflow Model Registry, push S3, auto-kill FinOps garanti par `finally` et `if: always()`
4. **MLflow Registry en production** — Model Registry hébergé en Cloud Run scale-to-zero, historique des versions `qwen-7b-chia-ner-lora` avec promotion `@champion`

---

## 🔒 Note confidentialité

Ces vidéos ne contiennent **aucune donnée patient réelle** :

- Les protocoles cliniques utilisés proviennent du dataset public **ClinicalTrials.gov** et du gold standard **CHIA** (Columbia University, Nature Scientific Data 2020, licence ouverte).
- Les logs et métriques MLflow montrés sont ceux du dry-run local, aucune donnée de production hospitalière.
- Les credentials AWS et Supabase ont été **volontairement retirés** du repository public pour des raisons de sécurité ; les workflows GitHub Actions restent pleinement fonctionnels si des secrets y sont injectés.

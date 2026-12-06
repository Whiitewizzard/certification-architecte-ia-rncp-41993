# 🎥 Script vidéo démo — Terraform IaC Stripe AI

**Durée cible** : 5 minutes · **Candidat** : Arnaud Hoarau · **Certification** : Jedha RNCP 41993 Bloc 2

## 📋 Avant d'enregistrer — checklist pré-tournage

### Setup technique

- [ ] **Résolution** 1920×1080 (Full HD), 30 fps minimum
- [ ] **Micro** : AirPods ou micro externe (pas le micro intégré portable, souffle)
- [ ] **Logiciel** : QuickTime (Mac, gratuit) · OBS Studio · Loom · ScreenFlow
- [ ] **Mode "Ne pas déranger"** activé (pas de notifs Slack / Mail à l'écran)
- [ ] **Zoom éditeur** : VS Code à 150 % (lisible en vidéo)
- [ ] **Terminal** : font 18-20 pt, thème clair ou foncé mais contrasté
- [ ] **Nettoyer** le desktop (pas de fichiers persos visibles)

### Fichiers / fenêtres préparés à l'avance

1. **VS Code** ouvert sur `~/Desktop/Jedha/Certification/Bloc2_Stripe/terraform/` avec `README.md` affiché
2. **Terminal 1** : prêt dans `environments/prod/`, chrono effectué
3. **Terminal 2** (optionnel) : pour la commande `tree` ou `ls -R`
4. **Navigateur** : onglet AWS Pricing Calculator Share link ouvert (pour cross-ref)
5. **Fichier `terraform.tfvars`** copié depuis `.example` (sinon `terraform plan` échoue)

### Test préalable (répétition)

- [ ] `terraform init` tourne sans erreur
- [ ] `terraform validate` passe
- [ ] `terraform plan` affiche ~ 40-50 ressources à créer
- [ ] Avoir le compte AWS configuré (`aws sts get-caller-identity` fonctionne)

---

## 🎬 Script — 5 minutes découpées

### 0:00 → 0:30 — Intro & contexte (30 s)

**[Caméra sur l'écran VS Code avec `README.md` ouvert]**

> *"Bonjour, je vous présente l'Infrastructure as Code de la plateforme de fraud scoring de Stripe, bâti en Terraform.*
> 
> *Objectif : déployer en 15 minutes sur un compte AWS vierge un socle production-grade — VPC Multi-AZ, Aurora PostgreSQL, DynamoDB feature store, S3 Data Lake WORM, Lambda Graviton avec Provisioned Concurrency, et une baseline IAM."*

**🎯 Action à l'écran** : scroll rapide sur le README pour montrer l'architecture et les 6 modules.

---

### 0:30 → 1:30 — Structure du projet (60 s)

**[VS Code — explorateur de fichiers ouvert à gauche]**

> *"Le projet est organisé en 2 niveaux : les modules réutilisables dans **modules/**, et la composition d'environnement dans **environments/prod/**.*
> 
> *Les 6 modules — VPC, IAM, Aurora, DynamoDB, S3-Lake, Lambda — ont chacun leur **main.tf**, **variables.tf**, **outputs.tf** et un **README** qui documente les choix de design et les trade-offs."*

**🎯 Actions à l'écran** :
1. Déplier `modules/` dans l'explorateur, cliquer sur `vpc/README.md` 2 secondes
2. Cliquer sur `aurora/main.tf`, scroller rapidement pour montrer le code
3. Cliquer sur `environments/prod/main.tf` → montrer l'orchestration des 6 modules

> *"Au niveau racine, le fichier **main.tf** orchestre les 6 modules et gère les dépendances : le VPC est créé en premier, puis les stocks de données, enfin la Lambda qui les référence."*

---

### 1:30 → 2:30 — Zoom sur un module : Lambda (60 s)

**[VS Code — `modules/lambda/main.tf`]**

> *"Prenons l'exemple du module Lambda pour illustrer la qualité du code.*
> 
> *La fonction tourne en **Python 3.12 sur Arm64 Graviton** — c'est 20 % moins cher que x86 pour la même perf. Elle est attachée au VPC pour accéder à Aurora en privé, avec **Provisioned Concurrency de 50** exécuteurs pré-chauffés pour garantir le p99 sous 100 ms."*

**🎯 Actions à l'écran** :
1. Scroller jusqu'à `aws_lambda_function.fraud_scoring` → highlighter les paramètres `architectures = ["arm64"]` et `memory_size = 512`
2. Scroller jusqu'à `aws_lambda_provisioned_concurrency_config.live`
3. Montrer `aws_iam_role_policy.scoped` → highlighter que les permissions sont scopées à l'ARN exact (`dynamodb:GetItem` + `s3:PutObject` sur `audit/*` uniquement)

> *"La policy IAM est strictement scopée au principe du moindre privilège : lecture DynamoDB sur la table features, écriture S3 sur le préfixe audit uniquement. Pas de wildcard, pas de **\*:\***."*

---

### 2:30 → 3:30 — Terraform init + validate + plan (60 s)

**[Terminal — `cd environments/prod/`]**

> *"Place à la démonstration live. J'initialise d'abord Terraform pour télécharger le provider AWS et les modules locaux."*

```bash
terraform init
```

**🎯 Attendre quelques secondes → le prompt revient**

> *"Terraform télécharge les providers. Ensuite je valide la syntaxe HCL de tous les modules."*

```bash
terraform validate
```

**[Output attendu : `Success! The configuration is valid.`]**

> *"Enfin, le `terraform plan` me montre ce qui serait créé sans toucher à AWS. Aucune ressource n'est provisionnée à cette étape — zéro coût."*

```bash
terraform plan -out=plan.out
```

**🎯 Actions à l'écran** :
- Laisser dérouler le plan output
- Pointer **"Plan: 42 to add, 0 to change, 0 to destroy"** (ou nombre similaire)
- Scroller rapidement pour montrer les ressources clés (VPC, Aurora, Lambda)

---

### 3:30 → 4:15 — CI GitHub Actions (45 s)

**[VS Code — `.github/workflows/terraform-plan.yml`]**

> *"Le projet est aussi industrialisé en CI/CD. À chaque pull request, GitHub Actions exécute automatiquement **fmt**, **init**, **validate**, **plan**, et **tflint**, puis commente le résultat du plan dans la PR pour review par un pair."*

**🎯 Actions à l'écran** :
1. Ouvrir le fichier `.github/workflows/terraform-plan.yml`
2. Scroller pour montrer les 5 jobs
3. (Optionnel) Ouvrir le navigateur sur l'onglet "Actions" du repo GitHub → montrer un build vert

> *"Ça garantit qu'aucun code Terraform cassé ne peut atterrir sur `main`."*

---

### 4:15 → 4:50 — Résultat & cost warning (35 s)

**[VS Code — README.md section "Coût estimé"]**

> *"Un `terraform apply` complet déploierait ce stack en environ 15 minutes et coûterait **12 500 € par mois** en OnDemand. Dans le cadre de la démo cert, je m'arrête volontairement au `plan` validé — c'est suffisant pour prouver que l'infra est reproductible, sans facture AWS."*

**🎯 Actions à l'écran** :
- Scroller sur le tableau "Coût estimé" du README
- Pointer la ligne "Total mensuel ≈ 12 545 €"
- (Optionnel) Ouvrir l'onglet AWS Pricing Calculator Share link en cross-ref

---

### 4:50 → 5:00 — Conclusion (10 s)

**[VS Code — README.md en haut]**

> *"Voilà : 6 modules Terraform, 42 ressources, CI/CD, documentation, prêts à déployer. Le code est public sur GitHub : github.com/Whiitewizzard/stripe-architecture-terraform. Merci."*

---

## 🎙️ Conseils de prise de parole

- **Débit** : 150 mots/minute (parle un peu plus lentement que la normale)
- **Pauses** : respire 1 seconde entre chaque action à l'écran (ne pas enchaîner click sur click sur commentaire)
- **Jargon** : définis "Graviton" / "PC" / "WORM" en 2-3 mots inline si pas évident
- **Volume** : parle fort et clair, pas de "euh" ni de "donc" en remplissage

---

## 🚨 Erreurs à éviter

| Erreur | Antidote |
|---|---|
| Montrer un `terraform plan` qui échoue en live | Faire 2 répétitions complètes avant d'enregistrer |
| Afficher accidentellement des credentials AWS | `aws sts get-caller-identity` masque le secret, mais vérifie l'env avant |
| Audio saturé ou trop faible | Enregistre 10 s de test, écoute avant la vraie prise |
| Vidéo > 7 min | Chrono visible pendant le tournage, coupe en post-prod si besoin |
| Oublier de montrer le lien AWS Pricing Calculator | Garde l'onglet navigateur ouvert en permanence |

---

## 📤 Après l'enregistrement

### 1. Édition minimale

- Couper les 2-3 premières secondes de silence au début
- Couper les 2-3 secondes à la fin
- Pas de musique de fond (bruit parasite pour la narration tech)
- Export : MP4 H.264, 1920×1080, 30 fps, bitrate ~ 5 Mbps

### 2. Upload

**Options par ordre de préférence** :

1. **YouTube non-répertorié** (gratuit, lien partageable) :
   - Titre : *"Stripe AI Infrastructure — Terraform MVP · Jedha Bloc 2"*
   - Description : lien vers le repo GitHub + lien Pricing Calculator
   - Visibilité : **Non répertorié** (pas Private, pas Public)

2. **Loom** (si tu as un compte, affichage auto des commentaires)

3. **Google Drive** avec partage lien (fallback)

### 3. Mettre à jour le repo GitHub

Dans `README.md`, ajouter en haut :

```markdown
🎥 **Vidéo démo** : [YouTube — 5 min](https://youtu.be/XXXXX)
```

Puis commit + push :

```bash
git add README.md
git commit -m "docs: add demo video link"
git push
```

### 4. Transmettre au jury

- Lien GitHub repo : `https://github.com/Whiitewizzard/stripe-architecture-terraform`
- Lien vidéo YouTube : `https://youtu.be/XXXXX`
- Lien AWS Pricing Calculator : `https://calculator.aws/#/estimate?id=d572da359a8474f2d8faf1029b54f0bbbfa6bbf5`

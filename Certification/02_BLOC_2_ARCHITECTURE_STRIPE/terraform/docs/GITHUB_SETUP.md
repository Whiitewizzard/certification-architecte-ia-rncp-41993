# 🚀 Push du repo sur GitHub — mode d'emploi

Guide pas-à-pas pour pusher le dossier `terraform/` sur ton compte GitHub `Whiitewizzard`.

---

## Étape 1 — Créer le repo sur GitHub.com

### Option A — Via l'interface web (plus simple)

1. Va sur https://github.com/new
2. **Repository name** : `stripe-architecture-terraform`
3. **Description** : `Terraform IaC for Stripe AI fraud scoring platform · Jedha RNCP 41993 Bloc 2 certification`
4. **Visibility** : **Public** (requis pour que le jury puisse review sans account)
5. **Important** : **NE PAS cocher** "Add a README file", "Add .gitignore", ou "Choose a license" → on les a déjà en local
6. Clique **Create repository**

### Option B — Via la CLI GitHub (plus rapide)

Si tu as `gh` installé (`brew install gh` + `gh auth login`) :

```bash
gh repo create Whiitewizzard/stripe-architecture-terraform \
  --public \
  --description "Terraform IaC for Stripe AI fraud scoring platform · Jedha RNCP 41993 Bloc 2 certification" \
  --source . \
  --remote origin
```

→ ça crée le repo distant **et** configure le remote local en 1 commande.

---

## Étape 2 — Initialiser Git et faire le premier push

Depuis `~/Desktop/Jedha/Certification/Bloc2_Stripe/terraform/` :

```bash
# 1. Positionne-toi dans le dossier terraform
cd ~/Desktop/Jedha/Certification/Bloc2_Stripe/terraform

# 2. Initialise Git
git init

# 3. Configure ton identité Git (si pas déjà fait globalement)
git config user.name "Arnaud Hoarau"
git config user.email "ton.email@proton.me"

# 4. Ajoute tous les fichiers (le .gitignore exclut déjà les secrets)
git add .

# 5. Vérifie ce qui va être commit (SURTOUT vérifier qu'aucun .tfvars ou .tfstate ne traîne)
git status

# 6. Premier commit
git commit -m "feat: initial Terraform MVP for Stripe AI Infrastructure

- 6 modules: vpc, iam, aurora, dynamodb, s3-lake, lambda
- 3-AZ layout in eu-west-3 (Paris) for GDPR data residency
- Multi-AZ Aurora with KMS CMK + Secrets Manager
- Lambda Graviton Arm64 + Provisioned Concurrency 50
- S3 Data Lake with Object Lock WORM (7 years)
- GitHub Actions CI with terraform fmt/validate/plan
- Full README + ARCHITECTURE.md + video script

Jedha RNCP 41993 Bloc 2 - Architecte IA certification"

# 7. Renomme la branche en main (standard GitHub)
git branch -M main

# 8. Lie le repo local au repo distant (si pas déjà fait avec gh)
git remote add origin https://github.com/Whiitewizzard/stripe-architecture-terraform.git

# 9. Push vers GitHub
git push -u origin main
```

**→ Vérification** : va sur https://github.com/Whiitewizzard/stripe-architecture-terraform, tu devrais voir tous les fichiers.

---

## Étape 3 — Vérifier que la CI tourne

1. Va sur https://github.com/Whiitewizzard/stripe-architecture-terraform/actions
2. Tu devrais voir le workflow **"Terraform CI"** en cours ou terminé
3. **Attendu** : badge vert ✅ pour `terraform` et `tflint`
4. Si rouge ❌ : clique dessus pour voir le log, probablement un petit ajustement HCL. Dis-moi, je corrige.

---

## Étape 4 — Ajouter des topics (SEO + lisibilité jury)

Sur la page du repo, clique sur l'engrenage à côté de "About" en haut à droite, puis ajoute :

- `terraform`
- `aws`
- `infrastructure-as-code`
- `iac`
- `jedha`
- `rncp-41993`
- `architecte-ia`
- `fraud-detection`
- `multi-az`
- `pci-dss`

---

## Étape 5 — Vérifier qu'aucun secret n'a été commit (CRITIQUE)

```bash
# Vérifie que ces fichiers ne sont PAS dans git
git ls-files | grep -E "\.(tfstate|tfvars)$"
# ↑ ne doit RIEN retourner (sauf terraform.tfvars.example qui est OK)

# Scan avec gitleaks (optionnel mais recommandé)
brew install gitleaks   # si pas installé
gitleaks detect --source . --verbose
```

Si gitleaks trouve quelque chose :
```bash
# Supprime le fichier concerné
git rm --cached <file>
# Ajoute au .gitignore
echo "<file>" >> .gitignore
git add .gitignore
git commit -m "chore: remove accidentally committed secret"
git push --force-with-lease   # si déjà push, re-push force (prudent)
# Puis fais tourner les secrets concernés
```

---

## Étape 6 — Transmission au jury

Dans le livrable final (email ou plateforme Jedha), inclure :

> **Repo IaC Terraform** : https://github.com/Whiitewizzard/stripe-architecture-terraform
>
> **CI badge** : [![Terraform CI](https://github.com/Whiitewizzard/stripe-architecture-terraform/actions/workflows/terraform-plan.yml/badge.svg)](https://github.com/Whiitewizzard/stripe-architecture-terraform/actions)
>
> **Vidéo démo** : https://youtu.be/XXXXX (upload après enregistrement)
>
> **Instructions reproduction** : voir [README.md](https://github.com/Whiitewizzard/stripe-architecture-terraform#démarrage-rapide)

---

## 🆘 Troubleshooting

### `remote: Permission denied` au push

Tu n'es pas authentifié avec GitHub. Options :

1. **HTTPS + token** : 
   - Génère un Personal Access Token sur https://github.com/settings/tokens
   - `git remote set-url origin https://<USERNAME>:<TOKEN>@github.com/Whiitewizzard/stripe-architecture-terraform.git`

2. **SSH** (meilleur long terme) :
   - Génère une clé SSH : `ssh-keygen -t ed25519 -C "ton.email@proton.me"`
   - Ajoute `~/.ssh/id_ed25519.pub` à https://github.com/settings/keys
   - `git remote set-url origin git@github.com:Whiitewizzard/stripe-architecture-terraform.git`

### `error: failed to push some refs` 

```bash
git pull --rebase origin main
git push
```

### CI qui échoue sur `terraform validate`

Erreur de syntaxe quelque part. Lance en local :
```bash
cd environments/prod
terraform init
terraform validate
```
→ affiche le fichier et la ligne concernés. Envoie-moi le message, je corrige.

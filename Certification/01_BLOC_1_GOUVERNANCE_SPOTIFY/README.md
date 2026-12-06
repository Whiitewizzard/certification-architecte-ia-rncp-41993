# Bloc 1 — Data Governance and Strategy

**Cas d'étude : Spotify — Framework de gouvernance des données & de l'IA**

Candidat : **Arnaud Hoarau**
Certification : **Jedha — RNCP 41993 Architecte en Intelligence Artificielle (Niveau 7)**
Soutenance : **Décembre 2026** (15 min présentation + 15 min Q&A)

---

## Résumé exécutif

Framework de gouvernance des données et de l'IA conçu pour Spotify, acteur mondial du streaming audio opérant dans **180 pays** auprès de **450 millions d'utilisateurs actifs**. Le plan vise à faire passer la maturité data du groupe de **2,4 à 3,5 sur 5** en **18 mois**, pour un budget de **3,1 millions d'euros** et un retour prudent estimé à **12 millions d'euros** (facteur 4).

La méthode croise deux référentiels : **Gartner EIM** pour le diagnostic de maturité en amont, **DMBOK de la DAMA** pour la stack technique opérationnelle en aval.

### Chiffres clés

| Indicateur | Valeur |
|---|---|
| Sanction IMY juin 2023 (motif RGPD Article 15) | **5 M€** |
| Maturité Gartner EIM actuelle → cible 18 mois | **2,4 / 5 → 3,5 / 5** |
| Framework | **9 principes · 4 cadres · 6 rôles** |
| Center of Excellence | **3 ETP centraux + 6 Data Stewards fédérés** |
| Matrice RACI | **10 décisions critiques couvertes** |
| Pilote DSAR | **12 semaines · SLA cible < 15 j** (vs 30 j légaux) |
| Taux d'automatisation DSAR cible | **≥ 70 %** |
| Investissement total | **3,1 M€ sur 18 mois** |
| ROI prudent attendu | **12 M€ (facteur 4)** |
| Cadres réglementaires couverts | RGPD · EU AI Act · CCPA · PCI-DSS · DPDPA |

### Principe structurant

Un **modèle hybride CoE (Hub & Spoke)** avec un hub central très léger (3 ETP) qui donne les règles et outille, et 6 Data Stewards distribués dans les Tribes produit (Marketing, Curation, Engineering, Ads, Podcast, Payment) qui assurent la qualité métier.

---

## Structure des livrables

```
Livrables/
├── 00_Dossier_Complet_Spotify.docx + .pdf        # Dossier maître consolidé (80+ pages)
├── 01_Diagnostic_Maturite_Spotify.docx + .pdf    # Diagnostic Gartner EIM croisé DMBOK
├── 01_Annexe_Grille_Gartner_DMBOK.xlsx           # Grille d'audit détaillée
├── 02_Plan_de_Gouvernance_Spotify.docx + .pdf    # Framework complet (principes, cadres, rôles, RACI)
├── 02_Schema_Roles_RACI_Spotify.pptx + .pdf      # Organigramme Hub & Spoke (charte Spotify)
├── 02_Annexe_Matrice_RACI.xlsx                   # Matrice RACI 10 décisions × 9 rôles
├── 02_Annexe_Checklist_Conformite.xlsx           # Check-list conformité multi-juridictionnelle
├── 03_Plan_Implementation_Spotify.docx + .pdf    # Roadmap 18 mois (3 phases) + pilote DSAR
├── 04_Presentation_Executive_Spotify.pptx + .pdf # Deck 10 slides (15 min soutenance)
└── LIENS_GITHUB_ET_DEMO.txt                      # Liens repo mega-certif + mention pas de vidéo
```

---

## Détail des livrables

### 00 — Dossier Complet Spotify

Dossier maître consolidé de plus de 80 pages réunissant l'intégralité du cadrage, du diagnostic, du framework de gouvernance, de l'organisation cible et du plan d'implémentation. Document de référence unique pour le jury.

### 01 — Diagnostic Maturité

Évaluation croisée de la maturité data de Spotify sur **10 dimensions** communes à **Gartner EIM** (Enterprise Information Management) et **DMBOK** de la DAMA : gouvernance, qualité, architecture, conformité, usage, sécurité, culture, intégration, analytics et metadata management.

Résultat global : **2,4 sur 5** (entre Reactive et Proactive). Profil déséquilibré, fort sur la tech (3/5), faible sur le pilotage et la conformité (2/5). Cible à 18 mois : **3,5 sur 5** (niveau Proactive stable).

Trois chantiers prioritaires identifiés et lancés dès le mois 1 :
- Automatiser les DSAR (motif direct de la sanction IMY)
- Créer un comité de gouvernance co-présidé par CDO + Head of AI
- Rendre les Model Cards obligatoires pour tous les modèles en production

### 02 — Plan de Gouvernance

Framework complet en 3 piliers :

- **9 principes de gouvernance** : Accountability, Transparency, Data Security, Data Quality, Compliance, Data Minimization, User Rights, Continuous Improvement, et un neuvième nouveau **AI Ethics** (explicabilité + détection de biais).
- **4 cadres de conformité couverts par une matrice unique** (80 % d'exigences communes) : **RGPD** (UE), **CCPA** (Californie), **PCI-DSS** (paiement carte), **EU AI Act** (IA). Cadre émergent **DPDPA Inde** inclus en anticipation de l'ouverture du marché.
- **6 rôles clés** : CDO, DPO, Data Steward (un par Tribe), Governance Committee (coprésidé CDO + Head of AI, mensuel), **Model Owner (NEW)**, **AI Risk Owner (NEW)**. Les deux rôles NEW sont spécifiques à l'IA, inexistants chez Spotify aujourd'hui.

Le document inclut le **schéma d'organisation Hub & Spoke** (fichier séparé `02_Schema_Roles_RACI_Spotify.pptx`), la **matrice RACI** sur 10 décisions critiques et la **check-list de conformité** multi-juridictionnelle en annexes Excel.

### 03 — Plan d'Implémentation

Roadmap en 3 phases de 6 mois avec **paliers décisionnels** : on n'engage la phase suivante que si les objectifs de la phase actuelle sont atteints.

- **Phase 1 (M1–M3)** : pilote DSAR + socle catalogue (OneTrust + Collibra en production, 5 systèmes intégrés, mentions Articles 13 et 14 refondues, SLA DSAR descendu sous 15 jours)
- **Phase 2 (M4–M9)** : qualité métadonnées de contenu (Talend Data Quality opérationnel, Reltio en production, −60 % d'erreurs sur les redevances artistes)
- **Phase 3 (M10–M18)** : gouvernance IA et conformité EU AI Act (AI Ethics Review, MLflow Model Registry gouverné, première FRIA sur AI DJ, audit externe AI Act, 100 % des modèles IA gouvernés)

Détail chiffré du **pilote DSAR 12 semaines** (6 étapes séquentielles de cartographie PII → test de charge 100 DSAR → revue Committee) et des **sept indicateurs clés** suivis mensuellement par le Committee et trimestriellement par le COMEX.

### 04 — Présentation Executive

**Deck de 10 slides** calibré pour 15 minutes de soutenance orale, charte Spotify (fond noir `#191414`, accent vert `#1DB954`). Mappe précisément les 15 minutes de présentation sur les 3 chantiers prioritaires, le framework, le CoE, le pilote DSAR, la stack DMBOK, la roadmap, le budget et les 3 décisions demandées au COMEX simulé.

---

## Compétences RNCP 41993 Bloc 1 couvertes

| Compétence | Livrable principal |
|---|---|
| Diagnostiquer la maturité data d'une organisation | 01 (grille Gartner EIM + DMBOK) |
| Concevoir un framework de gouvernance des données et de l'IA | 02 (9 principes, 4 cadres, 6 rôles) |
| Définir une organisation data cible et ses rôles | 02 (CoE Hub & Spoke + schéma RACI) |
| Assurer la conformité multi-juridictionnelle | 02 (checklist + matrice unique 5 cadres) |
| Planifier une mise en œuvre réaliste et chiffrée | 03 (roadmap 18 mois + pilote DSAR 12 semaines + budget 3,1 M€) |
| Présenter un plan de gouvernance à un COMEX | 04 (deck exécutif 10 slides) |
| Maîtriser les référentiels professionnels | Croisement explicite Gartner EIM + DMBOK (DAMA) partout |

---

## ️ Stack méthodologique & technologique

**Référentiels & méthodes** : Gartner EIM (diagnostic maturité) · DMBOK de la DAMA (stack opérationnelle) · RACI (clarification responsabilités) · FRIA (étude impact droits fondamentaux, EU AI Act Article 27) · DPIA (RGPD Article 35)

**Cadres réglementaires** : RGPD · CCPA · PCI-DSS · EU AI Act · DPDPA Inde

**Outils de la stack DMBOK (6 outils, 3 vagues)** :
- Vague 1 (0–90 j) : **OneTrust** (Privacy) · **Collibra Data Intelligence Cloud** (Catalog)
- Vague 2 (90–180 j) : **Talend Data Quality** · **OpenLineage + Marquez** (Lineage)
- Vague 3 (6–12 mois) : **Reltio** (Master Data) · **MLflow + Fiddler AI** (Model Registry + Bias Monitoring)

**Pattern transverse** : **Data Contract** (engagement formel entre deux équipes sur un flux de données) sur toute la stack.

**Modèle d'organisation** : **Center of Excellence (CoE) hybride Hub & Spoke** (3 ETP centraux + 6 Data Stewards fédérés dans les Tribes)

---

## Annexes externes (non incluses dans ce dossier `Livrables/`)

- **Pitch oral 15 minutes + 28 Q/R anticipées** : conservé hors livrable (support de préparation personnel, format `.docx` + `.pdf`)
- **Explication / Glossaire** boomer-friendly : conservé hors livrable (support de révision personnel)

---

## Lien soutenance

- Format épreuve : **15 min présentation + 15 min Q&A** (30 min total)
- Référentiel : RNCP 41993 Architecte en Intelligence Artificielle
- Organisme certificateur : Jedha Bootcamp (France Compétences)
- Nature du bloc : **gouvernance stratégique** (DMBOK, Gartner, RACI, RGPD / AI Act). Pas de déploiement applicatif ni de démonstration vidéo.

---

*Dernière mise à jour : Décembre 2026*

# 🎥 Lien de la démo vidéo

## Pourquoi un lien et pas un fichier directement dans le repo ?

La vidéo pèse **~644 Mo** (format .mov · résolution Retina 3456×2234 · H.264 + AAC audio · ~8 min).

GitHub limite les fichiers versionnés à **100 Mo chacun** (git-lfs peut gérer plus gros mais ajoute une complexité inutile pour un simple livrable à visionner).

J'ai donc choisi de l'héberger sur **Google Drive**, à l'image de Christopher et de la plupart des candidats Jedha.

---

## 📺 Lien de visionnage

👉 **[VIDÉO DÉMO — INFRA EN PRODUCTION](https://drive.google.com/file/d/1qfeTTp7G0lMidoYo4CDOKgdufFSIR7rL/view?usp=drive_link)**

Hébergé sur Google Drive, en accès **"toute personne disposant du lien"**. Format `.mov`, lisible directement dans le lecteur intégré de Drive (ou téléchargeable).

---

## 🎬 Contenu de la vidéo (8 segments)

| Segment | Durée cumulée | Contenu |
|---|---|---|
| 1 — Introduction + Infra | 0 → 15 s | `docker compose ps` + vérification des 6 containers |
| 2 — Flux streaming | 15 → 30 s | Producer Kafka + Consumer en temps réel |
| 3 — Démo scénarisée | 30 → 1 min 20 | `python run_full_demo.py` — 5 transactions : 2 légitimes, 2 fraudes, 1 corrompue |
| 4 — Inspection Kafka UI | 1 min 20 → 1 min 45 | Topics + Consumer group `fraud_consumer` (lag 0) |
| 5 — Email d'alerte | 1 min 45 → 2 min 05 | Email SMTP reçu quelques secondes après la fraude critique |
| 6 — Gouvernance MLflow | 2 min 05 → 2 min 35 | Model Registry `fraud_detector@champion` avec 4 versions |
| 7 — Batch Airflow | 2 min 35 → 3 min 05 | DAG `daily_fraud_report` cron 0 7 * * * |
| 8 — Base Neon & clôture | 3 min 05 → 3 min 45 | Tables `fraud_predictions` + `transactions_log` pseudonymisée · S3 bucket reports |

---

## 🔒 Note confidentialité

La vidéo ne contient **aucune donnée personnelle** réelle :

- Les transactions montrées viennent soit de l'API HuggingFace (dataset Sparkov public), soit du script d'injection scénarisé (données synthétiques — Honolulu / Moscou, dates fictives, cc_num qui ne correspond à aucune vraie carte)
- La boîte email affichée (`arnaudhoarau0@gmail.com`) est une adresse technique dédiée au projet, créée exprès pour cette démonstration et détruite après la soutenance.

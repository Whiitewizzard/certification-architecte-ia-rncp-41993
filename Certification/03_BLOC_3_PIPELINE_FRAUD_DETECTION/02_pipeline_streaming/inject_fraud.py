"""
inject_fraud.py — injecte manuellement une transaction au profil "suspect"
dans le topic Kafka `transactions`.

Utilisé UNIQUEMENT pour la démo / les captures d'écran : quand l'API HF
stream une vague de petites tx "clean" (toutes < 50 % de proba), aucune
fraude n'est détectée à l'écran. Ce script publie une tx qui coche les
cases connues du modèle pour déclencher à coup sûr un `🚨 FRAUD` :

  - montant élevé (amt ≈ $4 800)
  - horaire nocturne (2h30 du matin UTC → feature hour=2)
  - distance domicile ↔ marchand très grande (~70° de latitude/longitude)
  - catégorie "shopping_net" (vecteur de fraude e-commerce classique)

Le message respecte le schéma Pandera (validation passera), seul le
modèle de scoring devrait lever l'alerte.

Lancer (depuis le venv du projet, pipeline up) :
    python inject_fraud.py            # pousse 1 tx suspecte
    python inject_fraud.py --n 3      # pousse 3 tx suspectes d'affilée
"""

import argparse
import json
import time

from confluent_kafka import Producer


TOPIC = "transactions"
BOOTSTRAP = "localhost:9092"


def _now_ms_at_night() -> int:
    """
    Retourne un timestamp unix en millisecondes correspondant à AUJOURD'HUI
    à 02:30 UTC — horaire typique de fraude. Si on appelait time.time() direct,
    la tx tomberait à l'heure actuelle (souvent en journée) et le signal
    "hour nocturne" serait perdu.
    """
    now_s = int(time.time())
    today_midnight = now_s - (now_s % 86400)
    return (today_midnight + 2 * 3600 + 30 * 60) * 1000  # 02:30 UTC en ms


def build_suspicious_tx() -> dict:
    """
    Construit une transaction qui respecte le contrat Pandera (passera la
    validation) mais qui présente les signaux de fraude que le modèle a appris
    pendant l'entraînement.
    """
    return {
        # Identifiants techniques
        "cc_num": 4532015112830366,       # 16 chiffres, format carte Visa classique
        "trans_num": f"demo_{int(time.time())}",

        # Montant + marchand → SIGNAL FORT #1 (gros montant)
        "amt": 4812.57,
        "merchant": "fraud_Keeling-Crist",
        "category": "shopping_net",       # e-commerce = vecteur fraude n°1

        # PII client (seront droppées par le consumer avant scoring)
        "first": "John",
        "last": "Doe",
        "street": "742 Evergreen Terrace",
        "city": "Springfield",
        "state": "IL",
        "zip": 62701,
        "job": "Nuclear safety inspector",
        "dob": "1965-05-12",              # âgé → +sensible dans le modèle

        # Géoloc client (Illinois) vs marchand (Alaska) → SIGNAL FORT #2
        # L1 distance ≈ |61.2-39.8| + |-149.9-(-89.6)| ≈ 21 + 60 = 81 degrés.
        # L'entraînement voit rarement des distances > 5 pour une tx légitime.
        "lat": 39.7817,
        "long": -89.6501,
        "merch_lat": 61.2181,             # Anchorage, Alaska
        "merch_long": -149.9003,
        "city_pop": 114394,

        # Timestamp → SIGNAL FORT #3 (horaire nocturne)
        "current_time": _now_ms_at_night(),
        "gender": "M",
    }


def main():
    parser = argparse.ArgumentParser(description="Injecte des tx suspectes dans Kafka.")
    parser.add_argument("--n", type=int, default=1, help="Nombre de tx à publier (défaut 1)")
    parser.add_argument("--bootstrap", default=BOOTSTRAP, help="Broker Kafka")
    args = parser.parse_args()

    producer = Producer({"bootstrap.servers": args.bootstrap})

    for i in range(args.n):
        tx = build_suspicious_tx()
        # Format "split" DataFrame → même shape que ce que l'API HF renvoie,
        # comme ça le consumer déballe pareil
        payload = {
            "columns": list(tx.keys()),
            "index": [0],
            "data": [list(tx.values())],
        }
        producer.produce(TOPIC, value=json.dumps(payload).encode("utf-8"))
        producer.poll(0)
        print(f"💉 Tx suspecte #{i+1} publiée sur '{TOPIC}' → "
              f"${tx['amt']:.2f} chez {tx['merchant']} (shopping_net, 02:30 UTC, "
              f"distance ~80°)")
        time.sleep(0.3)

    producer.flush(timeout=5)
    print(f"\n✅ {args.n} tx injectée(s). Le consumer devrait logger "
          f"'🚨 FRAUD' dans la seconde qui vient.")


if __name__ == "__main__":
    main()

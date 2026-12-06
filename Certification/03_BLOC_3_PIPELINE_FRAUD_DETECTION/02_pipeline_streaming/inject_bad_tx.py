"""
inject_bad_tx.py — injecte une transaction VOLONTAIREMENT corrompue dans
le topic Kafka `transactions` pour prouver que le filtre Pandera fait son
boulot.

Même logique que inject_fraud.py mais à l'envers : au lieu d'une tx au
profil suspect (que le modèle doit flaguer), on publie une tx aux types
et valeurs cassés (que Pandera doit rejeter AVANT même d'atteindre le
modèle).

Violations volontaires de FraudTransactionSchema (schemas.py) :
  1. cc_num     = 42            → viole in_range(1e9, 1e19)
  2. amt        = -125.4        → viole greater_than(0)
  3. category   = "crypto_nft"  → viole isin(CATEGORIES_VALIDES)
  4. state      = "france"      → viole regex ^[A-Z]{2}$
  5. lat        = 999.0         → viole in_range(-90, 90)
  6. merch_long = -200.5        → viole in_range(-180, 180)

Côté consumer, on doit voir dans le terminal :

    ⚠  Batch rejeté (1 tx) — validation Pandera a échoué :
     column      check                           failure_case
     cc_num      in_range(1000000000, ...)       42
     amt         greater_than(0)                 -125.4
     category    isin(...)                       crypto_nft
     state       str_matches(^[A-Z]{2}$)         france
     lat         in_range(-90, 90)               999.0
     merch_long  in_range(-180, 180)             -200.5
       → Stats cumulées : X ok / 1 rejetés

Lancer (depuis le venv du projet, pipeline up) :
    python inject_bad_tx.py
"""

import json
import time

from confluent_kafka import Producer


TOPIC = "transactions"
BOOTSTRAP = "localhost:9092"


def build_bad_tx() -> dict:
    """
    Construit une tx qui viole SIX règles Pandera en même temps.
    Les autres champs restent valides pour qu'on soit sûr que ce sont
    bien ces 6-là qui déclenchent la rejection (et pas un oubli de clé).
    """
    return {
        # --- VIOLATIONS VOLONTAIRES ---
        "cc_num": 42,                    # viole in_range(1e9, 1e19)
        "amt": -125.4,                    # viole greater_than(0)
        "category": "crypto_nft",         # viole isin(CATEGORIES_VALIDES)
        "state": "france",                # viole regex ^[A-Z]{2}$
        "lat": 999.0,                     # viole in_range(-90, 90)
        "merch_long": -200.5,             # viole in_range(-180, 180)

        # --- champs valides (pour que le reste passe) ---
        "trans_num": f"bad_{int(time.time())}",
        "merchant": "fraud_TestCorp",
        "first": "Jane",
        "last": "Doe",
        "street": "1 Infinite Loop",
        "city": "Cupertino",
        "zip": 95014,
        "job": "QA Engineer",
        "dob": "1990-06-15",
        "long": -89.6501,
        "merch_lat": 39.7817,
        "city_pop": 60000,
        "current_time": int(time.time() * 1000),
        "gender": "F",
    }


def main():
    producer = Producer({"bootstrap.servers": BOOTSTRAP})

    bad = build_bad_tx()
    # Même format "split" que l'API HF — le consumer déballe pareil
    payload = {
        "columns": list(bad.keys()),
        "index": [0],
        "data": [list(bad.values())],
    }
    producer.produce(TOPIC, value=json.dumps(payload).encode("utf-8"))
    producer.flush(timeout=5)

    print(f"💥 Tx corrompue publiée sur '{TOPIC}' avec 6 violations Pandera.")
    print("   → Regarde le terminal consumer : le batch doit être rejeté")
    print("     avec le détail des 6 règles qui échouent.")


if __name__ == "__main__":
    main()

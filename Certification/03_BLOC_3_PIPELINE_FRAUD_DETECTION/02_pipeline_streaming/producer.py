"""
PRODUCER — étape EXTRACT du pipeline temps réel.

Toutes les X secondes :
  1. appelle l'API HuggingFace Space fraud detection (GET /current-transactions)
  2. publie la réponse brute telle quelle dans le topic Kafka "transactions"

Le producer ne transforme RIEN : son seul travail est de pousser la donnée
brute dans Kafka le plus vite possible. Toute l'intelligence (prédiction,
stockage, alerte) est côté consumer.

Lancer :
    python producer.py
"""

import os
import time

import requests
from confluent_kafka import Producer
from confluent_kafka.admin import AdminClient, NewTopic

API_URL = os.getenv(
    "FRAUD_API_URL",
    "https://sdacelo-real-time-fraud-detection.hf.space/current-transactions",
)
TOPIC = "transactions"
POLL_INTERVAL_SECONDS = int(os.getenv("POLL_INTERVAL_SECONDS", "60"))

# En local : config Kafka tient en 1 ligne (pas de SASL/SSL comme Confluent Cloud).
KAFKA_CONF = {"bootstrap.servers": os.getenv("KAFKA_BOOTSTRAP", "localhost:9092")}


def create_topic_if_needed():
    """Crée le topic s'il n'existe pas (idempotent)."""
    admin = AdminClient(KAFKA_CONF)
    if TOPIC not in admin.list_topics(timeout=10).topics:
        admin.create_topics(
            [NewTopic(TOPIC, num_partitions=3, replication_factor=1)]
        )
        print(f"✅ Topic '{TOPIC}' créé (3 partitions)")
    else:
        print(f"✅ Topic '{TOPIC}' déjà existant")


def acked(err, msg):
    """Callback appelé quand Kafka confirme (ou non) la livraison."""
    if err is not None:
        print(f"❌ Échec de livraison : {err}")
    else:
        print(
            f"  → delivered topic={msg.topic()} partition={msg.partition()} offset={msg.offset()}"
        )


def main():
    create_topic_if_needed()
    producer = Producer(KAFKA_CONF)
    print(f"\n🚀 Producer démarré")
    print(f"   API source : {API_URL}")
    print(f"   Interval   : {POLL_INTERVAL_SECONDS}s")
    print(f"   Topic      : {TOPIC}\n")

    sent = 0
    try:
        while True:
            try:
                response = requests.get(API_URL, timeout=15)
            except requests.exceptions.RequestException as e:
                print(f"⚠️  API injoignable : {e}, retry dans {POLL_INTERVAL_SECONDS}s")
                time.sleep(POLL_INTERVAL_SECONDS)
                continue

            if response.status_code == 200:
                # L'API HF renvoie du JSON (string ou objet selon implémentation).
                # On publie BRUT, le consumer reparsera.
                raw = response.text
                producer.produce(
                    TOPIC,
                    key="transaction",
                    value=raw.encode("utf-8"),
                    on_delivery=acked,
                )
                producer.poll(0)  # déclenche les callbacks en attente
                sent += 1
                print(f"[{sent}] transaction publiée ({len(raw)} bytes)")
            else:
                print(f"⚠️  API HTTP {response.status_code}, retry prochain tick")

            time.sleep(POLL_INTERVAL_SECONDS)

    except KeyboardInterrupt:
        print(f"\n🛑 Arrêt demandé. {sent} transactions publiées au total.")
    finally:
        # On s'assure que le dernier message est bien parti
        producer.flush(timeout=10)


if __name__ == "__main__":
    main()

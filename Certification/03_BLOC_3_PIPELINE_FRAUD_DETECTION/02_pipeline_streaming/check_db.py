"""
check_db.py — vérifie l'état de la table `fraud_predictions` dans Neon.

Usage :
    python check_db.py            # résumé des 24 dernières heures
    python check_db.py --tail 20  # dernières 20 lignes (debug)
"""

import argparse
import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()


def _normalize_database_uri(uri):
    """Force le driver psycopg2 (installé) au lieu de psycopg3 (SQLAlchemy default)."""
    if not uri:
        return uri
    if uri.startswith("postgresql://"):
        return uri.replace("postgresql://", "postgresql+psycopg2://", 1)
    if uri.startswith("postgres://"):
        return uri.replace("postgres://", "postgresql+psycopg2://", 1)
    return uri


DATABASE_URI = _normalize_database_uri(os.getenv("DATABASE_URI"))
TABLE_NAME = "fraud_predictions"


def summary():
    engine = create_engine(DATABASE_URI)
    with engine.connect() as conn:
        total = conn.execute(text(f"SELECT COUNT(*) FROM {TABLE_NAME}")).scalar()
        last_24h = conn.execute(
            text(
                f"SELECT COUNT(*) FROM {TABLE_NAME} "
                f"WHERE processed_at > now() - INTERVAL '24 hours'"
            )
        ).scalar()
        frauds_24h = conn.execute(
            text(
                f"SELECT COUNT(*) FROM {TABLE_NAME} "
                f"WHERE processed_at > now() - INTERVAL '24 hours' AND fraud_prediction = 1"
            )
        ).scalar()
        alerts_24h = conn.execute(
            text(
                f"SELECT COUNT(*) FROM {TABLE_NAME} "
                f"WHERE processed_at > now() - INTERVAL '24 hours' AND is_alert = TRUE"
            )
        ).scalar()
        avg_amount = conn.execute(
            text(f"SELECT COALESCE(AVG(amt), 0) FROM {TABLE_NAME}")
        ).scalar()

    print("─" * 50)
    print(f"  Table : {TABLE_NAME}")
    print("─" * 50)
    print(f"  Total transactions                 : {total:>8,}")
    print(f"  Transactions (24h glissantes)      : {last_24h:>8,}")
    print(f"  Fraudes prédites (24h)             : {frauds_24h:>8,}")
    print(f"  Alertes déclenchées (24h)          : {alerts_24h:>8,}")
    print(f"  Montant moyen par transaction      : $ {float(avg_amount):>7.2f}")
    rate = (frauds_24h / last_24h * 100) if last_24h else 0
    print(f"  Taux de fraude (24h)               : {rate:>7.2f} %")
    print("─" * 50)


def tail(n: int):
    engine = create_engine(DATABASE_URI)
    df = pd.read_sql(
        f"SELECT processed_at, merchant, amt, fraud_proba, is_alert "
        f"FROM {TABLE_NAME} ORDER BY processed_at DESC LIMIT {n}",
        engine,
    )
    print(df.to_string(index=False))


def main():
    if not DATABASE_URI:
        raise SystemExit("DATABASE_URI manquante — remplis le .env")
    parser = argparse.ArgumentParser()
    parser.add_argument("--tail", type=int, default=0, help="afficher les N dernières lignes")
    args = parser.parse_args()

    if args.tail > 0:
        tail(args.tail)
    else:
        summary()


if __name__ == "__main__":
    main()

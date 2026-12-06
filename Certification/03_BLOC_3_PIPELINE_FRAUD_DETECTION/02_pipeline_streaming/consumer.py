"""
CONSUMER — étapes TRANSFORM + LOAD + ALERTE du pipeline temps réel.

Pour chaque message du topic "transactions" :
  1. TRANSFORM : parse le JSON, dérive les mêmes features qu'à l'entraînement
                 (hour, dow, age, distance), charge le modèle MLflow @champion
                 et prédit (fraud / no-fraud) + probabilité.
  2. LOAD      : INSERT la ligne (données + prédiction) dans Postgres (Neon) via
                 SQLAlchemy, table `fraud_predictions`.
  3. ALERTE    : si fraud détectée (proba > SEUIL), envoie un email SMTP Gmail
                 à l'équipe Fraud Risk.

Prérequis :
  - Kafka + MLflow lancés (docker compose up)
  - Modèle entraîné (python train.py) et aliasé @champion
  - Fichier .env rempli (DATABASE_URI + optionnellement Gmail)

Lancer :
    python consumer.py
"""

import hashlib
import json
import os
import smtplib
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import mlflow
import pandas as pd
from confluent_kafka import Consumer
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from schemas import validate_transaction_batch

load_dotenv()

# Compteurs de qualité données (reset à chaque redémarrage du consumer).
# TODO : à terme pousser dans Prometheus, pour l'instant un simple print périodique
_stats = {"validated": 0, "rejected": 0}

MLFLOW_TRACKING_URI = os.getenv("MLFLOW_TRACKING_URI", "http://localhost:4000")
MODEL_URI = "models:/fraud_detector@champion"
TOPIC = "transactions"
TABLE_NAME = "fraud_predictions"
AUDIT_TABLE_NAME = "transactions_log"   # table d'audit pseudonymisée (conformité LCB-FT)
FRAUD_THRESHOLD = float(os.getenv("FRAUD_THRESHOLD", "0.45"))  # proba au-dessus → alerte

# Salt pour pseudonymiser les PII avant stockage dans transactions_log.
# Généré une seule fois (openssl rand -hex 32) et placé dans .env.
# Sans salt → pas de pseudonymisation possible, on désactive la table d'audit.
SECRET_SALT = os.getenv("SECRET_SALT", "")


def _normalize_database_uri(uri: str | None) -> str | None:
    """Force le driver psycopg2 (installé) au lieu de psycopg3 (SQLAlchemy default)."""
    if not uri:
        return uri
    if uri.startswith("postgresql://"):
        return uri.replace("postgresql://", "postgresql+psycopg2://", 1)
    if uri.startswith("postgres://"):  # vieux format Heroku-style
        return uri.replace("postgres://", "postgresql+psycopg2://", 1)
    return uri


DATABASE_URI = _normalize_database_uri(os.getenv("DATABASE_URI"))
GMAIL_USER = os.getenv("GMAIL_USER")
GMAIL_APP_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
ALERT_RECIPIENT = os.getenv("ALERT_RECIPIENT", GMAIL_USER)

KAFKA_CONF = {
    "bootstrap.servers": os.getenv("KAFKA_BOOTSTRAP", "localhost:9092"),
    "group.id": "fraud_consumer",  # Kafka mémorise où on en est pour ce groupe
    "auto.offset.reset": "earliest",  # au 1er lancement, lire depuis le début
}

# Debug : afficher les colonnes au 1er message pour comprendre le format API
_debug_columns_printed = False


# -------------------------------------------------------------------
# Email alert
# -------------------------------------------------------------------
def send_fraud_alert(tx: pd.Series, proba: float):
    """Envoie un email d'alerte Fraud Risk quand une fraude est prédite."""
    if not (GMAIL_USER and GMAIL_APP_PASSWORD):
        print("   (email non configuré → alerte console uniquement)")
        return

    msg = MIMEMultipart()
    msg["From"] = GMAIL_USER
    msg["To"] = ALERT_RECIPIENT
    msg["Subject"] = (
        f"🚨 FRAUDE DÉTECTÉE — ${tx.get('amt', '?'):.2f} chez {tx.get('merchant', '?')}"
    )

    body = (
        "Alerte Fraud Detection — scoring temps réel\n" +
        "=" * 50 + "\n\n" +
        f"Montant        : $ {tx.get('amt', 0):.2f}\n"
        f"Marchand       : {tx.get('merchant', 'N/A')}\n"
        f"Catégorie      : {tx.get('category', 'N/A')}\n"
        f"État/Ville     : {tx.get('state', 'N/A')}\n"
        f"Probabilité    : {proba:.1%}\n\n"
        "Action recommandée : review manuelle par l'équipe Risk\n"
        "SLA human-in-the-loop : 4h (EU AI Act — système haut risque)\n\n"
        "— Pipeline Fraud Detection temps réel (Kafka → MLflow → Postgres)\n"
    )
    msg.attach(MIMEText(body, "plain"))

    try:
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.login(GMAIL_USER, GMAIL_APP_PASSWORD)
        server.sendmail(GMAIL_USER, ALERT_RECIPIENT, msg.as_string())
        server.quit()
        print(f"   📧 Email alerte envoyé à {ALERT_RECIPIENT}")
    except Exception as e:
        print(f"   ❌ Échec envoi email : {e}")


# -------------------------------------------------------------------
# Feature engineering (IDENTIQUE au train.py — contract critique)
# -------------------------------------------------------------------
PII_COLS_TO_DROP = [
    "trans_num",
    "first",
    "last",
    "street",
    "city",
    "zip",
    "cc_num",
    "dob",
    "job",
    "trans_date_trans_time",
    "unix_time",
    "current_time",  # colonne spécifique API HF (timestamp unix ms) — à drop après dérivation
]


def build_features(tx_df: pd.DataFrame) -> pd.DataFrame:
    """Applique le même feature engineering qu'à l'entraînement."""

    # Drop les colonnes "Unnamed:*" qui pourraient venir de l'API (défensif)
    unnamed_cols = [c for c in tx_df.columns if c.startswith("Unnamed")]
    if unnamed_cols:
        tx_df = tx_df.drop(columns=unnamed_cols)

    # L'API HuggingFace renvoie "current_time" (unix millisecondes) au lieu de
    # "trans_date_trans_time" du dataset d'entraînement. On normalise.
    if "trans_date_trans_time" not in tx_df.columns and "current_time" in tx_df.columns:
        tx_df["trans_date_trans_time"] = pd.to_datetime(tx_df["current_time"], unit="ms")

    tx_df["trans_date_trans_time"] = pd.to_datetime(tx_df["trans_date_trans_time"])
    tx_df["hour"] = tx_df["trans_date_trans_time"].dt.hour
    tx_df["dow"] = tx_df["trans_date_trans_time"].dt.dayofweek
    tx_df["dob"] = pd.to_datetime(tx_df["dob"])
    tx_df["age"] = (tx_df["trans_date_trans_time"] - tx_df["dob"]).dt.days // 365
    tx_df["distance"] = (
        (tx_df["merch_lat"] - tx_df["lat"]).abs()
        + (tx_df["merch_long"] - tx_df["long"]).abs()
    )
    cols_to_drop = [c for c in PII_COLS_TO_DROP if c in tx_df.columns]
    if "is_fraud" in tx_df.columns:  # au cas où l'API renvoie le label pour debug
        cols_to_drop.append("is_fraud")
    return tx_df.drop(columns=cols_to_drop)


# -------------------------------------------------------------------
# Pseudonymisation (SHA-256 salée) pour la table d'audit transactions_log
# -------------------------------------------------------------------
def _pseudonymize(value) -> str | None:
    """
    Transforme une PII en hash SHA-256 salé irréversible mais indexable.
    Si SECRET_SALT n'est pas configuré ou si value est None/vide → retourne None.
    """
    if not SECRET_SALT or value is None or value == "":
        return None
    payload = (SECRET_SALT + str(value)).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _mask_cc_num(cc_num) -> str | None:
    """
    Masquage PCI-DSS style : garde les 4 derniers chiffres, cache le reste.
    Permet à l'équipe Risk de référencer la carte dans sa com' au client
    sans manipuler le PAN complet.

    Exemple :  4532015112830366 → '**** **** **** 0366'
    """
    if cc_num is None or str(cc_num) == "":
        return None
    s = str(cc_num)
    if len(s) < 4:
        return "****"
    return f"**** **** **** {s[-4:]}"


def _mask_customer_name(first, last) -> str | None:
    """
    Masquage visuel du nom : initiales + ID court dérivé du hash salé.
    Permet à l'équipe Risk de référencer un porteur dans ses logs/tickets
    sans exposer le nom complet.

    Exemple :  'John Doe' → 'J*** D*** (ID:ab12)'
    L'ID court (4 premiers chars du hash) permet de distinguer deux porteurs
    qui auraient les mêmes initiales, tout en restant non-réversible.
    """
    first = first or ""
    last = last or ""
    if not first and not last:
        return None
    first_init = f"{first[0]}***" if first else "?***"
    last_init = f"{last[0]}***" if last else "?***"
    full_name = f"{first} {last}".strip()
    short_id = _pseudonymize(full_name)
    short_id_display = short_id[:4] if short_id else "----"
    return f"{first_init} {last_init} (ID:{short_id_display})"


# -------------------------------------------------------------------
# Table init
# -------------------------------------------------------------------
def ensure_audit_table_exists(engine):
    """
    Crée la table d'audit transactions_log si elle n'existe pas.
    Cette table stocke les transactions complètes avec PII pseudonymisées
    par hash SHA-256 salé, pour couvrir les obligations de conservation
    LCB-FT / AMLD / PCI-DSS (5 à 10 ans).

    Les index sur les hashs permettent la recherche « toutes les tx d'une
    carte » ou « toutes les tx d'un porteur » sans réversibilité directe.
    """
    with engine.begin() as conn:
        # Création initiale (idempotent)
        conn.execute(
            text(
                f"""
                CREATE TABLE IF NOT EXISTS {AUDIT_TABLE_NAME} (
                    id BIGSERIAL PRIMARY KEY,
                    trans_num TEXT,
                    trans_date_trans_time TIMESTAMPTZ,
                    merchant TEXT,
                    category TEXT,
                    amt NUMERIC,
                    state TEXT,
                    city TEXT,
                    cc_num_hash TEXT,
                    customer_name_hash TEXT,
                    customer_dob_hash TEXT,
                    processed_at TIMESTAMPTZ DEFAULT now()
                );

                CREATE INDEX IF NOT EXISTS idx_{AUDIT_TABLE_NAME}_cc_hash
                    ON {AUDIT_TABLE_NAME} (cc_num_hash);

                CREATE INDEX IF NOT EXISTS idx_{AUDIT_TABLE_NAME}_customer_hash
                    ON {AUDIT_TABLE_NAME} (customer_name_hash);

                CREATE INDEX IF NOT EXISTS idx_{AUDIT_TABLE_NAME}_processed_at
                    ON {AUDIT_TABLE_NAME} (processed_at DESC);
                """
            )
        )
        # Migration : ajoute les colonnes de masking visuel (PCI-DSS + nom)
        # si la table existait déjà sans elles. Idempotent.
        conn.execute(
            text(
                f"""
                ALTER TABLE {AUDIT_TABLE_NAME}
                    ADD COLUMN IF NOT EXISTS cc_num_masked TEXT,
                    ADD COLUMN IF NOT EXISTS customer_name_masked TEXT;
                """
            )
        )


def ensure_table_exists(engine):
    """Crée la table de prédictions si elle n'existe pas."""
    with engine.begin() as conn:
        conn.execute(
            text(
                f"""
                CREATE TABLE IF NOT EXISTS {TABLE_NAME} (
                    id BIGSERIAL PRIMARY KEY,
                    trans_date_trans_time TIMESTAMPTZ,
                    merchant TEXT,
                    category TEXT,
                    amt NUMERIC,
                    state TEXT,
                    distance NUMERIC,
                    fraud_prediction INT,
                    fraud_proba NUMERIC,
                    is_alert BOOLEAN,
                    processed_at TIMESTAMPTZ DEFAULT now()
                );

                CREATE INDEX IF NOT EXISTS idx_{TABLE_NAME}_processed_at
                    ON {TABLE_NAME} (processed_at DESC);

                CREATE INDEX IF NOT EXISTS idx_{TABLE_NAME}_fraud
                    ON {TABLE_NAME} (fraud_prediction, processed_at DESC);
                """
            )
        )


# -------------------------------------------------------------------
# Message processing
# -------------------------------------------------------------------
def process_message(raw_value: bytes, model, engine):
    """TRANSFORM + LOAD + ALERTE sur un message Kafka."""
    # 1. Parse JSON — l'API HF peut renvoyer plusieurs formats :
    #    a) str JSON double-encodé (DataFrame.to_json(orient="split") retourné via .json())
    #    b) dict format "split" {columns, index, data}
    #    c) list de dicts (records)
    #    d) dict unique (1 record)
    raw_str = raw_value.decode("utf-8")
    try:
        payload = json.loads(raw_str)
    except json.JSONDecodeError:
        # Pas du JSON du tout, tente de lire comme DataFrame split brut
        tx_df = pd.read_json(StringIO(raw_str), orient="split")
    else:
        # Déballer les niveaux d'encodage JSON successifs si besoin
        # (l'API HF renvoie souvent un str JSON à l'intérieur d'un JSON)
        while isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except json.JSONDecodeError:
                break  # c'est une vraie string, pas du JSON encodé

        if isinstance(payload, dict) and "data" in payload and "columns" in payload:
            # Format DataFrame.to_json(orient="split") -> {columns, index, data}
            tx_df = pd.DataFrame(payload["data"], columns=payload["columns"])
        elif isinstance(payload, list):
            # List de dicts (records)
            tx_df = pd.DataFrame(payload)
        elif isinstance(payload, dict):
            # Dict unique (1 record)
            tx_df = pd.DataFrame([payload])
        else:
            raise ValueError(f"Format API inattendu après unwrapping : {type(payload)}")

    if len(tx_df) == 0:
        print("   (API a renvoyé 0 transaction)")
        return

    # Debug : afficher les colonnes reçues au tout premier message (puis plus jamais)
    global _debug_columns_printed
    if not _debug_columns_printed:
        print(f"\n🔍 [DEBUG - 1er message] Colonnes reçues de l'API ({len(tx_df.columns)}):")
        for c in tx_df.columns:
            print(f"    - {c}  (sample: {tx_df[c].iloc[0]!r})")
        print()
        _debug_columns_printed = True

    # 1.bis. Validation Pandera — on vérifie types, bornes, valeurs attendues
    # AVANT le feature engineering (sinon le drop des PII vire les colonnes
    # dont on a besoin pour détecter les anomalies, type cc_num mal formé).
    tx_df_ok, erreurs = validate_transaction_batch(tx_df)
    if erreurs is not None:
        _stats["rejected"] += len(tx_df)
        print(f"⚠  Batch rejeté ({len(tx_df)} tx) — validation Pandera a échoué :")
        print(erreurs)
        print(f"   → Stats cumulées : {_stats['validated']} ok / {_stats['rejected']} rejetés")
        return
    _stats["validated"] += len(tx_df_ok)
    tx_df = tx_df_ok  # on continue avec la version validée + coerced

    # Toutes les 50 tx, on affiche un petit résumé qualité
    if _stats["validated"] % 50 == 0 and _stats["validated"] > 0:
        total = _stats["validated"] + _stats["rejected"]
        taux_ok = _stats["validated"] / total * 100
        print(f"   [QUALITÉ] {_stats['validated']} valides / {_stats['rejected']} rejetés "
              f"({taux_ok:.1f}% ok)")

    # 1.ter. AUDIT : stockage pseudonymisé (conformité LCB-FT / AMLD / PCI-DSS)
    # On capture ici les PII avant qu'elles soient droppées par build_features().
    # Si SECRET_SALT n'est pas configuré, on skippe silencieusement.
    if SECRET_SALT:
        try:
            audit_rows = []
            for _, tx in tx_df.iterrows():
                # Nom complet = concat first + last pour un hash unique porteur
                full_name = f"{tx.get('first', '')} {tx.get('last', '')}".strip()
                tx_time = (
                    pd.to_datetime(tx["current_time"], unit="ms")
                    if "current_time" in tx and pd.notna(tx["current_time"])
                    else tx.get("trans_date_trans_time")
                )
                audit_rows.append(
                    {
                        "trans_num": tx.get("trans_num"),
                        "trans_date_trans_time": tx_time,
                        "merchant": tx.get("merchant"),
                        "category": tx.get("category"),
                        "amt": float(tx.get("amt", 0)),
                        "state": tx.get("state"),
                        "city": tx.get("city"),
                        # Masquage visuel (lisibilité équipe Risk)
                        "cc_num_masked": _mask_cc_num(tx.get("cc_num")),
                        "customer_name_masked": _mask_customer_name(
                            tx.get("first"), tx.get("last")
                        ),
                        # Hashes SHA-256 salés (indexation anti-join)
                        "cc_num_hash": _pseudonymize(tx.get("cc_num")),
                        "customer_name_hash": _pseudonymize(full_name),
                        "customer_dob_hash": _pseudonymize(tx.get("dob")),
                        "processed_at": datetime.now(timezone.utc),
                    }
                )
            pd.DataFrame(audit_rows).to_sql(
                AUDIT_TABLE_NAME, engine, if_exists="append", index=False
            )
        except Exception as audit_err:
            # L'échec de l'audit ne doit JAMAIS interrompre le scoring principal.
            print(f"⚠️  Audit transactions_log a échoué (non-bloquant) : {audit_err}")

    # 2. Feature engineering (identique au train)
    features = build_features(tx_df.copy())

    # 3. Prédiction
    predictions = model.predict(features)
    probas = model.predict_proba(features)[:, 1]  # proba classe "fraud=1"

    # 4. LOAD : insert dans Postgres
    now_iso = datetime.now(timezone.utc)
    rows = []
    for i, tx in tx_df.iterrows():
        pred = int(predictions[i])
        proba = float(probas[i])
        is_alert = bool(proba >= FRAUD_THRESHOLD)

        # Récupère le timestamp : trans_date_trans_time (train format)
        # ou current_time (API HF format unix ms) dérivé dans features
        tx_time = features.loc[i, "trans_date_trans_time"] if "trans_date_trans_time" in features.columns else None
        if tx_time is None and "current_time" in tx:
            tx_time = pd.to_datetime(tx["current_time"], unit="ms")

        rows.append(
            {
                "trans_date_trans_time": tx_time,
                "merchant": tx.get("merchant"),
                "category": tx.get("category"),
                "amt": float(tx.get("amt", 0)),
                "state": tx.get("state"),
                "distance": float(features.loc[i, "distance"]) if "distance" in features.columns else None,
                "fraud_prediction": pred,
                "fraud_proba": round(proba, 4),
                "is_alert": is_alert,
                "processed_at": now_iso,
            }
        )

    pd.DataFrame(rows).to_sql(TABLE_NAME, engine, if_exists="append", index=False)

    # 5. Log + alertes
    for row in rows:
        flag = "🚨 FRAUD" if row["is_alert"] else ("⚠️  suspect" if row["fraud_prediction"] else "✅ ok")
        print(
            f"{flag} | ${row['amt']:>8.2f} | {str(row['merchant'])[:30]:30s} | "
            f"proba={row['fraud_proba']:.1%}"
        )
        if row["is_alert"]:
            tx_series = pd.Series(row)
            send_fraud_alert(tx_series, row["fraud_proba"])


# -------------------------------------------------------------------
# Main loop
# -------------------------------------------------------------------
def main():
    if not DATABASE_URI:
        raise SystemExit(
            "❌ DATABASE_URI manquante : copiez .env.example vers .env et remplissez"
        )

    # Chargements UNE SEULE FOIS au démarrage (pas à chaque message)
    mlflow.set_tracking_uri(MLFLOW_TRACKING_URI)
    print(f"⏳ Chargement du modèle {MODEL_URI} ...")
    model = mlflow.sklearn.load_model(MODEL_URI)
    engine = create_engine(DATABASE_URI, pool_pre_ping=True)
    ensure_table_exists(engine)
    ensure_audit_table_exists(engine)
    audit_status = "ON" if SECRET_SALT else "OFF (SECRET_SALT manquant)"
    print(f"✅ Modèle chargé + connexion Neon OK + table '{TABLE_NAME}' prête")
    print(f"   Table d'audit '{AUDIT_TABLE_NAME}' prête · pseudonymisation : {audit_status}")
    print(f"   Seuil d'alerte : proba >= {FRAUD_THRESHOLD:.0%}\n")

    consumer = Consumer(KAFKA_CONF)
    consumer.subscribe([TOPIC])
    print(f"👂 En écoute sur '{TOPIC}' (Ctrl+C pour arrêter)\n")

    try:
        while True:
            msg = consumer.poll(1.0)
            if msg is None:
                continue
            if msg.error():
                print(f"⚠️  Erreur Kafka : {msg.error()}")
                continue
            try:
                process_message(msg.value(), model, engine)
            except Exception as e:
                # Un message cassé ne doit pas tuer le consumer
                print(f"⚠️  Message ignoré (erreur) : {e}")

    except KeyboardInterrupt:
        print("\n🛑 Arrêt demandé.")
    finally:
        consumer.close()  # quitte proprement le groupe + commit offsets


if __name__ == "__main__":
    main()

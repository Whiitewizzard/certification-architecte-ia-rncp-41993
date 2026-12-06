"""
════════════════════════════════════════════════════════════════════════════
Stripe Bloc 2 — Requêtes NoSQL DynamoDB exécutables (boto3 + PartiQL)
════════════════════════════════════════════════════════════════════════════
Certification Jedha RNCP 41993 · Architecte en Intelligence Artificielle
Candidat : Arnaud Hoarau · Décembre 2026

Ce fichier contient les 6 requêtes NoSQL décrites dans 08_SQL_NoSQL_Queries.docx,
prêtes à être exécutées contre les tables DynamoDB du projet.

Les 11 requêtes SQL (6 OLTP Aurora + 5 OLAP Redshift) sont dans queries.sql.

────────────────────────────────────────────────────────────────────────────
Prérequis
────────────────────────────────────────────────────────────────────────────
    pip install boto3

    # Credentials AWS :
    # - soit via AWS CLI : `aws configure` (profil par défaut)
    # - soit via variables d'env : AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY
    # - soit via rôle IAM (Lambda, EC2 instance profile)

────────────────────────────────────────────────────────────────────────────
Tables DynamoDB référencées (déployées via `terraform/modules/dynamodb/`)
────────────────────────────────────────────────────────────────────────────
    - features_online       : feature store ML (PK: pk, SK: sk)
    - inference_cache       : cache de scores (PK: transaction_hash, TTL 1h)
    - 3ds_challenges        : état des challenges 3DS (PK: challenge_id, TTL 10min)
    - device_fingerprints   : profils devices (PK: device_hash, GSI1 sur risk)
    - clickstream_events    : événements utilisateur (PK: event_id, GSI1 sur customer)

────────────────────────────────────────────────────────────────────────────
Usage
────────────────────────────────────────────────────────────────────────────
    python3 queries.py --example 1        # exécute l'exemple NOSQL-01
    python3 queries.py --example all      # exécute tous les exemples
════════════════════════════════════════════════════════════════════════════
"""

from __future__ import annotations

import argparse
import time
from datetime import datetime, timedelta, timezone

import boto3
from boto3.dynamodb.conditions import Key


# ────────────────────────────────────────────────────────────────────────────
# Config AWS
# ────────────────────────────────────────────────────────────────────────────
AWS_REGION = "eu-west-3"  # Paris (primaire)

dynamodb = boto3.resource("dynamodb", region_name=AWS_REGION)
dynamodb_client = boto3.client("dynamodb", region_name=AWS_REGION)


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ NOSQL-01 · Lookup features pour inférence (chemin critique < 10 ms)      ║
# ╚══════════════════════════════════════════════════════════════════════════╝
def nosql_01_lookup_features(customer_id: str, model_version: int = 4) -> dict:
    """
    Latence attendue : < 10 ms en ConsistentRead=False.
    Point d'entrée du chemin d'inférence depuis la Lambda fraud scoring.

    Returns:
        dict : contenu de 'features' (dict ML) ou {} si pas trouvé.
    """
    table = dynamodb.Table("features_online")
    response = table.get_item(
        Key={
            "pk": f"CUST#{customer_id}",
            "sk": f"FEATURES#v{model_version}",
        },
        # Eventual consistent = 2× moins cher et suffisant pour features.
        ConsistentRead=False,
    )
    return response.get("Item", {}).get("features", {})


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ NOSQL-02 · Batch lookup pour re-scoring nocturne (100 customers / appel) ║
# ╚══════════════════════════════════════════════════════════════════════════╝
def nosql_02_batch_lookup_features(
    customer_ids_batch: list[str], model_version: int = 4
) -> list[dict]:
    """
    DynamoDB BatchGetItem : jusqu'à 100 Keys par appel.
    Utilisé par le DAG Airflow nocturne pour re-scorer un portfolio.

    Returns:
        list[dict] : items trouvés (features + metadata).
    """
    response = dynamodb.batch_get_item(
        RequestItems={
            "features_online": {
                "Keys": [
                    {"pk": f"CUST#{cid}", "sk": f"FEATURES#v{model_version}"}
                    for cid in customer_ids_batch
                ],
                "ProjectionExpression": "features, computed_at",
            }
        }
    )
    return response.get("Responses", {}).get("features_online", [])


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ NOSQL-03 · Query timeline comportementale d'un customer (GSI1)           ║
# ╚══════════════════════════════════════════════════════════════════════════╝
def nosql_03_customer_timeline(
    customer_id: str, since: datetime, now: datetime | None = None
) -> list[dict]:
    """
    Récupère les 100 derniers événements clickstream d'un customer, triés DESC.
    Utilise un Global Secondary Index (GSI1) sur customer_id + timestamp.

    Args:
        customer_id : identifiant client
        since       : borne inférieure (datetime UTC)
        now         : borne supérieure (défaut : maintenant UTC)

    Returns:
        list[dict] : événements triés du plus récent au plus ancien.
    """
    now = now or datetime.now(timezone.utc)
    table = dynamodb.Table("clickstream_events")

    response = table.query(
        IndexName="GSI1",
        KeyConditionExpression=(
            Key("gsi1pk").eq(customer_id)
            & Key("gsi1sk").between(since.isoformat(), now.isoformat())
        ),
        ScanIndexForward=False,  # tri DESC par timestamp
        Limit=100,
    )
    return response["Items"]


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ NOSQL-04 · Conditional UpdateItem : marquer un challenge 3DS complété    ║
# ╚══════════════════════════════════════════════════════════════════════════╝
def nosql_04_complete_3ds_challenge(challenge_id: str) -> dict:
    """
    Évite les double-updates via ConditionExpression (anti-race-condition).
    Si le challenge n'est pas en 'pending', l'opération échoue proprement.

    Returns:
        dict : nouvel état complet de l'item (ALL_NEW), ou lève
               ConditionalCheckFailedException si pas 'pending'.
    """
    challenges_table = dynamodb.Table("3ds_challenges")
    response = challenges_table.update_item(
        Key={"challenge_id": challenge_id},
        UpdateExpression="SET #st = :new_status, completed_at = :ts",
        ConditionExpression="#st = :expected_status",  # Anti-race-condition
        ExpressionAttributeNames={"#st": "status"},
        ExpressionAttributeValues={
            ":new_status": "completed",
            ":expected_status": "pending",
            ":ts": int(time.time()),
        },
        ReturnValues="ALL_NEW",
    )
    return response.get("Attributes", {})


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ NOSQL-05 · PartiQL — devices risqués vus dans la dernière heure           ║
# ╚══════════════════════════════════════════════════════════════════════════╝
def nosql_05_partiql_risky_devices(since_unix_ts: int | None = None) -> list[dict]:
    """
    Exécute une requête PartiQL (SQL-like) via execute_statement.
    Utilise le GSI1 de device_fingerprints partitionné par niveau de risque.

    Args:
        since_unix_ts : timestamp UNIX (défaut : il y a 1 heure).

    Returns:
        list[dict] : devices HIGH risk vus après `since_unix_ts`.
    """
    if since_unix_ts is None:
        since_unix_ts = int((datetime.now(timezone.utc) - timedelta(hours=1)).timestamp())

    response = dynamodb_client.execute_statement(
        Statement=(
            "SELECT device_hash, risk_score, last_seen_at "
            'FROM "device_fingerprints"."GSI1" '
            "WHERE gsi1pk = 'HIGH' "
            "  AND gsi1sk > ?"
        ),
        Parameters=[{"N": str(since_unix_ts)}],
    )
    return response.get("Items", [])


# ╔══════════════════════════════════════════════════════════════════════════╗
# ║ NOSQL-06 · Scan paginé pour analyse ad-hoc (⚠ à éviter sur grosse table) ║
# ╚══════════════════════════════════════════════════════════════════════════╝
def nosql_06_scan_known_fraudsters() -> list[dict]:
    """
    ⚠ NE PAS utiliser sur features_online (coût prohibitif, millions d'items).
    OK sur device_fingerprints avec un filtre fort (parallel scan recommandé
    pour > 10 GB).

    Returns:
        list[dict] : devices marqués is_known_fraudster = True.
    """
    paginator = dynamodb_client.get_paginator("scan")
    pages = paginator.paginate(
        TableName="device_fingerprints",
        FilterExpression="is_known_fraudster = :t",
        ExpressionAttributeValues={":t": {"BOOL": True}},
        Select="SPECIFIC_ATTRIBUTES",
        ProjectionExpression="device_hash, risk_score, last_seen_at",
    )

    fraudster_devices: list[dict] = []
    for page in pages:
        fraudster_devices.extend(page["Items"])
    return fraudster_devices


# ────────────────────────────────────────────────────────────────────────────
# CLI d'exemple
# ────────────────────────────────────────────────────────────────────────────
EXAMPLES = {
    "1": ("Lookup features inférence",
          lambda: nosql_01_lookup_features("cust_01HYZ4C2VB3TKWSN9QA6PD8Z1Y")),
    "2": ("Batch lookup re-scoring",
          lambda: nosql_02_batch_lookup_features(
              [f"cust_batch_{i:03d}" for i in range(10)]
          )),
    "3": ("Timeline customer",
          lambda: nosql_03_customer_timeline(
              "cust_01HYZ4C2VB3TKWSN9QA6PD8Z1Y",
              since=datetime.now(timezone.utc) - timedelta(hours=24),
          )),
    "4": ("Complete 3DS challenge",
          lambda: nosql_04_complete_3ds_challenge("3ds_01HYZ4C2VB3TKWSN")),
    "5": ("PartiQL risky devices",
          lambda: nosql_05_partiql_risky_devices()),
    "6": ("Scan known fraudsters",
          lambda: nosql_06_scan_known_fraudsters()),
}


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Exécute une requête d'exemple contre DynamoDB (Stripe Bloc 2)."
    )
    parser.add_argument(
        "--example",
        choices=[*EXAMPLES.keys(), "all"],
        default="1",
        help="numéro de requête à exécuter (1-6) ou 'all'",
    )
    args = parser.parse_args()

    to_run = list(EXAMPLES.items()) if args.example == "all" else [
        (args.example, EXAMPLES[args.example])
    ]

    for num, (label, fn) in to_run:
        print(f"\n═══ NOSQL-{num.zfill(2)} · {label} ═══")
        try:
            result = fn()
            print(f"  → {len(result) if hasattr(result, '__len__') else 'OK'}"
                  f" résultat(s)")
            if isinstance(result, list) and result:
                print(f"  premier item : {result[0]}")
            elif isinstance(result, dict) and result:
                print(f"  item : {result}")
        except Exception as exc:
            print(f"  ⚠ Exception : {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    main()

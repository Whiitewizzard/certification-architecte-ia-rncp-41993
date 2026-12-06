"""
DAG Airflow — Daily Fraud Report (besoin business #2 du brief).

> "Once every morning, they need to check all the payments and frauds that
>  happened during the previous day"

Ce DAG tourne tous les matins à 7h UTC :
  1. EXTRACT : lit la table `fraud_predictions` (Postgres Neon) sur J-1
  2. TRANSFORM : agrège stats (total tx, total frauds, montants, top merchants)
  3. LOAD / NOTIFY :
       - exporte un CSV détaillé dans S3 (bucket "fraud-reports/YYYY-MM-DD.csv")
       - envoie un email récapitulatif HTML au Fraud Risk team

Dépendances Airflow (installées via Dockerfile) :
  - apache-airflow[postgres,amazon,smtp]==2.10.5
  - pandas, sqlalchemy

Variables / Connections Airflow à configurer (via UI /admin/connections) :
  - neon_postgres  (Postgres Connection)
  - aws_default    (S3 for CSV upload)
  - smtp_default   (SMTP for email alerts)
"""

import os
from datetime import datetime, timedelta
from io import StringIO

import pandas as pd
from airflow.decorators import dag, task
from airflow.providers.amazon.aws.hooks.s3 import S3Hook
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.providers.smtp.operators.smtp import EmailOperator

# ============================================================
# CONFIGURATION — variables d'environnement
# ============================================================
# FRAUD_REPORT_WINDOW_HOURS : si définie (ex "24", "48", "72"), le DAG utilise
#   une fenêtre glissante de N heures à partir de NOW() au lieu du mode strict
#   "J-1 calendaire". Pratique pour les démos (triggers manuels à n'importe
#   quelle heure sans attendre minuit UTC).
#   En PROD, laisser cette variable VIDE/non définie → mode "yesterday" strict
#   qui garantit un rapport reproductible aligné sur les jours calendaires.
#
# FRAUD_S3_BUCKET : nom du bucket S3 pour les CSV reports (défaut "fraud-reports")
# ============================================================
_WINDOW_HOURS_RAW = os.getenv("FRAUD_REPORT_WINDOW_HOURS")
FRAUD_REPORT_WINDOW_HOURS = int(_WINDOW_HOURS_RAW) if _WINDOW_HOURS_RAW else None
S3_BUCKET = os.getenv("FRAUD_S3_BUCKET", "fraud-reports")

DEFAULT_ARGS = {
    "owner": "fraud-risk-team",
    "retries": 2,
    "retry_delay": timedelta(minutes=10),
    # Désactivé pour éviter les tentatives SMTP système qui échouent
    # (le DAG a sa propre tâche send_summary_email pour les notifications métier)
    "email_on_failure": False,
    "email_on_retry": False,
}

EMAIL_TO = ["apple.overprice984@passmail.net"]


@dag(
    dag_id="daily_fraud_report",
    description="Résumé quotidien des fraudes détectées la veille (brief business #2)",
    start_date=datetime(2026, 1, 1),
    schedule="0 7 * * *",  # tous les jours à 7h UTC = 8h Paris en hiver / 9h en été
    catchup=False,
    default_args=DEFAULT_ARGS,
    tags=["fraud", "daily", "report", "bloc3-jedha"],
)
def daily_fraud_report():
    """DAG racine : extract Postgres → transform agrégats → load S3 + email."""

    @task()
    def extract_yesterday_transactions(ds: str) -> pd.DataFrame:
        """
        EXTRACT — lit toutes les transactions scorées pendant J-1 (jour calendaire UTC).

        ds (string) est la date d'exécution logique du DAG au format YYYY-MM-DD
        (fournie par Airflow). On lit les transactions J-1 par rapport à ds.
        """
        hook = PostgresHook(postgres_conn_id="neon_postgres")

        if FRAUD_REPORT_WINDOW_HOURS:
            # Mode DÉMO : fenêtre glissante (ex 24h, 48h, 72h) à partir de NOW()
            sql = f"""
                SELECT
                    processed_at, trans_date_trans_time, merchant, category, amt,
                    state, distance, fraud_prediction, fraud_proba, is_alert
                FROM fraud_predictions
                WHERE processed_at >= NOW() - INTERVAL '{FRAUD_REPORT_WINDOW_HOURS} hours'
                ORDER BY processed_at;
            """
            df = hook.get_pandas_df(sql)
            print(
                f"✅ Extracted {len(df):,} transactions "
                f"(window={FRAUD_REPORT_WINDOW_HOURS}h, triggered for ds={ds})"
            )
        else:
            # Mode PROD : fenêtre stricte J-1 calendaire (00:00 à 23:59 UTC d'hier)
            sql = """
                SELECT
                    processed_at, trans_date_trans_time, merchant, category, amt,
                    state, distance, fraud_prediction, fraud_proba, is_alert
                FROM fraud_predictions
                WHERE processed_at >= (DATE %s - INTERVAL '1 day')
                  AND processed_at <  (DATE %s)
                ORDER BY processed_at;
            """
            df = hook.get_pandas_df(sql, parameters=[ds, ds])
            print(f"✅ Extracted {len(df):,} transactions for yesterday (ds-1 = {ds})")

        return df

    @task()
    def compute_aggregates(df: pd.DataFrame) -> dict:
        """TRANSFORM — calcule les stats quotidiennes pour le report."""
        if len(df) == 0:
            return {
                "total_tx": 0,
                "total_frauds": 0,
                "total_alerts": 0,
                "fraud_amount_sum": 0.0,
                "top_merchants": [],
                "top_states": [],
                "fraud_rate_pct": 0.0,
            }

        frauds = df[df["fraud_prediction"] == 1]
        alerts = df[df["is_alert"] == True]  # noqa: E712

        aggregates = {
            "total_tx": len(df),
            "total_frauds": len(frauds),
            "total_alerts": len(alerts),
            "fraud_amount_sum": float(frauds["amt"].sum()),
            "avg_tx_amount": float(df["amt"].mean()),
            "fraud_rate_pct": round(100 * len(frauds) / len(df), 2),
            "top_merchants": frauds.groupby("merchant")["amt"]
            .sum()
            .nlargest(10)
            .round(2)
            .to_dict(),
            "top_states": frauds.groupby("state")
            .size()
            .nlargest(5)
            .to_dict(),
            "top_categories": frauds.groupby("category")
            .size()
            .nlargest(5)
            .to_dict(),
        }
        print(
            f"📊 Stats: {aggregates['total_tx']:,} tx, "
            f"{aggregates['total_frauds']:,} frauds "
            f"({aggregates['fraud_rate_pct']}%), "
            f"${aggregates['fraud_amount_sum']:,.2f} potentiel"
        )
        return aggregates

    @task()
    def upload_csv_to_s3(df: pd.DataFrame, ds: str) -> str:
        """LOAD — exporte le détail en CSV dans S3 pour audit + download CFO."""
        if len(df) == 0:
            print("⚠️  Pas de données à exporter.")
            return ""

        key = f"daily/{ds}/fraud_predictions.csv"
        buf = StringIO()
        df.to_csv(buf, index=False)

        hook = S3Hook(aws_conn_id="aws_default")
        hook.load_string(
            string_data=buf.getvalue(),
            key=key,
            bucket_name=S3_BUCKET,
            replace=True,
            encrypt=True,  # SSE-S3 at-rest
        )
        s3_uri = f"s3://{S3_BUCKET}/{key}"
        print(f"📤 CSV uploadé : {s3_uri}")
        return s3_uri

    @task()
    def build_email_html(agg: dict, s3_uri: str, ds: str) -> str:
        """Construit le corps HTML du mail de synthèse pour le Fraud Risk team."""
        yesterday = (datetime.strptime(ds, "%Y-%m-%d") - timedelta(days=1)).strftime("%d %B %Y")

        top_merchants_html = (
            "<ul>"
            + "".join(
                f"<li><b>{m}</b> — $ {amt:,.2f}</li>"
                for m, amt in list(agg.get("top_merchants", {}).items())[:5]
            )
            + "</ul>"
            if agg.get("top_merchants")
            else "<p><em>Aucune fraude détectée.</em></p>"
        )

        html = f"""
        <h2>Fraud Detection — Daily Report {yesterday}</h2>

        <table style="border-collapse: collapse; margin: 20px 0;">
          <tr style="background: #0F4C81; color: white;">
            <th style="padding: 8px 16px;">KPI</th>
            <th style="padding: 8px 16px;">Valeur</th>
          </tr>
          <tr><td>Transactions scorées</td><td><b>{agg['total_tx']:,}</b></td></tr>
          <tr><td>Fraudes prédites</td><td style="color: red;"><b>{agg['total_frauds']:,}</b></td></tr>
          <tr><td>Alertes déclenchées (proba ≥ 45%)</td><td style="color: red;"><b>{agg['total_alerts']:,}</b></td></tr>
          <tr><td>Montant potentiel de fraude</td><td><b>$ {agg['fraud_amount_sum']:,.2f}</b></td></tr>
          <tr><td>Taux de fraude</td><td><b>{agg['fraud_rate_pct']} %</b></td></tr>
        </table>

        <h3>Top 5 marchands impactés</h3>
        {top_merchants_html}

        <h3>Export CSV détaillé</h3>
        <p>Fichier complet dans S3 : <code>{s3_uri}</code></p>

        <hr>
        <p style="font-size: 11px; color: gray;">
          Pipeline Fraud Detection — Jedha RNCP 41993 Bloc 3<br>
          Généré par <code>daily_fraud_report</code> DAG · Airflow
        </p>
        """
        return html

    # Orchestration DAG
    df = extract_yesterday_transactions()
    agg = compute_aggregates(df)
    s3_uri = upload_csv_to_s3(df, ds="{{ ds }}")
    html = build_email_html(agg, s3_uri, ds="{{ ds }}")

    send_email = EmailOperator(
        task_id="send_summary_email",
        to=EMAIL_TO,
        subject="[Fraud] Daily report — {{ ds }}",
        html_content="{{ ti.xcom_pull(task_ids='build_email_html') }}",
        conn_id="smtp_default",
    )

    html >> send_email


dag = daily_fraud_report()

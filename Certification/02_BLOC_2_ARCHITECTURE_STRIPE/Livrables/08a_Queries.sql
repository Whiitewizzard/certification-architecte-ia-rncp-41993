-- ════════════════════════════════════════════════════════════════════════════
-- Stripe Bloc 2 — Requêtes SQL exécutables
-- ════════════════════════════════════════════════════════════════════════════
-- Certification Jedha RNCP 41993 · Architecte en Intelligence Artificielle
-- Candidat : Arnaud Hoarau · Décembre 2026
--
-- Ce fichier contient les 11 requêtes PostgreSQL décrites dans
-- 08_SQL_NoSQL_Queries.docx, prêtes à être exécutées :
--   • 6 requêtes OLTP sur Aurora PostgreSQL (ledger financier)
--   • 5 requêtes OLAP sur Redshift Serverless (datawarehouse)
--
-- Les 6 requêtes NoSQL DynamoDB sont dans queries.py (boto3 + PartiQL).
--
-- ────────────────────────────────────────────────────────────────────────────
-- Exécution
-- ────────────────────────────────────────────────────────────────────────────
--   psql -h <aurora-endpoint>   -U <user> -d <db> -f queries.sql     -- OLTP
--   psql -h <redshift-endpoint> -U <user> -d <db> -f queries.sql     -- OLAP
--
-- Les paramètres $1, $2, … sont des placeholders. Les remplacer par des
-- valeurs réelles ou utiliser psql \set si besoin.
--
-- Prérequis OLTP (Aurora) :
--   CREATE EXTENSION IF NOT EXISTS vector;        -- pour pgvector (Q03, Q04)
--   CREATE EXTENSION IF NOT EXISTS pgcrypto;      -- pour gen_random_uuid()
-- ════════════════════════════════════════════════════════════════════════════


-- ╔══════════════════════════════════════════════════════════════════════════╗
-- ║ SECTION 01 — OLTP · Aurora PostgreSQL                                    ║
-- ║ 6 requêtes sur le ledger financier (ACID multi-lignes, pgvector HNSW)    ║
-- ╚══════════════════════════════════════════════════════════════════════════╝

-- ────────────────────────────────────────────────────────────────────────────
-- OLTP-01 · Insérer une transaction avec idempotency (chemin critique)
-- ────────────────────────────────────────────────────────────────────────────
-- Dans une seule transaction BEGIN/COMMIT, garantie ACID multi-lignes.
-- Anti double-débit grâce à la table idempotency_keys (TTL 24h).

BEGIN;

-- Étape 1 : vérifier si la clé d'idempotence existe déjà
SELECT response_body
FROM idempotency_keys
WHERE idempotency_key = $1::VARCHAR
  AND expires_at > NOW();
-- Si trouvé → retourner response_body et ROLLBACK, pas de double-débit.

-- Étape 2 : si nouvelle clé, créer la transaction
INSERT INTO transactions (
    transaction_id, customer_id, account_id, payment_method_id,
    amount_cents, currency, status, idempotency_key,
    ip_address, created_at
)
VALUES (
    gen_random_uuid(), $2, $3, $4,
    $5, $6, 'pending', $1,
    $7::INET, NOW()
)
RETURNING transaction_id;

-- Étape 3 : cacher la réponse dans idempotency_keys
INSERT INTO idempotency_keys (
    idempotency_key, transaction_id, request_hash,
    response_status, response_body, created_at, expires_at
)
VALUES (
    $1, $8, $9,
    200, $10::JSONB, NOW(), NOW() + INTERVAL '24 hours'
);

COMMIT;


-- ────────────────────────────────────────────────────────────────────────────
-- OLTP-02 · Lookup du solde disponible d'un marchand
-- ────────────────────────────────────────────────────────────────────────────
-- Latence attendue : < 2 ms (index sur account_id + currency)

SELECT
    available_cents,
    pending_cents,
    currency,
    updated_at
FROM balances
WHERE account_id = $1
  AND currency = $2;


-- ────────────────────────────────────────────────────────────────────────────
-- OLTP-03 · Similarity search pgvector sur un embedding de transaction
-- ────────────────────────────────────────────────────────────────────────────
-- Récupère les 10 transactions historiques les plus similaires à une
-- nouvelle transaction (via son embedding) pour détecter les patterns
-- de cartes volées ou de fraude coordonnée.
-- Latence attendue : < 20 ms avec index HNSW
--   CREATE INDEX ON fraud_scores USING hnsw (embedding vector_cosine_ops);

SELECT
    fs.transaction_id,
    fs.score,
    fs.decision,
    fs.scored_at,
    1 - (fs.embedding <=> $1::vector) AS similarity
FROM fraud_scores fs
WHERE fs.scored_at > NOW() - INTERVAL '30 days'
ORDER BY fs.embedding <=> $1::vector  -- distance cosinus
LIMIT 10;


-- ────────────────────────────────────────────────────────────────────────────
-- OLTP-04 · Mise à jour du statut post-scoring
-- ────────────────────────────────────────────────────────────────────────────
-- Chemin critique < 100 ms : après la décision du modèle, on met à jour
-- la transaction ET on insère le score dans la même BEGIN/COMMIT.

BEGIN;

UPDATE transactions
SET status = CASE $2::VARCHAR
    WHEN 'approve' THEN 'authorized'
    WHEN 'decline' THEN 'failed'
    WHEN 'review'  THEN 'pending'
END
WHERE transaction_id = $1;

INSERT INTO fraud_scores (
    fraud_score_id, transaction_id, score, decision,
    model_version, features_hash, embedding,
    latency_ms, scored_at
)
VALUES (
    gen_random_uuid(), $1, $3, $2,
    $4, $5, $6::vector,
    $7, NOW()
);

COMMIT;


-- ────────────────────────────────────────────────────────────────────────────
-- OLTP-05 · Détection anti-fraude : vélocité d'un customer sur 1 heure
-- ────────────────────────────────────────────────────────────────────────────
-- Compte des transactions récentes pour détection de card testing.
-- Latence attendue : < 10 ms (index sur customer_id + created_at)

SELECT
    COUNT(*) AS tx_1h,
    COUNT(DISTINCT payment_method_id) AS distinct_cards_1h,
    SUM(amount_cents) AS total_cents_1h,
    MAX(amount_cents) AS max_cents_1h
FROM transactions
WHERE customer_id = $1
  AND created_at > NOW() - INTERVAL '1 hour';


-- ────────────────────────────────────────────────────────────────────────────
-- OLTP-06 · Chargeback rate d'un marchand sur 30 jours (alerte PCI-DSS)
-- ────────────────────────────────────────────────────────────────────────────
-- Si > 1 %, le marchand passe en monitoring programme VISA Risk Identification.

SELECT
    a.account_id,
    a.business_name,
    COUNT(DISTINCT t.transaction_id) AS tx_count_30d,
    COUNT(DISTINCT d.dispute_id)    AS dispute_count_30d,
    ROUND(
      COUNT(DISTINCT d.dispute_id)::NUMERIC
      / NULLIF(COUNT(DISTINCT t.transaction_id), 0) * 100,
      3
    ) AS chargeback_rate_pct
FROM accounts a
JOIN transactions t ON t.account_id   = a.account_id
JOIN charges c      ON c.transaction_id = t.transaction_id
LEFT JOIN disputes d ON d.charge_id  = c.charge_id
WHERE t.created_at > NOW() - INTERVAL '30 days'
GROUP BY a.account_id, a.business_name
HAVING COUNT(DISTINCT t.transaction_id) > 100
ORDER BY chargeback_rate_pct DESC NULLS LAST
LIMIT 50;


-- ╔══════════════════════════════════════════════════════════════════════════╗
-- ║ SECTION 02 — OLAP · Amazon Redshift Serverless                           ║
-- ║ 5 requêtes analytiques sur le Star Schema (3 faits × 8 dimensions SCD2)  ║
-- ╚══════════════════════════════════════════════════════════════════════════╝

-- ────────────────────────────────────────────────────────────────────────────
-- OLAP-01 · Volume quotidien par pays sur 90 jours (dashboard CFO)
-- ────────────────────────────────────────────────────────────────────────────

SELECT
    d.full_date,
    g.country_code,
    g.country_name,
    COUNT(*) AS tx_count,
    SUM(f.amount_eur_cents) / 100.0 AS gmv_eur,
    AVG(f.amount_eur_cents) / 100.0 AS avg_basket_eur
FROM fact_transactions f
JOIN dim_date      d ON f.date_key    = d.date_key
JOIN dim_geography g ON f.country_key = g.country_key
WHERE d.full_date >= CURRENT_DATE - INTERVAL '90 days'
  AND f.is_captured = TRUE
GROUP BY d.full_date, g.country_code, g.country_name
ORDER BY d.full_date DESC, gmv_eur DESC;


-- ────────────────────────────────────────────────────────────────────────────
-- OLAP-02 · Precision/Recall du modèle fraud scoring par version
-- ────────────────────────────────────────────────────────────────────────────
-- Évalue la performance de chaque version du modèle en prod
-- sur les transactions dont le feedback est disponible (30+ jours).

SELECT
    mv.model_version,
    mv.deployed_at::DATE AS deployed_date,
    COUNT(*) AS decisions_total,
    SUM(CASE WHEN fd.decision = 'decline' AND fd.is_true_positive  THEN 1 ELSE 0 END) AS true_positives,
    SUM(CASE WHEN fd.decision = 'decline' AND fd.is_false_positive THEN 1 ELSE 0 END) AS false_positives,
    ROUND(
        SUM(CASE WHEN fd.decision = 'decline' AND fd.is_true_positive THEN 1 ELSE 0 END)::NUMERIC
        / NULLIF(SUM(CASE WHEN fd.decision = 'decline' THEN 1 ELSE 0 END), 0),
        4
    ) AS precision_pct,
    ROUND(
        SUM(CASE WHEN fd.decision = 'decline' AND fd.is_true_positive THEN 1 ELSE 0 END)::NUMERIC
        / NULLIF(SUM(CASE WHEN fd.is_true_positive THEN 1 ELSE 0 END), 0),
        4
    ) AS recall_pct
FROM fact_fraud_decisions fd
JOIN dim_model_version   mv ON fd.model_version_key = mv.model_version_key
WHERE fd.date_key >= TO_CHAR(CURRENT_DATE - INTERVAL '60 days', 'YYYYMMDD')::INT
GROUP BY mv.model_version, mv.deployed_at
ORDER BY mv.deployed_at DESC;


-- ────────────────────────────────────────────────────────────────────────────
-- OLAP-03 · Top 20 marchands par taux de chargeback (reporting mensuel PCI-DSS)
-- ────────────────────────────────────────────────────────────────────────────

WITH monthly_data AS (
    SELECT
        m.business_name,
        m.mcc_description,
        g.country_code,
        COUNT(DISTINCT f.transaction_sk) AS tx_count,
        COUNT(DISTINCT c.chargeback_sk)  AS cb_count,
        SUM(c.amount_cents) / 100.0      AS cb_amount_eur
    FROM fact_transactions f
    LEFT JOIN fact_chargebacks c ON c.transaction_sk = f.transaction_sk
    JOIN dim_merchant  m ON f.merchant_key = m.merchant_key
                         AND m.scd_is_current = TRUE
    JOIN dim_geography g ON f.country_key  = g.country_key
    WHERE f.date_key >= TO_CHAR(DATE_TRUNC('month', CURRENT_DATE), 'YYYYMMDD')::INT
    GROUP BY m.business_name, m.mcc_description, g.country_code
    HAVING COUNT(DISTINCT f.transaction_sk) > 1000
)
SELECT
    business_name,
    mcc_description,
    country_code,
    tx_count,
    cb_count,
    cb_amount_eur,
    ROUND(cb_count::NUMERIC / tx_count * 100, 3) AS cb_rate_pct
FROM monthly_data
ORDER BY cb_rate_pct DESC
LIMIT 20;


-- ────────────────────────────────────────────────────────────────────────────
-- OLAP-04 · Analyse de drift du modèle (distribution des scores par jour)
-- ────────────────────────────────────────────────────────────────────────────
-- Bucketing des scores par décile pour détecter un data drift.

SELECT
    d.full_date,
    WIDTH_BUCKET(f.fraud_score, 0, 1, 10) AS score_decile,
    COUNT(*) AS n_transactions,
    ROUND(AVG(f.fraud_score), 4) AS avg_score_bucket
FROM fact_transactions f
JOIN dim_date d ON f.date_key = d.date_key
WHERE d.full_date >= CURRENT_DATE - INTERVAL '30 days'
  AND f.fraud_score IS NOT NULL
GROUP BY d.full_date, score_decile
ORDER BY d.full_date DESC, score_decile;


-- ────────────────────────────────────────────────────────────────────────────
-- OLAP-05 · Impact Black Friday vs jour normal (comparaison SCD2)
-- ────────────────────────────────────────────────────────────────────────────
-- Compare les volumes, paniers moyens et taux de fraude.

SELECT
    CASE WHEN d.is_black_friday_week THEN 'Black Friday' ELSE 'Normal' END AS period,
    COUNT(*) AS tx_count,
    SUM(f.amount_eur_cents) / 100.0 AS gmv_eur,
    AVG(f.amount_eur_cents) / 100.0 AS avg_basket_eur,
    ROUND(AVG(f.fraud_score), 4) AS avg_fraud_score,
    ROUND(
        SUM(CASE WHEN f.fraud_decision_key IN (
                SELECT fraud_decision_key
                FROM   dim_fraud_decision
                WHERE  decision = 'decline'
            ) THEN 1 ELSE 0 END)::NUMERIC / COUNT(*) * 100,
        3
    ) AS decline_rate_pct
FROM fact_transactions f
JOIN dim_date d ON f.date_key = d.date_key
WHERE d.year = 2026
GROUP BY d.is_black_friday_week;


-- ════════════════════════════════════════════════════════════════════════════
-- Fin du fichier · 11 requêtes PostgreSQL (6 OLTP + 5 OLAP)
-- Pour les 6 requêtes NoSQL DynamoDB, voir queries.py
-- ════════════════════════════════════════════════════════════════════════════

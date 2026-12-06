-- ============================================================
-- Schéma PostgreSQL · Neon · fraud-detection
-- ============================================================
-- Base `neondb` (projet `fraud-detection` sur Neon · région eu-central-1 Frankfurt)
--
-- Deux tables complémentaires :
--   1. `fraud_predictions` : scoring temps réel (zéro PII — minimisation RGPD)
--   2. `transactions_log`  : audit LCB-FT (données pseudonymisées, rétention 10 ans)
--
-- Les deux sont alimentées par consumer.py à chaque message Kafka traité.
-- Création automatique au démarrage via ensure_table_exists() et ensure_audit_table_exists().
-- Ce fichier sert de documentation et de référence.
-- ============================================================

-- ─────────────────────────────────────────────────────────────
-- 1. Table de prédictions (scoring temps réel — pas de PII)
-- ─────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS fraud_predictions (
    id                     BIGSERIAL PRIMARY KEY,
    trans_date_trans_time  TIMESTAMPTZ,       -- horodatage (non-PII)
    merchant               TEXT,              -- nom du marchand (non-PII)
    category               TEXT,              -- grocery_pos, shopping_net, etc.
    amt                    NUMERIC,           -- montant en USD
    state                  TEXT,              -- état US sur 2 lettres
    distance               NUMERIC,           -- feature dérivée lat/long
    fraud_prediction       INT,               -- 0 ou 1 (classification du modèle)
    fraud_proba            NUMERIC,           -- probabilité ∈ [0,1]
    is_alert               BOOLEAN,           -- true si proba >= FRAUD_THRESHOLD
    processed_at           TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_fraud_predictions_processed_at
    ON fraud_predictions (processed_at DESC);

CREATE INDEX IF NOT EXISTS idx_fraud_predictions_fraud
    ON fraud_predictions (fraud_prediction, processed_at DESC);


-- ─────────────────────────────────────────────────────────────
-- 2. Table d'audit (conservation LCB-FT · PII pseudonymisées)
-- ─────────────────────────────────────────────────────────────
-- Rétention cible : 5 à 10 ans (obligations LCB-FT / AMLD / PCI-DSS)
-- Pseudonymisation sur deux niveaux :
--   - Masquage visible (PCI-DSS style)  → *_masked
--   - Hash SHA-256 salé (indexable)     → *_hash
CREATE TABLE IF NOT EXISTS transactions_log (
    id                     BIGSERIAL PRIMARY KEY,
    trans_num              TEXT,              -- identifiant technique
    trans_date_trans_time  TIMESTAMPTZ,
    merchant               TEXT,
    category               TEXT,
    amt                    NUMERIC,
    state                  TEXT,
    city                   TEXT,              -- non-PII seul
    cc_num_masked          TEXT,              -- "**** **** **** 5498"
    customer_name_masked   TEXT,              -- "A*** P*** (ID:1119)"
    cc_num_hash            TEXT,              -- SHA-256 salé, 64 chars hex
    customer_name_hash     TEXT,              -- SHA-256 salé, 64 chars hex
    customer_dob_hash      TEXT,              -- SHA-256 salé, 64 chars hex
    processed_at           TIMESTAMPTZ DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_transactions_log_cc_hash
    ON transactions_log (cc_num_hash);

CREATE INDEX IF NOT EXISTS idx_transactions_log_customer_hash
    ON transactions_log (customer_name_hash);

CREATE INDEX IF NOT EXISTS idx_transactions_log_processed_at
    ON transactions_log (processed_at DESC);


-- ─────────────────────────────────────────────────────────────
-- Exemples de requêtes
-- ─────────────────────────────────────────────────────────────
--
-- Compter les fraudes des 7 derniers jours :
--   SELECT COUNT(*) FROM fraud_predictions
--   WHERE processed_at > NOW() - INTERVAL '7 days'
--     AND fraud_prediction = 1;
--
-- Top 10 marchands à risque sur 30 jours :
--   SELECT merchant, COUNT(*) AS nb_fraudes, SUM(amt) AS montant_total
--   FROM fraud_predictions
--   WHERE processed_at > NOW() - INTERVAL '30 days'
--     AND fraud_prediction = 1
--   GROUP BY merchant
--   ORDER BY nb_fraudes DESC
--   LIMIT 10;
--
-- Recherche LCB-FT : toutes les transactions d'une carte via son hash
--   (le salt est dans .env, on hash côté application avant la requête)
--   SELECT * FROM transactions_log WHERE cc_num_hash = '61c423d76c3cb56ed99a08...';

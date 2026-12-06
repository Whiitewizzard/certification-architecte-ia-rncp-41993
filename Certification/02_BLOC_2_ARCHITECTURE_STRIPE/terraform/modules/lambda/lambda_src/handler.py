"""Fraud scoring Lambda — minimal placeholder.

In production this handler:
  1. Receives a transaction event (via API Gateway or EventBridge).
  2. Looks up features in DynamoDB (entity_id + feature_window).
  3. Scores the transaction with the loaded XGBoost model (bundled in layer).
  4. Logs SHAP values + decision to S3 Data Lake (compliance audit trail).
  5. Returns {approved: bool, fraud_score: float}.

The real model + feature lookup logic lives in a separate repo
(stripe-ai/fraud-scoring-model) and is packaged into a Lambda layer.
"""

import json
import os
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def handler(event, context):
    """Lambda entrypoint — see module docstring."""
    logger.info(f"Received event: {json.dumps(event)[:200]}")

    # In real impl: lookup features in DynamoDB
    _ = os.environ.get("DYNAMODB_TABLE")
    _ = os.environ.get("S3_LAKE_BUCKET")

    # Placeholder decision
    response = {
        "approved": True,
        "fraud_score": 0.12,
        "model_version": "fraud-xgboost-v3.2.1",
    }

    return {
        "statusCode": 200,
        "body": json.dumps(response),
    }

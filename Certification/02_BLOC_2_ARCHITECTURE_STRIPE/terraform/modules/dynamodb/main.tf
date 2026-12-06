# ============================================================
# DynamoDB — fraud feature store (online lookup < 1 ms)
# ============================================================
# - On-Demand capacity mode (unpredictable spikes during Black Friday)
# - Streams enabled (triggers downstream Lambda for feature propagation)
# - PITR enabled (compliance + accidental delete protection)
# - KMS CMK encryption
# ============================================================

locals {
  name       = "${var.project}-${var.environment}"
  full_table = "${local.name}-${var.table_name}"
}

# ----- KMS Customer-Managed Key -----
resource "aws_kms_key" "dynamodb" {
  description             = "CMK for DynamoDB fraud features table (${local.name})"
  deletion_window_in_days = 30
  enable_key_rotation     = true

  tags = {
    Name = "${local.name}-dynamodb-cmk"
  }
}

resource "aws_kms_alias" "dynamodb" {
  name          = "alias/${local.name}-dynamodb"
  target_key_id = aws_kms_key.dynamodb.key_id
}

# ----- Table -----
resource "aws_dynamodb_table" "features" {
  name         = local.full_table
  billing_mode = "PAY_PER_REQUEST" # on-demand, no provisioned throughput
  hash_key     = "entity_id"
  range_key    = "feature_window"

  attribute {
    name = "entity_id" # e.g. customer_id, card_hash
    type = "S"
  }

  attribute {
    name = "feature_window" # e.g. "7d", "30d", "90d" for rolling windows
    type = "S"
  }

  # Encryption at-rest with CMK
  server_side_encryption {
    enabled     = true
    kms_key_arn = aws_kms_key.dynamodb.arn
  }

  # Streams for change propagation (fed into Lambda / Kinesis for feature sync)
  stream_enabled   = true
  stream_view_type = "NEW_AND_OLD_IMAGES"

  # Point-In-Time Recovery (continuous backup last 35 days)
  point_in_time_recovery {
    enabled = var.enable_pitr
  }

  # TTL for automatic feature expiration (e.g. features older than 90 days)
  ttl {
    enabled        = true
    attribute_name = "expires_at"
  }

  deletion_protection_enabled = true

  tags = {
    Name = local.full_table
  }
}

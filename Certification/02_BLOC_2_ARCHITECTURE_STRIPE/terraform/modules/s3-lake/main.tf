# ============================================================
# S3 Data Lake — Standard / IA / Glacier Deep Archive tiering
# ============================================================
# - Lifecycle policy: Standard → IA at 30d → Glacier Deep Archive at 90d
# - Object Lock enabled (WORM, immutable audit trail 7 years)
# - Versioning + MFA Delete capable
# - CMK encryption at-rest
# - Public access fully blocked
# ============================================================

locals {
  name       = "${var.project}-${var.environment}"
  bucket     = "${local.name}-datalake"
  object_log = "${local.name}-datalake-access-logs"
}

# ----- KMS CMK -----
resource "aws_kms_key" "s3" {
  description             = "CMK for S3 Data Lake encryption (${local.name})"
  deletion_window_in_days = 30
  enable_key_rotation     = true

  tags = {
    Name = "${local.name}-s3-cmk"
  }
}

resource "aws_kms_alias" "s3" {
  name          = "alias/${local.name}-s3-lake"
  target_key_id = aws_kms_key.s3.key_id
}

# ----- Access logging bucket (not the main one, else infinite loop) -----
resource "aws_s3_bucket" "logs" {
  bucket        = local.object_log
  force_destroy = false

  tags = {
    Name    = local.object_log
    Purpose = "access-logs"
  }
}

resource "aws_s3_bucket_public_access_block" "logs" {
  bucket                  = aws_s3_bucket.logs.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "logs" {
  bucket = aws_s3_bucket.logs.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256" # S3-managed for log bucket (simpler)
    }
  }
}

# ----- Main Data Lake bucket -----
resource "aws_s3_bucket" "lake" {
  bucket              = local.bucket
  force_destroy       = false
  object_lock_enabled = true # must be set at creation

  tags = {
    Name    = local.bucket
    Purpose = "data-lake"
  }
}

resource "aws_s3_bucket_versioning" "lake" {
  bucket = aws_s3_bucket.lake.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "lake" {
  bucket = aws_s3_bucket.lake.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm     = "aws:kms"
      kms_master_key_id = aws_kms_key.s3.arn
    }
    bucket_key_enabled = true # reduces KMS API cost by ~95%
  }
}

resource "aws_s3_bucket_public_access_block" "lake" {
  bucket                  = aws_s3_bucket.lake.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_logging" "lake" {
  bucket = aws_s3_bucket.lake.id

  target_bucket = aws_s3_bucket.logs.id
  target_prefix = "access-logs/"
}

# ----- Object Lock (WORM mode, 7-year retention for audit records) -----
resource "aws_s3_bucket_object_lock_configuration" "lake" {
  bucket = aws_s3_bucket.lake.id

  rule {
    default_retention {
      mode = "COMPLIANCE" # cannot be lifted, even by root. For audit immutability.
      days = 2555         # ~ 7 years
    }
  }
}

# ----- Lifecycle: Standard -> IA -> Glacier Deep Archive -----
resource "aws_s3_bucket_lifecycle_configuration" "lake" {
  bucket = aws_s3_bucket.lake.id

  rule {
    id     = "tiered-storage"
    status = "Enabled"

    filter {} # applies to all objects

    transition {
      days          = var.transition_ia_days
      storage_class = "STANDARD_IA"
    }

    transition {
      days          = var.transition_glacier_days
      storage_class = "DEEP_ARCHIVE"
    }

    # Clean up non-current versions after 90 days
    noncurrent_version_expiration {
      noncurrent_days = 90
    }

    # Abort incomplete multipart uploads after 7 days
    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }

    dynamic "expiration" {
      for_each = var.expiration_days == null ? [] : [var.expiration_days]
      content {
        days = expiration.value
      }
    }
  }
}

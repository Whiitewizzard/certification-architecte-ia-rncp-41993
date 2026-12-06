# ============================================================
# Aurora PostgreSQL Multi-AZ — OLTP ledger
# ============================================================
# 1 writer + N read replicas spread across 3 AZs.
# Encrypted at-rest via KMS Customer-Managed Key (CMK).
# Deletion protection enabled in prod.
# ============================================================

locals {
  name = "${var.project}-${var.environment}"
}

# ----- KMS Customer-Managed Key for Aurora encryption -----
resource "aws_kms_key" "aurora" {
  description             = "CMK for Aurora PostgreSQL encryption (${local.name})"
  deletion_window_in_days = 30
  enable_key_rotation     = true

  tags = {
    Name = "${local.name}-aurora-cmk"
  }
}

resource "aws_kms_alias" "aurora" {
  name          = "alias/${local.name}-aurora"
  target_key_id = aws_kms_key.aurora.key_id
}

# ----- DB subnet group (3 AZs) -----
resource "aws_db_subnet_group" "aurora" {
  name       = "${local.name}-aurora"
  subnet_ids = var.subnet_ids

  tags = {
    Name = "${local.name}-aurora-subnet-group"
  }
}

# ----- Security group (ingress only from private app subnets) -----
resource "aws_security_group" "aurora" {
  name        = "${local.name}-aurora"
  description = "Aurora PostgreSQL access from private app subnets only"
  vpc_id      = var.vpc_id

  ingress {
    description = "PostgreSQL from private app subnets"
    from_port   = 5432
    to_port     = 5432
    protocol    = "tcp"
    cidr_blocks = var.allowed_cidr_blocks
  }

  egress {
    description = "All outbound (standard DB egress)"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${local.name}-aurora-sg"
  }
}

# ----- Master password (generated + stored in Secrets Manager) -----
resource "random_password" "master" {
  length  = 32
  special = true
  # Chars kept safe for RDS master password
  override_special = "!#$%&*()-_=+[]{}:?"
}

resource "aws_secretsmanager_secret" "master" {
  name                    = "${local.name}-aurora-master-password"
  description             = "Aurora master DB password (${local.name})"
  recovery_window_in_days = 7
  kms_key_id              = aws_kms_key.aurora.arn

  tags = {
    Name = "${local.name}-aurora-master-secret"
  }
}

resource "aws_secretsmanager_secret_version" "master" {
  secret_id = aws_secretsmanager_secret.master.id
  secret_string = jsonencode({
    username = var.master_username
    password = random_password.master.result
    engine   = "postgres"
    port     = 5432
    dbname   = var.database_name
  })
}

# ----- Aurora cluster -----
resource "aws_rds_cluster" "aurora" {
  cluster_identifier = "${local.name}-aurora"

  engine         = "aurora-postgresql"
  engine_version = var.engine_version
  engine_mode    = "provisioned"

  database_name   = var.database_name
  master_username = var.master_username
  master_password = random_password.master.result
  port            = 5432

  db_subnet_group_name   = aws_db_subnet_group.aurora.name
  vpc_security_group_ids = [aws_security_group.aurora.id]

  storage_encrypted = true
  kms_key_id        = aws_kms_key.aurora.arn

  backup_retention_period      = var.backup_retention_days
  preferred_backup_window      = "02:00-03:00"      # UTC, outside peak hours
  preferred_maintenance_window = "sun:03:30-sun:04:30"

  deletion_protection       = true # change to false for destroy in dev
  skip_final_snapshot       = false
  final_snapshot_identifier = "${local.name}-aurora-final-snapshot"

  enabled_cloudwatch_logs_exports = ["postgresql"]

  # Enable IAM database authentication (passwordless app connections)
  iam_database_authentication_enabled = true

  tags = {
    Name = "${local.name}-aurora-cluster"
  }

  lifecycle {
    ignore_changes = [master_password] # managed by secrets rotation Lambda
  }
}

# ----- Aurora cluster instances (1 writer + N replicas) -----
resource "aws_rds_cluster_instance" "aurora" {
  count = 1 + var.replica_count # writer + replicas

  identifier         = "${local.name}-aurora-${count.index}"
  cluster_identifier = aws_rds_cluster.aurora.id

  engine         = aws_rds_cluster.aurora.engine
  engine_version = aws_rds_cluster.aurora.engine_version
  instance_class = var.instance_class

  db_subnet_group_name = aws_db_subnet_group.aurora.name

  performance_insights_enabled    = true
  performance_insights_kms_key_id = aws_kms_key.aurora.arn
  monitoring_interval             = 60 # Enhanced Monitoring every 60s

  auto_minor_version_upgrade = true

  tags = {
    Name = "${local.name}-aurora-${count.index == 0 ? "writer" : "reader-${count.index}"}"
    Role = count.index == 0 ? "writer" : "reader"
  }
}

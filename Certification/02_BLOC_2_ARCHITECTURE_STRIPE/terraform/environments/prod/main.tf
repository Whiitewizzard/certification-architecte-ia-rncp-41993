# ============================================================
# Stripe AI Platform — root composition (prod environment)
# ============================================================
# Orchestrates the 6 modules into a working infrastructure.
# Deploy order is handled by implicit dependencies.
# ============================================================

provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = var.project
      Environment = var.environment
      Owner       = var.owner
      ManagedBy   = "terraform"
      CostCenter  = "fraud-ai"
    }
  }
}

# ---- Common locals ----
locals {
  name_prefix = "${var.project}-${var.environment}"
}

# ============================================================
# 1. Networking — VPC, subnets, NAT, security groups baseline
# ============================================================
module "vpc" {
  source = "../../modules/vpc"

  project     = var.project
  environment = var.environment
  cidr_block  = var.vpc_cidr
  azs         = var.availability_zones
}

# ============================================================
# 2. IAM — baseline roles & policies (least privilege)
# ============================================================
module "iam" {
  source = "../../modules/iam"

  project     = var.project
  environment = var.environment
}

# ============================================================
# 3. Aurora — OLTP PostgreSQL Multi-AZ (ACID ledger)
# ============================================================
module "aurora" {
  source = "../../modules/aurora"

  project             = var.project
  environment         = var.environment
  vpc_id              = module.vpc.vpc_id
  subnet_ids          = module.vpc.database_subnet_ids
  allowed_cidr_blocks = module.vpc.private_subnet_cidrs
  instance_class      = var.aurora_instance_class
  replica_count       = var.aurora_replica_count
}

# ============================================================
# 4. DynamoDB — Feature store online (lookup < 1 ms)
# ============================================================
module "dynamodb" {
  source = "../../modules/dynamodb"

  project     = var.project
  environment = var.environment
}

# ============================================================
# 5. S3 Data Lake — Standard / IA / Glacier Deep Archive
# ============================================================
module "s3_lake" {
  source = "../../modules/s3-lake"

  project     = var.project
  environment = var.environment
}

# ============================================================
# 6. Lambda — Fraud scoring (serverless, PC 50)
# ============================================================
module "lambda" {
  source = "../../modules/lambda"

  project                 = var.project
  environment             = var.environment
  vpc_id                  = module.vpc.vpc_id
  subnet_ids              = module.vpc.private_subnet_ids
  dynamodb_table_name     = module.dynamodb.table_name
  dynamodb_table_arn      = module.dynamodb.table_arn
  s3_lake_bucket_arn      = module.s3_lake.bucket_arn
  provisioned_concurrency = var.lambda_provisioned_concurrency
  memory_mb               = var.lambda_memory_mb
}

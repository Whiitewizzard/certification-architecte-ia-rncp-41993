# ============================================================
# Lambda — fraud scoring (serverless, Graviton Arm, VPC)
# ============================================================
# - Runtime : Python 3.12 on Arm64 (Graviton) = -20% vs x86
# - Memory  : 512 MB (profiling shows p99 at ~ 180 MB used)
# - PC      : 50 pre-warmed executors to guarantee p99 < 100 ms
# - VPC     : runs in private subnets to access Aurora privately
# - X-Ray   : active tracing for distributed observability
# ============================================================

locals {
  name     = "${var.project}-${var.environment}"
  function = "${local.name}-fraud-scoring"
}

# ----- Package Python source as deployment zip -----
data "archive_file" "lambda_zip" {
  type        = "zip"
  source_dir  = "${path.module}/lambda_src"
  output_path = "${path.module}/dist/lambda.zip"
}

# ----- Lambda execution role (narrow scope) -----
resource "aws_iam_role" "lambda" {
  name = "${local.function}-role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
      Action    = "sts:AssumeRole"
    }]
  })

  tags = {
    Service = "lambda-fraud-scoring"
  }
}

resource "aws_iam_role_policy_attachment" "basic" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy_attachment" "vpc" {
  role       = aws_iam_role.lambda.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

# Scoped policy: read features + write audit logs
resource "aws_iam_role_policy" "scoped" {
  name = "fraud-scoring-permissions"
  role = aws_iam_role.lambda.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "dynamodb:GetItem",
          "dynamodb:BatchGetItem",
          "dynamodb:Query"
        ]
        Resource = var.dynamodb_table_arn
      },
      {
        Effect = "Allow"
        Action = [
          "s3:PutObject"
        ]
        Resource = "${var.s3_lake_bucket_arn}/audit/*"
      },
      {
        Effect = "Allow"
        Action = [
          "xray:PutTraceSegments",
          "xray:PutTelemetryRecords"
        ]
        Resource = "*"
      }
    ]
  })
}

# ----- Security group for Lambda ENIs -----
resource "aws_security_group" "lambda" {
  name        = "${local.function}-sg"
  description = "Lambda fraud scoring (egress only, no ingress)"
  vpc_id      = var.vpc_id

  egress {
    description = "All outbound (DynamoDB, S3 via VPC endpoints, Aurora)"
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${local.function}-sg"
  }
}

# ----- CloudWatch log group (explicit, with retention) -----
resource "aws_cloudwatch_log_group" "lambda" {
  name              = "/aws/lambda/${local.function}"
  retention_in_days = 30

  tags = {
    Function = local.function
  }
}

# ----- Lambda function -----
resource "aws_lambda_function" "fraud_scoring" {
  function_name = local.function
  role          = aws_iam_role.lambda.arn
  handler       = "handler.handler"
  runtime       = var.runtime
  architectures = [var.architecture]

  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256

  memory_size = var.memory_mb
  timeout     = var.timeout_sec

  vpc_config {
    subnet_ids         = var.subnet_ids
    security_group_ids = [aws_security_group.lambda.id]
  }

  environment {
    variables = {
      DYNAMODB_TABLE  = var.dynamodb_table_name
      S3_LAKE_BUCKET  = split(":::", var.s3_lake_bucket_arn)[1]
      LOG_LEVEL       = "INFO"
      POWERTOOLS_SERVICE_NAME = local.function
    }
  }

  tracing_config {
    mode = "Active"
  }

  publish = true # publish a version so we can attach Provisioned Concurrency to the alias

  depends_on = [
    aws_iam_role_policy_attachment.basic,
    aws_iam_role_policy_attachment.vpc,
    aws_cloudwatch_log_group.lambda,
  ]

  tags = {
    Function = local.function
  }
}

# ----- Alias "live" (stable target for PC + API Gateway) -----
resource "aws_lambda_alias" "live" {
  name             = "live"
  description      = "Alias pointing to the latest published version"
  function_name    = aws_lambda_function.fraud_scoring.function_name
  function_version = aws_lambda_function.fraud_scoring.version
}

# ----- Provisioned Concurrency (pre-warmed executors) -----
resource "aws_lambda_provisioned_concurrency_config" "live" {
  count = var.provisioned_concurrency > 0 ? 1 : 0

  function_name                     = aws_lambda_function.fraud_scoring.function_name
  provisioned_concurrent_executions = var.provisioned_concurrency
  qualifier                         = aws_lambda_alias.live.name
}

# ============================================================
# IAM baseline — roles & policies (least privilege)
# ============================================================
# 1 role per service, scoped to the exact actions it needs.
# Permissions boundaries can be enforced via a separate guardrails stack.
# ============================================================

locals {
  name = "${var.project}-${var.environment}"
}

data "aws_caller_identity" "current" {}
data "aws_region" "current" {}

# ------------------------------------------------------------
# Lambda execution role (fraud scoring)
# ------------------------------------------------------------
resource "aws_iam_role" "lambda_execution" {
  name = "${local.name}-lambda-fraud-scoring"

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

# AWS managed policy for Lambda logging + VPC ENI
resource "aws_iam_role_policy_attachment" "lambda_basic" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
}

resource "aws_iam_role_policy_attachment" "lambda_vpc" {
  role       = aws_iam_role.lambda_execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaVPCAccessExecutionRole"
}

# Inline policy for X-Ray tracing (observability)
resource "aws_iam_role_policy" "lambda_xray" {
  name = "xray-write"
  role = aws_iam_role.lambda_execution.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "xray:PutTraceSegments",
        "xray:PutTelemetryRecords"
      ]
      Resource = "*"
    }]
  })
}

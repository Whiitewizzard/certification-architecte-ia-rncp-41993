# ============================================================
# REMOTE STATE BACKEND — commented out for local development.
# Uncomment and configure for production deployment to AWS.
# ============================================================
#
# Prerequisites (one-time setup, run once per org via a separate bootstrap stack):
#   - Create S3 bucket "stripe-ai-tfstate-prod" (versioning + encryption + Object Lock)
#   - Create DynamoDB table "stripe-ai-tfstate-locks" (PK = "LockID", String)
#   - Create KMS CMK alias "tfstate" with policy allowing terraform role to encrypt/decrypt
#
# terraform {
#   backend "s3" {
#     bucket         = "stripe-ai-tfstate-prod"
#     key            = "stripe-ai/prod/terraform.tfstate"
#     region         = "eu-west-3"
#     encrypt        = true
#     kms_key_id     = "alias/tfstate"
#     dynamodb_table = "stripe-ai-tfstate-locks"
#   }
# }

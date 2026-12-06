# ============================================================
# Stripe AI Infrastructure — convenience targets
# ============================================================
# Usage : run `make <target>` from the project root.
# Example: `make plan` to see what Terraform would do.
# ============================================================

ENV ?= prod
TF_DIR := environments/$(ENV)
TF := cd $(TF_DIR) &&

.PHONY: help init validate fmt plan apply destroy output clean docs

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-15s\033[0m %s\n", $$1, $$2}'

init: ## Initialize Terraform (download providers + modules)
	$(TF) terraform init

validate: ## Validate syntax of all .tf files
	$(TF) terraform validate

fmt: ## Format all .tf files (recursive)
	terraform fmt -recursive

plan: ## Show what Terraform would create/change/destroy
	$(TF) terraform plan -out=plan.out

apply: ## Apply the plan (WARNING: creates real AWS resources, incurs cost)
	@echo "⚠️  This will create real AWS resources and incur cost."
	@echo "⚠️  Deletion protection is ON. Review the plan carefully."
	@read -p "Type 'yes' to continue: " confirm && [ "$$confirm" = "yes" ] || exit 1
	$(TF) terraform apply plan.out

destroy: ## Destroy all resources (WARNING: Aurora deletion_protection must be OFF first)
	@echo "⚠️  DANGER: This will destroy ALL managed resources."
	@echo "⚠️  Aurora requires `deletion_protection = false` first."
	@echo "⚠️  S3 Lake Object Lock will BLOCK destroy (expected behaviour for compliance)."
	@read -p "Type 'destroy' to continue: " confirm && [ "$$confirm" = "destroy" ] || exit 1
	$(TF) terraform destroy

output: ## Show stack outputs (endpoints, bucket names, etc.)
	$(TF) terraform output

clean: ## Remove local .terraform/ cache and plan files
	find . -type d -name ".terraform" -exec rm -rf {} +
	find . -type f -name "*.tfplan*" -delete
	find . -type f -name "plan.out" -delete

docs: ## Regenerate module READMEs from code (requires terraform-docs)
	@command -v terraform-docs >/dev/null 2>&1 || { echo "Install terraform-docs: brew install terraform-docs"; exit 1; }
	@for m in modules/*/; do \
		terraform-docs markdown "$$m" > "$$m/README.generated.md"; \
	done

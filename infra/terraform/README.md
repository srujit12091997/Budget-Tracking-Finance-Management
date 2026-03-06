# Terraform Bootstrap

This folder contains a starter Terraform baseline for the project.

## What It Covers Today
- AWS provider and region wiring
- S3 bucket (frontend asset storage)
- ECR repository (backend image)
- ECS cluster placeholder
- CloudWatch log group
- RDS PostgreSQL instance + subnet group

## What You Still Need for Production
- ECS task definition + service
- Load balancer or API Gateway route configuration
- CloudFront distribution and origin setup
- IAM roles/policies with least privilege
- CloudWatch alarms and dashboards

## Usage
```bash
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
# edit terraform.tfvars
terraform init
terraform plan
terraform apply
```

Use separate state/backends per environment (`dev`, `staging`, `prod`).

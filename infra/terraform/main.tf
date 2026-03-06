terraform {
  required_version = ">= 1.6.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

resource "aws_s3_bucket" "frontend" {
  bucket = var.frontend_bucket_name
}

resource "aws_s3_bucket_public_access_block" "frontend" {
  bucket                  = aws_s3_bucket.frontend.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_ecr_repository" "backend" {
  name = "finance-copilot-backend"
}

resource "aws_ecs_cluster" "main" {
  name = "finance-copilot-cluster"
}

resource "aws_cloudwatch_log_group" "api" {
  name              = "/finance-copilot/api"
  retention_in_days = 30
}

resource "aws_db_subnet_group" "db" {
  name       = "finance-copilot-db-subnet-group"
  subnet_ids = var.db_subnet_ids
}

resource "aws_db_instance" "postgres" {
  identifier             = "finance-copilot-postgres"
  engine                 = "postgres"
  engine_version         = "16.3"
  instance_class         = "db.t4g.micro"
  allocated_storage      = 20
  username               = var.db_username
  password               = var.db_password
  db_subnet_group_name   = aws_db_subnet_group.db.name
  vpc_security_group_ids = [var.db_security_group_id]
  skip_final_snapshot    = true
  publicly_accessible    = false
}

# API Gateway, ECS service/task, Lambda ingestion workers, EventBridge schedules,
# WAF, and CloudFront distribution are intentionally omitted here to keep the
# template compact. Add them in modules as you operationalize this stack.

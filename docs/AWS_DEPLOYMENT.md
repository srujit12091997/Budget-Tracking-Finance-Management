# AWS Deployment Plan

## Target Services
- `S3 + CloudFront`: serve React frontend assets.
- `ECS Fargate`: run FastAPI backend and optional worker services.
- `RDS PostgreSQL`: primary relational store.
- `SQS` (optional): asynchronous ingestion jobs.
- `ElastiCache Redis` (optional): caching/session coordination.
- `CloudWatch`: logs, metrics, alarms.
- `Secrets Manager`: runtime secrets (DB credentials, API keys).

## Recommended Environments
- `dev`: shared, lower-cost profile.
- `staging`: pre-prod verification with production-like topology.
- `prod`: isolated VPC, autoscaling, backups, tighter IAM.

## Rollout Sequence
1. Provision network + DB + logging baseline.
2. Deploy backend service against RDS.
3. Deploy frontend assets to S3/CloudFront.
4. Configure CI/CD for image build + deploy.
5. Add queue-backed ingestion workers if throughput requires.
6. Add autoscaling and alerting policies.

## Data and Reliability Controls
- Enable automated RDS backups and point-in-time recovery.
- Use DB migrations (Alembic recommended) for schema evolution.
- Define alert thresholds for ingestion failures and API latency.
- Keep health checks and readiness probes strict.

## Security Controls
- Keep backend in private subnets behind ALB/API Gateway.
- Restrict DB security groups to backend task role/network only.
- Store all keys in Secrets Manager.
- Apply least-privilege IAM policies for tasks and CI.

## Current Terraform Status
Terraform under `infra/terraform` is a bootstrap foundation.
It should be expanded with:
- ECS task/service definitions
- ALB or API Gateway integration
- CloudFront distribution and routing
- alarms and dashboards

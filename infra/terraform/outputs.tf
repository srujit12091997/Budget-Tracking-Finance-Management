output "frontend_bucket" {
  value = aws_s3_bucket.frontend.bucket
}

output "ecr_repo_url" {
  value = aws_ecr_repository.backend.repository_url
}

output "db_endpoint" {
  value = aws_db_instance.postgres.address
}

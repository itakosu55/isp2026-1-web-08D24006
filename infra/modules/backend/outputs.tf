output "service_name" {
  description = "Cloud Run のサービス名"
  value       = google_cloud_run_v2_service.backend.name
}

output "service_url" {
  description = "Cloud Run が払い出した URL"
  value       = google_cloud_run_v2_service.backend.uri
}

output "runner_service_account_email" {
  description = "Cloud Run 実行時サービスアカウントのメールアドレス"
  value       = google_service_account.runner.email
}

output "runner_service_account_name" {
  description = "Cloud Run 実行時サービスアカウントの完全なリソース名"
  value       = google_service_account.runner.name
}

output "artifact_repository_url" {
  description = "docker push 先のリポジトリ URL"
  value       = "${google_artifact_registry_repository.backend.location}-docker.pkg.dev/${google_artifact_registry_repository.backend.project}/${google_artifact_registry_repository.backend.repository_id}"
}

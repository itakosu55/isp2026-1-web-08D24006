output "service_account_email" {
  description = "デプロイ用サービスアカウントのメールアドレス"
  value       = google_service_account.deployer.email
}

output "service_account_name" {
  description = "デプロイ用サービスアカウントの完全なリソース名"
  value       = google_service_account.deployer.name
}

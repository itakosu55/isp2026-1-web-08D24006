output "backend_service_url" {
  description = "Cloud Run のバックエンド URL"
  value       = module.backend.service_url
}

output "backend_image_repository" {
  description = "CD が docker push する先"
  value       = module.backend.artifact_repository_url
}

output "backend_runner_service_account" {
  description = "Cloud Run 実行時サービスアカウント"
  value       = module.backend.runner_service_account_email
}

output "frontend_url" {
  description = "Firebase Hosting の既定 URL"
  value       = module.frontend.default_url
}

output "cicd_service_account" {
  description = "GitHub Actions / act が使うデプロイ用サービスアカウント"
  value       = module.cicd.service_account_email
}

output "d1_database_id" {
  description = "Cloudflare D1 のデータベース ID。database/wrangler.jsonc と一致するはず"
  value       = module.database.database_id
}

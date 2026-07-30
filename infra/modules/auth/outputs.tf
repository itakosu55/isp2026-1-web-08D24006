output "project_id" {
  description = "Identity Platform を有効化したプロジェクト ID"
  value       = google_identity_platform_config.this.project
}

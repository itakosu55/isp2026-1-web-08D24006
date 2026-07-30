output "database_id" {
  description = "D1 データベースの UUID。バックエンドの CLOUDFLARE_D1_DATABASE_ID に対応する"
  value       = cloudflare_d1_database.this.uuid
}

output "database_name" {
  description = "D1 データベース名"
  value       = cloudflare_d1_database.this.name
}

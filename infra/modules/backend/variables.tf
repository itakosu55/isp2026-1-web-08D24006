variable "region" {
  description = "Cloud Run / Artifact Registry のリージョン"
  type        = string
}

variable "service_name" {
  description = "Cloud Run のサービス名。firebase.json の rewrites の serviceId と一致させる"
  type        = string
}

variable "artifact_repository_id" {
  description = "コンテナイメージを置く Artifact Registry リポジトリの ID"
  type        = string
}

variable "runner_service_account_id" {
  description = "Cloud Run 実行時サービスアカウントの ID（@ より前の部分）"
  type        = string
}

variable "image" {
  description = "デプロイするコンテナイメージの完全な参照"
  type        = string
}

variable "d1_database_id" {
  description = "バックエンドが参照する Cloudflare D1 のデータベース ID"
  type        = string
}

variable "firebase_project_id" {
  description = "ID トークンの検証先となる Firebase プロジェクト ID"
  type        = string
}

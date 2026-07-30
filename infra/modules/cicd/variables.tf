variable "project_id" {
  description = "Google Cloud のプロジェクト ID"
  type        = string
}

variable "account_id" {
  description = "デプロイ用サービスアカウントの ID（@ より前の部分）"
  type        = string
}

variable "runner_service_account_id" {
  description = "Cloud Run 実行時 SA の完全なリソース名。actAs 権限の付与先"
  type        = string
}

variable "state_bucket" {
  description = "Terraform の state を置く GCS バケット名"
  type        = string
}

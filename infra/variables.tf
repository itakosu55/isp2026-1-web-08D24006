variable "gcp_project_id" {
  description = "Google Cloud のプロジェクト ID"
  type        = string
}

variable "gcp_region" {
  description = "Cloud Run / Artifact Registry を配置するリージョン"
  type        = string
  default     = "asia-northeast2"
}

variable "state_bucket" {
  description = <<-EOT
    Terraform の state を置く GCS バケット名。デプロイ用 SA に権限を付けるために使う。
    versions.tf の backend ブロックは変数を受け付けないので、変更する場合は両方を直すこと。
  EOT
  type        = string
  default     = "wanitter-749a3-tfstate"
}

variable "cloudflare_account_id" {
  description = "Cloudflare のアカウント ID"
  type        = string
  sensitive   = true
}

variable "cloudflare_api_token" {
  description = "Cloudflare API トークン。provider の認証にのみ使い、state には保存されない"
  type        = string
  sensitive   = true
}

variable "backend_image" {
  description = <<-EOT
    Cloud Run にデプロイするコンテナイメージの完全な参照（タグまたは digest 付き）。
    CD からは TF_VAR_backend_image で新しいイメージを渡す。
    既定値は import 時点でデプロイされていた digest で、これにより初回 plan が差分ゼロになる。
  EOT
  type        = string
  default     = "asia-northeast2-docker.pkg.dev/wanitter-749a3/cloud-run-source-deploy/flask-backend-service@sha256:120393d333ad68b350c1b1a746f2e82270a9e94797edd7f0bb58c1363a079e19"
}

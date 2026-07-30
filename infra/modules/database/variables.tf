variable "cloudflare_account_id" {
  description = "Cloudflare のアカウント ID"
  type        = string
}

variable "database_name" {
  description = "D1 データベース名。database/wrangler.jsonc の database_name と一致させる"
  type        = string
}

terraform {
  required_providers {
    cloudflare = {
      source = "cloudflare/cloudflare"
    }
  }
}

# D1 データベース本体のみを管理する。
# テーブル定義は database/migrations/ の SQL を wrangler で適用する担当なので、
# Terraform はスキーマには一切関与しない。
resource "cloudflare_d1_database" "this" {
  account_id = var.cloudflare_account_id
  name       = var.database_name

  # 省略すると現在の設定を消そうとして毎回差分が出るため、既定値を明示する。
  read_replication = {
    mode = "disabled"
  }
}

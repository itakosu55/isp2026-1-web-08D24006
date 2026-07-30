terraform {
  required_providers {
    google-beta = {
      source = "hashicorp/google-beta"
    }
  }
}

# Firebase Authentication の実体は Identity Platform (identitytoolkit) である。
# このリソースがプロジェクトに対する Identity Platform の設定そのものを表す。
#
# 【Google ログインについて】
# メール+パスワードはここで完結するが、Google ログインは Terraform だけでは有効化できない。
# google_identity_platform_default_supported_idp_config は OAuth クライアント ID と
# シークレットを要求し、その払い出しは Terraform の管轄外だからである。
# Secret Manager の値を `gcloud secrets versions add` で手当てしているのと同じ考え方で、
# Google ログインは Firebase コンソールでの一度きりの手作業として扱う:
#
#   Firebase コンソール > Authentication > Sign-in method > Google > 有効にする
#
# 有効化すると OAuth クライアントが自動で払い出され、以後 Terraform の plan には現れない。
resource "google_identity_platform_config" "this" {
  provider = google-beta

  project = var.project_id

  sign_in {
    # 同じメールアドレスで複数のプロバイダのアカウントを作らせない。
    # これにより、後から Google ログインを足しても同一ユーザとして扱われる。
    allow_duplicate_emails = false

    email {
      enabled           = true
      password_required = true
    }
  }
}

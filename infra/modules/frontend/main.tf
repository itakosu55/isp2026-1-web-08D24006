terraform {
  required_providers {
    google-beta = {
      source = "hashicorp/google-beta"
    }
  }
}

# Firebase 関連のリソースは google プロバイダには存在せず、google-beta にしかない。
resource "google_firebase_project" "this" {
  provider = google-beta

  project = var.project_id
}

# Hosting サイトの「器」だけを管理する。
# 配信する静的ファイル（frontend/dist）と rewrites などの設定はリポジトリ直下の
# firebase.json が持ち、`firebase deploy` が反映する。Terraform 側で
# google_firebase_hosting_version を持つと CLI のデプロイと衝突するため、あえて持たない。
#
# なお wanitter-749a3 は DEFAULT_SITE でありプロジェクトを消さない限り削除できない。
# terraform destroy ではこのリソースの削除が失敗するので、その際は state から
# remove する運用になる。
resource "google_firebase_hosting_site" "this" {
  provider = google-beta

  project = var.project_id
  site_id = var.site_id

  depends_on = [google_firebase_project.this]
}

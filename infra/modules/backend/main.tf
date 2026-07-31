terraform {
  required_providers {
    google = {
      source = "hashicorp/google"
    }
  }
}

locals {
  # Secret Manager 上のシークレット。値（バージョン）は Terraform では管理しない。
  # 箱と IAM だけを Terraform が持つことで、state に平文の秘密が入らないようにしている。
  # 値の更新は `gcloud secrets versions add <名前> --data-file=-` で行う。
  secret_ids = toset([
    "cloudflare-api-token",
    "cloudflare-account-id",
    "cloudflare-d1-database-id",
  ])
}

resource "google_artifact_registry_repository" "backend" {
  location      = var.region
  repository_id = var.artifact_repository_id
  format        = "DOCKER"
  description   = "Flask バックエンドのコンテナイメージ"

  # 無料枠が 0.5 GB しかないため、古いイメージを自動で掃除する。
  cleanup_policies {
    id     = "keep-recent-releases"
    action = "KEEP"

    most_recent_versions {
      keep_count = 5
    }
  }

  cleanup_policies {
    id     = "delete-stale"
    action = "DELETE"

    condition {
      tag_state  = "ANY"
      older_than = "86400s" # 1 日
    }
  }
}

resource "google_service_account" "runner" {
  account_id   = var.runner_service_account_id
  display_name = "Cloud Run backend runtime"
  description  = "Cloud Run のバックエンドサービスが実行時に使う ID"
}

resource "google_secret_manager_secret" "this" {
  for_each = local.secret_ids

  secret_id = each.value

  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_iam_member" "runner_accessor" {
  for_each = google_secret_manager_secret.this

  secret_id = each.value.id
  role      = "roles/secretmanager.secretAccessor"
  member    = google_service_account.runner.member
}

resource "google_cloud_run_v2_service" "backend" {
  name     = var.service_name
  location = var.region
  ingress  = "INGRESS_TRAFFIC_ALL"

  # 誤って terraform destroy でサービスを消さないための保険。
  # 意図的に削除するときだけ false に変更する。
  deletion_protection = true

  template {
    service_account                  = google_service_account.runner.email
    timeout                          = "30s"
    max_instance_request_concurrency = 8

    scaling {
      max_instance_count = 2
    }

    containers {
      image = var.image

      ports {
        container_port = 8080
      }

      resources {
        limits = {
          cpu    = "1000m"
          memory = "512Mi"
        }
        # リクエスト処理中のみ CPU を割り当てる（リクエストベース課金）。
        # 既定値と同じだが、明示しないと差分として現れ続けるため書いている。
        cpu_idle          = true
        startup_cpu_boost = true
      }

      env {
        name = "CLOUDFLARE_API_TOKEN"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.this["cloudflare-api-token"].secret_id
            version = "latest"
          }
        }
      }

      env {
        name = "CLOUDFLARE_ACCOUNT_ID"
        value_source {
          secret_key_ref {
            secret  = google_secret_manager_secret.this["cloudflare-account-id"].secret_id
            version = "latest"
          }
        }
      }

      # D1 のデータベース ID は資格情報ではなく単なる識別子なので、
      # Secret Manager を経由せず Terraform が database モジュールから直接配線する。
      # これにより D1 を作り直しても手作業の同期が不要になる。
      env {
        name  = "CLOUDFLARE_D1_DATABASE_ID"
        value = var.d1_database_id
      }

      # ID トークンの検証に使う。これも資格情報ではなく識別子なので平文で渡す。
      # 検証は Google の公開鍵を取得して署名を確かめるだけなので、
      # 実行サービスアカウントに追加の権限は要らない。
      env {
        name  = "FIREBASE_PROJECT_ID"
        value = var.firebase_project_id
      }

      startup_probe {
        failure_threshold = 1
        period_seconds    = 240
        timeout_seconds   = 240

        tcp_socket {
          port = 8080
        }
      }
    }
  }

  traffic {
    type    = "TRAFFIC_TARGET_ALLOCATION_TYPE_LATEST"
    percent = 100
  }

  depends_on = [google_secret_manager_secret_iam_member.runner_accessor]
}

# Firebase Hosting の rewrite から到達できるように公開する。
resource "google_cloud_run_v2_service_iam_member" "public_invoker" {
  name     = google_cloud_run_v2_service.backend.name
  location = google_cloud_run_v2_service.backend.location
  role     = "roles/run.invoker"
  member   = "allUsers"
}

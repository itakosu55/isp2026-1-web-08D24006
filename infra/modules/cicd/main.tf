terraform {
  required_providers {
    google = {
      source = "hashicorp/google"
    }
  }
}

locals {
  # Terraform がこの構成を管理しきるために必要なプロジェクトレベルの権限。
  # Owner や Editor は付けず、扱うリソース種別ごとの管理者ロールに限定している。
  project_roles = toset([
    "roles/run.admin",                      # Cloud Run のサービスと IAM
    "roles/artifactregistry.admin",         # リポジトリ設定 + イメージの push
    "roles/secretmanager.admin",            # シークレットの箱と IAM
    "roles/iam.serviceAccountAdmin",        # 実行時 SA の作成・更新
    "roles/serviceusage.serviceUsageAdmin", # google_project_service
    # Firebase の有効化と Hosting サイト。Identity Platform (Authentication) の
    # 設定に必要な firebaseauth.configs.* もこのロールに含まれる。
    "roles/firebase.admin",
  ])
}

resource "google_service_account" "deployer" {
  account_id   = var.account_id
  display_name = "CI/CD deployer"
  description  = "GitHub Actions / act から Terraform を実行するための ID"
}

resource "google_project_iam_member" "deployer" {
  for_each = local.project_roles

  project = var.project_id
  role    = each.value
  member  = google_service_account.deployer.member
}

# Cloud Run に「実行時 SA を割り当てる」操作には、その SA に対する actAs 権限が要る。
# プロジェクト全体ではなく対象の SA だけに絞って付与する。
resource "google_service_account_iam_member" "deployer_acts_as_runner" {
  service_account_id = var.runner_service_account_id
  role               = "roles/iam.serviceAccountUser"
  member             = google_service_account.deployer.member
}

# state バケットは Terraform 管理外（scripts/bootstrap-tfstate.sh が作成）だが、
# そこへの権限はここで管理する。プロジェクト全体の storage 権限は与えない。
resource "google_storage_bucket_iam_member" "deployer_state_object_admin" {
  bucket = var.state_bucket
  role   = "roles/storage.objectAdmin"
  member = google_service_account.deployer.member
}

# terraform init がバケットのメタデータを読むため、buckets.get を含むロールも要る。
resource "google_storage_bucket_iam_member" "deployer_state_bucket_reader" {
  bucket = var.state_bucket
  role   = "roles/storage.legacyBucketReader"
  member = google_service_account.deployer.member
}

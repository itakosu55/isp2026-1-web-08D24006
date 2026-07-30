locals {
  # いずれもすでに有効化済みだが、他プロジェクトへ作り直せるように明示しておく。
  gcp_services = toset([
    "artifactregistry.googleapis.com",
    "cloudbuild.googleapis.com",
    "cloudresourcemanager.googleapis.com",
    "firebase.googleapis.com",
    "firebasehosting.googleapis.com",
    "iam.googleapis.com",
    # Firebase Authentication の実体。
    "identitytoolkit.googleapis.com",
    "run.googleapis.com",
    "secretmanager.googleapis.com",
    "serviceusage.googleapis.com",
  ])
}

resource "google_project_service" "enabled" {
  for_each = local.gcp_services

  project = var.gcp_project_id
  service = each.value

  # API を無効化すると他のリソースを巻き込んで壊すため、destroy 時は触らない。
  disable_on_destroy = false
}

module "database" {
  source = "./modules/database"

  cloudflare_account_id = var.cloudflare_account_id
  database_name         = "wanitter-database"
}

module "backend" {
  source = "./modules/backend"

  region                    = var.gcp_region
  service_name              = "flask-backend-service"
  artifact_repository_id    = "cloud-run-source-deploy"
  runner_service_account_id = "backend-runner"
  image                     = var.backend_image

  # ここが Terraform 化の本命。D1 の ID を Cloud Run の環境変数へ直接配線する。
  d1_database_id = module.database.database_id

  # ID トークンの検証先となる Firebase プロジェクト。
  firebase_project_id = var.gcp_project_id

  depends_on = [google_project_service.enabled]
}

module "frontend" {
  source = "./modules/frontend"

  project_id = var.gcp_project_id
  site_id    = var.gcp_project_id

  depends_on = [google_project_service.enabled]
}

module "auth" {
  source = "./modules/auth"

  project_id = var.gcp_project_id

  # Identity Platform は Firebase プロジェクトが出来てから設定する。
  depends_on = [google_project_service.enabled, module.frontend]
}

module "cicd" {
  source = "./modules/cicd"

  project_id                = var.gcp_project_id
  account_id                = "github-actions-deployer"
  runner_service_account_id = module.backend.runner_service_account_name
  state_bucket              = var.state_bucket

  depends_on = [google_project_service.enabled]
}

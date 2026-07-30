# すでに手作業で作成済みのリソースを Terraform の管理下に取り込む。
#
# 取り込みが完了して state に載ったあとは、このファイルは削除してよい
# （import ブロックは適用済みでも無害だが、履歴として残す意味は薄い）。

locals {
  import_secret_ids = toset([
    "cloudflare-api-token",
    "cloudflare-account-id",
    "cloudflare-d1-database-id",
  ])

  import_runner_sa_email  = "backend-runner@${var.gcp_project_id}.iam.gserviceaccount.com"
  import_cloud_run_id     = "projects/${var.gcp_project_id}/locations/${var.gcp_region}/services/flask-backend-service"
  import_d1_database_uuid = "352e2018-695d-455a-9240-359fc24d9065"
}

import {
  to = module.database.cloudflare_d1_database.this
  id = "${var.cloudflare_account_id}/${local.import_d1_database_uuid}"
}

import {
  to = module.backend.google_artifact_registry_repository.backend
  id = "projects/${var.gcp_project_id}/locations/${var.gcp_region}/repositories/cloud-run-source-deploy"
}

import {
  to = module.backend.google_service_account.runner
  id = "projects/${var.gcp_project_id}/serviceAccounts/${local.import_runner_sa_email}"
}

import {
  for_each = local.import_secret_ids

  to = module.backend.google_secret_manager_secret.this[each.value]
  id = "projects/${var.gcp_project_id}/secrets/${each.value}"
}

import {
  for_each = local.import_secret_ids

  to = module.backend.google_secret_manager_secret_iam_member.runner_accessor[each.value]
  id = "projects/${var.gcp_project_id}/secrets/${each.value} roles/secretmanager.secretAccessor serviceAccount:${local.import_runner_sa_email}"
}

import {
  to = module.backend.google_cloud_run_v2_service.backend
  id = local.import_cloud_run_id
}

import {
  to = module.backend.google_cloud_run_v2_service_iam_member.public_invoker
  id = "${local.import_cloud_run_id} roles/run.invoker allUsers"
}

import {
  to = module.frontend.google_firebase_project.this
  id = "projects/${var.gcp_project_id}"
}

import {
  to = module.frontend.google_firebase_hosting_site.this
  id = "projects/${var.gcp_project_id}/sites/${var.gcp_project_id}"
}

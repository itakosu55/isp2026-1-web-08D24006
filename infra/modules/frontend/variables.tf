variable "project_id" {
  description = "Firebase を有効化する Google Cloud プロジェクト ID"
  type        = string
}

variable "site_id" {
  description = "Firebase Hosting のサイト ID。.firebaserc の default と一致させる"
  type        = string
}

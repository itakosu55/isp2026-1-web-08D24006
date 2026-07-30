terraform {
  required_version = ">= 1.13"

  required_providers {
    # Firebase 系のリソースは google-beta プロバイダにしか存在しないため、
    # google と google-beta の両方を宣言している。
    google = {
      source  = "hashicorp/google"
      version = "~> 7.0"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = "~> 7.0"
    }
    cloudflare = {
      source  = "cloudflare/cloudflare"
      version = "~> 5.0"
    }
  }

  # state を置く GCS バケットは Terraform 自身では作れない（鶏と卵）ため、
  # scripts/bootstrap-tfstate.sh で先に作成する。
  backend "gcs" {
    bucket = "wanitter-749a3-tfstate"
    prefix = "infra"
  }
}

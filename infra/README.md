# infra

Terraform によるインフラ定義。Google Cloud（Cloud Run / Firebase Hosting）と
Cloudflare（D1）にまたがる構成を 1 つの state で管理する。

## Terraform が持つ範囲・持たない範囲

| 対象                | Terraform が管理するもの                                             | 管理しないもの（担当）                                     |
| ------------------- | -------------------------------------------------------------------- | ---------------------------------------------------------- |
| Cloud Run           | サービス定義、リビジョン設定、実行時 SA、公開 IAM、Artifact Registry | イメージのビルドと push（`.github/workflows/cd.yml`）      |
| Firebase Hosting    | プロジェクトの Firebase 有効化、Hosting サイト                       | 配信内容と rewrites（`firebase.json` + `firebase deploy`） |
| Cloudflare D1       | データベース本体                                                     | テーブル定義（`database/migrations/` + wrangler）          |
| Secret Manager      | シークレットの「箱」と IAM                                           | シークレットの値（`gcloud secrets versions add`）          |

シークレットの値を Terraform で持たないことで、**state に平文の秘密が入らない**ようにしている。
Cloudflare API トークンも provider の認証に使うだけで state には保存されない。

## 構成上のポイント

- **D1 の ID は Terraform が配線する。** `module.database` の出力を `module.backend` の
  `CLOUDFLARE_D1_DATABASE_ID` 環境変数へ直接渡しているため、D1 を作り直しても
  バックエンドの設定を手で書き換える必要がない。
- **イメージは `var.backend_image` で渡す。** Terraform が「今どのイメージが動いているか」の
  真実の源になる。CD は `TF_VAR_backend_image` にコミット SHA タグを渡す。
  ロールバックは `terraform apply -var backend_image=<古い参照>` で完結する。
- **Firebase 系は google-beta プロバイダが必須。** `google` プロバイダには Firebase の
  リソースが存在しない。

## 初回セットアップ

state 用の GCS バケットは Terraform 自身では作れないので、先に作成する。

```sh
./scripts/bootstrap-tfstate.sh
```

`us-central1` に作るのは Cloud Storage の Always Free 枠の対象リージョンで、
state の運用が完全に無課金に収まるため。

## ローカルでの実行

```sh
gcloud auth application-default login
gcloud auth application-default set-quota-project wanitter-749a3

cd infra
cp terraform.tfvars.example terraform.tfvars   # 値を埋める（.gitignore 済み）
terraform init
terraform plan
```

## CI/CD 用サービスアカウント

`modules/cicd` が `github-actions-deployer@<project>.iam.gserviceaccount.com` を管理する。
付与しているのは以下だけで、Owner / Editor は使わない。

| スコープ | ロール | 用途 |
| --- | --- | --- |
| プロジェクト | `roles/run.admin` | Cloud Run のサービスと IAM |
| プロジェクト | `roles/artifactregistry.admin` | リポジトリ設定とイメージの push |
| プロジェクト | `roles/secretmanager.admin` | シークレットの箱と IAM |
| プロジェクト | `roles/iam.serviceAccountAdmin` | 実行時 SA の作成・更新 |
| プロジェクト | `roles/serviceusage.serviceUsageAdmin` | API の有効化 |
| プロジェクト | `roles/firebase.admin` | Firebase 有効化と Hosting サイト |
| `backend-runner` SA | `roles/iam.serviceAccountUser` | Cloud Run へ実行時 SA を割り当てる actAs |
| state バケット | `roles/storage.objectAdmin` + `roles/storage.legacyBucketReader` | state の読み書き |

本来は Workload Identity Federation で鍵レスにしたいが、CI を nektos/act でローカル実行しており
GitHub の OIDC トークンが発行されないため、JSON 鍵を使わざるを得ない。

### 鍵の発行

鍵は資格情報そのものなので Terraform では管理しない（state に平文で載るため）。
`terraform apply` で SA が作られたあとに手動で発行する。

```sh
gcloud iam service-accounts keys create ./deployer-key.json \
  --iam-account "github-actions-deployer@wanitter-749a3.iam.gserviceaccount.com"
```

act に渡すときは `.secrets`（`.gitignore` 済み）に置く。dotenv 形式は改行を含む値を
扱えないので、JSON は 1 行に潰しておくこと。

```sh
python -c "import json;print('GOOGLE_CREDENTIALS='+json.dumps(json.load(open('deployer-key.json')),separators=(',',':')))" >> .secrets
rm deployer-key.json
```

`.secrets` には他に `GCP_PROJECT_ID` / `CLOUDFLARE_ACCOUNT_ID` / `CLOUDFLARE_API_TOKEN` が要る。

使わなくなった鍵は必ず失効させる。

```sh
gcloud iam service-accounts keys list --iam-account "github-actions-deployer@wanitter-749a3.iam.gserviceaccount.com"
gcloud iam service-accounts keys delete <KEY_ID> --iam-account "github-actions-deployer@wanitter-749a3.iam.gserviceaccount.com"
```

## 既存リソースの取り込み

`imports.tf` に、手作業で作成済みだったリソースの `import` ブロックを置いてある。
初回の `terraform apply` でこれらが state に取り込まれる。取り込み後は
`imports.tf` を削除してよい。

初回 apply で発生する変更は以下だけであるべきで、これ以外が出たら定義と実体がズレている。

- `google_project_service` × 9 の作成（すでに有効な API を記録するだけで実体は変わらない）
- Artifact Registry の description 変更と cleanup policy の追加
- 実行時 SA の description 追加
- Cloud Run の `build_config` 削除（`gcloud run deploy --source` の自動ビルド設定を外す）
- Cloud Run の `CLOUDFLARE_D1_DATABASE_ID` を Secret Manager 参照から平文の値へ切り替え

## 注意

- `google_cloud_run_v2_service` に `deletion_protection = true` を設定している。
  意図的に削除するときだけ false に変更する。
- Hosting サイト `wanitter-749a3` は DEFAULT_SITE なので単体では削除できない。
  `terraform destroy` ではこのリソースだけ state から remove する必要がある。

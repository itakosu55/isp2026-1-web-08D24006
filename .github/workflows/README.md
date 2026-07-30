# workflows

CI / CD の定義。Frontend（Vue + Firebase Hosting）、Backend（Flask + Cloud Run）、
Database（SQLite + Cloudflare D1）、Infra（Terraform）の 4 つをまとめて扱う。

## 実行方法

GitHub Actions の使用が許可されていないため、`pull_request` / `push` のトリガーは
コメントアウトしてある。実行は **nektos/act によるローカル実行のみ**で、結果を
コミットステータスとして GitHub に貼り付ける形で運用する。

```sh
./scripts/run-local-ci.sh            # CI の全ジョブ
./scripts/run-local-ci-frontend.sh   # 対象ごとに個別実行
./scripts/run-local-ci-backend.sh
./scripts/run-local-ci-database.sh
./scripts/run-local-ci-infra.sh

./scripts/run-local-cd.sh            # デプロイ
```

初回は `scripts/.secrets.example` を `scripts/.secrets` にコピーして値を埋める。
値が足りないときはスクリプトが実行前に落ちて、不足しているキーを表示する。

## ci.yml

| ジョブ          | 対象     | 内容                                                              |
| --------------- | -------- | ----------------------------------------------------------------- |
| `frontend`      | Frontend | format / lint / type-check / build / E2E（Playwright コンテナ内） |
| `backend`       | Backend  | ruff format / ruff check / ty による型チェック                     |
| `backend-image` | Backend  | Cloud Run へ送るイメージのビルドと、実行イメージ内での import 検証 |
| `database`      | Database | マイグレーションをローカルの D1 に適用し、未適用が残らないか確認   |
| `infra`         | Infra    | `terraform.yml` を `apply: false` で呼ぶ（fmt / validate / plan）  |

`backend-image` を分けているのは、静的解析が通っても Dockerfile や依存関係の都合で
イメージが起動しないことがあり、それを CD ではなく CI で捕まえるため。

`database` は `--local`（`.wrangler/state`）に対して適用するので、資格情報を持たず
本番の D1 に一切触れない。クリーンなチェックアウトから流すため、初期構築が
壊れていればここで失敗する。

## cd.yml

```
run-ci ─┬─ migrate-database ─┬─ deploy-infra ── deploy-frontend ── verify
        └─ build-backend ────┘
```

| ジョブ             | 内容                                                                |
| ------------------ | ------------------------------------------------------------------- |
| `run-ci`           | `ci.yml` をそのまま実行する。CI を通らないものはデプロイしない       |
| `migrate-database` | `wrangler d1 migrations apply --remote` で本番の D1 にスキーマ反映   |
| `build-backend`    | イメージをビルドし、コミット SHA タグで Artifact Registry へ push    |
| `deploy-infra`     | `terraform.yml` を `apply: true` で呼ぶ。Cloud Run の新リビジョン    |
| `deploy-frontend`  | `frontend` をビルドし `firebase deploy --only hosting`               |
| `verify`           | 公開 URL 越しに 200 が返るかを確認し、結果をサマリに書き出す         |

順序には理由がある。

- **スキーマは新しいバックエンドより先**に反映する。逆順だと、新しいコードが
  まだ存在しない列やテーブルを参照する時間帯ができる。
- **Hosting はバックエンドの後**に切り替える。`firebase.json` の rewrites が
  Cloud Run のサービスを指しているため。
- `concurrency.cancel-in-progress` は **false**。デプロイを途中で打ち切ると
  state と実体、あるいはバックエンドと DB スキーマの整合が崩れた状態が残る。

配信物は CI のビルド結果を再利用せず `deploy-frontend` で作り直している。
ジョブ間でファイルを渡すには artifact サーバが必要で、act でのローカル実行では
追加の設定なしに動かないため。

## terraform.yml

`ci.yml` と `cd.yml` の両方から呼ばれる再利用ワークフロー。`apply` 入力で
plan だけか apply までかを切り替える。

- plan は `-out=tfplan` で保存し、apply はその plan を適用する。plan と apply で
  別々に差分を計算すると、その間に実体が変わったときにレビューしていない変更を
  適用してしまうため。保存した plan を使う以上、apply する実行では plan の時点から
  state をロックする（plan だけの実行は `-lock=false`）。
- `tfcmt` は PR にコメントするツールで PR の文脈が無いと失敗するため、
  `pull_request` イベントのときだけ使い、それ以外は素の `terraform plan` に落ちる。
- `terraform_wrapper: false` を指定している。出力を参照しないうえ、act 実行時に
  ラッパーが実行権限を失って `terraform` が exit 126 で落ちるため。
- apply したときだけ `backend_service_url` / `frontend_url` を出力し、
  CD の `verify` がそれを疎通確認に使う。

## 必要な秘密情報

すべて `scripts/.secrets` に置き、act の `--secret-file` 経由で渡す
（`secrets: inherit` で再利用ワークフローにも伝わる）。

| 名前                    | 用途                                                    |
| ----------------------- | ------------------------------------------------------- |
| `GOOGLE_CREDENTIALS`    | `github-actions-deployer` SA の JSON 鍵（1 行に潰す）    |
| `GCP_PROJECT_ID`        | プロジェクト ID。イメージ参照と Firebase の `--project`  |
| `CLOUDFLARE_ACCOUNT_ID` | D1 の操作と Terraform の cloudflare provider             |
| `CLOUDFLARE_API_TOKEN`  | 同上                                                    |

鍵の発行と失効の手順、SA に付けているロールの一覧は [infra/README.md](../../infra/README.md) を参照。

## ロールバック

イメージは Terraform の `backend_image` 変数が真実の源なので、古い参照を渡して
apply すれば戻る。

```sh
cd infra
terraform apply -var backend_image=<古いイメージ参照>
```

Hosting は `firebase hosting:rollback`、D1 のスキーマは打ち消すマイグレーションを
追加する（適用済みのマイグレーションは巻き戻せない）。

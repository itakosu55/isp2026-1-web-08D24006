# database

Cloudflare D1（SQLite）のスキーマを管理する。

- D1 データベース本体は Terraform（`infra/modules/database`）で作成する。
- テーブル定義の変更は `migrations/` に SQL を追加して適用する。適用履歴は D1 内の
  `d1_migrations` テーブルに記録されるため、同じマイグレーションが二重に流れることはない。

## 適用

このディレクトリで実行する。`--remote` は本番の D1 を、`--local` は
`.wrangler/state` 内のローカル DB を対象にする。

```sh
# 未適用のマイグレーションを確認
npx wrangler d1 migrations list wanitter-database --remote

# ローカルの開発用 DB に適用
npx wrangler d1 migrations apply wanitter-database --local

# 本番の D1 に適用
npx wrangler d1 migrations apply wanitter-database --remote
```

`--remote` を使う場合は `CLOUDFLARE_API_TOKEN` と `CLOUDFLARE_ACCOUNT_ID` が必要。

## スキーマを変更するとき

```sh
npx wrangler d1 migrations create wanitter-database <変更内容>
```

`migrations/` に連番付きの空ファイルが作られるので、そこに SQL を書く。

SQLite の制約として、`ALTER TABLE` では列の型変更・制約変更ができない。その場合は
新しいテーブルを作って `INSERT INTO ... SELECT` でデータを移し、旧テーブルを
`DROP` して `RENAME` する（`0002_change_ts_to_datetime.sql` が実例）。

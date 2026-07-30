#!/bin/bash
# Terraform の state を置く GCS バケットを作成する。
#
# state バケット自体は Terraform では管理できない（バケットが無いと terraform init が
# 通らないため）ので、このスクリプトで一度だけ手動作成する。
#
# us-central1 を使うのは Cloud Storage の Always Free 枠
# （5 GB-月ストレージ / Class A 5,000 回・Class B 50,000 回 per 月）の対象リージョンで、
# state の運用が完全に無課金に収まるため。

set -euo pipefail

PROJECT_ID="${PROJECT_ID:-wanitter-749a3}"
BUCKET="${BUCKET:-${PROJECT_ID}-tfstate}"
LOCATION="${LOCATION:-us-central1}"

if gcloud storage buckets describe "gs://${BUCKET}" --project "${PROJECT_ID}" >/dev/null 2>&1; then
	echo "✅ gs://${BUCKET} は既に存在します。何もしません。"
	exit 0
fi

echo "🪣 gs://${BUCKET} を ${LOCATION} に作成します..."

gcloud storage buckets create "gs://${BUCKET}" \
	--project "${PROJECT_ID}" \
	--location "${LOCATION}" \
	--default-storage-class STANDARD \
	--uniform-bucket-level-access \
	--public-access-prevention

# state が壊れたときに巻き戻せるようにバージョニングを有効化する。
gcloud storage buckets update "gs://${BUCKET}" --versioning

# 古い世代が無限に溜まらないよう、30 日経過した非最新バージョンを削除する。
LIFECYCLE_FILE="$(mktemp)"
trap 'rm -f "${LIFECYCLE_FILE}"' EXIT

cat >"${LIFECYCLE_FILE}" <<'EOF'
{
  "rule": [
    {
      "action": { "type": "Delete" },
      "condition": { "daysSinceNoncurrentTime": 30 }
    }
  ]
}
EOF

gcloud storage buckets update "gs://${BUCKET}" --lifecycle-file="${LIFECYCLE_FILE}"

echo "🎉 完了しました。infra/ で terraform init を実行してください。"

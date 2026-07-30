#!/bin/bash

# act で GitHub Actions のワークフローをローカル実行し、結果をコミットステータスとして
# GitHub に反映する共通処理。
#
# GitHub Actions の使用が許可されていないため、CI/CD の実行はすべてこの経路を通る。
# run-local-ci-*.sh / run-local-cd.sh は、このスクリプトに引数を渡すだけのラッパー。
#
# 使い方:
#   run-local-act.sh <context 接頭辞> <ワークフローのファイル> [ジョブ名...]
#
# ジョブ名を並べると 1 ジョブずつ実行し、ジョブ単位でコミットステータスを付ける。
# 省略した場合はワークフロー全体を 1 回で実行する（needs の依存関係が効くため、
# CD のように前後関係のあるワークフローはこちらを使う）。

set -uo pipefail

if [[ $# -lt 2 ]]; then
	echo "使い方: $(basename "$0") <context 接頭辞> <ワークフローのファイル> [ジョブ名...]" >&2
	exit 2
fi

CONTEXT_PREFIX="$1"
WORKFLOW="$2"
shift 2
JOBS=("$@")

# act はカレントディレクトリを基準に .github を探すため、リポジトリ直下へ移動する。
cd "$(git rev-parse --show-toplevel)" || exit 1

SECRET_FILE="scripts/.secrets"
ENV_FILE="scripts/.env"

if [[ ! -f "${SECRET_FILE}" ]]; then
	echo "❌ ${SECRET_FILE} がありません。scripts/.secrets.example を参考に作成してください。" >&2
	exit 1
fi

# 値が空のまま実行すると、terraform が「変数が無い」と言って落ちるところまで
# 進んでから失敗して原因が見えにくいため、先に揃っているか確かめる。
MISSING=()
for KEY in GOOGLE_CREDENTIALS GCP_PROJECT_ID CLOUDFLARE_ACCOUNT_ID CLOUDFLARE_API_TOKEN; do
	if ! grep -qE "^${KEY}=.+" "${SECRET_FILE}"; then
		MISSING+=("${KEY}")
	fi
done

if [[ ${#MISSING[@]} -gt 0 ]]; then
	echo "❌ ${SECRET_FILE} に次の値がありません: ${MISSING[*]}" >&2
	echo "   scripts/.secrets.example を参照してください。" >&2
	exit 1
fi

COMMIT_SHA=$(git rev-parse HEAD)
REPO_NAME=$(gh repo view --json nameWithOwner -q .nameWithOwner)

# コミットステータスを更新する。GitHub 上では Actions が動かないため、
# ローカル実行の結果をここで手動で貼り付けている。
post_status() {
	local state="$1" description="$2" context="$3"

	gh api \
		--method POST \
		-H "Accept: application/vnd.github+json" \
		"repos/${REPO_NAME}/statuses/${COMMIT_SHA}" \
		-f state="${state}" \
		-f description="${description}" \
		-f context="${context}" >/dev/null
}

run_act() {
	local job="$1"
	local args=(
		workflow_dispatch
		-W "${WORKFLOW}"
		--secret-file "${SECRET_FILE}"
		-s GITHUB_TOKEN="$(gh auth token)"
		--rm
	)

	# GCP_PROJECT_ID のような秘密でない設定値を .env に置いている場合に読ませる。
	if [[ -f "${ENV_FILE}" ]]; then
		args+=(--env-file "${ENV_FILE}")
	fi

	if [[ -n "${job}" ]]; then
		args+=(-j "${job}")
	fi

	act "${args[@]}"
}

# ジョブ名が無いときは「空文字 1 個」を回して、ワークフロー全体を 1 回実行する。
TARGETS=("")
if [[ ${#JOBS[@]} -gt 0 ]]; then
	TARGETS=("${JOBS[@]}")
fi

echo "🚀 ${WORKFLOW} をローカル実行します (Commit: ${COMMIT_SHA})"

FAILED=0

for JOB in "${TARGETS[@]}"; do
	if [[ -n "${JOB}" ]]; then
		LABEL="${JOB}"
		CONTEXT="${CONTEXT_PREFIX}/${JOB}"
	else
		LABEL="$(basename "${WORKFLOW}")"
		CONTEXT="${CONTEXT_PREFIX}"
	fi

	echo "----------------------------------------"
	echo "⏳ [${LABEL}] を開始します..."

	post_status pending "${LABEL} をローカルで実行中..." "${CONTEXT}"

	run_act "${JOB}"
	ACT_EXIT_CODE=$?

	if [[ ${ACT_EXIT_CODE} -eq 0 ]]; then
		echo "✅ [${LABEL}] が成功しました！"
		post_status success "${LABEL} を通過" "${CONTEXT}"
	else
		echo "❌ [${LABEL}] が失敗しました。"
		post_status failure "${LABEL} でエラーが発生しました" "${CONTEXT}"
		FAILED=1
	fi
done

echo "----------------------------------------"
if [[ ${FAILED} -eq 0 ]]; then
	echo "🎉 すべて完了しました！"
else
	echo "⚠️  失敗したジョブがあります。"
fi

exit "${FAILED}"

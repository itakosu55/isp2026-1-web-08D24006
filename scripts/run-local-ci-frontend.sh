#!/bin/bash

# 実行したいジョブの名前を配列で定義（YAML内の jobs: の下の名前に合わせます）
JOBS=("frontend")

COMMIT_SHA=$(git rev-parse HEAD)
REPO_NAME=$(gh repo view --json nameWithOwner -q .nameWithOwner)

echo "🚀 ローカル CI を開始します (Commit: ${COMMIT_SHA})"

# ジョブごとにループ処理
for JOB in "${JOBS[@]}"; do
	echo "----------------------------------------"
	echo "⏳ ジョブ [${JOB}] を開始します..."

	# 1. 該当ジョブのステータスを「実行中(pending)」にする
	gh api \
		--method POST \
		-H "Accept: application/vnd.github+json" \
		repos/${REPO_NAME}/statuses/${COMMIT_SHA} \
		-f state='pending' \
		-f description="${JOB} をローカルで実行中..." \
		-f context="local-ci/${JOB}" >/dev/null

	# 2. act で特定のジョブだけを実行
	act workflow_dispatch -j "${JOB}" --rm
	ACT_EXIT_CODE=$?

	# 3. 結果に応じて該当ジョブのステータスを更新
	if [ $ACT_EXIT_CODE -eq 0 ]; then
		echo "✅ ジョブ [${JOB}] が成功しました！"
		gh api \
			--method POST \
			-H "Accept: application/vnd.github+json" \
			repos/${REPO_NAME}/statuses/${COMMIT_SHA} \
			-f state='success' \
			-f description="${JOB} の CI を通過" \
			-f context="local-ci/${JOB}" >/dev/null
	else
		echo "❌ ジョブ [${JOB}] が失敗しました。"
		gh api \
			--method POST \
			-H "Accept: application/vnd.github+json" \
			repos/${REPO_NAME}/statuses/${COMMIT_SHA} \
			-f state='failure' \
			-f description="${JOB} でエラーが発生しました" \
			-f context="local-ci/${JOB}" >/dev/null
	fi
done

echo "----------------------------------------"
if [ "${ACT_EXIT_CODE}" -eq 0 ]; then
	echo "🎉 すべてのローカル CI プロセスが完了しました！"
else
	echo "⚠️  ローカル CI で失敗したジョブがあります。"
fi
exit "${ACT_EXIT_CODE}"

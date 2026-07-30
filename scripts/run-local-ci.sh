#!/bin/bash

# CI の全ジョブをローカル実行する。マージ前の最終確認用。
# 個別に回したいときは run-local-ci-<対象>.sh を使う。

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec "${SCRIPT_DIR}/run-local-act.sh" local-ci .github/workflows/ci.yml \
	frontend backend backend-image database infra

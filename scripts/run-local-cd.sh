#!/bin/bash

# CD をローカル実行する。
#
# ジョブ名を渡さないのは意図的で、CD は needs で
# CI → マイグレーション / イメージビルド → Terraform apply → Hosting → 疎通確認
# の順序を組んでいるため、ワークフロー全体を 1 回で流す必要がある。

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec "${SCRIPT_DIR}/run-local-act.sh" local-cd .github/workflows/cd.yml

#!/bin/bash

# Database（Cloudflare D1）の CI をローカル実行する。
# マイグレーションはローカルの D1 に適用するだけで、本番の D1 には触れない。

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec "${SCRIPT_DIR}/run-local-act.sh" local-ci .github/workflows/ci.yml database

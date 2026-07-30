#!/bin/bash

# Backend（Flask）の CI をローカル実行する。
# backend は静的解析、backend-image は Cloud Run へ送るイメージのビルド検証。

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec "${SCRIPT_DIR}/run-local-act.sh" local-ci .github/workflows/ci.yml backend backend-image

#!/bin/bash

# Frontend（Vue）の CI をローカル実行する。

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec "${SCRIPT_DIR}/run-local-act.sh" local-ci .github/workflows/ci.yml frontend

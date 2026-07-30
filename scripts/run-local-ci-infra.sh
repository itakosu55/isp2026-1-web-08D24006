#!/bin/bash

# Infra（Terraform）の CI をローカル実行する。fmt / validate と plan までで、apply はしない。

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

exec "${SCRIPT_DIR}/run-local-act.sh" local-ci .github/workflows/ci.yml infra

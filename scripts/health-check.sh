#!/usr/bin/env bash
set -euo pipefail

base_url=${1:?Usage: bash scripts/health-check.sh BASE_URL}
status=$(curl --silent --show-error --max-time 2 --output /dev/null \
  --write-out '%{http_code}' "${base_url%/}/ready")
[[ "$status" != 503 ]]

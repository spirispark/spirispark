#!/usr/bin/env bash
# Owner-only entry point. This command writes to the VPS through SSH.
set -euo pipefail
[[ $# -le 1 ]] || { echo 'Usage: deploy.sh [SSH-alias]' >&2; exit 2; }
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
ROOT=$(cd -- "$HERE/../.." && pwd)
if [[ ! -s "$ROOT/site/index.html" ]] || grep -q SPIRISPARK_DEPLOY_PLACEHOLDER "$ROOT/site/index.html"; then
  echo 'Final portfolio HTML is required; no connection made.' >&2
  exit 1
fi
tar -C "$ROOT" -czf - site deploy/spirispark |
  ssh -- "${1:-phiora_vps}" 'set -eu; test "$(id -u)" = 0; mkdir -p /opt/spirispark-portfolio/staging; stage=$(mktemp -d /opt/spirispark-portfolio/staging/upload-XXXXXXXX); trap '\''rm -rf "$stage"'\'' EXIT; tar -xzf - -C "$stage"; bash "$stage/deploy/spirispark/install.sh"'

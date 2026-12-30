#!/usr/bin/env bash
# Public read-only checks; curl's normal CA and hostname verification stays on.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
ROOT=$(cd -- "$HERE/../.." && pwd)
CHECK_DIR=$(mktemp -d)
trap 'rm -rf "$CHECK_DIR"' EXIT
for host in spirispark.com www.spirispark.com; do
  curl --fail --silent --show-error --proto '=https' --connect-timeout 10 --max-time 30 \
    "https://$host/" -o "$CHECK_DIR/$host.html"
  cmp "$ROOT/site/index.html" "$CHECK_DIR/$host.html"
  printf '%s: valid TLS and exact portfolio HTML\n' "$host"
done

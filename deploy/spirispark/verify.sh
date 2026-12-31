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
  for path in /portfolio /portfolio/; do
    location=$(curl --silent --show-error --proto '=https' --connect-timeout 10 --max-time 30 \
      --output /dev/null --write-out '%{http_code} %{redirect_url}' "https://$host$path")
    [[ "$location" == "302 https://drive.google.com/file/d/1M7EZTZ8ENOe_ekTbQfy6Ur9Hr3G_jgAI" ]]
    printf '%s: %s redirects (302) to the Drive file\n' "$host" "$path"
  done
done

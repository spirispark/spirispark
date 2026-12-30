#!/usr/bin/env bash
set -euo pipefail
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
for script in "$HERE"/*.sh; do bash -n "$script"; done
shellcheck "$HERE"/*.sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s "$HERE" -p 'test_*.py' -v
docker compose -f "$HERE/compose.yaml" config --quiet

#!/usr/bin/env bash
# Owner-run on phiora_vps as root, from the uploaded repository bundle.
set -euo pipefail
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
SOURCE=$(cd -- "$HERE/../.." && pwd)
APP=/opt/spirispark-portfolio
[[ $EUID -eq 0 ]] || { echo 'Run the deployment as root.' >&2; exit 1; }
[[ -s "$SOURCE/site/index.html" ]] || { echo 'Missing portfolio HTML.' >&2; exit 1; }
if grep -q SPIRISPARK_DEPLOY_PLACEHOLDER "$SOURCE/site/index.html"; then
  echo 'Refusing to deploy the placeholder.' >&2
  exit 1
fi
for tool in docker python3 flock; do command -v "$tool" >/dev/null; done
[[ -f /opt/phiora-edge/compose.yaml && -f /opt/phiora-edge/Caddyfile ]]
docker network inspect phiora-edge >/dev/null
install -d -m 755 "$APP" "$APP/www" "$APP/www/releases"
exec 9>"$APP/deploy.lock"
flock -w 120 9
release=$(mktemp -d "$APP/www/releases/release-XXXXXXXX")
cp -R "$SOURCE/site/." "$release/"
chmod -R a+rX "$release"
chmod 755 "$release"
previous=$(readlink "$APP/www/current" || true)
switch_release() {
  rm -f "$APP/www/.next"
  ln -s "$1" "$APP/www/.next"
  mv -Tf "$APP/www/.next" "$APP/www/current"
}
rollback() {
  local result=$?
  trap - EXIT
  if (( result != 0 )); then
    if [[ -n "$previous" ]]; then switch_release "$previous"; else rm -f "$APP/www/current"; fi
    echo 'Deployment failed; previous content restored. Inspect the app and retained edge backup.' >&2
  fi
  exit "$result"
}
trap rollback EXIT
install -m 644 "$HERE/compose.yaml" "$APP/compose.yaml"
# Preserve the file inode if an existing app container bind-mounts it.
touch "$APP/Caddyfile"
cat "$HERE/Caddyfile" > "$APP/Caddyfile"
chmod 644 "$APP/Caddyfile"
switch_release "releases/$(basename "$release")"
docker compose --project-directory "$APP" -f "$APP/compose.yaml" -p spirispark-portfolio up -d --force-recreate --wait --wait-timeout 60
# Same lock as the platform, held through validation, reload and rollback.
exec 8>/var/lock/phiora-edge.lock
flock -w 120 8
python3 "$HERE/register_edge.py"
echo 'Portfolio installed. Complete DNS, then run the public HTTPS verification.'

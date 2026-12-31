# spirispark.com on phiora_vps

The public portfolio lives in `site/index.html`, separate from the GitHub
Pages copy in `docs/`. The supplied final portfolio HTML is copied byte-for-byte,
retaining its contact details. Both deploy entry points refuse a missing or
empty page. There is no automatic deploy on push or merge.

The supplied HTML's SHA-256 is
`da9e8b4ba9bcf47a2753871634adfbd432285492baa7582eb2e8d779b933a323`.
Preserve its original formatting too; `.gitattributes` permits its supplied
trailing spaces instead of rewriting the artifact to satisfy whitespace lint.

## Owner deployment

After the PR is merged, run these commands from your local ghbio checkout on
the default branch. The SSH alias `phiora_vps` must authenticate as root to
`200.97.162.247` with an already trusted host key. This is an owner-operated
deployment path; an agent must not execute it or bypass SSH access gates.

1. Update the checkout: `git pull --ff-only`
2. Upload and install the app: `bash deploy/spirispark/deploy.sh phiora_vps`
3. In the Hostinger DNS zone editor for spirispark.com, replace the apex (`@`) A records with a single A record `@ → 200.97.162.247` (TTL 300).
4. In that DNS zone, remove the `www → www.spirispark.com.cdn.hstgr.net` CNAME and add an A record `www → 200.97.162.247` (TTL 300).
5. In that DNS zone, remove any AAAA records at `@` and `www` so IPv6 cannot keep directing visitors to Hostinger; leave MX/TXT and unrelated names unchanged.
6. Once DNS has propagated and Caddy has issued certificates: `bash deploy/spirispark/verify.sh`

The WordPress installation, database and files remain untouched on Hostinger;
the blog stops being served at these domains when DNS moves. DNS routing
is the only Hostinger configuration involved. No alternate blog address is
needed. The DNS controls can vary with the hPanel account layout.

Docker Engine, Compose v2 with `--wait`, Python 3 and `flock` must already be
installed. The existing platform must provide `/opt/phiora-edge/compose.yaml`,
its running `caddy` service and the external `phiora-edge` Docker network.
This app does not provision the platform. If edge setup is missing, the owner
runs `phiora_vps/scripts/vps.sh apply --only edge` from the machines checkout
before rerunning the app deployment. Agents must not run that command.

## Deployment contract

The script uploads only `site/` and `deploy/spirispark/`, not the profile README
or GitHub Pages copy. It installs a separate `spirispark-portfolio` Compose
project under `/opt/spirispark-portfolio`, with no published host ports. Its
static Caddy server listens on port 8080 on the existing edge network.
The image digest matches the platform's documented Caddy image.

The app `Caddyfile` answers `/portfolio` and `/portfolio/` with a 302 to the
owner's Google Drive portfolio file.

Content releases are retained under `www/releases/`; `www/current` switches
atomically. Each deploy recreates only this app's container, then waits for
its HTTP health check. The edge routes both hostnames over automatic HTTPS:

```caddyfile
# spirispark-portfolio begin
spirispark.com, www.spirispark.com {
    reverse_proxy spirispark-portfolio:8080
}
# spirispark-portfolio end
```

Registration holds `/var/lock/phiora-edge.lock`, preserves all bytes outside
this app's block, saves a backup under the app's `backups/`, and writes the
edge Caddyfile in place to retain its bind-mounted inode. It validates before
reload and restores the backup in place on failure, then validates and reloads
the original. It never stops, restarts, recreates or changes the edge service,
compose file, network, ports or other app blocks. Identical blocks need no reload.

A failed deployment restores the previous content symlink (or removes the
new one on a first install). App configuration/container changes are not rolled
back automatically: inspect the failure and rerun the desired repository
version's deploy script. Uploaded staging directories are removed; releases
and Caddyfile backups are retained for recovery. No credentials are committed.

## Local validation

Run `bash deploy/spirispark/check.sh`. The tests exercise preservation of other
app blocks, malformed-marker refusal, idempotence, validation/reload order,
backup restoration and inode preservation. Compose is checked by its actual
consumer. When Docker is available, the pinned Caddy image serves the app
`Caddyfile` to check both portfolio redirects. These checks never contact the VPS.

`verify.sh` is read-only and requires both HTTPS responses to match the local
final HTML byte-for-byte and both portfolio paths to return the 302 redirect
on each hostname. It checks certificates with curl's default trust
store and never uses `--insecure`. Run it from the exact deployed revision
after merge and the owner's DNS change; a local test cannot prove live TLS.

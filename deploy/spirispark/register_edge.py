#!/usr/bin/env python3
"""Register only this app's block; caller holds /var/lock/phiora-edge.lock."""

import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

BEGIN = b"# spirispark-portfolio begin"
END = b"# spirispark-portfolio end"


def merged_config(original, block):
    lines = original.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == BEGIN]
    ends = [i for i, line in enumerate(lines) if line.rstrip(b"\r\n") == END]
    if not starts and not ends:
        separator = b"" if not original or original.endswith(b"\n") else b"\n"
        return original + separator + block
    if len(starts) != 1 or len(ends) != 1 or starts[0] >= ends[0]:
        raise ValueError("Malformed or duplicate portfolio block; refusing to edit edge")
    start, end = starts[0], ends[0]
    if any(re.match(rb"^# \S+ (begin|end)\s*$", line) for line in lines[start + 1:end]):
        raise ValueError("Nested app block; refusing to edit edge")
    return b"".join(lines[:start]) + block + b"".join(lines[end + 1:])


def write_in_place(path, content):
    # Do not rename: the edge container bind-mounts this inode.
    with path.open("r+b") as output:
        output.write(content)
        output.truncate()
        output.flush()
        os.fsync(output.fileno())


def register(path, block, backup_dir, run):
    original = path.read_bytes()
    updated = merged_config(original, block)
    if original == updated:
        return
    backup_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(prefix="Caddyfile-", dir=backup_dir, delete=False) as backup:
        backup.write(original)
        backup.flush()
        os.fsync(backup.fileno())
    try:
        write_in_place(path, updated)
        run("validate")
        run("reload")
    except BaseException:
        write_in_place(path, original)
        # A failed reload may have reached Caddy before its client failed.
        run("validate")
        run("reload")
        raise


def edge_command(action):
    subprocess.run([
        "docker", "compose", "--project-directory", "/opt/phiora-edge",
        "-f", "/opt/phiora-edge/compose.yaml", "-p", "phiora-edge",
        "exec", "-T", "caddy", "caddy", action,
        "--config", "/etc/caddy/Caddyfile", "--adapter", "caddyfile",
    ], check=True, timeout=60)


if __name__ == "__main__":
    if len(sys.argv) != 1:
        raise SystemExit("Usage: register_edge.py (called by install.sh under the edge lock)")
    register(Path("/opt/phiora-edge/Caddyfile"),
             Path(__file__).with_name("edge.caddy").read_bytes(),
             Path("/opt/spirispark-portfolio/backups"), edge_command)

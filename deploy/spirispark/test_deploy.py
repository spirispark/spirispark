"""Reject incomplete content before any SSH connection is attempted."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
import unittest


def run_deploy(root, content):
    scripts = root / "deploy" / "spirispark"
    scripts.mkdir(parents=True)
    (root / "site").mkdir()
    shutil.copy(Path(__file__).with_name("deploy.sh"), scripts)
    if content is not None:
        (root / "site" / "index.html").write_text(content)
    stubs = root / "stubs"
    stubs.mkdir()
    calls = root / "calls"
    for tool in ("ssh", "tar"):
        stub = stubs / tool
        stub.write_text(f'#!/bin/sh\necho {tool} >> "{calls}"\nexit 1\n')
        stub.chmod(0o755)
    env = dict(os.environ, PATH=f"{stubs}{os.pathsep}{os.environ['PATH']}")
    result = subprocess.run(["bash", str(scripts / "deploy.sh")], env=env,
                            capture_output=True, text=True, timeout=5)
    invoked = calls.read_text().split() if calls.exists() else []
    return result, invoked


def parse_response(head):
    """Return (status, Location) from a raw HTTP head; ("", None) if unusable."""
    lines = head.splitlines()
    if not lines or len(lines[0].split(" ")) < 2:
        return "", None
    headers = dict(line.split(": ", 1) for line in lines[1:] if ": " in line)
    return lines[0].split(" ")[1], headers.get("Location")


class ParseResponseTests(unittest.TestCase):
    def test_empty_response_yields_no_status(self):
        self.assertEqual(parse_response(""), ("", None))

    def test_malformed_header_lines_are_ignored(self):
        head = "HTTP/1.0 302 Found\r\nbogus\r\nLocation: https://x.example/a\r\n\r"
        self.assertEqual(parse_response(head), ("302", "https://x.example/a"))


class DeployEntryTests(unittest.TestCase):
    def test_missing_or_empty_html_is_refused_without_connecting(self):
        for content in (None, ""):
            with self.subTest(content=content), tempfile.TemporaryDirectory() as folder:
                result, invoked = run_deploy(Path(folder), content)
                self.assertEqual(result.returncode, 1)
                self.assertIn("no connection made", result.stderr)
                self.assertEqual(invoked, [])

    def test_present_html_reaches_the_ssh_upload(self):
        with tempfile.TemporaryDirectory() as folder:
            result, invoked = run_deploy(Path(folder), "<!doctype html>")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("ssh", invoked)


DRIVE_FILE = "https://drive.google.com/file/d/1M7EZTZ8ENOe_ekTbQfy6Ur9Hr3G_jgAI"


def docker(*args):
    return subprocess.run(["docker", *args], capture_output=True, text=True,
                          timeout=60, check=True).stdout.strip()


@unittest.skipUnless(shutil.which("docker"), "docker is required to run Caddy")
class CaddyfileRedirectTests(unittest.TestCase):
    def test_portfolio_paths_redirect_to_drive_file(self):
        here = Path(__file__).parent
        image = docker("compose", "-f", str(here / "compose.yaml"), "config", "--images")
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "current").mkdir()
            (Path(folder) / "current" / "index.html").write_text("<!doctype html>")
            container = docker(
                "run", "-d", "--rm",
                "-v", f"{here / 'Caddyfile'}:/etc/caddy/Caddyfile:ro",
                "-v", f"{folder}:/srv:ro", image)
            self.addCleanup(subprocess.run, ["docker", "rm", "-f", container],
                            capture_output=True)
            self.assertEqual(self.request(container, "/")[0], "200")
            for path in ("/portfolio", "/portfolio/"):
                with self.subTest(path=path):
                    self.assertEqual(self.request(container, path), ("302", DRIVE_FILE))

    def request(self, container, path):
        deadline = time.monotonic() + 15
        while True:
            head = subprocess.run(
                ["docker", "exec", container, "sh", "-c",
                 f"printf 'GET {path} HTTP/1.0\\r\\n\\r\\n' | nc 127.0.0.1 8080"],
                capture_output=True, text=True, timeout=10).stdout.split("\n\n")[0]
            if head or time.monotonic() > deadline:
                break
            time.sleep(0.2)
        return parse_response(head)


if __name__ == "__main__":
    unittest.main()

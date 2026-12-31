"""Reject incomplete content before any SSH connection is attempted."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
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


class CaddyfileRedirectTests(unittest.TestCase):
    def test_portfolio_redirects_precede_root(self):
        text = Path(__file__).with_name("Caddyfile").read_text()
        target = "https://drive.google.com/file/d/1M7EZTZ8ENOe_ekTbQfy6Ur9Hr3G_jgAI"
        first = f"\tredir /portfolio {target} 302\n"
        second = f"\tredir /portfolio/ {target} 302\n"
        self.assertIn(first, text)
        self.assertIn(second, text)
        self.assertLess(text.index(second), text.index("\troot *"))


if __name__ == "__main__":
    unittest.main()

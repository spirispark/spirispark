"""Reject incomplete content before any SSH connection is attempted."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class DeployEntryTests(unittest.TestCase):
    def test_missing_empty_or_placeholder_html_is_refused(self):
        for content in (None, "", "<!-- SPIRISPARK_DEPLOY_PLACEHOLDER -->"):
            with self.subTest(content=content), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                scripts = root / "deploy" / "spirispark"
                scripts.mkdir(parents=True)
                (root / "site").mkdir()
                shutil.copy(Path(__file__).with_name("deploy.sh"), scripts)
                if content is not None:
                    (root / "site" / "index.html").write_text(content)
                result = subprocess.run(["bash", str(scripts / "deploy.sh")],
                                        capture_output=True, text=True, timeout=5)
                self.assertEqual(result.returncode, 1)
                self.assertIn("no connection made", result.stderr)


if __name__ == "__main__":
    unittest.main()

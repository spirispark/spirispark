"""Behavioral tests for the platform's byte-preservation and reload contract."""

from pathlib import Path
import tempfile
import unittest

from register_edge import merged_config, register

BLOCK = b"# spirispark-portfolio begin\nspirispark.com {\n respond ok\n}\n# spirispark-portfolio end\n"
OTHER = b"# another-app begin\r\nother.example { respond old }\r\n# another-app end\r\n"
BASE = b"{\n email owner@example.test\n}\n" + OTHER


class EdgeContractTests(unittest.TestCase):
    def test_install_and_repeat_preserve_other_bytes_and_inode(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            edge = root / "Caddyfile"
            edge.write_bytes(BASE)
            inode = edge.stat().st_ino
            calls = []
            register(edge, BLOCK, root / "backups", calls.append)
            self.assertEqual(edge.read_bytes(), BASE + BLOCK)
            self.assertEqual(edge.stat().st_ino, inode)
            self.assertEqual(calls, ["validate", "reload"])
            self.assertEqual(next((root / "backups").iterdir()).read_bytes(), BASE)
            register(edge, BLOCK, root / "backups", calls.append)
            self.assertEqual(calls, ["validate", "reload"])

    def test_replaces_only_owned_block(self):
        old = b"# spirispark-portfolio begin\nold.example {}\n# spirispark-portfolio end\n"
        self.assertEqual(merged_config(BASE + old + OTHER, BLOCK), BASE + BLOCK + OTHER)

    def test_rejects_damaged_or_nested_markers_before_writes(self):
        for original in (BASE + BLOCK + BLOCK, BASE + b"# spirispark-portfolio end\n",
                         BASE + b"# spirispark-portfolio begin\n",
                         b"# spirispark-portfolio begin\n" + OTHER + b"# spirispark-portfolio end\n"):
            with self.subTest(original=original), tempfile.TemporaryDirectory() as folder:
                edge = Path(folder) / "Caddyfile"
                edge.write_bytes(original)
                calls = []
                with self.assertRaises(ValueError):
                    register(edge, BLOCK, Path(folder) / "backups", calls.append)
                self.assertEqual(edge.read_bytes(), original)
                self.assertEqual(calls, [])

    def test_validation_or_reload_failure_restores_original_in_place(self):
        for failure in ("validate", "reload"):
            with self.subTest(failure=failure), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                edge = root / "Caddyfile"
                edge.write_bytes(BASE)
                inode = edge.stat().st_ino
                calls = []

                def run(action):
                    calls.append((action, edge.read_bytes()))
                    if action == failure and edge.read_bytes() != BASE:
                        raise RuntimeError("Caddy rejected update")

                with self.assertRaises(RuntimeError):
                    register(edge, BLOCK, root / "backups", run)
                self.assertEqual(edge.read_bytes(), BASE)
                self.assertEqual(edge.stat().st_ino, inode)
                self.assertEqual(calls[-2:], [("validate", BASE), ("reload", BASE)])
                if failure == "validate":
                    self.assertNotIn(("reload", BASE + BLOCK), calls)


if __name__ == "__main__":
    unittest.main()

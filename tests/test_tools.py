"""Release tooling: release check, winget and Scoop files."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import check_release  # noqa: E402
import make_packages  # noqa: E402
from holdpaste import config  # noqa: E402

HASH = "ab" * 32


class CheckReleaseTests(unittest.TestCase):
    def test_wrong_tag_is_reported(self):
        problems = check_release.check("v9.9.9")
        self.assertTrue(any("does not match" in p for p in problems))

    def test_missing_key_is_reported_and_a_key_passes(self):
        with mock.patch.object(config, "UPDATE_PUBLIC_KEY", ""):
            self.assertTrue(any("UPDATE_PUBLIC_KEY" in p for p in check_release.check()))
        with mock.patch.object(config, "UPDATE_PUBLIC_KEY", "a" * 64):
            self.assertEqual(check_release.check("v" + config.VERSION), [])


class PackageFilesTests(unittest.TestCase):
    def test_winget_manifests(self):
        files = make_packages.winget_files("1.0.0", HASH)
        self.assertEqual(len(files), 3)
        installer = files["ahoracapzy.HoldPaste.installer.yaml"]
        self.assertIn("InstallerSha256: " + HASH.upper(), installer)
        self.assertIn("releases/download/v1.0.0/HoldPaste-Setup.exe", installer)
        for text in files.values():
            self.assertIn("PackageIdentifier: ahoracapzy.HoldPaste", text)
            self.assertIn("ManifestVersion: 1.6.0", text)

    def test_scoop_manifest(self):
        data = make_packages.scoop_manifest("1.0.0", HASH.upper())
        self.assertEqual(data["architecture"]["64bit"]["hash"], HASH)
        self.assertEqual(data["bin"], "HoldPaste.exe")

    def test_script_writes_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            run = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "make_packages.py"),
                                  "--setup-sha256", HASH, "--exe-sha256", HASH, "--out", tmp],
                                 capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertTrue((Path(tmp) / "scoop" / "holdpaste.json").exists())
            json.loads((Path(tmp) / "scoop" / "holdpaste.json").read_text())
            bad = subprocess.run([sys.executable, "-I", str(ROOT / "tools" / "make_packages.py"),
                                  "--setup-sha256", "nope", "--exe-sha256", HASH, "--out", tmp],
                                 capture_output=True, text=True)
            self.assertNotEqual(bad.returncode, 0)


if __name__ == "__main__":
    unittest.main()

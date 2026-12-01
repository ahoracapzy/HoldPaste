"""Signed update notices: Ed25519 (RFC 8032 test vectors) and the way the app uses it."""
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from holdpaste import config, ed25519, updater  # noqa: E402

# official test vectors from RFC 8032, section 7.1
VECTORS = [
    ("9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
     "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a", "",
     "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b"),
    ("4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb",
     "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c", "72",
     "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00"),
]


def signed_notice(secret: bytes, **extra):
    data = {"version": "1.1.0", "published": "2026-11-20T10:00:00Z", "notes": "New things",
            "download": "https://holdpaste.nettfreedaily.xyz/holdpaste/HoldPaste-1.1.0.exe",
            "sha256": "a" * 64}
    data.update(extra)
    data["signature"] = ed25519.sign(secret, updater.canonical(data)).hex()
    return data


class FakeResponse(io.BytesIO):
    headers = {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def opener(payload):
    def _open(request, timeout=0):
        return FakeResponse(json.dumps(payload).encode("utf-8"))
    return _open


class Ed25519Tests(unittest.TestCase):
    def test_rfc_vectors(self):
        for secret, public, message, signature in VECTORS:
            secret, public, message, signature = map(bytes.fromhex, (secret, public, message, signature))
            self.assertEqual(ed25519.public_key(secret), public)
            self.assertEqual(ed25519.sign(secret, message), signature)
            self.assertTrue(ed25519.verify(public, message, signature))

    def test_round_trip_and_tampering(self):
        secret = ed25519.new_secret()
        public = ed25519.public_key(secret)
        signature = ed25519.sign(secret, b"hello")
        self.assertTrue(ed25519.verify(public, b"hello", signature))
        self.assertFalse(ed25519.verify(public, b"hellO", signature))
        bad = bytearray(signature)
        bad[10] ^= 1
        self.assertFalse(ed25519.verify(public, b"hello", bytes(bad)))
        other = ed25519.public_key(ed25519.new_secret())
        self.assertFalse(ed25519.verify(other, b"hello", signature))

    def test_garbage_never_raises(self):
        public = ed25519.public_key(ed25519.new_secret())
        for pub, sig in ((b"", b""), (public, b"x" * 63), (b"x" * 32, b"y" * 64), (public, b"\xff" * 64)):
            self.assertFalse(ed25519.verify(pub, b"m", sig))

    @unittest.skipUnless(__import__("importlib").util.find_spec("cryptography"), "cryptography not installed")
    def test_matches_a_trusted_library(self):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        from cryptography.hazmat.primitives import serialization
        for _ in range(3):
            secret = os.urandom(32)
            key = Ed25519PrivateKey.from_private_bytes(secret)
            raw_public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
            self.assertEqual(ed25519.public_key(secret), raw_public)
            message = os.urandom(50)
            self.assertEqual(ed25519.sign(secret, message), key.sign(message))


class NoticeSigningTests(unittest.TestCase):
    def setUp(self):
        self.secret = ed25519.new_secret()
        self.public = ed25519.public_key(self.secret).hex()

    def test_canonical_ignores_signature_and_key_order(self):
        a = {"b": 1, "a": "é", "signature": "00"}
        b = {"a": "é", "b": 1}
        self.assertEqual(updater.canonical(a), updater.canonical(b))

    def test_verify_notice(self):
        notice = signed_notice(self.secret)
        self.assertTrue(updater.verify_notice(notice, self.public))
        tampered = dict(notice, sha256="b" * 64)
        self.assertFalse(updater.verify_notice(tampered, self.public))
        tampered = dict(notice, grace_days=3)          # an attacker shortening the deadline
        self.assertFalse(updater.verify_notice(tampered, self.public))
        unsigned = {k: v for k, v in notice.items() if k != "signature"}
        self.assertFalse(updater.verify_notice(unsigned, self.public))
        self.assertFalse(updater.verify_notice(dict(notice, signature="zz"), self.public))

    def test_fetch_accepts_valid_signature(self):
        notice = signed_notice(self.secret)
        result = updater.fetch("https://holdpaste.nettfreedaily.xyz/x.json", _open=opener(notice), public_key=self.public)
        self.assertEqual(result.kind, "notice")
        self.assertEqual(result.data["sha256"], "a" * 64)

    def test_fetch_rejects_unsigned_and_forged(self):
        url = "https://holdpaste.nettfreedaily.xyz/x.json"
        notice = signed_notice(self.secret)
        unsigned = {k: v for k, v in notice.items() if k != "signature"}
        self.assertEqual(updater.fetch(url, _open=opener(unsigned), public_key=self.public).kind, "error")
        forged = signed_notice(ed25519.new_secret())          # signed by someone else
        self.assertEqual(updater.fetch(url, _open=opener(forged), public_key=self.public).kind, "error")
        swapped = dict(notice, download="https://holdpaste.nettfreedaily.xyz/holdpaste/evil.exe")
        self.assertEqual(updater.fetch(url, _open=opener(swapped), public_key=self.public).kind, "error")

    def test_without_a_key_no_install_is_ever_offered(self):
        notice = signed_notice(self.secret)
        with mock.patch.object(config, "UPDATE_PUBLIC_KEY", ""):
            result = updater.fetch("https://holdpaste.nettfreedaily.xyz/x.json", _open=opener(notice))
        self.assertEqual(result.kind, "notice")
        self.assertNotIn("download", result.data)
        self.assertNotIn("sha256", result.data)
        parsed = updater.parse_notice(result.data)
        self.assertEqual((parsed.download, parsed.sha256), ("", ""))


class ToolsTests(unittest.TestCase):
    """Runs the real tools on a throw-away copy of the project (never touches the real config)."""

    def run_tool(self, project, *args):
        return subprocess.run([sys.executable, "-I", *args], cwd=project, capture_output=True, text=True)

    def copy_project(self, tmp):
        project = Path(tmp, "project")
        for name in ("holdpaste", "tools"):
            shutil.copytree(ROOT / name, project / name, ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copy(ROOT / "CHANGELOG.md", project / "CHANGELOG.md")
        cfg = project / "holdpaste" / "config.py"          # the copy starts without a key, like a fresh download
        cfg.write_text(re.sub(r'UPDATE_PUBLIC_KEY = "[0-9a-f]*"', 'UPDATE_PUBLIC_KEY = ""',
                              cfg.read_text(encoding="utf-8")), encoding="utf-8")
        return project

    def test_keys_then_signed_update_from_server_and_github(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.copy_project(tmp)
            config_text = (project / "holdpaste" / "config.py").read_text(encoding="utf-8")
            self.assertIn('UPDATE_PUBLIC_KEY = ""', config_text)           # the shipped config has no key yet
            first = self.run_tool(project, "tools/setup_keys.py")
            self.assertEqual(first.returncode, 0, first.stderr + first.stdout)
            key_file = project / "holdpaste-update-private.key"
            self.assertTrue(key_file.exists())
            public = ed25519.public_key(bytes.fromhex(key_file.read_text().strip())).hex()
            self.assertIn(f'UPDATE_PUBLIC_KEY = "{public}"', (project / "holdpaste" / "config.py").read_text(encoding="utf-8"))
            again = self.run_tool(project, "tools/setup_keys.py")           # safe to repeat, never makes a new key
            self.assertEqual(again.returncode, 0, again.stdout)
            self.assertEqual(ed25519.public_key(bytes.fromhex(key_file.read_text().strip())).hex(), public)

            exe = project / "HoldPaste.exe"
            exe.write_bytes(b"MZ-fake-exe")
            made = self.run_tool(project, "tools/publish_update.py", "--from", "server", "--exe", str(exe),
                                 "--version", "1.2.3", "--notes", "One\\nTwo")
            self.assertEqual(made.returncode, 0, made.stderr + made.stdout)
            data = json.loads((project / "site" / "holdpaste" / "update.json").read_text(encoding="utf-8"))
            self.assertTrue(updater.verify_notice(data, public))
            self.assertEqual(data["download"], "https://holdpaste.nettfreedaily.xyz/holdpaste/HoldPaste-1.2.3.exe")
            self.assertEqual(data["sha256"], hashlib.sha256(b"MZ-fake-exe").hexdigest())
            self.assertEqual((project / "site" / "holdpaste" / "HoldPaste-1.2.3.exe").read_bytes(), b"MZ-fake-exe")
            self.assertEqual(json.loads((project / "update" / "update.json").read_text(encoding="utf-8")), data)

            digest = "ab" * 32
            gh = self.run_tool(project, "tools/publish_update.py", "--version", "1.2.4", "--sha256", digest)
            self.assertEqual(gh.returncode, 0, gh.stderr + gh.stdout)
            data = json.loads((project / "update" / "update.json").read_text(encoding="utf-8"))
            self.assertTrue(updater.verify_notice(data, public))
            self.assertTrue(data["download"].startswith("https://github.com/ahoracapzy/HoldPaste/releases/download/v1.2.4/"))
            self.assertIs(data["required"], True)

    def test_server_mode_needs_the_exe(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.copy_project(tmp)
            self.run_tool(project, "tools/setup_keys.py")
            result = self.run_tool(project, "tools/publish_update.py", "--from", "server")
            self.assertNotEqual(result.returncode, 0)

    def test_set_server_rewrites_config(self):
        with tempfile.TemporaryDirectory() as tmp:
            project = self.copy_project(tmp)
            done = self.run_tool(project, "tools/set_server.py", "Updates.Example.org", "--path", "hp")
            self.assertEqual(done.returncode, 0, done.stderr + done.stdout)
            text = (project / "holdpaste" / "config.py").read_text(encoding="utf-8")
            self.assertIn('UPDATE_SERVER = "https://updates.example.org/"', text)
            self.assertIn('UPDATE_FOLDER = "hp"', text)
            probe = self.run_tool(project, "-c", "import sys; sys.path.insert(0, '.'); from holdpaste import config as c; print(c.UPDATE_URLS[0]); "
                                  "print(c.link_allowed('https://updates.example.org/hp/x.exe')); "
                                  "print(c.link_allowed('https://holdpaste.nettfreedaily.xyz/x.exe'))")
            self.assertEqual(probe.stdout.split(), ["https://updates.example.org/hp/update.json", "True", "False"])
            bad = self.run_tool(project, "tools/set_server.py", "not a domain")
            self.assertNotEqual(bad.returncode, 0)


if __name__ == "__main__":
    unittest.main()

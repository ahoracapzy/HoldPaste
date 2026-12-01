import hashlib
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from holdpaste import config, selfupdate, updater  # noqa: E402
from holdpaste.store import Store  # noqa: E402

PUBLISHED = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)
GOOD_URL = "https://holdpaste.nettfreedaily.xyz/holdpaste/HoldPaste-1.1.0.exe"


def raw(**extra):
    data = {"version": "1.1.0", "published": "2026-11-10T12:00:00Z", "title": "New", "notes": "Fixes",
            "url": "https://github.com/ahoracapzy/HoldPaste/releases/latest"}
    data.update(extra)
    return data


class Clock:
    def __init__(self, now):
        self.now = now

    def __call__(self):
        return self.now


def manager(folder, clock, installed="1.0.0"):
    store = Store(Path(folder) / "data.json")
    return store, updater.UpdateManager(store, installed, lambda: "en", clock)


class ParseTests(unittest.TestCase):
    def test_download_needs_allowed_url_and_checksum(self):
        digest = "a" * 64
        n = updater.parse_notice(raw(download=GOOD_URL, sha256=digest))
        self.assertEqual((n.download, n.sha256), (GOOD_URL, digest))
        self.assertEqual(updater.parse_notice(raw(download=GOOD_URL)).download, "")
        self.assertEqual(updater.parse_notice(raw(download=GOOD_URL, sha256="xyz")).download, "")
        self.assertEqual(updater.parse_notice(raw(download="https://evil.example/a.exe", sha256=digest)).download, "")
        self.assertEqual(updater.parse_notice(raw(download="http://holdpaste.nettfreedaily.xyz/a.exe", sha256=digest)).download, "")

    def test_defaults_and_limits(self):
        n = updater.parse_notice(raw())
        self.assertEqual((n.grace_days, n.notice_days), (10, 10))
        self.assertEqual(updater.parse_notice(raw(grace_days=1)).grace_days, config.MIN_GRACE_DAYS)
        self.assertEqual(updater.parse_notice(raw(grace_days=999)).grace_days, config.MAX_GRACE_DAYS)

    def test_bad_data(self):
        self.assertIsNone(updater.parse_notice(None))
        self.assertIsNone(updater.parse_notice({"version": "1.1.0"}))
        self.assertIsNone(updater.parse_notice({"published": "2026-01-01T00:00:00Z"}))

    def test_language_pick(self):
        n = updater.parse_notice(raw(title={"en": "Hello", "es": "Hola"}), "es")
        self.assertEqual(n.title, "Hola")

    def test_version_compare(self):
        self.assertLess(updater.parse_version("1.9.0"), updater.parse_version("1.10.0"))


class DeadlineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.clock = Clock(PUBLISHED)
        self.store, self.mgr = manager(self.tmp.name, self.clock)
        self.mgr.apply(updater.FetchResult("notice", raw(grace_days=10, notice_days=10, required=True)))

    def test_not_locked_at_first(self):
        self.assertIsNotNone(self.mgr.notice())
        self.assertFalse(self.mgr.locked())

    def test_popup_every_other_day_for_ten_days(self):
        shown = []
        for day in range(0, 14):
            self.clock.now = PUBLISHED + timedelta(days=day, hours=1)
            if self.mgr.popup_due():
                shown.append(day)
                self.mgr.mark_popup()
        self.assertEqual(shown, [0, 2, 4, 6, 8])

    def test_no_second_popup_the_same_day(self):
        self.assertTrue(self.mgr.popup_due())
        self.mgr.mark_popup()
        self.assertFalse(self.mgr.popup_due())

    def test_locks_after_grace_days(self):
        self.clock.now = PUBLISHED + timedelta(days=9, hours=20)
        self.assertFalse(self.mgr.locked())
        self.clock.now = PUBLISHED + timedelta(days=10, hours=1)
        self.assertTrue(self.mgr.locked())
        self.assertFalse(self.mgr.popup_due())

    def test_new_install_is_not_locked(self):
        self.clock.now = PUBLISHED + timedelta(days=40)
        _store, updated = manager(self.tmp.name, self.clock, installed="1.1.0")
        self.assertFalse(updated.locked())

    def test_clock_cannot_go_back(self):
        self.clock.now = PUBLISHED + timedelta(days=10, hours=1)
        self.assertTrue(self.mgr.locked())
        self.mgr.now()
        self.clock.now = PUBLISHED
        self.assertTrue(self.mgr.locked())

    def test_server_404_cancels(self):
        self.mgr.apply(updater.FetchResult("none"))
        self.assertIsNone(self.mgr.notice())

    def test_server_error_keeps_notice(self):
        self.mgr.apply(updater.FetchResult("error"))
        self.assertIsNotNone(self.mgr.notice())

    def test_countdown_starts_when_the_user_first_sees_the_notice(self):
        fresh = tempfile.TemporaryDirectory()
        self.addCleanup(fresh.cleanup)
        clock = Clock(PUBLISHED + timedelta(days=30))      # opened the app a month after publishing
        _store, mgr = manager(fresh.name, clock)
        mgr.apply(updater.FetchResult("notice", raw(grace_days=10, required=True)))
        clock.now = PUBLISHED + timedelta(days=39)
        self.assertFalse(mgr.locked())
        clock.now = PUBLISHED + timedelta(days=41)
        self.assertTrue(mgr.locked())

    def test_first_seen_is_saved_even_if_missing(self):
        self.mgr.store.update.pop("first_seen", None)
        self.mgr.deadline()
        self.assertTrue(self.mgr.store.update.get("first_seen"))


class FakeResponse(io.BytesIO):
    def __init__(self, body, length=None):
        super().__init__(body)
        self.headers = {"Content-Length": str(len(body) if length is None else length)}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FetchTests(unittest.TestCase):
    def setUp(self):
        # these tests are about downloading and parsing; signing has its own tests (test_signing.py)
        patcher = mock.patch.object(config, "UPDATE_PUBLIC_KEY", "")
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_ok(self):
        body = json.dumps(raw()).encode()
        result = updater.fetch(_open=lambda *a, **k: FakeResponse(body))
        self.assertEqual(result.kind, "notice")

    def test_garbage_and_huge(self):
        self.assertEqual(updater.fetch(_open=lambda *a, **k: FakeResponse(b"nope")).kind, "error")
        big = b"{" + b" " * (config.MAX_NOTICE_BYTES + 5) + b"}"
        self.assertEqual(updater.fetch(_open=lambda *a, **k: FakeResponse(big)).kind, "error")

    def test_offline(self):
        def fail(*a, **k):
            raise OSError("offline")
        self.assertEqual(updater.fetch(_open=fail).kind, "error")


class DownloadTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.body = os.urandom(300_000)
        self.digest = hashlib.sha256(self.body).hexdigest()

    def test_good_file_is_kept(self):
        dest = self.dir / "a.new"
        selfupdate.download(GOOD_URL, self.digest, dest, _open=lambda *a, **k: FakeResponse(self.body))
        self.assertEqual(dest.read_bytes(), self.body)

    def test_wrong_checksum_is_deleted(self):
        dest = self.dir / "a.new"
        with self.assertRaises(selfupdate.UpdateError):
            selfupdate.download(GOOD_URL, "0" * 64, dest, _open=lambda *a, **k: FakeResponse(self.body))
        self.assertFalse(dest.exists())

    def test_foreign_address_is_refused_before_connecting(self):
        def boom(*a, **k):
            raise AssertionError("must not connect")
        with self.assertRaises(selfupdate.UpdateError):
            selfupdate.download("https://evil.example/x.exe", self.digest, self.dir / "a.new", _open=boom)

    def test_too_big_is_refused(self):
        dest = self.dir / "a.new"
        with self.assertRaises(selfupdate.UpdateError):
            selfupdate.download(GOOD_URL, self.digest, dest,
                                _open=lambda *a, **k: FakeResponse(b"x", length=config.MAX_DOWNLOAD_BYTES + 1))
        self.assertFalse(dest.exists())

    def test_network_error_is_readable(self):
        def fail(*a, **k):
            raise OSError("reset")
        with self.assertRaises(selfupdate.UpdateError):
            selfupdate.download(GOOD_URL, self.digest, self.dir / "a.new", _open=fail)

    def test_swap_files(self):
        current, new = self.dir / "HoldPaste.exe", self.dir / "HoldPaste.exe.new"
        current.write_bytes(b"old")
        new.write_bytes(b"new")
        old = selfupdate.swap_files(current, new)
        self.assertEqual(current.read_bytes(), b"new")
        self.assertEqual(old.read_bytes(), b"old")
        self.assertFalse(new.exists())

    def test_swap_rolls_back_when_new_file_is_missing(self):
        current = self.dir / "HoldPaste.exe"
        current.write_bytes(b"old")
        with self.assertRaises(selfupdate.UpdateError):
            selfupdate.swap_files(current, self.dir / "missing.new")
        self.assertEqual(current.read_bytes(), b"old")

    def test_cannot_install_from_source(self):
        n = updater.parse_notice(raw(download=GOOD_URL, sha256="a" * 64))
        self.assertFalse(selfupdate.can_install(n))


if __name__ == "__main__":
    unittest.main()

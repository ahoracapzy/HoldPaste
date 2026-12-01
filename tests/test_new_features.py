import importlib.util
import io
import os
import sys
import tempfile
import unittest
from unittest import mock
import urllib.error
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

from holdpaste import config, ed25519, history, selfupdate, smartvars, updater, winapi  # noqa: E402
from holdpaste.store import Store, parse_csv_rows, parse_text_blocks  # noqa: E402

NOW = datetime(2026, 11, 24, 15, 30, 5)      # a Tuesday


def load_tool(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, "tools", name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TempStore(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)
        self.store = Store(self.dir / "data.json")


class SmartFieldTests(TempStore):
    def render(self, text, **kw):
        return self.store.render(text, now=NOW, **kw)[0]

    def test_builtin_dates(self):
        self.assertEqual(self.render("{{date}}"), "2026-11-24")
        self.assertEqual(self.render("{{date+7}}"), "2026-12-01")
        self.assertEqual(self.render("{{date-24}}"), "2026-10-31")
        self.assertEqual(self.render("{{time}}"), "15:30")
        self.assertEqual(self.render("{{weekday}}"), "Tuesday")

    def test_uuid_is_unique(self):
        a, b = self.render("{{uuid}}"), self.render("{{uuid}}")
        self.assertEqual(len(a), 36)
        self.assertNotEqual(a, b)

    def test_unknown_tokens_are_left_alone(self):
        self.assertEqual(self.render("{{7*7}} {{nothing}}"), "{{7*7}} {{nothing}}")

    def test_clipboard_only_when_allowed(self):
        self.assertEqual(self.render("{{clipboard}}"), "{{clipboard}}")
        self.assertEqual(self.render("x {{clipboard}}", clipboard=lambda: "secret"), "x secret")

    def test_user_variable_wins_over_builtin(self):
        self.store.set_variables({"date": "my-date"})
        self.assertEqual(self.render("{{date}}"), "my-date")

    def test_ask_fields(self):
        text = "Hi {{ask:Name}}, see you {{ask:Day|Friday}} {{ask:Name}}"
        asks = self.store.find_asks(text)
        self.assertEqual([a.label for a in asks], ["Name", "Day"])
        self.assertEqual(asks[1].default, "Friday")
        self.assertEqual(self.render(text, answers={"Name": "Sam", "Day": "Monday"}),
                         "Hi Sam, see you Monday Sam")
        self.assertIn("{{ask:Name}}", self.render(text))     # no answers: left as is

    def test_parse_ask(self):
        self.assertIsNone(smartvars.parse_ask("date"))
        self.assertEqual(smartvars.parse_ask("ask:Who").label, "Who")


class HistoryTests(unittest.TestCase):
    def test_limit_dedupe_and_order(self):
        h = history.ClipboardHistory(limit=3, max_chars=20)
        for t in ("a", "b", "c", "a"):
            h.add(t)
        self.assertEqual(h.items(), ["a", "c", "b"])
        h.add("d")
        self.assertEqual(h.items(), ["d", "a", "c"])
        self.assertEqual(h.items(2), ["d", "a"])

    def test_skips_empty_and_too_long(self):
        h = history.ClipboardHistory(limit=3, max_chars=5)
        self.assertFalse(h.add(""))
        self.assertFalse(h.add("123456"))
        self.assertTrue(h.add("12345"))
        self.assertEqual(len(h), 1)

    def test_remove_and_clear(self):
        h = history.ClipboardHistory()
        h.add("x")
        h.add("y")
        h.remove("x")
        self.assertEqual(h.items(), ["y"])
        h.clear()
        self.assertEqual(len(h), 0)


class WatcherTests(unittest.TestCase):
    def setUp(self):
        self.seq, self.text, self.t, self.private = 5, "start", 0.0, False
        self.reads = []
        self.h = history.ClipboardHistory()

        def read():
            self.reads.append(self.text)
            return self.text

        self.w = history.ClipboardWatcher(self.h, lambda: self.seq, read, lambda: self.private,
                                          settle=0.15, clock=lambda: self.t)

    def step(self, dt=0.2):
        self.t += dt
        self.w.tick()

    def copy(self, text):
        self.seq += 1
        self.text = text

    def test_initial_clipboard_not_recorded(self):
        self.step()
        self.step()
        self.assertEqual(self.h.items(), [])

    def test_change_is_recorded_after_settle(self):
        self.copy("hello")
        self.step()                       # first sight of the change
        self.assertEqual(self.h.items(), [])
        self.step(0.05)                   # still settling
        self.assertEqual(self.h.items(), [])
        self.step(0.2)
        self.assertEqual(self.h.items(), ["hello"])
        self.step()
        self.assertEqual(self.reads, ["hello"])      # read once only

    def test_rapid_changes_record_the_last(self):
        self.copy("one")
        self.step(0.05)
        self.copy("two")
        self.step(0.05)
        self.step(0.2)
        self.assertEqual(self.h.items(), ["two"])

    def test_own_copy_is_ignored(self):
        self.copy("from holdpaste")
        self.w.ignore_current()
        self.step()
        self.step()
        self.assertEqual(self.h.items(), [])

    def test_private_mode_records_nothing(self):
        self.private = True
        self.copy("password")
        self.step()
        self.step()
        self.assertEqual(self.h.items(), [])

    def test_busy_clipboard_retries(self):
        state = {"busy": True}
        w = history.ClipboardWatcher(self.h, lambda: self.seq,
                                     lambda: None if state["busy"] else "late", lambda: False,
                                     settle=0.15, clock=lambda: self.t)
        self.seq += 1
        for _ in range(3):
            self.t += 0.2
            w.tick()
        self.assertEqual(self.h.items(), [])
        state["busy"] = False
        self.t += 0.2
        w.tick()
        self.t += 0.2
        w.tick()
        self.assertEqual(self.h.items(), ["late"])


class StatsAndBackupTests(TempStore):
    def test_record_copy_and_minutes(self):
        sid = self.store.add_snippet("", text="abc")
        self.store.record_copy(sid, 400)
        self.store.record_copy(sid, 400)
        self.assertEqual(self.store.copies, 2)
        self.assertEqual(self.store.minutes_saved(), 800 // config.TYPING_CHARS_PER_MIN)
        self.assertEqual(self.store.get_snippet(sid)["uses"], 2)
        again = Store(self.dir / "data.json")
        self.assertEqual(again.copies, 2)

    def test_stats_survive_damaged_values(self):
        self.store.data["stats"] = {"copies": "x"}
        self.store.save()
        self.assertGreaterEqual(Store(self.dir / "data.json").copies, 0)

    def test_daily_backup_once_per_day_and_pruned(self):
        self.store.save()
        first = self.store.backup_daily(today=date(2026, 11, 1))
        self.assertTrue(first and first.exists())
        self.assertIsNone(self.store.backup_daily(today=date(2026, 11, 1)))
        for day in range(2, 12):
            self.store.backup_daily(keep=3, today=date(2026, 11, day))
        names = sorted(p.name for p in self.store.backup_dir().glob("data-*.json"))
        self.assertEqual(names, ["data-2026-11-09.json", "data-2026-11-10.json", "data-2026-11-11.json"])


class ImportTests(TempStore):
    def test_text_blocks(self):
        self.assertEqual(parse_text_blocks("a\nb\n"), ["a", "b"])
        self.assertEqual(parse_text_blocks("line1\nline2\n---\nsecond"), ["line1\nline2", "second"])
        self.assertEqual(parse_text_blocks("\n\n"), [])

    def test_csv_rows(self):
        rows = parse_csv_rows("text,group,title\nHello,Work,Greeting\nBye,,\n")
        self.assertEqual(rows[0], ("Work", "Greeting", "Hello"))
        self.assertEqual(rows[1][2], "Bye")

    def test_import_txt_csv(self):
        before = len(self.store.snippets_all)
        txt = self.dir / "a.txt"
        txt.write_text("one\ntwo\n", encoding="utf-8")
        self.assertEqual(self.store.import_any(txt), 2)
        csv_file = self.dir / "b.csv"
        csv_file.write_text("snippet,group\nHi there,Work\n", encoding="utf-8-sig")
        self.assertEqual(self.store.import_any(csv_file), 1)
        self.assertEqual(len(self.store.snippets_all), before + 3)

    def test_import_legacy_encoding(self):
        path = self.dir / "old.txt"
        path.write_bytes("café مرحبا".encode("cp1256"))
        self.assertEqual(self.store.import_any(path), 1)

    def test_import_json_roundtrip(self):
        self.store.add_snippet("", text="keep me")
        export = self.dir / "export.json"
        self.store.export_to(export)
        other = Store(self.dir / "other" / "data.json")
        self.assertGreaterEqual(other.import_any(export), 1)
        self.assertTrue(any(s["text"] == "keep me" for s in other.snippets_all))


class RestartTests(unittest.TestCase):
    def test_command_keeps_non_latin_paths(self):
        exe = Path("C:/Users/\u041c\u0430\u0448\u0430/AppData/Local/Programs/HoldPaste/HoldPaste.exe")
        command = selfupdate.restart_command(exe)
        self.assertIn(str(exe), command)
        self.assertTrue(command.startswith('cmd /d /s /c "'))
        self.assertTrue(command.endswith('""'))


class AppListTests(unittest.TestCase):
    def test_parse_app_list(self):
        self.assertEqual(winapi.parse_app_list("game.exe, MSTSC;notepad\n"), {"game.exe", "mstsc.exe", "notepad.exe"})
        self.assertEqual(winapi.parse_app_list(""), set())


class FakeResponse(io.BytesIO):
    def __init__(self, body, date_header=None):
        super().__init__(body)
        self.headers = {"Date": date_header} if date_header else {}

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def notice(version, **extra):
    data = {"version": version, "published": "2026-11-10T12:00:00Z", "title": "T", "notes": "N"}
    data.update(extra)
    return data


class RequiredFlagTests(unittest.TestCase):
    def test_every_notice_has_a_deadline_unless_json_false(self):
        self.assertTrue(updater.parse_notice(notice("1.1.0")).required)
        self.assertTrue(updater.parse_notice(notice("1.1.0", required="false")).required)
        self.assertTrue(updater.parse_notice(notice("1.1.0", required=True)).required)
        self.assertFalse(updater.parse_notice(notice("1.1.0", required=False)).required)

    def test_optional_notice_never_locks_the_app(self):
        with tempfile.TemporaryDirectory() as folder:
            clock = [datetime(2026, 11, 10, 12, tzinfo=timezone.utc)]
            store = Store(Path(folder) / "data.json")
            mgr = updater.UpdateManager(store, "1.0.0", lambda: "en", lambda: clock[0])
            mgr.apply(updater.FetchResult("notice", notice("1.1.0", grace_days=3, required=False)))
            clock[0] = datetime(2027, 6, 1, 12, tzinfo=timezone.utc)      # months later
            self.assertIsNone(mgr.deadline())
            self.assertFalse(mgr.locked())

    def test_required_notice_locks_after_grace(self):
        with tempfile.TemporaryDirectory() as folder:
            clock = [datetime(2026, 11, 10, 12, tzinfo=timezone.utc)]
            store = Store(Path(folder) / "data.json")
            mgr = updater.UpdateManager(store, "1.0.0", lambda: "en", lambda: clock[0])
            mgr.apply(updater.FetchResult("notice", notice("1.1.0", required=True, grace_days=7)))
            self.assertFalse(mgr.locked())
            clock[0] = datetime(2026, 11, 20, 12, tzinfo=timezone.utc)
            self.assertTrue(mgr.locked())


class FetchAnyTests(unittest.TestCase):
    URLS = ("https://a.example/update.json", "https://b.example/update.json")

    def setUp(self):
        patcher = mock.patch.object(config, "UPDATE_PUBLIC_KEY", "")      # these notices are unsigned
        patcher.start()
        self.addCleanup(patcher.stop)

    def opener(self, table):
        def _open(request, timeout=0):
            value = table[request.full_url]
            if isinstance(value, Exception):
                raise value
            return FakeResponse(value)
        return _open

    @staticmethod
    def body(version):
        import json
        return json.dumps(notice(version)).encode()

    def test_newest_notice_wins(self):
        table = {self.URLS[0]: self.body("1.1.0"), self.URLS[1]: self.body("1.2.0")}
        result = updater.fetch_any(self.URLS, _open=self.opener(table))
        self.assertEqual((result.kind, result.data["version"]), ("notice", "1.2.0"))

    def test_one_address_down_is_fine(self):
        table = {self.URLS[0]: OSError("down"), self.URLS[1]: self.body("1.1.0")}
        self.assertEqual(updater.fetch_any(self.URLS, _open=self.opener(table)).kind, "notice")

    def test_404_means_none_and_all_down_means_error(self):
        gone = urllib.error.HTTPError("u", 404, "nf", {}, None)
        table = {self.URLS[0]: gone, self.URLS[1]: OSError("down")}
        self.assertEqual(updater.fetch_any(self.URLS, _open=self.opener(table)).kind, "none")
        table = {self.URLS[0]: OSError("down"), self.URLS[1]: OSError("down")}
        self.assertEqual(updater.fetch_any(self.URLS, _open=self.opener(table)).kind, "error")

    def test_unsigned_notice_is_rejected_when_key_is_set(self):
        key = ed25519.public_key(b"\x01" * 32).hex()
        table = {self.URLS[0]: self.body("9.9.9"), self.URLS[1]: self.body("9.9.9")}
        result = updater.fetch_any(self.URLS, _open=self.opener(table), public_key=key)
        self.assertNotEqual(result.kind, "notice")


class PublishToolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tool = load_tool("publish_update")

    def test_signed_notice_verifies(self):
        secret = b"\x07" * 32
        public = ed25519.public_key(secret).hex()
        old = config.UPDATE_PUBLIC_KEY
        config.UPDATE_PUBLIC_KEY = public
        self.addCleanup(setattr, config, "UPDATE_PUBLIC_KEY", old)
        data = self.tool.build_notice("1.1.0", "a" * 64, secret, notes="line1\\nline2")
        self.assertTrue(updater.verify_notice(data, public))
        self.assertEqual(data["notes"], "line1\nline2")
        self.assertIs(data["required"], True)
        data["sha256"] = "b" * 64                      # tampering breaks the signature
        self.assertFalse(updater.verify_notice(data, public))

    def test_optional_notice_is_explicit(self):
        patcher = mock.patch.object(config, "UPDATE_PUBLIC_KEY", "")
        patcher.start()
        self.addCleanup(patcher.stop)
        data = self.tool.build_notice("1.1.0", "a" * 64, None, required=False)
        self.assertIs(data["required"], False)

    def test_required_adds_grace(self):
        old = config.UPDATE_PUBLIC_KEY
        config.UPDATE_PUBLIC_KEY = ""
        self.addCleanup(setattr, config, "UPDATE_PUBLIC_KEY", old)
        data = self.tool.build_notice("1.1.0", "a" * 64, None, required=True, grace_days=5)
        self.assertTrue(data["required"])
        self.assertEqual(data["grace_days"], 5)

    def test_bad_inputs(self):
        with self.assertRaises(ValueError):
            self.tool.build_notice("1.1.0", "xyz", None)

    def test_wrong_key_is_refused(self):
        old = config.UPDATE_PUBLIC_KEY
        config.UPDATE_PUBLIC_KEY = ed25519.public_key(b"\x01" * 32).hex()
        self.addCleanup(setattr, config, "UPDATE_PUBLIC_KEY", old)
        with self.assertRaises(ValueError):
            self.tool.build_notice("1.1.0", "a" * 64, b"\x02" * 32)


class AnnotateTests(unittest.TestCase):
    def setUp(self):
        try:
            import PIL  # noqa: F401
        except ImportError:
            self.skipTest("Pillow is not installed")
        sys.path.insert(0, os.path.join(ROOT, "tools"))
        self.addCleanup(sys.path.remove, os.path.join(ROOT, "tools"))

    def test_marks_are_drawn_and_size_grows(self):
        from PIL import Image
        import annotate
        shot = Image.new("RGB", (400, 300), (20, 20, 20))
        out = annotate.annotate(shot, [(1, (10, 10, 100, 20)), (2, (300, 10, 80, 20)), (3, (300, 14, 80, 20))])
        self.assertGreater(out.width, 400)
        self.assertGreater(out.height, 300)
        self.assertNotEqual(out.getpixel((out.width - 40, 40)), annotate.CANVAS)       # a badge is in the margin

    def test_spread_keeps_badges_apart_and_inside(self):
        import annotate
        ys = annotate._spread([100, 101, 102, 103], 40, 20, 200)
        self.assertEqual(sorted(ys), ys)
        self.assertTrue(all(b - a >= 40 for a, b in zip(ys, ys[1:])))
        low = annotate._spread([190, 195, 199], 40, 20, 200)
        self.assertLessEqual(low[-1], 200)
        self.assertTrue(all(b - a >= 40 for a, b in zip(low, low[1:])))

    def test_every_readme_picture_has_a_marker_in_the_tool(self):
        text = (Path(ROOT) / "tools" / "make_screenshots.py").read_text(encoding="utf-8")
        readme = (Path(ROOT) / "README.md").read_text(encoding="utf-8")
        import re
        for name in set(re.findall(r"docs/images/([\w-]+)\.png", readme)):
            self.assertIn(name, text, f"{name} is in the README but the tool never makes it")


class DocsTests(unittest.TestCase):
    def test_local_links_in_markdown_exist(self):
        import re
        root = Path(ROOT).resolve()
        broken = []
        for path in list(root.glob("*.md")) + list((root / "docs").glob("*.md")) + list((root / "server").glob("*.md")):
            for target in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
                if target.startswith(("http", "#", "mailto:", "../../")) or target.startswith("docs/images/"):
                    continue
                local = (path.parent / target.split("#")[0]).resolve()
                if not local.exists():
                    broken.append(f"{path.name} -> {target}")
        self.assertEqual(broken, [])

    def test_language_links_at_top_of_readme_match_headings(self):
        text = (Path(ROOT) / "README.md").read_text(encoding="utf-8")
        for name in ("Español", "Français", "Deutsch", "Português", "Русский", "中文", "日本語", "한국어", "العربية", "Türkçe"):
            self.assertIn(f"[{name}](#{name.lower()})", text)
            self.assertIn(f"\n## {name}\n", text)

    def test_readme_starts_with_english(self):
        text = (Path(ROOT) / "README.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# HoldPaste: free snippet manager"))
        self.assertLess(text.index("## Privacy and trust"), text.index("\n## Español\n"))


class NoPersianTests(unittest.TestCase):
    """Nothing in the project may contain Persian-only letters (the app has no Persian)."""
    PERSIAN_ONLY = set("پچژگکی")     # pe, che, zhe, gaf, keheh, farsi yeh

    def test_sources_and_docs(self):
        root = Path(ROOT).resolve()
        bad = []
        for path in root.rglob("*"):
            if path.suffix not in {".py", ".md", ".json", ".txt", ".yml", ".iss", ".sh"} or "__pycache__" in path.parts:
                continue
            if path.name == "test_new_features.py":
                continue
            text = path.read_text(encoding="utf-8", errors="ignore")
            if self.PERSIAN_ONLY & set(text):
                bad.append(str(path.relative_to(root)))
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()


class NoOldNameTests(unittest.TestCase):
    def test_old_name_is_gone_from_every_text_file(self):
        root = Path(__file__).resolve().parent.parent
        needle = "zi" + "mo"
        for path in root.rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts or path.suffix in {".png", ".pyc", ".zip", ".ico"}:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            self.assertNotIn(needle, text.lower(), str(path.relative_to(root)))

"""Built-in variables, portable mode and the clipboard-related helpers."""
import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from holdpaste import diagnostics, store as store_module  # noqa: E402
from holdpaste.store import Store  # noqa: E402

MOMENT = datetime(2026, 11, 21, 3, 5)


class BuiltinVariableTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(Path(self.tmp.name) / "data.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_date_and_time(self):
        text, missing = self.store.render("On {{date}} at {{time}} ({{datetime}})", now=MOMENT)
        self.assertEqual(text, "On 2026-11-21 at 03:05 (2026-11-21 03:05)")
        self.assertEqual(missing, [])

    def test_names_are_not_case_sensitive(self):
        self.assertEqual(self.store.render("{{Date}}", now=MOMENT)[0], "2026-11-21")

    def test_your_own_variable_wins(self):
        self.store.set_variables({"date": "my-date"})
        self.assertEqual(self.store.render("{{date}}", now=MOMENT)[0], "my-date")

    def test_clipboard_only_when_asked_for(self):
        self.assertEqual(self.store.render("x {{clipboard}}")[0], "x {{clipboard}}")     # a preview never reads it
        self.assertEqual(self.store.render("x {{clipboard}}", clipboard=lambda: "COPIED")[0], "x COPIED")
        self.assertEqual(self.store.render("x {{clipboard}}", clipboard=lambda: "")[0], "x ")

    def test_old_behaviour_is_unchanged(self):
        self.store.set_variables({"target": "example.com", "empty": ""})
        text, missing = self.store.render("{{target}} {{empty}} {{unknown}}")
        self.assertEqual(text, "example.com {{empty}} {{unknown}}")
        self.assertEqual(missing, ["empty"])

    def test_number_keys_default_off(self):
        self.assertFalse(self.store.get("number_keys"))


class PortableModeTests(unittest.TestCase):
    def test_marker_switches_the_data_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(store_module, "app_dir", return_value=Path(tmp)):
                self.assertFalse(store_module.portable())
                self.assertNotEqual(store_module.data_dir(), Path(tmp) / "HoldPasteData")
                (Path(tmp) / store_module.PORTABLE_MARKER).write_text("")
                self.assertTrue(store_module.portable())
                self.assertEqual(store_module.data_dir(), Path(tmp) / "HoldPasteData")


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        patcher = mock.patch.object(store_module, "data_dir", return_value=Path(self.tmp.name))
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.tmp.cleanup)

    def test_crash_is_logged_without_texts(self):
        try:
            raise ValueError("boom")
        except ValueError:
            diagnostics.write_crash(*sys.exc_info(), where="test")
        text = (Path(self.tmp.name) / "error.log").read_text(encoding="utf-8")
        self.assertIn("ValueError: boom", text)
        self.assertIn("HoldPaste", text)

    def test_log_is_rotated(self):
        log = Path(self.tmp.name) / "error.log"
        log.write_text("x" * (diagnostics.MAX_LOG_BYTES + 10), encoding="utf-8")
        try:
            raise RuntimeError("again")
        except RuntimeError:
            diagnostics.write_crash(*sys.exc_info())
        self.assertTrue((Path(self.tmp.name) / "error.old").exists())
        self.assertLess(log.stat().st_size, 5000)

    def test_report_has_no_saved_texts(self):
        store = Store(Path(self.tmp.name) / "data.json")
        store.add_snippet(text="MY-PRIVATE-TEXT")
        store.set_variables({"target": "SECRET-TARGET"})
        text = diagnostics.report(store, "Left Ctrl + Left Alt")
        self.assertNotIn("MY-PRIVATE-TEXT", text)
        self.assertNotIn("SECRET-TARGET", text)
        self.assertIn("Left Ctrl + Left Alt", text)
        self.assertIn("Texts: 4", text)

    def test_never_raises_when_the_folder_is_unwritable(self):
        with mock.patch.object(diagnostics, "log_path", return_value=Path("/proc/nope/error.log")):
            diagnostics.write_crash(ValueError, ValueError("x"), None)       # must simply return


if __name__ == "__main__":
    unittest.main()


class DataFolderOverrideTests(unittest.TestCase):
    def test_env_override_wins_over_everything(self):
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.dict(os.environ, {"HOLDPASTE_DATA_DIR": tmp}):
                self.assertEqual(store_module.data_dir(), Path(tmp))

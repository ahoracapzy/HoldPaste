import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from holdpaste import packs, winapi  # noqa: E402
from holdpaste.lang import STRINGS  # noqa: E402
from holdpaste.store import Store  # noqa: E402


class HotkeyTests(unittest.TestCase):
    def test_valid(self):
        self.assertTrue(winapi.valid_hotkey([0xA2, 0xA4]))     # Left Ctrl + Left Alt
        self.assertTrue(winapi.valid_hotkey([0xA2]))           # a single modifier
        self.assertTrue(winapi.valid_hotkey([0x70]))           # F1
        self.assertTrue(winapi.valid_hotkey([0x41, 0x42]))     # two ordinary keys

    def test_invalid(self):
        self.assertFalse(winapi.valid_hotkey([]))
        self.assertFalse(winapi.valid_hotkey([0x08]))          # Backspace alone
        self.assertFalse(winapi.valid_hotkey([0x41]))          # a letter alone
        self.assertFalse(winapi.valid_hotkey([0x14]))          # Caps Lock
        self.assertFalse(winapi.valid_hotkey([0x1B, 0xA2]))    # Esc
        self.assertFalse(winapi.valid_hotkey([0xA2, 0xA4, 0xA0]))


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "data.json"

    def test_starter_snippets_and_persistence(self):
        store = Store(self.path)
        self.assertEqual(len(store.snippets_all), 3)
        sid = store.add_snippet("", text="hello")
        self.assertEqual(Store(self.path).get_snippet(sid)["text"], "hello")

    def test_groups(self):
        store = Store(self.path)
        gid = store.add_group("Work")
        sid = store.add_snippet(gid, text="x")
        self.assertEqual([s["id"] for s in store.snippets(gid)], [sid])
        store.delete_group(gid)
        self.assertEqual(store.get_snippet(sid)["group"], "")

    def test_variables(self):
        store = Store(self.path)
        store.set_variables({"target": "example.com", "me": "Sam"})
        text, missing = store.render("scan {{target}} by {{me}} {{unknown}}")
        self.assertEqual(text, "scan example.com by Sam {{unknown}}")
        self.assertEqual(missing, [])

    def test_export_import(self):
        store = Store(self.path)
        gid = store.add_group("Work")
        store.add_snippet(gid, text="exported text")
        out = Path(self.tmp.name) / "out.json"
        store.export_to(out)
        other = Store(Path(self.tmp.name) / "other.json")
        before = len(other.snippets_all)
        self.assertGreaterEqual(other.import_from(out), 1)
        self.assertGreater(len(other.snippets_all), before)

    def test_corrupt_file_falls_back(self):
        self.path.write_text("{ broken", encoding="utf-8")
        self.assertEqual(len(Store(self.path).snippets_all), 3)

    def test_move(self):
        store = Store(self.path)
        first, second = store.snippets_all[0]["id"], store.snippets_all[1]["id"]
        store.move_snippet(second, -1)
        self.assertEqual(store.snippets_all[0]["id"], second)
        self.assertEqual(store.snippets_all[1]["id"], first)


class ExtrasTests(unittest.TestCase):
    def test_use_counter(self):
        with tempfile.TemporaryDirectory() as folder:
            store = Store(Path(folder) / "data.json")
            sid = store.snippets_all[0]["id"]
            store.update_snippet(sid, uses=3)
            self.assertEqual(Store(Path(folder) / "data.json").get_snippet(sid)["uses"], 3)

    def test_packs_are_not_empty(self):
        self.assertGreaterEqual(len(packs.PACKS), 3)
        for name, texts in packs.PACKS.items():
            self.assertTrue(texts and all(t.strip() for t in texts), name)


class LanguageTests(unittest.TestCase):
    def test_every_language_has_every_key(self):
        english = set(STRINGS["en"])
        for code, strings in STRINGS.items():
            self.assertEqual(english - set(strings), set(), code)

    def test_turkish_is_last(self):
        self.assertEqual(list(STRINGS)[-1], "tr")


if __name__ == "__main__":
    unittest.main()

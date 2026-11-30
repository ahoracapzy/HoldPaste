#!/usr/bin/env python3
"""Open every window of HoldPaste once and report any error. Takes about 20 seconds.

    python tools/smoke_gui.py

Run it on Windows (needs Python with tkinter, which the normal python.org installer includes).
It uses a temporary data folder, so your real texts and settings are never touched. It does
replace what is on your clipboard a few times. Windows will flash by; that is normal.

It walks through: the main window, groups, search, packs, all settings tabs (and applies
them), every interface language, the hold-to-peek panel, the number keys, the hotkey state
machine, the update box, the locked window, the welcome window, {{date}} / {{clipboard}}
variables and "Save clipboard as a new text". It prints OK or FAIL for each step and a
summary at the end. Send the FAIL lines (if any) to the developer.
"""
import os
import sys
import tempfile
import time
import traceback
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

TMP = tempfile.mkdtemp(prefix="holdpaste-smoke-")
os.environ["APPDATA"] = TMP                 # Windows data folder
os.environ["XDG_CONFIG_HOME"] = TMP         # Linux data folder

try:
    import tkinter  # noqa: F401
except ImportError:
    print("tkinter is missing. On Windows install Python from python.org (it includes tkinter).")
    sys.exit(2)

from holdpaste import app as appmod, dialogs, i18n, mainwin, updater, winapi  # noqa: E402

results = []
callback_errors = []


def step(name):
    def wrap(fn):
        try:
            fn()
            results.append((name, None))
            print(f"  OK    {name}")
        except Exception:
            results.append((name, traceback.format_exc()))
            print(f"  FAIL  {name}")
            print("        " + traceback.format_exc().strip().replace("\n", "\n        "))
        return fn
    return wrap


def main() -> int:
    print(f"HoldPaste smoke test (temporary data in {TMP})")
    a = appmod.App()
    a.root.report_callback_exception = lambda *exc: callback_errors.append("".join(traceback.format_exception(*exc)))
    a.set_autostart = lambda enabled: None          # never touch the real Windows start-up entry
    ui = lambda: (a.root.update_idletasks(), a.root.update())  # noqa: E731
    store = a.store

    @step("main window opens")
    def _():
        a.show_main()
        ui()
        assert a.main is not None and a.main.win.winfo_exists()

    @step("texts: long, multi-line, sensitive, grouped")
    def _():
        gid = store.add_group("Work")
        store.add_snippet(gid, text="curl -i https://{{target}}/\n" * 6)
        store.add_snippet("", text="x" * 900)
        sid = store.add_snippet("", text="my secret")
        store.update_snippet(sid, sensitive=True)
        store.add_snippet("", text="Today is {{date}} {{time}} and the clipboard is [{{clipboard}}]")
        a.main.reload()
        ui()
        assert len(a.main.cards) >= 4

    @step("groups and search")
    def _():
        gid = store.groups[0]["id"]
        a.main.select_group(gid)
        ui()
        a.main.select_group("all")
        a.main.search_var.set("curl")
        a.main.reload()
        ui()
        assert a.main.cards, "search found nothing"
        a.main._clear_search()
        a.main.reload()
        ui()

    @step("ready-made packs")
    def _():
        from holdpaste import packs
        before = len(store.snippets_all)
        a.main.add_pack(next(iter(packs.PACKS)))
        ui()
        assert len(store.snippets_all) > before

    @step("settings: all six tabs, change and apply")
    def _():
        dialog = mainwin.SettingsDialog(a.main)
        for key in list(dialog.frames):
            dialog.select(key)
            ui()
        dialog._copy_diagnostics()
        assert "HoldPaste" in dialog.about_status.cget("text") or dialog.about_status.cget("text").startswith("✓")
        dialog.digits_var.set(True)
        dialog._apply()
        ui()
        assert store.get("number_keys") is True

    for code, _name in i18n.languages():
        @step(f"language {code}: main window and settings")
        def _(code=code):
            store.set("language", code)
            a.apply_language()
            ui()
            dialog = mainwin.SettingsDialog(a.main)
            for key in list(dialog.frames):
                dialog.select(key)
            ui()
            dialog.win.destroy()
            ui()
    store.set("language", "en")
    a.apply_language()
    ui()

    @step("hold-to-peek panel shows, numbers and copy")
    def _():
        store.set("number_keys", True)
        a.panel.show()
        ui()
        assert a.panel.visible and a.panel._cards
        a.panel.copy_nth(1)
        ui()
        a.panel.hide()
        store.set("number_keys", False)
        a.panel.show()
        ui()
        a.panel.hide()

    @step("hotkey state machine: hold opens the panel, release closes it")
    def _():
        real_down, real_pressed = winapi.key_down, winapi.pressed_keys
        try:
            winapi.key_down = lambda vk: True
            winapi.pressed_keys = lambda ignore=(): set()
            a._state = "idle"
            a._watch_keys()
            assert a._state == "arming"
            a._armed_at -= 5
            a._watch_keys()
            ui()
            assert a._state == "shown" and a.panel.visible
            store.set("number_keys", True)
            real_digits = winapi.digits_down
            winapi.digits_down = lambda: {2}
            a._watch_keys()                      # the "2" key copies the second text
            winapi.digits_down = real_digits
            store.set("number_keys", False)
            winapi.key_down = lambda vk: False
            a._watch_keys()
            ui()
            assert a._state == "idle" and not a.panel.visible
        finally:
            winapi.key_down, winapi.pressed_keys = real_down, real_pressed

    def set_clip(text, private=False):
        if winapi.IS_WIN:
            assert winapi.set_clipboard_text(text, private)
        else:
            a.root.clipboard_clear()
            a.root.clipboard_append(text)

    @step("{{date}} and {{clipboard}} are filled in when copying")
    def _():
        set_clip("FROM-CLIPBOARD")
        snippet = next(s for s in store.snippets_all if "{{clipboard}}" in s["text"])
        ok, _missing = a.copy_snippet(snippet)
        result = a._clipboard_text()
        assert ok and "{{" not in result, result
        assert "FROM-CLIPBOARD" in result and datetime.now().strftime("%Y-%m-%d") in result, result

    @step("tray: save clipboard as a new text")
    def _():
        set_clip("saved from the clipboard")
        count = len(store.snippets_all)
        a.save_clipboard()
        ui()
        assert len(store.snippets_all) == count + 1
        assert store.snippets_all[-1]["text"] == "saved from the clipboard"

    if winapi.IS_WIN:
        @step("tray: a private clipboard is not saved")
        def _():
            set_clip("password", private=True)
            count = len(store.snippets_all)
            a.tray.notify = lambda message: None
            a.save_clipboard()
            assert len(store.snippets_all) == count

    @step("number key copies the matching text")
    def _():
        store.set("number_keys", True)
        a.panel.show()
        ui()
        first, _card = a.panel._cards[0]
        expected, _m = store.render(first["text"], clipboard=a._clipboard_text)
        real = winapi.digits_down
        winapi.digits_down = lambda: {1}
        a._digits_down = set()
        try:
            a._watch_digits()
        finally:
            winapi.digits_down = real
        ui()
        assert a._clipboard_text() == expected, (a._clipboard_text(), expected)
        a.panel.hide()
        store.set("number_keys", False)

    @step("settings: recent copies, game-safe options, backup folder")
    def _():
        dialog = mainwin.SettingsDialog(a.main)
        dialog.history_var.set(True)
        dialog.fullscreen_var.set(True)
        dialog.ignore_var.set("game.exe, mstsc")
        dialog._apply()
        ui()
        assert store.get("history") is True and store.get("skip_fullscreen") is True
        assert store.get("ignore_apps") == "game.exe, mstsc"
        assert winapi.parse_app_list(store.get("ignore_apps")) == {"game.exe", "mstsc.exe"}
        a.main.refresh_extras()
        ui()
        assert store.backup_daily() is not None or store.backup_dir().exists()

    @step("recent copies: window, panel section, copy as it was")
    def _():
        a.history.clear()
        a.history.add("first recent text")
        a.history.add("second recent text")
        a.show_recent()
        ui()
        assert a.recent_window is not None and a.recent_window.exists()
        a.recent_window.refresh()
        ui()
        a.recent_window.close()
        ui()
        a.panel.show()
        ui()
        assert a.panel.visible
        a.panel.hide()
        ok, _missing = a.copy_snippet({"id": "", "text": "{{date}} stays as typed", "raw": True})
        assert ok and a._clipboard_text() == "{{date}} stays as typed", a._clipboard_text()
        a.clear_history()
        assert len(a.history) == 0

    @step("fill-in fields: question box, answers, cancel")
    def _():
        created = []
        real = appmod.AskDialog

        def spy(root, asks, callback):
            box = real(root, asks, callback)
            created.append(box)
            return box

        appmod.AskDialog = spy
        try:
            sid = store.add_snippet("", text="Hi {{ask:Name}}, see you {{ask:Day|Friday}}!")
            snippet = store.get_snippet(sid)
            outcome = []
            a.copy_snippet_async(snippet, lambda ok, missing: outcome.append(ok))
            ui()
            assert created and created[0].win.winfo_exists()
            created[0].vars["Name"].set("Sam")
            created[0]._ok()
            ui()
            assert outcome == [True], outcome
            assert a._clipboard_text() == "Hi Sam, see you Friday!", a._clipboard_text()
            created.clear()
            outcome.clear()
            a.copy_snippet_async(snippet, lambda ok, missing: outcome.append(ok))
            ui()
            created[0]._cancel()
            ui()
            assert outcome == [], "a cancelled question box must not copy"
        finally:
            appmod.AskDialog = real

    @step("import: text, csv and json files")
    def _():
        folder = Path(TMP)
        (folder / "a.txt").write_text("one\ntwo\n", encoding="utf-8")
        (folder / "b.csv").write_text("text,group\nHello,Work\n", encoding="utf-8")
        before = len(store.snippets_all)
        assert store.import_any(folder / "a.txt") == 2
        assert store.import_any(folder / "b.csv") == 1
        store.export_to(folder / "c.json")
        assert store.import_any(folder / "c.json") > 0
        assert len(store.snippets_all) > before + 3
        a.main.reload()
        ui()

    @step("copy counter and time-saved line")
    def _():
        before = store.copies
        sid = store.add_snippet("", text="counting")
        a.copy_snippet(store.get_snippet(sid))
        assert store.copies == before + 1
        a.main.refresh_extras()
        ui()

    @step("update: banner and update box")
    def _():
        raw = {"version": "9.9.9", "published": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "title": "HoldPaste 9.9.9", "notes": "- Faster\n- Fixes", "grace_days": 10,
               "url": "https://github.com/ahoracapzy/HoldPaste/releases/latest"}
        a.updates.apply(updater.FetchResult("notice", raw))
        a.main.update_banner()
        ui()
        notice = a.updates.notice()
        assert notice is not None
        box = dialogs.UpdateDialog(a.main.win, a, notice, a.deadline_text())
        ui()
        box.win.destroy()

    @step("update: locked window after the deadline")
    def _():
        store.update["first_seen"] = (datetime.now(timezone.utc) - timedelta(days=30)).isoformat()
        assert a.updates.locked()
        a._refresh_lock()
        ui()
        assert a.locked_window is not None and a.locked_window.win.winfo_exists()
        a.locked_window.close()
        a.locked_window = None
        store.update.pop("raw", None)
        store.update.pop("first_seen", None)
        a.main.win.deiconify()
        ui()

    @step("welcome window")
    def _():
        window = dialogs.Welcome(a.main.win, a)
        ui()
        window.win.destroy()

    ui()
    time.sleep(0.2)
    ui()
    a.quit()

    failed = [name for name, error in results if error]
    print()
    if callback_errors:
        print("ERRORS inside window callbacks:")
        for text in callback_errors:
            print(text)
    print(f"{len(results) - len(failed)} of {len(results)} steps OK" + ("" if not failed else f", FAILED: {failed}"))
    return 1 if failed or callback_errors else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Take real screenshots of every HoldPaste window, with numbered arrows, for the README. Windows only.

    python tools/make_screenshots.py

It starts HoldPaste with a throw-away data folder and demo texts (your own texts are never touched), opens
each window in turn, photographs it and draws numbered arrows on the parts the README explains. Results go
to docs/images/. Windows will flash by for about a minute: do not touch the mouse meanwhile and close other
windows first. Needs Python with tkinter and Pillow (`pip install -r requirements.txt`).

If a picture looks wrong, run it again. The numbers in the pictures match the lists in README.md.
"""
import os
import sys
import tempfile
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

TMP = tempfile.mkdtemp(prefix="holdpaste-shots-")
os.environ["APPDATA"] = TMP
os.environ["XDG_CONFIG_HOME"] = TMP
OUT = ROOT / "docs" / "images"

if sys.platform != "win32":
    print("This tool takes screenshots of real windows, so it runs on Windows only.")
    sys.exit(2)
try:
    import tkinter as tk
    from PIL import ImageGrab
except ImportError as error:
    print(f"Missing piece: {error}. Run: pip install -r requirements.txt  (and use Python from python.org).")
    sys.exit(2)

from annotate import annotate  # noqa: E402
from holdpaste import app as appmod, config, dialogs, mainwin, updater, winapi  # noqa: E402
from holdpaste.i18n import T  # noqa: E402

failures = []


# ---------------------------------------------------------------- finding widgets
def walk(widget):
    yield widget
    for child in widget.winfo_children():
        yield from walk(child)


def find(root, cls, text=None, contains=None, nth=0):
    """The nth widget of a kind (Button, Label, Checkbutton, Entry, Spinbox...) with the given text."""
    seen = 0
    for widget in walk(root):
        if widget.winfo_class() != cls:
            continue
        if text is not None or contains is not None:
            try:
                shown = str(widget.cget("text"))
            except tk.TclError:
                continue
            if text is not None and shown != text:
                continue
            if contains is not None and contains not in shown:
                continue
        if seen == nth:
            return widget
        seen += 1
    raise LookupError(f"no {cls} with text={text!r} contains={contains!r} (number {nth})")


# ---------------------------------------------------------------- photographing
LEAVES = {"Button", "Label", "Checkbutton", "Entry", "Spinbox", "TCombobox", "Text", "Radiobutton"}


def frame_bounds(win, framed=True):
    """Screen rectangle of a window, including its title bar but not its shadow."""
    import ctypes
    from ctypes import wintypes
    if framed:
        user32 = ctypes.windll.user32
        user32.GetParent.argtypes = [wintypes.HWND]
        user32.GetParent.restype = wintypes.HWND
        hwnd = user32.GetParent(win.winfo_id()) or win.winfo_id()
        rect = wintypes.RECT()
        if ctypes.windll.dwmapi.DwmGetWindowAttribute(wintypes.HWND(hwnd), 9, ctypes.byref(rect),
                                                      ctypes.sizeof(rect)) == 0:
            return rect.left, rect.top, rect.right, rect.bottom
    x, y = win.winfo_rootx(), win.winfo_rooty()
    return x, y, x + win.winfo_width(), y + win.winfo_height()


def settle(app, seconds=0.5):
    end = time.time() + seconds
    while time.time() < end:
        app.root.update()
        time.sleep(0.02)
    app.root.update_idletasks()


def raise_window(app, win, x=None, y=None):
    if x is not None:
        win.geometry(f"+{x}+{y}")
    win.attributes("-topmost", True)
    win.lift()
    settle(app, 0.6)


def shoot(app, name, win, marks, framed=True):
    """Photograph `win` and save docs/images/<name>.png with arrows. marks = [(number, widget), ...]."""
    left, top, right, bottom = frame_bounds(win, framed)
    picture = ImageGrab.grab(bbox=(left, top, right, bottom), all_screens=True).convert("RGB")
    boxes = []
    for number, widget in marks:
        x, y = widget.winfo_rootx() - left, widget.winfo_rooty() - top
        w, h = max(widget.winfo_width(), 8), max(widget.winfo_height(), 8)
        if x < -2 or y < -2 or x + w > picture.width + 2 or y + h > picture.height + 2:
            raise ValueError(f"marker {number} is outside the window")
        boxes.append((number, (max(0, x), max(0, y), w, h)))
    obstacles = []
    for widget in walk(win):
        if widget.winfo_class() in LEAVES and widget.winfo_viewable():
            obstacles.append((widget.winfo_rootx() - left, widget.winfo_rooty() - top,
                              widget.winfo_width(), widget.winfo_height()))
    OUT.mkdir(parents=True, exist_ok=True)
    result = annotate(picture, boxes, obstacles=obstacles) if boxes else picture
    result.save(OUT / f"{name}.png", optimize=True)
    (OUT / "clean").mkdir(exist_ok=True)
    picture.save(OUT / "clean" / f"{name}.png", optimize=True)  # same picture without arrows (website, social preview)
    print(f"  saved  docs/images/{name}.png  ({len(boxes)} markers) and docs/images/clean/{name}.png")


def attempt(name, fn):
    try:
        fn()
    except Exception:
        failures.append(name)
        print(f"  FAILED {name}")
        print("         " + traceback.format_exc().strip().replace("\n", "\n         "))


# ---------------------------------------------------------------- the demo
def demo_data(app):
    store = app.store
    store.set("language", "en")
    store.set("position", "center")
    store.set("number_keys", True)
    store.set("history", True)
    store.set("onboarded", True)
    work = store.add_group("Work")
    support = store.add_group("Support")
    dev = store.add_group("Dev")
    store.add_snippet(support, text="Hi {{ask:Name}}, thanks for getting in touch! I'm looking into this now "
                                    "and will reply within 24 hours.")
    store.add_snippet(support, text="Good news: your order {{ask:Order number}} has shipped. "
                                    "Tracking link: {{ask:Tracking link}}")
    store.add_snippet(work, text="Best regards,\nSam Rivera\nProduct Designer")
    store.add_snippet(work, text="Let's meet on {{weekday}} {{date+1}}. Call link: https://meet.example.com/sam")
    store.add_snippet(dev, text="git log --oneline --graph --decorate -20")
    store.add_snippet(dev, text="docker compose up -d --build")
    store.add_snippet("", text="Studio address: 12 Example Street, 10115 Berlin")
    secret = store.add_snippet("", text="demo-api-key-0000")
    store.update_snippet(secret, sensitive=True)
    store.set_variables({"target": "example.com", "my_name": "Sam Rivera"})
    for text in ("https://example.com/pricing?plan=team", "Invoice #2041 is attached.", "Thanks, talk soon!"):
        app.history.add(text)
    first = store.snippets_all[0]["id"]
    for _ in range(14):
        store.record_copy(first, 900)
    return work


def run() -> int:
    winapi.set_dpi_aware()          # real pixels, same as the running program
    app = appmod.App()
    app.set_autostart = lambda enabled: None
    app.root.report_callback_exception = lambda *exc: failures.append("callback error")
    work_group = demo_data(app)
    width, height = app.root.winfo_screenwidth(), app.root.winfo_screenheight()
    if height < 860 or width < 1100:
        print(f"Your screen is {width}x{height}; at least 1100x860 gives the best pictures.")
    print(f"HoldPaste screenshots (temporary data in {TMP})")

    # 1. the main window ------------------------------------------------------------
    app.show_main()
    main = app.main
    main.win.geometry("700x780+50+20")
    settle(app, 0.8)
    main.refresh_extras()

    def shot_main():
        raise_window(app, main.win, 50, 20)
        card = list(main.cards.values())[0]
        shoot(app, "01-main-window", main.win, [
            (1, main.hint),
            (2, find(main.win, "Button", T("settings"))),
            (3, main.chips),
            (4, find(main.win, "Entry")),
            (5, card.text),
            (6, card.copy_btn),
            (7, card.more_btn),
            (8, find(main.win, "Button", contains="＋")),
            (9, find(main.win, "Button", contains="✨")),
            (10, main.check_btn),
            (11, main.stats_label),
            (12, main.recent_btn),
        ])
    attempt("01-main-window", shot_main)

    # 2. the panel -------------------------------------------------------------------
    def shot_panel():
        previous = app.store.active_group
        app.store.active_group = work_group      # a short list, so "recent copies" fits under it
        app.panel.show()
        settle(app, 0.7)
        panel = app.panel
        cards = [card for _snippet, card in panel._cards]
        recent_title = find(panel.inner, "Label", T("recent_title"))
        frames = [w for w in panel.inner.winfo_children() if w.winfo_class() == "Frame"]
        recent_card = frames[len(cards)]         # the first recent copy, right under its title
        number = find(cards[0], "Label", "1")
        marks = [(1, cards[0]), (2, number), (3, recent_title), (4, recent_card), (5, panel.footer)]
        shoot(app, "02-panel", panel.win, marks, framed=False)
        panel._copied(cards[1], True, [])
        settle(app, 0.25)
        shoot(app, "03-panel-copied", panel.win, [(1, cards[1]), (2, panel.footer)], framed=False)
        panel.hide()
        app.store.active_group = previous
    attempt("02-panel", shot_panel)

    # 3. the fill-in question box ----------------------------------------------------
    def shot_ask():
        asks = app.store.find_asks("Hi {{ask:Name}}, your order {{ask:Order number|A-1042}} has shipped.")
        box = dialogs.AskDialog(app.root, asks, lambda _answers: None)
        box.vars[asks[0].label].set("Alex")
        raise_window(app, box.win, 500, 260)
        entries = [w for w in walk(box.win) if w.winfo_class() == "Entry"]
        shoot(app, "04-fill-in-box", box.win, [
            (1, find(box.win, "Label", T("ask_hint"))),
            (2, entries[0]),
            (3, entries[1]),
            (4, find(box.win, "Button", T("ok"))),
        ])
        box.win.destroy()
    attempt("04-fill-in-box", shot_ask)

    # 4. recent copies ---------------------------------------------------------------
    def shot_recent():
        app.show_recent()
        win = app.recent_window.win
        raise_window(app, win, 450, 200)
        shoot(app, "05-recent-copies", win, [
            (1, find(win, "Label", T("recent_note"))),
            (2, find(win, "Label", contains="pricing")),
            (3, find(win, "Button", T("copy"))),                       # one button per row, so the
            (4, find(win, "Button", T("recent_save"), nth=1)),         # arrows never point at the same spot
            (5, find(win, "Button", "✕", nth=2)),
            (6, find(win, "Button", T("recent_clear"))),
        ])
        app.recent_window.close()
    attempt("05-recent-copies", shot_recent)

    # 5. the settings tabs -----------------------------------------------------------
    def shot_settings():
        dialog = mainwin.SettingsDialog(main)
        win = dialog.win
        raise_window(app, win, 420, 60)

        def tab(key, name, marks):
            dialog.select(key)
            settle(app, 0.4)
            shoot(app, name, win, marks)

        f = dialog.frames
        attempt("06-settings-general", lambda: tab("general", "06-settings-general", [
            (1, dialog.hotkey_label), (2, find(f["general"], "Button", T("change"))), (3, dialog.lang_box),
            (4, find(f["general"], "Checkbutton", T("autostart"))),
            (5, find(f["general"], "Checkbutton", T("history_setting"))),
            (6, find(f["general"], "Label", T("history_note")))]))
        attempt("07-settings-panel", lambda: tab("panel", "07-settings-panel", [
            (1, dialog.pos_box), (2, dialog.copy_box), (3, dialog.group_box), (4, dialog.order_box),
            (5, find(f["panel"], "Spinbox", nth=0)), (6, find(f["panel"], "Spinbox", nth=1)),
            (7, find(f["panel"], "Spinbox", nth=2)),
            (8, find(f["panel"], "Checkbutton", T("number_keys"))),
            (9, find(f["panel"], "Checkbutton", T("skip_fullscreen"))),
            (10, find(f["panel"], "Entry")),
            (11, find(f["panel"], "Button", T("preview_panel")))]))
        attempt("08-settings-variables", lambda: tab("variables", "08-settings-variables", [
            (1, find(f["variables"], "Label", T("variables_hint"))), (2, dialog.vars_text),
            (3, find(f["variables"], "Label", T("variables_builtin")))]))
        attempt("09-settings-backup", lambda: tab("backup", "09-settings-backup", [
            (1, find(f["backup"], "Button", T("export_"))), (2, find(f["backup"], "Button", T("import_"))),
            (3, find(f["backup"], "Label", T("backup_auto"))),
            (4, find(f["backup"], "Button", T("open_backups")))]))
        attempt("10-settings-updates", lambda: tab("updates", "10-settings-updates", [
            (1, dialog.upd_title), (2, dialog.upd_check), (3, find(f["updates"], "Label", T("upd_policy")))]))
        attempt("11-settings-about", lambda: tab("about", "11-settings-about", [
            (1, find(f["about"], "Button", T("open_project"))), (2, find(f["about"], "Button", T("report_problem"))),
            (3, find(f["about"], "Button", T("copy_diagnostics"))),
            (4, find(f["about"], "Button", T("open_data_folder")))]))
        win.destroy()
    attempt("settings", shot_settings)

    # 6. the welcome window ----------------------------------------------------------
    def shot_welcome():
        welcome = dialogs.Welcome(main.win, app)
        raise_window(app, welcome.win, 450, 40)
        win = welcome.win
        shoot(app, "12-welcome", win, [
            (1, find(win, "Label", T("welcome_packs"))),
            (2, find(win, "Checkbutton", contains="Everyday replies")),
            (3, find(win, "Checkbutton", T("autostart"))),
            (4, find(win, "Checkbutton", T("history_setting"))),
            (5, find(win, "Button", T("got_it"))),
        ])
        win.destroy()
    attempt("12-welcome", shot_welcome)

    # 7. an update notice ------------------------------------------------------------
    def shot_update():
        data = {"version": "1.1.0", "published": datetime.now(timezone.utc).isoformat(),
                "title": "HoldPaste 1.1.0",
                "notes": "Faster panel on large screens\nNew: import from CSV\nBug fixes",
                "download": config.UPDATE_SERVER + config.UPDATE_FOLDER + "/HoldPaste-1.1.0.exe",
                "sha256": "a" * 64}
        notice = updater.parse_notice(data)
        app.updates.apply(updater.FetchResult("notice", data))
        main.update_banner()
        raise_window(app, main.win, 50, 20)
        settle(app, 0.5)
        shoot(app, "13-update-banner", main.win, [(1, main.banner), (2, main.check_btn)])
        app.can_self_update = lambda _notice: True      # the released exe offers it; a source run does not
        box = dialogs.UpdateDialog(main.win, app, notice, "")
        raise_window(app, box.win, 450, 200)
        shoot(app, "14-update-box", box.win, [
            (1, find(box.win, "Label", "HoldPaste 1.1.0")),
            (2, find(box.win, "Label", contains="Faster panel")),
            (3, find(box.win, "Button", T("later"))),
            (4, find(box.win, "Button", T("update_now"))),
        ])
        box.win.destroy()
    attempt("13-update", shot_update)

    app.quit()
    return 0


if __name__ == "__main__":
    try:
        run()
    except SystemExit:
        pass
    print()
    if failures:
        print("Some pictures failed: " + ", ".join(failures))
        print("Copy the lines above that start with FAILED and send them to the developer.")
        sys.exit(1)
    print(f"Done. {len(list(OUT.glob('*.png')))} pictures are in {OUT}")

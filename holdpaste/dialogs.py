"""Small windows: hotkey recorder, update notice, update-required screen, welcome."""
from __future__ import annotations

import tkinter as tk
from typing import Callable, Dict, List, Optional

from . import packs, theme, winapi
from .i18n import T


def _base(parent: tk.Misc, title: str, width: int = 460) -> tk.Toplevel:
    win = tk.Toplevel(parent)
    win.title(title)
    win.configure(bg=theme.BG)
    win.resizable(False, False)
    win.columnconfigure(0, weight=1)
    win._width = width  # type: ignore[attr-defined]
    return win


def _finish(win: tk.Toplevel, parent: tk.Misc, modal: bool = True) -> None:
    theme.center_on(win, parent)
    win.transient(parent)
    if modal:
        try:
            win.grab_set()
        except tk.TclError:
            pass
    win.lift()
    win.focus_force()


class HotkeyRecorder:
    """Hold two keys, let go: those become the hotkey."""

    def __init__(self, parent: tk.Misc, app, on_done: Callable[[List[int]], None]) -> None:
        self.app, self.on_done, self.parent = app, on_done, parent
        self.peak: set = set()
        self.win = _base(parent, T("rec_title"), 420)
        self.win.protocol("WM_DELETE_WINDOW", self._close)
        theme.label(self.win, T("rec_title"), "title").grid(row=0, column=0, padx=24, pady=(22, 6), sticky="w")
        theme.label(self.win, T("rec_prompt"), fg=theme.MUTED, wraplength=370, justify="left").grid(
            row=1, column=0, padx=24, sticky="w")
        self.shown = theme.label(self.win, "", "title", fg=theme.ACCENT, bg=theme.CARD, pady=18)
        self.shown.grid(row=2, column=0, padx=24, pady=16, sticky="ew")
        self.error = theme.label(self.win, "", "small", fg=theme.WARN, wraplength=370, justify="left")
        self.error.grid(row=3, column=0, padx=24, sticky="w")
        theme.button(self.win, T("cancel"), self._close).grid(row=4, column=0, padx=24, pady=(8, 20), sticky="e")
        app.recording = True
        _finish(self.win, parent)
        self._tick()

    def _tick(self) -> None:
        if not self.win.winfo_exists():
            return
        down = winapi.pressed_keys()
        if down:
            self.peak |= down
            self.shown.configure(text=winapi.hotkey_text(sorted(self.peak, key=lambda k: (k >= 0x30, k))))
        elif self.peak:
            keys = sorted(self.peak)
            if winapi.valid_hotkey(keys):
                self._close()
                self.on_done(keys)
                return
            self.error.configure(text=T("rec_invalid"))
            self.peak = set()
            self.shown.configure(text="")
        self.win.after(30, self._tick)

    def _close(self) -> None:
        self.app.recording = False
        try:
            self.win.grab_release()
        except tk.TclError:
            pass
        self.win.destroy()
        try:
            self.parent.grab_set()   # give the settings window its modal focus back
        except tk.TclError:
            pass


class AskDialog:
    """A small question box with one field for every {{ask:...}} in a text. Enter = OK, Esc = cancel.

    `on_done` gets a dict {label: value}, or None when the box was cancelled."""

    def __init__(self, root: tk.Tk, asks, on_done: Callable[[Optional[Dict[str, str]]], None]) -> None:
        self.on_done = on_done
        self._finished = False
        self.win = _base(root, T("ask_title"), 420)
        self.win.protocol("WM_DELETE_WINDOW", self._cancel)
        theme.label(self.win, T("ask_hint"), fg=theme.MUTED, wraplength=370, justify="left").grid(
            row=0, column=0, padx=24, pady=(20, 6), sticky="w")
        self.vars: Dict[str, tk.StringVar] = {}
        first: Optional[tk.Entry] = None
        for index, ask in enumerate(asks):
            theme.label(self.win, ask.label, "small", fg=theme.MUTED, wraplength=370, justify="left").grid(
                row=1 + 2 * index, column=0, padx=24, pady=(8, 2), sticky="w")
            var = tk.StringVar(value=ask.default)
            entry = theme.entry(self.win, var, width=44)
            entry.grid(row=2 + 2 * index, column=0, padx=24, ipady=4, sticky="ew")
            entry.bind("<Return>", lambda _e: self._ok())
            self.vars[ask.label] = var
            first = first or entry
        row = tk.Frame(self.win, bg=theme.BG)
        row.grid(row=2 + 2 * len(asks), column=0, padx=24, pady=(16, 20), sticky="e")
        theme.button(row, T("cancel"), self._cancel).pack(side="left", padx=(0, 8))
        theme.button(row, T("ok"), self._ok, "primary", padx=22).pack(side="left")
        self.win.bind("<Escape>", lambda _e: self._cancel())
        self._place()
        self.win.attributes("-topmost", True)
        self.win.lift()
        winapi.bring_to_front(self.win)
        self.win.focus_force()
        if first is not None:
            first.focus_set()
            first.select_range(0, "end")

    def _place(self) -> None:
        self.win.update_idletasks()
        width, height = self.win.winfo_reqwidth(), self.win.winfo_reqheight()
        px, py = self.win.winfo_pointerx(), self.win.winfo_pointery()
        left, top, right, bottom = winapi.work_area(px, py) or (
            0, 0, self.win.winfo_screenwidth(), self.win.winfo_screenheight())
        x = max(left, min(px - width // 2, right - width))
        y = max(top, min(py - height // 2, bottom - height))
        self.win.geometry(f"+{x}+{y}")

    def _finish(self, answers: Optional[Dict[str, str]]) -> None:
        if self._finished:
            return
        self._finished = True
        try:
            self.win.destroy()
        except tk.TclError:
            pass
        self.on_done(answers)

    def _ok(self) -> None:
        self._finish({label: var.get() for label, var in self.vars.items()})

    def _cancel(self) -> None:
        self._finish(None)


class RecentDialog:
    """The recent copies (opt-in): copy one again, keep one as a snippet, or remove it."""

    def __init__(self, app) -> None:
        self.app = app
        self.win = _base(app.root, T("recent_title"), 540)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        theme.label(self.win, T("recent_title"), "title").grid(row=0, column=0, padx=24, pady=(20, 2), sticky="w")
        theme.label(self.win, T("recent_note"), "small", fg=theme.MUTED, wraplength=490, justify="left").grid(
            row=1, column=0, padx=24, pady=(0, 8), sticky="w")
        self.body = tk.Frame(self.win, bg=theme.BG)
        self.body.grid(row=2, column=0, padx=20, sticky="ew")
        self.body.columnconfigure(0, weight=1)
        self.status = theme.label(self.win, "", "small", fg=theme.OK)
        self.status.grid(row=3, column=0, padx=24, pady=(6, 0), sticky="w")
        foot = tk.Frame(self.win, bg=theme.BG)
        foot.grid(row=4, column=0, padx=24, pady=(10, 20), sticky="e")
        theme.button(foot, T("recent_clear"), self._clear, "danger").pack(side="left", padx=(0, 8))
        theme.button(foot, T("close"), self.close).pack(side="left")
        self.win.bind("<Escape>", lambda _e: self.close())
        self.refresh()
        parent = app.main.win if app.main is not None else app.root
        theme.center_on(self.win, parent)
        self.win.lift()

    def exists(self) -> bool:
        try:
            return bool(self.win.winfo_exists())
        except tk.TclError:
            return False

    def refresh(self) -> None:
        for child in self.body.winfo_children():
            child.destroy()
        items = self.app.history.items()
        if not items:
            theme.label(self.body, T("recent_empty"), fg=theme.MUTED, wraplength=490, justify="left").grid(
                row=0, column=0, pady=12, sticky="w")
            return
        for index, text in enumerate(items):
            card = tk.Frame(self.body, bg=theme.CARD, highlightthickness=1, highlightbackground=theme.BORDER)
            card.grid(row=index, column=0, sticky="ew", pady=(0, 6))
            card.columnconfigure(0, weight=1)
            lines = text.strip().splitlines()
            preview = "\n".join(lines[:3])[:240] + ("…" if len(lines) > 3 or len(text.strip()) > 240 else "")
            tk.Label(card, text=preview, fg=theme.TEXT, bg=theme.CARD, font=theme.fonts(self.win)["ui"],
                     anchor="w", justify="left", wraplength=330, padx=12, pady=8).grid(row=0, column=0, sticky="w")
            side = tk.Frame(card, bg=theme.CARD)
            side.grid(row=0, column=1, padx=8, pady=6)
            theme.button(side, T("copy"), lambda t=text: self._copy(t), "ghost", padx=10, pady=3).pack(side="left")
            theme.button(side, T("recent_save"), lambda t=text: self._save(t), "ghost", padx=10, pady=3).pack(
                side="left", padx=(6, 0))
            theme.button(side, "✕", lambda t=text: self._remove(t), "danger", padx=8, pady=3).pack(
                side="left", padx=(6, 0))

    def _copy(self, text: str) -> None:
        ok, _missing = self.app.copy_snippet({"text": text, "raw": True})
        self.status.configure(text=("✓  " + T("copied")) if ok else "", fg=theme.OK)

    def _save(self, text: str) -> None:
        self.app.store.add_snippet("" if self.app.store.active_group == "all" else self.app.store.active_group,
                                   text=text[:20000])
        if self.app.main is not None:
            self.app.main.reload()
        self.status.configure(text="✓  " + T("recent_saved"), fg=theme.OK)

    def _remove(self, text: str) -> None:
        self.app.history.remove(text)
        self.refresh()

    def _clear(self) -> None:
        self.app.history.clear()
        self.refresh()

    def close(self) -> None:
        try:
            self.win.destroy()
        except tk.TclError:
            pass


class UpdateButtons:
    """"Update now" (installs from your server) and "Download" (opens the browser), plus a status line."""

    def __init__(self, parent: tk.Misc, app, notice, bg: str = theme.BG) -> None:
        self.app, self.notice, self.now_btn = app, notice, None
        self.status = tk.Label(parent, text="", fg=theme.MUTED, bg=bg, font=theme.fonts(parent)["small"],
                               wraplength=430, justify="left", anchor="w")

    def populate(self, row: tk.Misc, compact: bool = False) -> None:
        link = self.notice.url
        if self.app.can_self_update(self.notice):
            if link and not compact:
                theme.button(row, T("download"), lambda: self.app.open_link(link)).pack(side="left", padx=(0, 8))
            self.now_btn = theme.button(row, T("update_now"), self.start, "primary")
            self.now_btn.pack(side="left")
        elif link:
            theme.button(row, T("download"), lambda: self.app.open_link(link), "primary").pack(side="left")

    def start(self) -> None:
        self.now_btn.configure(state="disabled")
        self.status.configure(text=T("upd_downloading"), fg=theme.MUTED)
        self.app.install_update(self.notice, self._progress, self._failed)

    def _progress(self, done: int, total: int) -> None:
        try:
            percent = f"  {done * 100 // total}%" if total else ""
            self.status.configure(text=T("upd_downloading") + percent)
        except tk.TclError:
            pass

    def _failed(self, reason: str) -> None:
        try:
            self.status.configure(text=T("upd_failed", why=reason), fg=theme.WARN)
            self.now_btn.configure(state="normal")
        except tk.TclError:
            pass


class UpdateDialog:
    """The update box: your notes, the deadline, a download button."""

    def __init__(self, parent: tk.Misc, app, notice, deadline_text: str) -> None:
        self.app = app
        self.win = _base(parent, T("upd_title"), 480)
        theme.label(self.win, notice.title or T("upd_title"), "title", wraplength=430,
                    justify="left").grid(row=0, column=0, padx=26, pady=(24, 4), sticky="w")
        theme.label(self.win, T("upd_body", new=notice.version, cur=app.version), fg=theme.MUTED,
                    wraplength=430, justify="left").grid(row=1, column=0, padx=26, sticky="w")
        if notice.notes:
            box = tk.Label(self.win, text=notice.notes, fg=theme.TEXT, bg=theme.CARD, justify="left",
                           anchor="nw", wraplength=410, padx=14, pady=12, font=theme.fonts(parent)["ui"])
            box.grid(row=2, column=0, padx=26, pady=14, sticky="ew")
        if deadline_text:
            theme.label(self.win, T("upd_deadline", date=deadline_text), fg=theme.WARN, wraplength=430,
                        justify="left").grid(row=3, column=0, padx=26, sticky="w")
        buttons = UpdateButtons(self.win, app, notice)
        buttons.status.grid(row=4, column=0, padx=26, pady=(10, 0), sticky="w")
        row = tk.Frame(self.win, bg=theme.BG)
        row.grid(row=5, column=0, padx=26, pady=(12, 22), sticky="e")
        theme.button(row, T("later"), self.win.destroy).pack(side="left", padx=(0, 8))
        buttons.populate(row)
        _finish(self.win, parent, modal=False)


class LockedWindow:
    """Shown when the deadline has passed. The only ways out: update or quit."""

    def __init__(self, root: tk.Tk, app, notice, deadline_text: str) -> None:
        self.win = _base(root, T("locked_title"), 480)
        self.win.protocol("WM_DELETE_WINDOW", app.quit)
        theme.label(self.win, T("locked_title"), "title", fg=theme.DANGER).grid(
            row=0, column=0, padx=26, pady=(24, 6), sticky="w")
        theme.label(self.win, T("locked_body"), wraplength=430, justify="left").grid(
            row=1, column=0, padx=26, sticky="w")
        theme.label(self.win, T("upd_body", new=notice.version, cur=app.version), fg=theme.MUTED,
                    wraplength=430, justify="left").grid(row=2, column=0, padx=26, pady=(10, 0), sticky="w")
        if notice.notes:
            tk.Label(self.win, text=notice.notes, fg=theme.TEXT, bg=theme.CARD, justify="left",
                     anchor="nw", wraplength=410, padx=14, pady=12, font=theme.fonts(root)["ui"]).grid(
                row=3, column=0, padx=26, pady=14, sticky="ew")
        buttons = UpdateButtons(self.win, app, notice)
        buttons.status.grid(row=4, column=0, padx=26, sticky="w")
        row = tk.Frame(self.win, bg=theme.BG)
        row.grid(row=5, column=0, padx=26, pady=(10, 22), sticky="e")
        theme.button(row, T("quit"), app.quit).pack(side="left", padx=(0, 8))
        buttons.populate(row)
        theme.center_on(self.win, root)
        self.win.attributes("-topmost", True)
        self.win.lift()

    def close(self) -> None:
        if self.win.winfo_exists():
            self.win.destroy()


class Welcome:
    """First start: how it works in three sentences, and whether to start with Windows."""

    def __init__(self, parent: tk.Misc, app) -> None:
        self.app = app
        self.win = _base(parent, T("welcome_title"), 500)
        keys = winapi.hotkey_text(app.store.get("hotkey"))
        theme.label(self.win, T("welcome_title"), "title").grid(row=0, column=0, padx=28, pady=(26, 10), sticky="w")
        theme.label(self.win, T("welcome_body", keys=keys), wraplength=440, justify="left").grid(
            row=1, column=0, padx=28, sticky="w")
        theme.label(self.win, T("welcome_packs"), "bold").grid(row=2, column=0, padx=28, pady=(18, 4), sticky="w")
        self.pack_vars = {}
        for i, name in enumerate(packs.PACKS):
            var = tk.BooleanVar(value=name in ("Everyday replies", "AI prompts", "Fill-in templates"))
            self.pack_vars[name] = var
            theme.check(self.win, f"{name}  ({len(packs.PACKS[name])})", var).grid(
                row=3 + i, column=0, padx=26, pady=1, sticky="w")
        last = 3 + len(packs.PACKS)
        self.auto = tk.BooleanVar(value=True)
        theme.check(self.win, T("autostart"), self.auto).grid(row=last, column=0, padx=26, pady=(16, 0), sticky="w")
        self.history = tk.BooleanVar(value=False)
        theme.check(self.win, T("history_setting"), self.history).grid(
            row=last + 1, column=0, padx=26, pady=(4, 0), sticky="w")
        theme.label(self.win, T("privacy"), "small", fg=theme.MUTED, wraplength=440, justify="left").grid(
            row=last + 2, column=0, padx=28, pady=(14, 0), sticky="w")
        theme.button(self.win, T("got_it"), self._done, "primary", padx=22).grid(
            row=last + 3, column=0, padx=28, pady=(18, 24), sticky="e")
        self.win.protocol("WM_DELETE_WINDOW", self._done)
        _finish(self.win, parent)

    def _done(self) -> None:
        self.app.set_autostart(self.auto.get())
        for name, var in self.pack_vars.items():
            if var.get():
                self.app.store.add_texts_group(name, packs.PACKS[name])
        self.app.store.set("history", bool(self.history.get()))
        self.app.apply_history_setting()
        self.app.store.set("onboarded", True)
        if getattr(self.app, "main", None) is not None:
            self.app.main.reload()
        try:
            self.win.grab_release()
        except tk.TclError:
            pass
        self.win.destroy()

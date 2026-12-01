"""The one window you use to edit your snippets. It looks like a simple notepad.

Everything extra (groups, sensitive texts, variables, panel options, backup, updates) is one
click away but never in the way: groups are small chips above the list, each card has a
"⋯" menu, and the rest lives in Settings.
"""
from __future__ import annotations

import os
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from typing import Dict, List, Optional

from . import config, diagnostics, i18n, packs, theme, winapi
from .store import data_dir
from .dialogs import HotkeyRecorder, UpdateButtons, UpdateDialog
from .i18n import T

BANNER_BG = "#2b2616"


def _menu(parent: tk.Misc) -> tk.Menu:
    return tk.Menu(parent, tearoff=0, bg=theme.CARD, fg=theme.TEXT, activebackground=theme.ACCENT,
                   activeforeground=theme.ACCENT_TEXT, relief="flat", bd=1, font=theme.fonts(parent)["ui"])


def _spin(parent: tk.Misc, variable: tk.Variable, low: int, high: int, step: int, width: int = 7) -> tk.Spinbox:
    return tk.Spinbox(parent, textvariable=variable, from_=low, to=high, increment=step, width=width,
                      bg=theme.CARD, fg=theme.TEXT, insertbackground=theme.TEXT, relief="flat",
                      buttonbackground=theme.CARD_HOVER, highlightthickness=1,
                      highlightbackground=theme.BORDER, highlightcolor=theme.ACCENT,
                      font=theme.fonts(parent)["ui"])


def _int(variable: tk.Variable, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(variable.get())))
    except (tk.TclError, ValueError):
        return default


class NameDialog:
    """Ask for one short name (used for groups)."""

    def __init__(self, parent: tk.Misc, title: str, initial: str = "") -> None:
        self.result: Optional[str] = None
        self.win = tk.Toplevel(parent)
        self.win.title(title)
        self.win.configure(bg=theme.BG)
        self.win.resizable(False, False)
        self.var = tk.StringVar(value=initial)
        theme.label(self.win, T("name_prompt")).grid(row=0, column=0, padx=22, pady=(20, 6), sticky="w")
        entry = theme.entry(self.win, self.var, width=30)
        entry.grid(row=1, column=0, padx=22, ipady=5, sticky="ew")
        row = tk.Frame(self.win, bg=theme.BG)
        row.grid(row=2, column=0, padx=22, pady=(16, 20), sticky="e")
        theme.button(row, T("cancel"), self.win.destroy).pack(side="left", padx=(0, 8))
        theme.button(row, T("ok"), self._ok, "primary", padx=20).pack(side="left")
        self.win.bind("<Return>", lambda _e: self._ok())
        self.win.bind("<Escape>", lambda _e: self.win.destroy())
        theme.center_on(self.win, parent)
        self.win.transient(parent)
        self.win.grab_set()
        entry.focus_set()
        entry.select_range(0, "end")
        parent.wait_window(self.win)

    def _ok(self) -> None:
        text = self.var.get().strip()
        if text:
            self.result = text[:40]
            self.win.destroy()


class Card:
    """One snippet: a text box you type in directly, a Copy button and a "⋯" menu."""

    def __init__(self, main: "MainWindow", snippet) -> None:
        self.main, self.sid = main, snippet["id"]
        self._job: Optional[str] = None
        self._reset_job: Optional[str] = None
        fonts = theme.fonts(main.win)
        self.frame = tk.Frame(main.inner, bg=theme.CARD, highlightthickness=1,
                              highlightbackground=theme.BORDER, highlightcolor=theme.ACCENT)
        self.frame.pack(fill="x", padx=(2, 6), pady=(0, 10))
        self.frame.columnconfigure(0, weight=1)
        self.text = tk.Text(self.frame, bg=theme.CARD, fg=theme.TEXT, insertbackground=theme.TEXT,
                            relief="flat", bd=0, highlightthickness=0, wrap="word", undo=True,
                            font=fonts["ui"], padx=12, pady=10, height=2,
                            selectbackground=theme.ACCENT, selectforeground=theme.ACCENT_TEXT)
        self.text.grid(row=0, column=0, sticky="ew")
        side = tk.Frame(self.frame, bg=theme.CARD)
        side.grid(row=0, column=1, sticky="n", padx=(0, 8), pady=8)
        self.copy_btn = theme.button(side, T("copy"), self.copy, "ghost", padx=12, pady=4)
        self.copy_btn.configure(width=10)          # same width for "Copy" and "✓ Copied": no jumping
        self.copy_btn.pack(fill="x")
        self.more_btn = theme.button(side, "⋯", self.open_menu, "ghost", padx=12, pady=0)
        self.more_btn.pack(fill="x", pady=(6, 0))
        self.lock = tk.Label(side, text="", bg=theme.CARD, fg=theme.MUTED, font=fonts["small"])
        self.lock.pack(pady=(6, 0))
        self._show_lock()

        self.text.insert("1.0", snippet.get("text", ""))
        self.text.edit_modified(False)
        self.text.bind("<<Modified>>", self._on_modified)
        self.text.bind("<Configure>", self._fit_soon)          # also re-fit when the window is resized
        self.text.bind("<FocusIn>", lambda _e: self.frame.configure(highlightbackground=theme.ACCENT))
        self.text.bind("<FocusOut>", lambda _e: self.frame.configure(highlightbackground=theme.BORDER))
        for widget in (self.frame, self.text, side, self.lock):
            main.bind_wheel(widget)
        self.frame.after_idle(self.fit)

    # ------------------------------------------------------------ text box
    def fit(self) -> None:
        """Make the box exactly as tall as its text (2 to 14 lines)."""
        self._fit_job = None
        try:
            if self.text.winfo_width() < 60:       # not laid out yet: measuring now would give nonsense
                return
            counted = self.text.count("1.0", "end-1c", "displaylines")
            lines = counted[0] if counted else 1
        except (tk.TclError, TypeError):
            lines = int(self.text.index("end-1c").split(".")[0])
        wanted = max(2, min(lines, 14))
        if int(self.text.cget("height")) != wanted:
            self.text.configure(height=wanted)

    def _fit_soon(self, _event=None) -> None:
        if getattr(self, "_fit_job", None):
            self.frame.after_cancel(self._fit_job)
        self._fit_job = self.frame.after(30, self.fit)

    def _on_modified(self, _event=None) -> None:
        if self.text.edit_modified():
            self.text.edit_modified(False)
            self._fit_soon()
            if self._job:
                self.frame.after_cancel(self._job)
            self._job = self.frame.after(400, self.flush)

    def flush(self) -> None:
        if self._job:
            try:
                self.frame.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None
        if self.main.store.get_snippet(self.sid):
            self.main.store.update_snippet(self.sid, text=self.text.get("1.0", "end-1c"))

    def _show_lock(self) -> None:
        snippet = self.main.store.get_snippet(self.sid)
        self.lock.configure(text="🔒" if snippet and snippet.get("sensitive") else "")

    # --------------------------------------------------------------- actions
    def copy(self) -> None:
        self.flush()
        snippet = self.main.store.get_snippet(self.sid)
        if snippet is None:
            return
        # a text with {{ask:...}} first opens a small question box, so the button changes a moment later
        self.main.app.copy_snippet_async(snippet, self._copied)

    def _copied(self, ok: bool, _missing: list) -> None:
        try:
            self.copy_btn.configure(text="✓  " + T("copied") if ok else "✕", fg=theme.OK if ok else theme.DANGER)
            if self._reset_job:
                self.frame.after_cancel(self._reset_job)
            self._reset_job = self.frame.after(1200, self._reset_copy)
            self.main.refresh_extras()
        except tk.TclError:
            pass

    def _reset_copy(self) -> None:
        try:
            self.copy_btn.configure(text=T("copy"), fg=theme.TEXT)
        except tk.TclError:
            pass

    def open_menu(self) -> None:
        store = self.main.store
        snippet = store.get_snippet(self.sid)
        if snippet is None:
            return
        menu = _menu(self.frame)
        menu.add_command(label="▲  " + T("move_up"), command=lambda: self.move(-1))
        menu.add_command(label="▼  " + T("move_down"), command=lambda: self.move(1))
        groups = _menu(menu)
        current = snippet.get("group", "")
        groups.add_command(label=("✓ " if not current else "    ") + T("no_group"),
                           command=lambda: self.set_group(""))
        for group in store.groups:
            groups.add_command(label=("✓ " if current == group["id"] else "    ") + group["name"],
                               command=lambda gid=group["id"]: self.set_group(gid))
        menu.add_cascade(label=T("move_to"), menu=groups)
        menu.add_separator()
        var = tk.BooleanVar(value=bool(snippet.get("sensitive")))
        menu.add_checkbutton(label=T("sensitive"), variable=var,
                             command=lambda: self.set_sensitive(var.get()))
        menu.add_separator()
        menu.add_command(label=T("delete"), foreground=theme.DANGER, command=self.delete)
        try:
            menu.tk_popup(self.more_btn.winfo_rootx(), self.more_btn.winfo_rooty() + self.more_btn.winfo_height())
        finally:
            menu.grab_release()

    def move(self, direction: int) -> None:
        self.flush()
        self.main.store.move_snippet(self.sid, direction)
        self.main.reload()

    def set_group(self, gid: str) -> None:
        self.flush()
        self.main.store.update_snippet(self.sid, group=gid)
        self.main.reload()

    def set_sensitive(self, value: bool) -> None:
        self.main.store.update_snippet(self.sid, sensitive=bool(value))
        self._show_lock()

    def delete(self) -> None:
        body = self.text.get("1.0", "end-1c").strip()
        if body:
            name = body.splitlines()[0][:40]
            if not messagebox.askyesno(T("delete"), T("delete_confirm", name=name), parent=self.main.win):
                return
        self.flush()
        self.main.store.delete_snippet(self.sid)
        self.frame.destroy()
        self.main.cards.pop(self.sid, None)
        self.main.resize_list()


class MainWindow:
    def __init__(self, app) -> None:
        self.app, self.store = app, app.store
        self.cards: Dict[str, Card] = {}
        self.group = "all"          # which group this window shows (not what the panel shows)
        self.win = tk.Toplevel(app.root)
        self.win.title(config.APP_NAME)
        self.win.configure(bg=theme.BG)
        screen_w, screen_h = self.win.winfo_screenwidth(), self.win.winfo_screenheight()
        width = max(700, min(900, int(screen_w * 0.5)))          # roomy on first start, never bigger than the screen
        height = max(640, min(860, int(screen_h * 0.8)))
        self.win.geometry(f"{min(width, screen_w - 40)}x{min(height, screen_h - 80)}")
        self.win.minsize(580, 460)
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        if app.icon_image is not None:
            self.win.iconphoto(True, app.icon_image)
        self._build()
        self.reload()
        self.update_banner()

    # ---------------------------------------------------------------- build
    def _build(self) -> None:
        win = self.win
        theme.fonts(win)
        win.columnconfigure(0, weight=1)
        win.rowconfigure(4, weight=1)

        top = tk.Frame(win, bg=theme.BG)
        top.grid(row=0, column=0, sticky="ew", padx=22, pady=(18, 4))
        theme.label(top, config.APP_NAME, "title").pack(side="left")
        theme.label(top, T("version", v=self.app.version), "small", fg=theme.MUTED).pack(
            side="left", padx=(10, 0), pady=(5, 0))
        theme.button(top, T("settings"), self.open_settings).pack(side="right")

        self.banner = tk.Frame(win, bg=BANNER_BG)
        self.banner.grid(row=1, column=0, sticky="ew")

        self.hint = theme.label(win, "", fg=theme.MUTED, wraplength=620, justify="left")
        self.hint.grid(row=2, column=0, sticky="w", padx=22, pady=(0, 10))
        self.refresh_hint()
        self.banner_label: Optional[tk.Label] = None
        win.bind("<Configure>", self._on_resize)       # long texts wrap instead of being cut off

        bar = tk.Frame(win, bg=theme.BG)
        bar.grid(row=3, column=0, sticky="ew", padx=22, pady=(0, 12))
        self.search_var = tk.StringVar()
        self._search_job: Optional[str] = None
        box = tk.Frame(bar, bg=theme.BG)
        box.pack(side="right")
        theme.label(box, T("search"), "small", fg=theme.MUTED).pack(side="left", padx=(0, 6))
        theme.entry(box, self.search_var, width=16).pack(side="left", ipady=3)
        self.search_var.trace_add("write", lambda *_: self._search_changed())
        self.chips = tk.Frame(bar, bg=theme.BG)
        self.chips.pack(side="left", fill="x")

        area = tk.Frame(win, bg=theme.BG)
        area.grid(row=4, column=0, sticky="nsew", padx=(22, 14))
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)
        self.canvas = tk.Canvas(area, bg=theme.BG, highlightthickness=0, bd=0, yscrollincrement=24)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        bar = ttk.Scrollbar(area, orient="vertical", command=self.canvas.yview)
        bar.grid(row=0, column=1, sticky="ns")
        self.canvas.configure(yscrollcommand=bar.set)
        self.inner = tk.Frame(self.canvas, bg=theme.BG)
        self._inner_id = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda _e: self.resize_list())
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._inner_id, width=e.width))
        self.bind_wheel(self.canvas)
        self.bind_wheel(self.inner)

        actions = tk.Frame(win, bg=theme.BG)
        actions.grid(row=5, column=0, sticky="ew", padx=22, pady=(10, 8))
        actions.columnconfigure(0, weight=1)
        theme.button(actions, "＋  " + T("new_snippet"), self.new_snippet, "primary", pady=10).grid(
            row=0, column=0, sticky="ew")
        theme.button(actions, "✨  " + T("add_pack"), self.pack_menu, "ghost", pady=10).grid(
            row=0, column=1, padx=(8, 0))

        foot = tk.Frame(win, bg=theme.BG)
        foot.grid(row=6, column=0, sticky="ew", padx=22, pady=(0, 14))
        self.check_btn = theme.button(foot, "⟳  " + T("check_now"), self.check_updates, "ghost", padx=10, pady=3)
        self.check_btn.pack(side="left")
        self.upd_status = theme.label(foot, "", "small", fg=theme.MUTED)
        self.upd_status.pack(side="left", padx=(10, 0))
        self.stats_label = theme.label(foot, "", "small", fg=theme.MUTED)
        self.stats_label.pack(side="right")
        self.recent_btn = theme.button(foot, "🕘  " + T("recent_title"), self.app.show_recent, "ghost", padx=10, pady=3)
        self._show_update_status()
        self.refresh_extras()

    def _on_resize(self, event) -> None:
        if event.widget is not self.win:
            return
        self.hint.configure(wraplength=max(200, event.width - 50))
        if self.banner_label is not None:
            try:
                self.banner_label.configure(wraplength=max(180, event.width - 360))
            except tk.TclError:
                pass

    def bind_wheel(self, widget: tk.Misc) -> None:
        widget.bind("<MouseWheel>", self._on_wheel, add="+")

    def _on_wheel(self, event) -> str:
        first, last = self.canvas.yview()
        if first > 0.0 or last < 1.0:
            self.canvas.yview_scroll(-2 if event.delta > 0 else 2, "units")
        return "break"

    def resize_list(self) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def refresh_hint(self) -> None:
        self.hint.configure(text=T("main_hint", keys=winapi.hotkey_text(self.store.get("hotkey"))))

    def refresh_extras(self) -> None:
        """The footer: the "Recent copies" button (only when it is turned on) and the time-saved note."""
        try:
            if self.store.get("history"):
                if not self.recent_btn.winfo_ismapped():
                    self.recent_btn.pack(side="right", padx=(0, 12))
            else:
                self.recent_btn.pack_forget()
            minutes = self.store.minutes_saved()
            self.stats_label.configure(
                text=T("stats_line", n=self.store.copies, m=minutes) if self.store.copies >= 5 and minutes >= 1 else "")
        except tk.TclError:
            pass

    # --------------------------------------------------------------- groups
    def _chip(self, text: str, gid: str) -> None:
        active = gid == self.group
        button = tk.Button(self.chips, text=text, command=lambda: self.select_group(gid), relief="flat", bd=0,
                           bg=theme.ACCENT if active else theme.CARD,
                           fg=theme.ACCENT_TEXT if active else theme.TEXT,
                           activebackground=theme.ACCENT_HOVER if active else theme.CARD_HOVER,
                           activeforeground=theme.ACCENT_TEXT if active else theme.TEXT,
                           padx=12, pady=4, cursor="hand2", highlightthickness=0, font=theme.fonts(self.win)["ui"])
        button.pack(side="left", padx=(0, 6))

    def build_chips(self) -> None:
        for child in self.chips.winfo_children():
            child.destroy()
        if self.group != "all" and not any(g["id"] == self.group for g in self.store.groups):
            self.group = "all"
        self._chip(T("all_snippets"), "all")
        for group in self.store.groups:
            self._chip(group["name"], group["id"])
        theme.button(self.chips, "＋ " + T("new_group"), self.add_group, "ghost", padx=10, pady=4).pack(side="left")
        if self.group != "all":
            theme.button(self.chips, "⋯", self.group_menu, "ghost", padx=10, pady=4).pack(side="left", padx=(6, 0))

    def select_group(self, gid: str) -> None:
        self.flush()
        self.group = gid
        self.reload()

    def add_group(self) -> None:
        name = NameDialog(self.win, T("new_group")).result
        if name:
            self.group = self.store.add_group(name)
            self.reload()

    def group_menu(self) -> None:
        menu = _menu(self.win)
        menu.add_command(label=T("rename"), command=self.rename_group)
        menu.add_command(label=T("delete"), foreground=theme.DANGER, command=self.delete_group)
        x, y = self.win.winfo_pointerx(), self.win.winfo_pointery()
        try:
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()

    def rename_group(self) -> None:
        name = NameDialog(self.win, T("rename"), self.store.group_name(self.group)).result
        if name:
            self.store.rename_group(self.group, name)
            self.reload()

    def delete_group(self) -> None:
        name = self.store.group_name(self.group)
        if messagebox.askyesno(T("delete"), T("delete_confirm", name=name), parent=self.win):
            self.store.delete_group(self.group)
            self.group = "all"
            self.reload()

    # ----------------------------------------------------------------- list
    def _clear_search(self) -> None:
        self.search_var.set("")
        if self._search_job:                 # the typing above must not trigger a second rebuild
            self.win.after_cancel(self._search_job)
            self._search_job = None

    def _search_changed(self) -> None:
        if self._search_job:
            self.win.after_cancel(self._search_job)
        self._search_job = self.win.after(200, self.reload)

    def reload(self) -> None:
        self._search_job = None
        self.flush()
        for card in list(self.cards.values()):
            card.frame.destroy()
        self.cards.clear()
        self.build_chips()
        for snippet in self.store.snippets(self.group, self.search_var.get()):
            self.cards[snippet["id"]] = Card(self, snippet)
        self.resize_list()
        self.canvas.yview_moveto(0)

    def new_snippet(self) -> None:
        sid = self.store.add_snippet(self.group)
        self._clear_search()
        self.reload()
        card = self.cards[sid]
        self.win.update_idletasks()
        self.resize_list()
        self.canvas.yview_moveto(1.0)
        card.text.focus_set()

    # ---------------------------------------------------------------- packs
    def pack_menu(self) -> None:
        menu = _menu(self.win)
        for name in packs.PACKS:
            menu.add_command(label=f"{name}  ({len(packs.PACKS[name])})", command=lambda n=name: self.add_pack(n))
        try:
            menu.tk_popup(self.win.winfo_pointerx(), self.win.winfo_pointery())
        finally:
            menu.grab_release()

    def add_pack(self, name: str) -> None:
        self.group = self.store.add_texts_group(name, packs.PACKS[name])
        self._clear_search()
        self.reload()
        self._show_update_status(T("pack_added", n=len(packs.PACKS[name]), name=name), theme.OK)
        self.win.after(5000, lambda: self._show_update_status())

    # ------------------------------------------------------- show / hide / misc
    def show(self) -> None:
        self.refresh_hint()
        self.refresh_extras()
        self.win.deiconify()
        self.win.lift()
        self.win.focus_force()

    def flush(self) -> None:
        for card in list(self.cards.values()):
            card.flush()

    def close(self) -> None:
        self.flush()
        self.app.main_closed()

    def destroy(self) -> None:
        self.flush()
        self.win.destroy()

    # --------------------------------------------------------------- updates
    def update_banner(self) -> None:
        for child in self.banner.winfo_children():
            child.destroy()
        notice = self.app.updates.notice()
        self.banner_label = None
        self._show_update_status()
        if notice is None:
            self.banner.grid_remove()
            return
        self.banner.grid()
        top = tk.Frame(self.banner, bg=BANNER_BG)
        top.pack(fill="x", padx=22, pady=(10, 4))
        text = T("upd_body", new=notice.version, cur=self.app.version)
        if self.app.deadline_text():
            text += "  " + T("upd_deadline", date=self.app.deadline_text())
        self.banner_label = tk.Label(top, text=text, bg=BANNER_BG, fg=theme.WARN, font=theme.fonts(self.win)["ui"],
                                     wraplength=max(180, self.win.winfo_width() - 360), justify="left", anchor="w")
        self.banner_label.pack(side="left")
        buttons = UpdateButtons(self.banner, self.app, notice, bg=BANNER_BG)
        row = tk.Frame(top, bg=BANNER_BG)
        row.pack(side="right")
        theme.button(row, T("details"), lambda: UpdateDialog(self.win, self.app, notice, self.app.deadline_text())
                     ).pack(side="left", padx=(0, 8))
        buttons.populate(row, compact=True)          # the banner keeps two buttons; the box has all three
        buttons.status.pack(fill="x", padx=22, pady=(0, 8))

    def _show_update_status(self, text: Optional[str] = None, color: str = theme.MUTED) -> None:
        if text is None:
            notice = self.app.updates.notice()
            if notice is not None:
                text, color = T("upd_status_new", new=notice.version), theme.WARN
            elif self.app.last_check_text():
                text = T("upd_status_ok")
            else:
                text = ""
        try:
            self.upd_status.configure(text=text, fg=color)
        except tk.TclError:
            pass

    def check_updates(self) -> None:
        self._show_update_status(T("checking"))

        def done(kind: str) -> None:
            try:
                if kind == "error":
                    self._show_update_status(T("upd_error"), theme.WARN)
                else:
                    self.update_banner()
            except tk.TclError:
                pass
        self.app.check_updates_now(done)

    def open_settings(self) -> None:
        SettingsDialog(self)


class SettingsDialog:
    """Six small tabs: General, Panel, Variables, Backup, Updates, About."""

    def __init__(self, main: MainWindow) -> None:
        self.main, self.app, self.store = main, main.app, main.app.store
        self.win = tk.Toplevel(main.win)
        self.win.title(T("settings"))
        self.win.configure(bg=theme.BG)
        self.win.resizable(False, False)
        self.hotkey = list(self.store.get("hotkey"))

        tabs = [("general", T("tab_general"), self._tab_general), ("panel", T("tab_panel"), self._tab_panel),
                ("variables", T("tab_variables"), self._tab_variables), ("backup", T("tab_backup"), self._tab_backup),
                ("updates", T("tab_updates"), self._tab_updates), ("about", T("tab_about"), self._tab_about)]
        bar = tk.Frame(self.win, bg=theme.BG)
        bar.grid(row=0, column=0, sticky="ew", padx=20, pady=(18, 10))
        body = tk.Frame(self.win, bg=theme.BG)
        body.grid(row=1, column=0, sticky="nsew", padx=24)
        body.columnconfigure(0, weight=1)
        self.frames: Dict[str, tk.Frame] = {}
        self.buttons: Dict[str, tk.Button] = {}
        for key, title, build in tabs:
            frame = tk.Frame(body, bg=theme.BG, width=470)
            frame.grid(row=0, column=0, sticky="nsew")
            frame.columnconfigure(1, weight=1)
            build(frame)
            self.frames[key] = frame
            button = tk.Button(bar, text=title, command=lambda k=key: self.select(k), relief="flat", bd=0, padx=11,
                               pady=5, cursor="hand2", highlightthickness=0, font=theme.fonts(self.win)["ui"])
            button.pack(side="left", padx=(0, 4))
            self.buttons[key] = button

        buttons = tk.Frame(self.win, bg=theme.BG)
        buttons.grid(row=2, column=0, padx=24, pady=(14, 22), sticky="e")
        theme.button(buttons, T("cancel"), self.win.destroy).pack(side="left", padx=(0, 8))
        theme.button(buttons, T("ok"), self._apply, "primary", padx=22).pack(side="left")
        self.select("general")
        theme.center_on(self.win, main.win)
        self.win.transient(main.win)
        self.win.grab_set()

    def select(self, key: str) -> None:
        self.frames[key].tkraise()
        for name, button in self.buttons.items():
            active = name == key
            button.configure(bg=theme.ACCENT if active else theme.CARD, fg=theme.ACCENT_TEXT if active else theme.TEXT,
                             activebackground=theme.ACCENT if active else theme.CARD_HOVER,
                             activeforeground=theme.ACCENT_TEXT if active else theme.TEXT)

    # ------------------------------------------------------------- general
    def _tab_general(self, f: tk.Frame) -> None:
        theme.label(f, T("hotkey")).grid(row=0, column=0, pady=(6, 10), sticky="w")
        cell = tk.Frame(f, bg=theme.BG)
        cell.grid(row=0, column=1, pady=(6, 10), sticky="ew")
        self.hotkey_label = theme.label(cell, winapi.hotkey_text(self.hotkey), "bold", fg=theme.ACCENT)
        self.hotkey_label.pack(side="left", padx=(16, 0))
        theme.button(cell, T("change"), self._record).pack(side="right")

        theme.label(f, T("language")).grid(row=1, column=0, pady=8, sticky="w")
        self.codes = ["auto"] + [code for code, _ in i18n.languages()]
        names = [T("auto")] + [name for _, name in i18n.languages()]
        current = self.store.get("language")
        self.lang_box = ttk.Combobox(f, state="readonly", values=names, width=24)
        self.lang_box.current(self.codes.index(current) if current in self.codes else 0)
        self.lang_box.grid(row=1, column=1, pady=8, padx=(16, 0), sticky="w")

        self.auto_var = tk.BooleanVar(value=winapi.autostart_enabled(config.APP_NAME))
        theme.check(f, T("autostart"), self.auto_var).grid(row=2, column=0, columnspan=2, pady=(8, 0), sticky="w")
        self.history_var = tk.BooleanVar(value=bool(self.store.get("history")))
        theme.check(f, T("history_setting"), self.history_var).grid(
            row=3, column=0, columnspan=2, pady=(4, 0), sticky="w")
        theme.label(f, T("history_note"), "small", fg=theme.MUTED, wraplength=440, justify="left").grid(
            row=4, column=0, columnspan=2, padx=(24, 0), sticky="w")
        theme.label(f, T("privacy"), "small", fg=theme.MUTED, wraplength=440, justify="left").grid(
            row=5, column=0, columnspan=2, pady=(18, 0), sticky="w")

    def _record(self) -> None:
        def done(keys: List[int]) -> None:
            self.hotkey = keys
            self.hotkey_label.configure(text=winapi.hotkey_text(keys))
        HotkeyRecorder(self.win, self.app, done)

    # --------------------------------------------------------------- panel
    def _combo(self, f: tk.Frame, row: int, label: str, names: List[str], index: int) -> ttk.Combobox:
        theme.label(f, label).grid(row=row, column=0, pady=6, sticky="w")
        box = ttk.Combobox(f, state="readonly", values=names, width=24)
        box.current(max(0, index))
        box.grid(row=row, column=1, pady=6, padx=(16, 0), sticky="w")
        return box

    def _tab_panel(self, f: tk.Frame) -> None:
        self.pos_codes = ["cursor", "center"]
        self.pos_box = self._combo(f, 0, T("position"), [T("pos_cursor"), T("pos_center")],
                                   self.pos_codes.index(self.store.get("position")) if self.store.get("position") in self.pos_codes else 0)
        self.copy_codes = ["right", "left"]
        self.copy_box = self._combo(f, 1, T("copy_with"), [T("right_click"), T("left_click")],
                                    self.copy_codes.index(self.store.get("copy_button")) if self.store.get("copy_button") in self.copy_codes else 0)
        self.group_codes = ["all"] + [g["id"] for g in self.store.groups]
        self.group_box = self._combo(f, 2, T("panel_shows"), [T("all_snippets")] + [g["name"] for g in self.store.groups],
                                     self.group_codes.index(self.store.active_group))
        self.order_codes = ["mine", "used"]
        self.order_box = self._combo(f, 3, T("panel_order"), [T("order_mine"), T("order_used")],
                                     self.order_codes.index(self.store.get("panel_order")) if self.store.get("panel_order") in self.order_codes else 0)
        self.width_var = tk.IntVar(value=int(self.store.get("panel_width")))
        theme.label(f, T("panel_width")).grid(row=4, column=0, pady=6, sticky="w")
        _spin(f, self.width_var, 280, 700, 20).grid(row=4, column=1, pady=6, padx=(16, 0), sticky="w")
        self.delay_var = tk.IntVar(value=int(self.store.get("hold_ms")))
        theme.label(f, T("hold_delay")).grid(row=5, column=0, pady=6, sticky="w")
        _spin(f, self.delay_var, 50, 600, 10).grid(row=5, column=1, pady=6, padx=(16, 0), sticky="w")
        self.clear_var = tk.IntVar(value=int(self.store.get("clear_after")))
        theme.label(f, T("clear_after"), wraplength=250, justify="left").grid(row=6, column=0, pady=6, sticky="w")
        _spin(f, self.clear_var, 0, 600, 5).grid(row=6, column=1, pady=6, padx=(16, 0), sticky="w")
        self.hint_var = tk.BooleanVar(value=bool(self.store.get("show_hint")))
        theme.check(f, T("show_hint"), self.hint_var).grid(row=7, column=0, columnspan=2, pady=(8, 0), sticky="w")
        self.digits_var = tk.BooleanVar(value=bool(self.store.get("number_keys")))
        theme.check(f, T("number_keys"), self.digits_var).grid(row=8, column=0, columnspan=2, pady=(4, 0), sticky="w")
        theme.label(f, T("number_keys_note"), "small", fg=theme.MUTED, wraplength=440, justify="left").grid(
            row=9, column=0, columnspan=2, padx=(24, 0), sticky="w")
        self.fullscreen_var = tk.BooleanVar(value=bool(self.store.get("skip_fullscreen")))
        theme.check(f, T("skip_fullscreen"), self.fullscreen_var).grid(
            row=10, column=0, columnspan=2, pady=(8, 0), sticky="w")
        theme.label(f, T("ignore_apps"), wraplength=250, justify="left").grid(row=11, column=0, pady=6, sticky="w")
        self.ignore_var = tk.StringVar(value=str(self.store.get("ignore_apps") or ""))
        theme.entry(f, self.ignore_var, width=30).grid(row=11, column=1, pady=6, padx=(16, 0), sticky="w", ipady=3)
        theme.button(f, T("preview_panel"), self.app.preview_panel).grid(row=12, column=0, columnspan=2, pady=(10, 0), sticky="w")

    # ----------------------------------------------------------- variables
    def _tab_variables(self, f: tk.Frame) -> None:
        theme.label(f, T("variables_hint"), "small", fg=theme.MUTED, wraplength=440, justify="left").grid(
            row=0, column=0, columnspan=2, pady=(6, 10), sticky="w")
        self.vars_text = tk.Text(f, width=52, height=10, bg=theme.CARD, fg=theme.TEXT, insertbackground=theme.TEXT,
                                 relief="flat", highlightthickness=1, highlightbackground=theme.BORDER,
                                 highlightcolor=theme.ACCENT, font=theme.fonts(self.win)["mono"], padx=10, pady=8)
        self.vars_text.grid(row=1, column=0, columnspan=2, sticky="ew")
        self.vars_text.insert("1.0", "\n".join(f"{k} = {v}" for k, v in self.store.variables.items()))
        theme.label(f, T("variables_builtin"), "small", fg=theme.MUTED, wraplength=440, justify="left").grid(
            row=2, column=0, columnspan=2, pady=(10, 0), sticky="w")

    def _read_variables(self) -> Dict[str, str]:
        values: Dict[str, str] = {}
        for line in self.vars_text.get("1.0", "end").splitlines():
            if "=" in line:
                name, _, value = line.partition("=")
                if name.strip():
                    values[name.strip()] = value.strip()
        return values

    # -------------------------------------------------------------- backup
    def _tab_backup(self, f: tk.Frame) -> None:
        theme.label(f, T("backup_hint"), "small", fg=theme.MUTED, wraplength=440, justify="left").grid(
            row=0, column=0, columnspan=2, pady=(6, 14), sticky="w")
        row = tk.Frame(f, bg=theme.BG)
        row.grid(row=1, column=0, columnspan=2, sticky="w")
        theme.button(row, T("export_"), self._export).pack(side="left", padx=(0, 8))
        theme.button(row, T("import_"), self._import).pack(side="left")
        theme.label(f, T("backup_auto"), "small", fg=theme.MUTED, wraplength=440, justify="left").grid(
            row=2, column=0, columnspan=2, pady=(16, 6), sticky="w")
        theme.button(f, T("open_backups"), self._open_backups).grid(row=3, column=0, columnspan=2, sticky="w")
        self.backup_status = theme.label(f, "", "small", fg=theme.MUTED, wraplength=440, justify="left")
        self.backup_status.grid(row=4, column=0, columnspan=2, pady=(12, 0), sticky="w")

    def _export(self) -> None:
        self.main.flush()
        path = filedialog.asksaveasfilename(parent=self.win, defaultextension=".json", initialfile="holdpaste-snippets.json",
                                            filetypes=[("JSON", "*.json")])
        if path:
            self.store.export_to(Path(path))
            self.backup_status.configure(text="✓  " + path, fg=theme.OK)

    def _open_backups(self) -> None:
        folder = self.store.backup_dir()
        try:
            folder.mkdir(parents=True, exist_ok=True)
            if winapi.IS_WIN:
                os.startfile(str(folder))                       # type: ignore[attr-defined]
            else:
                webbrowser.open(folder.as_uri())
        except OSError:
            pass

    def _import(self) -> None:
        path = filedialog.askopenfilename(parent=self.win, filetypes=[
            ("HoldPaste, CSV, text", "*.json *.csv *.txt"), ("JSON", "*.json"), ("CSV", "*.csv"), ("Text", "*.txt")])
        if not path:
            return
        try:
            count = self.store.import_any(Path(path))
        except Exception:
            self.backup_status.configure(text=T("import_fail"), fg=theme.WARN)
            return
        self.backup_status.configure(text=T("import_ok", n=count), fg=theme.OK)
        self.main.reload()

    # ------------------------------------------------------------- updates
    def _tab_updates(self, f: tk.Frame) -> None:
        self.upd_title = theme.label(f, "", "bold", wraplength=440, justify="left")
        self.upd_title.grid(row=0, column=0, columnspan=2, pady=(6, 2), sticky="w")
        self.upd_last = theme.label(f, "", "small", fg=theme.MUTED)
        self.upd_last.grid(row=1, column=0, columnspan=2, sticky="w")
        row = tk.Frame(f, bg=theme.BG)
        row.grid(row=2, column=0, columnspan=2, pady=(12, 0), sticky="w")
        self.upd_check = theme.button(row, "⟳  " + T("check_now"), self._check)
        self.upd_check.pack(side="left", padx=(0, 8))
        self.upd_actions = tk.Frame(row, bg=theme.BG)
        self.upd_actions.pack(side="left")
        self.upd_extra = tk.Frame(f, bg=theme.BG)
        self.upd_extra.grid(row=3, column=0, columnspan=2, sticky="w")
        theme.label(f, T("upd_policy"), "small", fg=theme.MUTED, wraplength=440, justify="left").grid(
            row=4, column=0, columnspan=2, pady=(18, 0), sticky="w")
        self._refresh_updates()

    # --------------------------------------------------------------- about
    def _tab_about(self, f: tk.Frame) -> None:
        theme.label(f, f"{config.APP_NAME} {config.VERSION}", "title").grid(row=0, column=0, columnspan=2, pady=(6, 2), sticky="w")
        theme.label(f, T("about_desc"), wraplength=440, justify="left").grid(row=1, column=0, columnspan=2, sticky="w")
        theme.label(f, T("about_free"), "small", fg=theme.MUTED, wraplength=440, justify="left").grid(
            row=2, column=0, columnspan=2, pady=(8, 0), sticky="w")
        links = tk.Frame(f, bg=theme.BG)
        links.grid(row=3, column=0, columnspan=2, pady=(16, 0), sticky="w")
        theme.button(links, T("open_project"), lambda: webbrowser.open(config.HOMEPAGE)).pack(side="left", padx=(0, 8))
        theme.button(links, T("report_problem"),
                     lambda: webbrowser.open(config.HOMEPAGE + "/issues/new/choose")).pack(side="left")
        tools = tk.Frame(f, bg=theme.BG)
        tools.grid(row=4, column=0, columnspan=2, pady=(10, 0), sticky="w")
        theme.button(tools, T("copy_diagnostics"), self._copy_diagnostics).pack(side="left", padx=(0, 8))
        theme.button(tools, T("open_data_folder"), self._open_data_folder).pack(side="left")
        self.about_status = theme.label(f, "", "small", fg=theme.OK)
        self.about_status.grid(row=5, column=0, columnspan=2, pady=(10, 0), sticky="w")

    def _copy_diagnostics(self) -> None:
        text = diagnostics.report(self.store, winapi.hotkey_text(self.store.get("hotkey")))
        if winapi.IS_WIN:
            winapi.set_clipboard_text(text)
        else:
            self.win.clipboard_clear()
            self.win.clipboard_append(text)
        self.app.watcher.ignore_current()
        self.about_status.configure(text="✓  " + T("diagnostics_copied"))

    def _open_data_folder(self) -> None:
        folder = data_dir()
        try:
            folder.mkdir(parents=True, exist_ok=True)
            if winapi.IS_WIN:
                os.startfile(str(folder))                       # type: ignore[attr-defined]
            else:
                webbrowser.open(folder.as_uri())
        except OSError:
            pass

    def _refresh_updates(self) -> None:
        notice = self.app.updates.notice()
        for child in list(self.upd_actions.winfo_children()) + list(self.upd_extra.winfo_children()):
            child.destroy()
        last = self.app.last_check_text()
        self.upd_last.configure(text=T("upd_last", when=last) if last else "")
        if notice is None:
            self.upd_title.configure(text=T("upd_status_ok") if last else T("upd_never"), fg=theme.TEXT)
            return
        title = T("upd_status_new", new=notice.version)
        if self.app.deadline_text():
            title += "  " + T("upd_deadline", date=self.app.deadline_text())
        self.upd_title.configure(text=title, fg=theme.WARN)
        buttons = UpdateButtons(self.upd_extra, self.app, notice)
        buttons.populate(self.upd_actions)
        buttons.status.pack(anchor="w", pady=(10, 0))
        if notice.notes:
            tk.Label(self.upd_extra, text=notice.notes, fg=theme.TEXT, bg=theme.CARD, justify="left", anchor="nw",
                     wraplength=420, padx=12, pady=10, font=theme.fonts(self.win)["ui"]).pack(fill="x", pady=(12, 0))

    def _check(self) -> None:
        self.upd_check.configure(state="disabled")
        self.upd_title.configure(text=T("checking"), fg=theme.MUTED)

        def done(kind: str) -> None:
            try:
                self.upd_check.configure(state="normal")
                self._refresh_updates()
                if kind == "error":
                    self.upd_title.configure(text=T("upd_error"), fg=theme.WARN)
            except tk.TclError:
                pass
        self.app.check_updates_now(done)

    # --------------------------------------------------------------- apply
    def _apply(self) -> None:
        language = self.codes[self.lang_box.current()]
        changed = language != self.store.get("language")
        settings = self.store.data["settings"]
        settings["hotkey"] = self.hotkey
        settings["language"] = language
        settings["position"] = self.pos_codes[self.pos_box.current()]
        settings["copy_button"] = self.copy_codes[self.copy_box.current()]
        settings["panel_order"] = self.order_codes[self.order_box.current()]
        settings["panel_width"] = _int(self.width_var, 400, 280, 700)
        settings["hold_ms"] = _int(self.delay_var, 150, 50, 600)
        settings["clear_after"] = _int(self.clear_var, 30, 0, 600)
        settings["show_hint"] = bool(self.hint_var.get())
        settings["number_keys"] = bool(self.digits_var.get())
        settings["skip_fullscreen"] = bool(self.fullscreen_var.get())
        settings["ignore_apps"] = self.ignore_var.get().strip()[:300]
        settings["history"] = bool(self.history_var.get())
        self.store.data["active_group"] = self.group_codes[self.group_box.current()]
        self.store.set_variables(self._read_variables())
        self.store.save()
        self.app.set_autostart(bool(self.auto_var.get()))
        self.app.apply_history_setting()
        self.win.destroy()
        if changed:
            self.app.apply_language()
        else:
            self.main.refresh_hint()

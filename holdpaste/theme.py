"""Colors, fonts and a few styled widgets shared by every window."""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from typing import Callable, Dict

BG = "#14161b"
SURFACE = "#1b1e25"
CARD = "#232731"
CARD_HOVER = "#2c3240"
BORDER = "#323846"
TEXT = "#e9ebf1"
MUTED = "#8b93a5"
ACCENT = "#7c9cff"
ACCENT_HOVER = "#98b0ff"
ACCENT_TEXT = "#0d1220"
OK = "#4cc38a"
WARN = "#f2b84b"
DANGER = "#ef6b68"

UI_FONT = "Segoe UI"
MONO_FONT = "Consolas"

_fonts: Dict[str, tkfont.Font] = {}


def fonts(root: tk.Misc) -> Dict[str, tkfont.Font]:
    if not _fonts:
        _fonts["ui"] = tkfont.Font(root, family=UI_FONT, size=10)
        _fonts["bold"] = tkfont.Font(root, family=UI_FONT, size=10, weight="bold")
        _fonts["small"] = tkfont.Font(root, family=UI_FONT, size=9)
        _fonts["title"] = tkfont.Font(root, family=UI_FONT, size=14, weight="bold")
        _fonts["mono"] = tkfont.Font(root, family=MONO_FONT, size=10)
        _fonts["mono_small"] = tkfont.Font(root, family=MONO_FONT, size=9)
    return _fonts


def apply(root: tk.Tk) -> None:
    """Dark look for the ttk widgets (combobox, scrollbar) and the classic ones."""
    fonts(root)
    root.configure(bg=BG)
    root.option_add("*Font", _fonts["ui"])
    root.option_add("*TCombobox*Listbox.background", CARD)
    root.option_add("*TCombobox*Listbox.foreground", TEXT)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT)
    root.option_add("*TCombobox*Listbox.selectForeground", ACCENT_TEXT)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("TCombobox", fieldbackground=CARD, background=CARD, foreground=TEXT,
                    arrowcolor=MUTED, bordercolor=BORDER, lightcolor=CARD, darkcolor=CARD,
                    selectbackground=CARD, selectforeground=TEXT, padding=5)
    style.map("TCombobox", fieldbackground=[("readonly", CARD)], foreground=[("readonly", TEXT)],
              background=[("active", CARD_HOVER)])
    style.configure("Vertical.TScrollbar", background=CARD_HOVER, troughcolor=SURFACE,
                    bordercolor=SURFACE, arrowcolor=MUTED, lightcolor=CARD_HOVER,
                    darkcolor=CARD_HOVER, relief="flat")


def button(parent: tk.Misc, text: str, command: Callable[[], None], kind: str = "ghost",
           padx: int = 14, pady: int = 6) -> tk.Button:
    colors = {"primary": (ACCENT, ACCENT_TEXT, ACCENT_HOVER),
              "ghost": (CARD, TEXT, CARD_HOVER),
              "danger": (CARD, DANGER, CARD_HOVER)}
    bg, fg, hover = colors[kind]
    widget = tk.Button(parent, text=text, command=command, bg=bg, fg=fg, activebackground=hover,
                       activeforeground=fg, relief="flat", bd=0, padx=padx, pady=pady,
                       cursor="hand2", highlightthickness=0, font=_fonts.get("ui"))
    widget.bind("<Enter>", lambda _e: widget.configure(bg=hover))
    widget.bind("<Leave>", lambda _e: widget.configure(bg=bg))
    return widget


def entry(parent: tk.Misc, textvariable=None, width: int = 20) -> tk.Entry:
    return tk.Entry(parent, textvariable=textvariable, width=width, bg=CARD, fg=TEXT,
                    insertbackground=TEXT, relief="flat", highlightthickness=1,
                    highlightbackground=BORDER, highlightcolor=ACCENT, font=_fonts.get("ui"))


def label(parent: tk.Misc, text: str = "", kind: str = "ui", fg: str = TEXT, bg: str = BG,
          **options) -> tk.Label:
    return tk.Label(parent, text=text, fg=fg, bg=bg, font=_fonts[kind], **options)


def check(parent: tk.Misc, text: str, variable: tk.Variable, command=None, bg: str = BG) -> tk.Checkbutton:
    return tk.Checkbutton(parent, text=text, variable=variable, command=command, bg=bg, fg=TEXT,
                          activebackground=bg, activeforeground=TEXT, selectcolor=CARD,
                          relief="flat", bd=0, highlightthickness=0, anchor="w", justify="left",
                          cursor="hand2", font=_fonts["ui"])


def center_on(window: tk.Toplevel, parent: tk.Misc) -> None:
    window.update_idletasks()
    w, h = window.winfo_reqwidth(), window.winfo_reqheight()
    try:
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        pw, ph = parent.winfo_width(), parent.winfo_height()
        x, y = px + (pw - w) // 2, py + (ph - h) // 2
    except tk.TclError:
        x = (window.winfo_screenwidth() - w) // 2
        y = (window.winfo_screenheight() - h) // 2
    window.geometry(f"+{max(0, x)}+{max(0, y)}")

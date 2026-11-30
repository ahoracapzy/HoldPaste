"""The window that appears while the hotkey is held: all your snippets, in full.

It never takes keyboard focus, so the app you are working in keeps it. Right-click a
snippet to copy it; when you let go of the keys the panel disappears.
"""
from __future__ import annotations

import tkinter as tk
from typing import Optional, Tuple

from . import config, theme, winapi
from .i18n import T

MAX_LINES = 8          # long snippets are cut after this many lines in the panel
MAX_CHARS = 600
SCREEN_SHARE = 0.72    # the panel never grows taller than this part of the screen


class HoldPanel:
    def __init__(self, app) -> None:
        self.app = app
        self.store = app.store
        self.visible = False
        self._flash_job: Optional[str] = None
        self._status_job: Optional[str] = None
        self._cards: list = []          # (snippet, card) in the order shown, for the 1-9 keys

        self.win = tk.Toplevel(app.root)
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.configure(bg=theme.BORDER)
        self.win.attributes("-topmost", True)
        fonts = theme.fonts(app.root)

        self.shell = tk.Frame(self.win, bg=theme.BG)
        self.shell.pack(fill="both", expand=True, padx=1, pady=1)
        self.canvas = tk.Canvas(self.shell, bg=theme.BG, highlightthickness=0, bd=0,
                                yscrollincrement=24)
        self.canvas.pack(fill="x", pady=(10, 0))
        self.inner = tk.Frame(self.canvas, bg=theme.BG)
        self._inner_id = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.footer = tk.Label(self.shell, fg=theme.MUTED, bg=theme.BG, font=fonts["small"],
                               anchor="w", justify="left", padx=14, pady=9)
        self.footer.pack(fill="x")
        self._bind_wheel(self.canvas)
        self._bind_wheel(self.inner)

    # ------------------------------------------------------------ lifecycle
    def prime(self) -> None:
        """Create the real window once, off screen, and mark it as never-focus."""
        try:
            self.win.geometry("200x80+-3000+-3000")
            self.win.deiconify()
            self.win.update_idletasks()
            winapi.style_overlay(self.win)
            self.win.withdraw()
        except tk.TclError:
            pass

    def show(self) -> None:
        if self.visible:
            return
        self._rebuild()
        width, height = self._layout()
        x, y = self._place(width, height)
        self.win.geometry(f"{width}x{height}+{x}+{y}")
        self.win.deiconify()
        self.win.attributes("-topmost", True)
        self.win.lift()
        self.visible = True

    def hide(self) -> None:
        if not self.visible:
            return
        for job in (self._flash_job, self._status_job):
            if job:
                try:
                    self.win.after_cancel(job)
                except tk.TclError:
                    pass
        self._flash_job = self._status_job = None
        self.win.withdraw()
        self.visible = False

    # --------------------------------------------------------------- content
    def _scale(self) -> float:
        try:
            return max(1.0, self.win.winfo_fpixels("1i") / 96.0)
        except tk.TclError:
            return 1.0

    def _shown_text(self, snippet) -> str:
        if snippet.get("sensitive"):
            return "••••••••••••"
        if snippet.get("raw"):                                              # a recent copy: shown exactly as copied
            text = (snippet.get("text") or "").strip()
        else:
            text, _missing = self.store.render(snippet.get("text") or "")   # no clipboard in a preview
            text = text.strip()
        lines = text.splitlines()
        clipped = len(lines) > MAX_LINES or len(text) > MAX_CHARS
        text = "\n".join(lines[:MAX_LINES])[:MAX_CHARS]
        return text + ("\n…" if clipped else "")

    def _rebuild(self) -> None:
        for child in self.inner.winfo_children():
            child.destroy()
        fonts = theme.fonts(self.app.root)
        self._width = max(280, int(self.store.get("panel_width") * self._scale()))
        wrap = self._width - 60
        sequence = "<Button-3>" if self.store.get("copy_button") == "right" else "<Button-1>"
        self._set_hint()

        items = [s for s in self.store.snippets(self.store.active_group) if (s.get("text") or "").strip()]
        if self.store.get("panel_order") == "used":
            items.sort(key=lambda s: -int(s.get("uses", 0)))      # stable: ties keep your own order
        if not items:
            note = tk.Label(self.inner, text=T("panel_empty"), fg=theme.MUTED, bg=theme.BG,
                            font=fonts["ui"], wraplength=wrap, justify="left", pady=14)
            note.pack(fill="x", padx=14)
        self._cards = []
        numbered = bool(self.store.get("number_keys"))
        for index, snippet in enumerate(items):
            self._make_card(snippet, sequence, wrap, fonts, index + 1 if numbered and index < 9 else 0)
        if self.store.get("history"):
            recent = self.app.history.items(config.HISTORY_IN_PANEL)
            if recent:
                title = tk.Label(self.inner, text=T("recent_title"), fg=theme.MUTED, bg=theme.BG,
                                 font=fonts["small"], anchor="w")
                title.pack(fill="x", padx=14, pady=(6, 4))
                self._bind_wheel(title)
                for text in recent:
                    self._make_card({"text": text, "raw": True}, sequence, wrap, fonts)

    def copy_nth(self, number: int) -> None:
        """Copy the number-th text shown (1-9). Used by the optional number keys."""
        if self.visible and 1 <= number <= len(self._cards):
            snippet, card = self._cards[number - 1]
            self._copy(snippet, card)

    def _make_card(self, snippet, sequence: str, wrap: int, fonts, number: int = 0) -> None:
        card = tk.Frame(self.inner, bg=theme.CARD, highlightthickness=1,
                        highlightbackground=theme.BORDER, cursor="hand2")
        card.pack(fill="x", padx=10, pady=(0, 6))
        if not snippet.get("raw"):
            self._cards.append((snippet, card))        # only your own texts get the 1-9 keys
        parts = [card]
        if number:
            badge = tk.Label(card, text=str(number), fg=theme.ACCENT, bg=theme.CARD,
                             font=fonts["small"], width=2)
            badge.pack(side="left", padx=(8, 0))
            parts.append(badge)
            wrap -= 30
        body = tk.Label(card, text=self._shown_text(snippet), fg=theme.TEXT, bg=theme.CARD,
                        font=fonts["ui"], anchor="w", justify="left", wraplength=wrap)
        body.pack(side="left", fill="x", expand=True, padx=12, pady=10)
        parts.append(body)

        def paint(color: str) -> None:
            for part in parts:
                part.configure(bg=color)

        for part in parts:
            part.bind("<Enter>", lambda _e: paint(theme.CARD_HOVER))
            part.bind("<Leave>", lambda _e: paint(theme.CARD))
            part.bind(sequence, lambda _e, s=snippet, c=card: self._copy(s, c))
            self._bind_wheel(part)

    def _copy(self, snippet, card: tk.Frame) -> None:
        # a text with {{ask:...}} first opens a small question box, so this finishes a moment later
        self.app.copy_snippet_async(snippet, lambda ok, missing: self._copied(card, ok, missing))

    def _copied(self, card: tk.Frame, ok: bool, missing: list) -> None:
        try:
            card.configure(highlightbackground=theme.OK if ok else theme.DANGER)
            if self._flash_job:
                self.win.after_cancel(self._flash_job)
            self._flash_job = self.win.after(900, lambda: self._unflash(card))
            if ok and missing:
                self._status(T("copied_missing", name=missing[0]), theme.WARN)
            elif ok:
                self._status("✓  " + T("copied"), theme.OK)
        except tk.TclError:
            pass

    def _unflash(self, card: tk.Frame) -> None:
        try:
            card.configure(highlightbackground=theme.BORDER)
        except tk.TclError:
            pass

    def _set_hint(self) -> None:
        if self.store.get("show_hint"):
            key = "panel_hint" if self.store.get("copy_button") == "right" else "panel_hint_left"
            self.footer.configure(text=T(key), fg=theme.MUTED)
        else:
            self.footer.configure(text="")

    def _status(self, text: str, color: str) -> None:
        self.footer.configure(text=text, fg=color)
        if self._status_job:
            self.win.after_cancel(self._status_job)
        self._status_job = self.win.after(1600, self._set_hint)

    # ---------------------------------------------------------- size & place
    def _area(self) -> Tuple[int, int, int, int]:
        cx, cy = self.win.winfo_pointerx(), self.win.winfo_pointery()
        return winapi.work_area(cx, cy) or (0, 0, self.win.winfo_screenwidth(), self.win.winfo_screenheight())

    def _layout(self) -> Tuple[int, int]:
        inner_w = self._width - 2
        self.inner.update_idletasks()
        content_h = max(self.inner.winfo_reqheight(), 1)
        _l, top, _r, bottom = self._area()
        limit = int((bottom - top) * SCREEN_SHARE)
        canvas_h = min(content_h, max(limit, 120))
        self.canvas.configure(width=inner_w, height=canvas_h, scrollregion=(0, 0, inner_w, content_h))
        self.canvas.itemconfigure(self._inner_id, width=inner_w)
        self.canvas.yview_moveto(0)
        self.win.update_idletasks()
        return self._width, self.shell.winfo_reqheight() + 2

    def _place(self, width: int, height: int) -> Tuple[int, int]:
        cx, cy = self.win.winfo_pointerx(), self.win.winfo_pointery()
        left, top, right, bottom = self._area()
        if self.store.get("position") == "center":
            return left + (right - left - width) // 2, top + (bottom - top - height) // 2
        gap = int(16 * self._scale())
        x, y = cx + gap, cy + gap
        if x + width > right:
            x = cx - width - gap
        if y + height > bottom:
            y = cy - height - gap
        return max(left, min(x, right - width)), max(top, min(y, bottom - height))

    # ---------------------------------------------------------------- wheel
    def _bind_wheel(self, widget: tk.Misc) -> None:
        widget.bind("<MouseWheel>", self._on_wheel, add="+")
        widget.bind("<Button-4>", lambda e: self._scroll(-1), add="+")
        widget.bind("<Button-5>", lambda e: self._scroll(1), add="+")

    def _on_wheel(self, event) -> None:
        self._scroll(-1 if event.delta > 0 else 1)

    def _scroll(self, step: int) -> None:
        try:
            first, last = self.canvas.yview()
            if first > 0.0 or last < 1.0:
                self.canvas.yview_scroll(step * 2, "units")
        except tk.TclError:
            pass

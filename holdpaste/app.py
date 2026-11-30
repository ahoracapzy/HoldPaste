"""Wires everything together: hotkey watching, the panel, windows, tray and updates."""
from __future__ import annotations

import queue
import sys
import threading
import time
import tkinter as tk
import webbrowser
from typing import Callable, Dict, Optional, Tuple

from . import config, diagnostics, i18n, icon, selfupdate, theme, updater, winapi
from .dialogs import AskDialog, LockedWindow, RecentDialog, UpdateDialog, Welcome
from .history import ClipboardHistory, ClipboardWatcher
from .i18n import T
from .mainwin import MainWindow
from .panel import HoldPanel
from .store import Store
from .tray import Tray

POLL_MS = 30


class App:
    version = config.VERSION

    def __init__(self, background: bool = False, selftest: str = "") -> None:
        self.started = time.perf_counter()
        self.background = background
        self.selftest = selftest
        self.recording = False
        self.store = Store()
        i18n.set_language(self.store.get("language"))
        self.updates = updater.UpdateManager(self.store, config.VERSION, i18n.current)

        winapi.set_dpi_aware()
        winapi.set_app_id("HoldPaste.App")
        self.root = tk.Tk()
        diagnostics.install(self.root)
        self.root.withdraw()
        self.root.title(config.APP_NAME)
        theme.apply(self.root)
        encoded = icon.png_base64(64)
        self.icon_image = tk.PhotoImage(data=encoded) if encoded else None
        if self.icon_image is not None:
            self.root.iconphoto(True, self.icon_image)

        self.queue: "queue.Queue[Callable[[], None]]" = queue.Queue()
        self.main: Optional[MainWindow] = None
        self.locked_window: Optional[LockedWindow] = None
        self.recent_window: Optional[RecentDialog] = None
        self.history = ClipboardHistory()
        self.watcher = ClipboardWatcher(
            self.history, winapi.clipboard_sequence,
            lambda: winapi.read_clipboard_text(config.HISTORY_MAX_CHARS + 1, tries=3),
            winapi.clipboard_is_private)
        self.panel = HoldPanel(self)
        self.panel.prime()
        self.tray = Tray(self)

        self._state = "idle"          # idle | arming | shown | blocked
        self._armed_at = 0.0
        self._digits_down: set = set()
        self._fetching = False
        self._last_update_check = 0.0
        self._clear_job: Optional[str] = None
        self._quitting = False

    # ------------------------------------------------------------------ run
    def run(self, instance: winapi.SingleInstance) -> None:
        self.instance = instance
        self.tray.start()
        first = not self.store.get("onboarded")
        if not self.background or first or not self.tray.ok:
            self.show_main()
        if first and self.main is not None:
            self.root.after(300, lambda: Welcome(self.main.win, self))
        self.root.after(1500, self._update_tick)
        self.root.after(POLL_MS, self._poll)
        if self.selftest:
            self.root.after(1200, self._finish_selftest)
        self.root.mainloop()

    def _finish_selftest(self) -> None:
        """Used by the build script: prove the built exe can start, then write a line and quit."""
        seconds = time.perf_counter() - self.started
        try:
            with open(self.selftest, "w", encoding="utf-8") as handle:
                handle.write(f"ok version={config.VERSION} tray={'yes' if self.tray.ok else 'no'} "
                             f"main_window={'yes' if self.main is not None else 'no'} "
                             f"start_seconds={seconds - 1.2:.2f}\n")
        finally:
            self.quit()

    def post(self, job: Callable[[], None]) -> None:
        """Safe to call from any thread: run `job` on the main thread."""
        self.queue.put(job)

    # --------------------------------------------------------------- hotkey
    def _poll(self) -> None:
        if self._quitting:
            return
        try:
            while True:
                self.queue.get_nowait()()
        except queue.Empty:
            pass
        if self.instance.show_requested():
            self.show_main()
        self._watch_keys()
        if self.store.get("history"):
            self.watcher.tick()
        self.root.after(POLL_MS, self._poll)

    def _active(self) -> bool:
        if self.store.get("paused") or self.recording or self.updates.locked():
            return False
        return not self._foreground_blocked()

    def _foreground_blocked(self) -> bool:
        """True when the program in front is one where the hotkey must stay quiet (games, remote desktop)."""
        ignored = winapi.parse_app_list(str(self.store.get("ignore_apps") or ""))
        skip_fullscreen = bool(self.store.get("skip_fullscreen"))
        if not ignored and not skip_fullscreen:
            return False
        info = winapi.foreground_info()
        if info is None:
            return False
        name, fullscreen = info
        return name in ignored or (skip_fullscreen and fullscreen)

    def _hold_ms(self, keys) -> int:
        return int(self.store.get("hold_ms")) if len(keys) > 1 else winapi.SINGLE_KEY_HOLD_MS

    def _watch_keys(self) -> None:
        keys = [int(k) for k in self.store.get("hotkey")]
        held = bool(keys) and all(winapi.key_down(vk) for vk in keys)
        if not held or not self._active():
            if self._state == "shown":
                self.panel.hide()
            self._state = "idle"
            self._digits_down = set()
            return
        if self._state == "shown":
            self._watch_digits()
            return
        now = time.monotonic()
        if self._state == "idle":
            self._state, self._armed_at = "arming", now
        elif self._state == "arming":
            if winapi.pressed_keys(ignore=keys) - set(keys):
                self._state = "blocked"       # another key was pressed: this was a shortcut
            elif (now - self._armed_at) * 1000 >= self._hold_ms(keys):
                self.panel.show()
                self._state = "shown"

    def _watch_digits(self) -> None:
        """Opt-in: while the panel is open, pressing 1-9 copies that text (only these nine keys are read)."""
        if not self.store.get("number_keys"):
            return
        down = winapi.digits_down()
        for number in sorted(down - self._digits_down):
            self.panel.copy_nth(number)
        self._digits_down = down

    def preview_panel(self, seconds: int = 10) -> None:
        """Show the panel for a few seconds without holding any key (for a look or a screenshot)."""
        self.panel.show()
        self.root.after(seconds * 1000, self._end_preview)

    def _end_preview(self) -> None:
        if self._state != "shown":          # a real hold is in progress: leave it alone
            self.panel.hide()

    # ---------------------------------------------------------------- copy
    def copy_snippet(self, snippet, answers: Optional[Dict[str, str]] = None) -> Tuple[bool, list]:
        """Put a snippet on the clipboard. `answers` fills its {{ask:...}} fields.
        A snippet marked {"raw": True} (a recent copy) is copied exactly as it is."""
        if snippet.get("raw"):
            text, missing = snippet.get("text") or "", []
        else:
            text, missing = self.store.render(snippet.get("text") or "", clipboard=self._clipboard_text,
                                              answers=answers)
        private = bool(snippet.get("sensitive"))
        if winapi.IS_WIN:
            ok = winapi.set_clipboard_text(text, private)
        else:
            self.root.clipboard_clear()
            self.root.clipboard_append(text)
            ok = True
        if ok:
            self.watcher.ignore_current()          # our own copy never goes into the recent copies
            if snippet.get("id"):
                self.store.record_copy(snippet["id"], len(text))
            if private:
                self._schedule_clear()
        return ok, missing

    def copy_snippet_async(self, snippet, done: Optional[Callable[[bool, list], None]] = None) -> None:
        """Like copy_snippet, but first asks for the {{ask:...}} values when the text has any.
        `done(ok, missing)` is called after the copy; it is not called if the question box is cancelled."""
        asks = [] if snippet.get("raw") else self.store.find_asks(snippet.get("text") or "")
        if not asks:
            ok, missing = self.copy_snippet(snippet)
            if done is not None:
                done(ok, missing)
            return
        previous = winapi.foreground_window()

        def answered(answers: Optional[Dict[str, str]]) -> None:
            winapi.focus_window(previous)                  # back to the app you were typing in
            if answers is None:
                return
            ok, missing = self.copy_snippet(snippet, answers)
            if done is not None:
                done(ok, missing)

        AskDialog(self.root, asks, answered)

    # ------------------------------------------------------- recent copies
    def apply_history_setting(self) -> None:
        """Called when the "remember recent copies" setting is saved."""
        if self.store.get("history"):
            self.watcher.ignore_current()       # what is on the clipboard right now is not recorded
        else:
            self.history.clear()
        if self.main is not None:
            self.main.refresh_extras()
        self.tray.refresh()

    def show_recent(self) -> None:
        if self.recent_window is not None and self.recent_window.exists():
            self.recent_window.refresh()
            self.recent_window.win.lift()
            return
        self.recent_window = RecentDialog(self)

    def clear_history(self) -> None:
        self.history.clear()
        if self.recent_window is not None and self.recent_window.exists():
            self.recent_window.refresh()

    def _clipboard_text(self) -> str:
        if winapi.IS_WIN:
            return winapi.get_clipboard_text()
        try:
            return self.root.clipboard_get()
        except tk.TclError:
            return ""

    def save_clipboard(self) -> None:
        """Tray: keep whatever text is on the clipboard as a new snippet in the current group."""
        if winapi.clipboard_is_private():
            self.tray.notify(T("clipboard_private"))
            return
        text = self._clipboard_text().strip()
        if not text:
            self.tray.notify(T("clipboard_empty"))
            return
        group = self.store.active_group
        self.store.add_snippet("" if group == "all" else group, text=text[:20000])
        self.show_main()
        if self.main is not None:
            self.main.reload()

    def _schedule_clear(self) -> None:
        seconds = int(self.store.get("clear_after") or 0)
        if self._clear_job:
            self.root.after_cancel(self._clear_job)
            self._clear_job = None
        if seconds <= 0:
            return
        sequence = winapi.clipboard_sequence()

        def clear() -> None:
            self._clear_job = None
            if winapi.IS_WIN and winapi.clipboard_sequence() == sequence:
                winapi.clear_clipboard()      # only if nothing else was copied meanwhile
                self.watcher.ignore_current()
            elif not winapi.IS_WIN:
                self.root.clipboard_clear()

        self._clear_job = self.root.after(seconds * 1000, clear)

    # -------------------------------------------------------------- windows
    def show_main(self) -> None:
        if self.updates.locked():
            self._refresh_lock()
            return
        if self.main is None:
            self.main = MainWindow(self)
        self.main.update_banner()
        self.main.show()

    def main_closed(self) -> None:
        if self.main is None:
            return
        if self.tray.ok:
            self.main.win.withdraw()
            if not self.store.get("bg_note_shown"):
                self.store.set("bg_note_shown", True)
                self.tray.notify(T("bg_note"))
        else:
            self.main.win.iconify()

    def refresh_tray(self) -> None:
        self.tray.refresh()

    def toggle_pause(self) -> None:
        self.store.set("paused", not self.store.get("paused"))
        self.panel.hide()
        self.tray.refresh()

    def apply_language(self) -> None:
        i18n.set_language(self.store.get("language"))
        if self.main is not None:
            self.main.destroy()
            self.main = None
            self.show_main()
        self.tray.refresh()

    def set_autostart(self, enabled: bool) -> None:
        winapi.set_autostart(config.APP_NAME, enabled)
        self.store.set("autostart", enabled)

    def open_link(self, url: str) -> None:
        if config.link_allowed(url):
            webbrowser.open(url)

    # -------------------------------------------------------------- updates
    def deadline_text(self) -> str:
        """The date an old version stops working. Empty when the notice never pauses anything."""
        end = self.updates.deadline()
        return end.astimezone().strftime("%Y-%m-%d") if end else ""

    def _update_tick(self) -> None:
        """Runs every minute: re-check the deadline locally, download the notice when due."""
        if self._quitting:
            return
        self.store.backup_daily()               # one copy of your texts per day, the last 7 are kept
        if config.update_configured() and self.updates.fetch_due() and not self._fetching:
            self._fetching = True
            threading.Thread(target=self._fetch_worker, daemon=True).start()
        self._evaluate_updates()
        self.root.after(60_000, self._update_tick)

    def _fetch_worker(self, done: Optional[Callable[[str], None]] = None) -> None:
        result = updater.fetch_any()
        self.post(lambda: self._fetched(result, done))

    def _fetched(self, result: updater.FetchResult, done: Optional[Callable[[str], None]] = None) -> None:
        self._fetching = False
        self.updates.apply(result)
        self._evaluate_updates()
        if done is not None:
            done(result.kind)

    def check_updates_now(self, done: Callable[[str], None]) -> None:
        """The "Check for updates" button. `done` gets "notice", "none" or "error"."""
        if self._fetching:
            return
        if not config.update_configured():
            done("error")
            return
        self._fetching = True
        threading.Thread(target=self._fetch_worker, args=(done,), daemon=True).start()

    def last_check_text(self) -> str:
        stamp = updater.parse_time(self.store.update.get("last_check"))
        return stamp.astimezone().strftime("%Y-%m-%d %H:%M") if stamp else ""

    def can_self_update(self, notice) -> bool:
        return selfupdate.can_install(notice)

    def install_update(self, notice, progress: Callable[[int, int], None],
                       done: Callable[[str], None]) -> None:
        """"Update now": download, verify, swap, restart. `done("")` is never needed on success
        because the app restarts; on failure `done(reason)` is called on the main thread."""
        def work() -> None:
            try:
                selfupdate.install(notice, lambda d, t: self.post(lambda: progress(d, t)))
            except selfupdate.UpdateError as err:
                reason = str(err)
                self.post(lambda: done(reason))
                return
            except Exception as err:                      # never crash the app over an update
                reason = err.__class__.__name__
                self.post(lambda: done(reason))
                return
            self.post(self._restart_into_new)
        threading.Thread(target=work, daemon=True).start()

    def _restart_into_new(self) -> None:
        exe = selfupdate.running_exe()
        if exe is None:
            return
        try:
            selfupdate.restart_helper(exe)
        except OSError:
            pass
        self.quit()

    def _evaluate_updates(self) -> None:
        if self.updates.locked():
            self._refresh_lock()
            return
        if self.locked_window is not None:
            self.locked_window.close()
            self.locked_window = None
        notice = self.updates.notice()
        if self.main is not None:
            self.main.update_banner()
        if notice is not None and self.updates.popup_due():
            self.updates.mark_popup()
            self.show_main()
            if self.main is not None:
                UpdateDialog(self.main.win, self, notice, self.deadline_text())

    def _refresh_lock(self) -> None:
        notice = self.updates.notice()
        if notice is None:
            return
        self.panel.hide()
        if self.main is not None:
            self.main.win.withdraw()
        if self.locked_window is None or not self.locked_window.win.winfo_exists():
            self.locked_window = LockedWindow(self.root, self, notice, self.deadline_text())

    # ----------------------------------------------------------------- quit
    def quit(self) -> None:
        self._quitting = True
        self.history.clear()
        self.panel.hide()
        self.tray.stop()
        try:
            self.store.save()
            self.root.destroy()
        except tk.TclError:
            pass


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    instance = winapi.SingleInstance("HoldPaste")
    if not instance.ok:
        return 0   # already running: it was asked to show its window
    selfupdate.cleanup_old()
    selftest = argv[argv.index("--selftest") + 1] if "--selftest" in argv and argv.index("--selftest") + 1 < len(argv) else ""
    app = App(background="--background" in argv, selftest=selftest)
    app.run(instance)
    return 0

"""System tray icon (uses pystray). If it is not available the app still works without it."""
from __future__ import annotations

from typing import Any, Optional

from . import config, icon
from .i18n import T


class Tray:
    def __init__(self, app) -> None:
        self.app = app
        self.icon: Optional[Any] = None
        self.ok = False

    def start(self) -> bool:
        try:
            import pystray
        except Exception:
            return False
        image = icon.make_image(64)
        if image is None:
            return False
        self._pystray = pystray
        try:
            self.icon = pystray.Icon(config.APP_NAME, image, config.APP_NAME, self._menu())
            self.icon.run_detached()
            self.ok = True
        except Exception:
            self.ok = False
        return self.ok

    # Menu callbacks run on the tray thread, so they only queue work for the main thread.
    def _menu(self):
        p, app = self._pystray, self.app

        return p.Menu(
            p.MenuItem(T("tray_open"), lambda *_: app.post(app.show_main), default=True),
            p.MenuItem(T("save_clipboard"), lambda *_: app.post(app.save_clipboard)),
            p.MenuItem(T("preview_panel"), lambda *_: app.post(app.preview_panel)),
            p.MenuItem(T("recent_title"), lambda *_: app.post(app.show_recent),
                       visible=lambda _item: bool(app.store.get("history"))),
            p.MenuItem(T("recent_clear"), lambda *_: app.post(app.clear_history),
                       visible=lambda _item: bool(app.store.get("history"))),
            p.MenuItem(T("tray_pause"), lambda *_: app.post(app.toggle_pause),
                       checked=lambda _item: bool(app.store.get("paused"))),
            p.Menu.SEPARATOR,
            p.MenuItem(T("tray_quit"), lambda *_: app.post(app.quit)),
        )

    def refresh(self) -> None:
        if self.icon is not None:
            try:
                self.icon.menu = self._menu()
                self.icon.update_menu()
            except Exception:
                pass

    def notify(self, message: str) -> None:
        if self.icon is not None:
            try:
                self.icon.notify(message, config.APP_NAME)
            except Exception:
                pass

    def stop(self) -> None:
        if self.icon is not None:
            try:
                self.icon.stop()
            except Exception:
                pass
            self.icon = None

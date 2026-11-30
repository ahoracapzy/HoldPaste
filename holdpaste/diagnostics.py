"""A local error log and a "copy diagnostic info" text for bug reports. Nothing is ever sent anywhere.

The log (`error.log` in the data folder) holds only Python tracebacks: what went wrong and where
in the program. It never contains your saved texts. The diagnostic text lists the version,
Windows version and non-private settings, so a bug report is easy to write.
"""
from __future__ import annotations

import platform
import sys
import threading
import traceback
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

from . import config, store as store_module

MAX_LOG_BYTES = 200_000
TAIL_CHARS = 1500


def log_path() -> Path:
    return store_module.data_dir() / "error.log"


def write_crash(exc_type, exc, tb, where: str = "") -> None:
    """Append one traceback to the log. Never raises (a broken log must not break the app)."""
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists() and path.stat().st_size > MAX_LOG_BYTES:
            path.replace(path.with_suffix(".old"))
        head = f"--- {datetime.now().isoformat(timespec='seconds')}  HoldPaste {config.VERSION}  {where}\n"
        text = "".join(traceback.format_exception(exc_type, exc, tb))
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(head + text + "\n")
    except Exception:
        pass


def install(root=None) -> None:
    """Send otherwise-silent errors (a windowed exe has no console) to the log."""
    def hook(exc_type, exc, tb):
        write_crash(exc_type, exc, tb, "main")
        sys.__excepthook__(exc_type, exc, tb)

    def thread_hook(args):
        write_crash(args.exc_type, args.exc_value, args.exc_traceback, f"thread {getattr(args.thread, 'name', '')}")

    sys.excepthook = hook
    threading.excepthook = thread_hook
    if root is not None:
        root.report_callback_exception = lambda exc_type, exc, tb: write_crash(exc_type, exc, tb, "window")


def install_kind() -> str:
    if store_module.portable():
        return "portable"
    return "exe" if getattr(sys, "frozen", False) else "source"


def report(store, hotkey_text: str = "", tail: Optional[Callable[[], str]] = None) -> str:
    """Plain text to paste into a bug report. No saved texts, no variables, no personal data."""
    settings = {k: v for k, v in store.data["settings"].items() if k not in ("hotkey", "onboarded", "bg_note_shown")}
    lines = [
        f"HoldPaste {config.VERSION} ({install_kind()})",
        f"Windows: {platform.platform()}",
        f"Python: {platform.python_version()}",
        f"Hotkey: {hotkey_text or store.get('hotkey')}",
        f"Texts: {len(store.snippets_all)}   Groups: {len(store.groups)}",
        "Settings: " + ", ".join(f"{k}={v}" for k, v in sorted(settings.items())),
    ]
    log = (tail or last_errors)()
    lines.append("Last errors: " + (log if log else "none"))
    return "\n".join(lines)


def last_errors(limit: int = TAIL_CHARS) -> str:
    try:
        text = log_path().read_text(encoding="utf-8")
    except OSError:
        return ""
    return text[-limit:].strip()

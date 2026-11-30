"""Recent copies: the last texts you copied, kept in memory only (opt-in).

Nothing here is ever written to disk, and it is gone when HoldPaste quits. Only plain text is
kept; anything a password manager marked private is skipped, and so is everything HoldPaste
copied itself (your own snippets, including sensitive ones).
"""
from __future__ import annotations

import time
from typing import Callable, List, Optional

from . import config


class ClipboardHistory:
    def __init__(self, limit: int = config.HISTORY_LIMIT, max_chars: int = config.HISTORY_MAX_CHARS) -> None:
        self.limit, self.max_chars = limit, max_chars
        self._items: List[str] = []

    def add(self, text: str) -> bool:
        """Remember `text` as the newest copy. Returns False when it was skipped."""
        if not text or not text.strip() or len(text) > self.max_chars:
            return False
        if self._items and self._items[0] == text:
            return False
        if text in self._items:
            self._items.remove(text)           # a repeat moves to the top instead of showing twice
        self._items.insert(0, text)
        del self._items[self.limit:]
        return True

    def items(self, count: Optional[int] = None) -> List[str]:
        return list(self._items if count is None else self._items[:count])

    def remove(self, text: str) -> None:
        if text in self._items:
            self._items.remove(text)

    def clear(self) -> None:
        self._items.clear()

    def __len__(self) -> int:
        return len(self._items)


class ClipboardWatcher:
    """Notices that the clipboard changed (by its sequence number) and records the new text.

    It never installs a hook: it only asks Windows, a few times a second, "did the clipboard change?".
    It waits a moment after a change so a program that fills the clipboard in several steps is read
    once it is finished.
    """

    def __init__(self, history: ClipboardHistory, sequence: Callable[[], int],
                 read: Callable[[], Optional[str]], is_private: Callable[[], bool],
                 settle: float = 0.15, clock: Callable[[], float] = time.monotonic) -> None:
        self.history, self._sequence, self._read, self._is_private = history, sequence, read, is_private
        self._settle, self._clock = settle, clock
        self._seen = sequence()          # what is on the clipboard now is NOT recorded
        self._pending: Optional[int] = None
        self._since = 0.0

    def ignore_current(self) -> None:
        """Call right after HoldPaste itself changed the clipboard, so that change is not recorded."""
        self._seen = self._sequence()
        self._pending = None

    def tick(self) -> None:
        seq = self._sequence()
        if seq == self._seen:
            self._pending = None
            return
        now = self._clock()
        if seq != self._pending:
            self._pending, self._since = seq, now
            return
        if now - self._since < self._settle:
            return
        text = self._read()
        if text is None:                 # the clipboard was busy: try again a little later
            self._since = now
            return
        self._seen, self._pending = seq, None
        if text and not self._is_private():
            self.history.add(text)

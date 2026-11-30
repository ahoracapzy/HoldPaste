"""Interface languages. Missing words fall back to English, so a language file can be partial."""
from __future__ import annotations

import locale
import os
import sys
from typing import List, Tuple

from .lang import NAMES, STRINGS

_current = "en"

# Windows language ids (low 10 bits) -> our codes
_WIN_IDS = {0x09: "en", 0x0A: "es", 0x0C: "fr", 0x07: "de", 0x16: "pt", 0x19: "ru",
            0x04: "zh", 0x11: "ja", 0x12: "ko", 0x01: "ar", 0x1F: "tr"}


def languages() -> List[Tuple[str, str]]:
    return [(code, NAMES[code]) for code in STRINGS]


def detect() -> str:
    if sys.platform == "win32":
        try:
            import ctypes
            lang_id = ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF
            return _WIN_IDS.get(lang_id, "en")
        except Exception:
            pass
    raw = os.environ.get("LC_ALL") or os.environ.get("LANG") or (locale.getlocale()[0] or "")
    code = raw.split("_")[0].split(".")[0].lower()
    return code if code in STRINGS else "en"


def set_language(code: str) -> str:
    global _current
    _current = detect() if code == "auto" else code
    if _current not in STRINGS:
        _current = "en"
    return _current


def current() -> str:
    return _current


def is_rtl() -> bool:
    return _current in ("ar",)


def T(key: str, **values) -> str:
    text = STRINGS.get(_current, {}).get(key) or STRINGS["en"].get(key) or key
    if values:
        try:
            return text.format(**values)
        except (KeyError, IndexError, ValueError):
            return text
    return text

"""The smart {{...}} fields you can write inside a text. No setup needed.

    {{date}}  {{date+7}}  {{date-1}}      today, in 7 days, yesterday  (2026-11-24)
    {{time}}  {{datetime}}                14:05  /  2026-11-24 14:05
    {{weekday}}                           Tuesday
    {{uuid}}                              a fresh random id
    {{ask:Name}}  {{ask:Name|default}}    asks you for a value when you copy

`{{clipboard}}` and your own `{{name}}` variables are handled by the store.
"""
from __future__ import annotations

import re
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from typing import List, Optional

_ASK = re.compile(r"ask\s*:\s*([^|]+?)\s*(?:\|(.*))?", re.I | re.S)
_DATE = re.compile(r"date\s*(?:([+-])\s*(\d{1,5}))?", re.I)
MAX_OFFSET_DAYS = 36500


@dataclass(frozen=True)
class Ask:
    label: str
    default: str = ""


def parse_ask(inner: str) -> Optional[Ask]:
    """`ask:Client name|Sam` -> Ask("Client name", "Sam"); anything else -> None."""
    match = _ASK.fullmatch(inner.strip())
    if not match:
        return None
    label = match.group(1).strip()[:60]
    return Ask(label, (match.group(2) or "").strip()[:200]) if label else None


def builtin_value(inner: str, now: datetime) -> Optional[str]:
    """The value of a built-in field such as `date+7`, or None if `inner` is not one."""
    text = inner.strip()
    lower = text.lower()
    if lower == "time":
        return now.strftime("%H:%M")
    if lower == "datetime":
        return now.strftime("%Y-%m-%d %H:%M")
    if lower == "weekday":
        return now.strftime("%A")
    if lower == "uuid":
        return str(uuid.uuid4())
    match = _DATE.fullmatch(text)
    if not match:
        return None
    sign, number = match.group(1), match.group(2)
    days = int(number) if number else 0
    if days > MAX_OFFSET_DAYS:
        return None
    day: date = now.date() + timedelta(days=-days if sign == "-" else days)
    return day.isoformat()


def find_asks(text: str) -> List[Ask]:
    """Every distinct {{ask:...}} in `text`, in the order they first appear."""
    found: List[Ask] = []
    seen = set()
    for match in re.finditer(r"\{\{([^{}]+)\}\}", text):
        ask = parse_ask(match.group(1))
        if ask and ask.label not in seen:
            seen.add(ask.label)
            found.append(ask)
    return found

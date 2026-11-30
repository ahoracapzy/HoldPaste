"""Update notices, signed by the author, found on the project's own server or on GitHub.

How it works
------------
The app downloads one small JSON file (update.json). If it names a version newer than the one
installed, an update box with the notes pops up every other day for `notice_days` days, and a
banner stays in the main window. The app keeps working meanwhile.

By default every notice has a deadline: when `grace_days` (10) have passed since THIS user first
saw it, the old version opens only after the update is installed. The count starts on the day each
user first opens the app after the notice was published, so users never all hit it on one day.
A notice with `"required": false` never pauses anything.
The file is plain text. A link in it is only offered if it points to a place listed in
config.ALLOWED_LINK_PREFIXES. If it also names a `download` file with its SHA-256, the user can
press "Update now": the file is downloaded, checked against that checksum and only then
installed (see selfupdate.py). Nothing is ever run without the user pressing the button.
The only thing the server can see is an ordinary web request for that one file.
"""
from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from typing import Any, Callable, Dict, Optional, Tuple

from . import config, ed25519


@dataclass(frozen=True)
class Notice:
    version: str
    published: datetime
    title: str
    notes: str
    url: str
    download: str
    sha256: str
    grace_days: int
    notice_days: int
    required: bool = True


@dataclass
class FetchResult:
    kind: str                      # "notice" | "none" | "error"
    data: Optional[Dict[str, Any]] = None
    server_time: Optional[datetime] = None


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def parse_version(text: str) -> Tuple[int, ...]:
    parts = []
    for piece in str(text or "").strip().lstrip("vV").split("."):
        digits = "".join(ch for ch in piece if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts) or (0,)


def parse_time(text: Any) -> Optional[datetime]:
    if not isinstance(text, str):
        return None
    try:
        value = datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _pick_text(value: Any, lang: str) -> str:
    if isinstance(value, dict):
        for key in (lang, lang.split("-")[0], "en"):
            if isinstance(value.get(key), str) and value[key].strip():
                return value[key].strip()
        for item in value.values():
            if isinstance(item, str) and item.strip():
                return item.strip()
        return ""
    return value.strip() if isinstance(value, str) else ""


def _clamp_days(value: Any, default: int, low: int, high: int) -> int:
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def parse_notice(data: Any, lang: str = "en") -> Optional[Notice]:
    if not isinstance(data, dict):
        return None
    version = str(data.get("version") or "").strip()[:32]
    published = parse_time(data.get("published"))
    if not version or published is None:
        return None
    url = str(data.get("url") or "")[:300]
    download = str(data.get("download") or "")[:300]
    digest = str(data.get("sha256") or "").strip().lower()
    if not (config.link_allowed(download) and re.fullmatch(r"[0-9a-f]{64}", digest)):
        download, digest = "", ""      # a file without a valid checksum is never offered
    return Notice(
        version=version,
        published=published,
        title=(_pick_text(data.get("title"), lang) or "")[:120],
        notes=_pick_text(data.get("notes") if data.get("notes") is not None else data.get("message"), lang)[:1500],
        url=url if config.link_allowed(url) else "",
        download=download,
        sha256=digest,
        grace_days=_clamp_days(data.get("grace_days"), config.DEFAULT_GRACE_DAYS,
                               config.MIN_GRACE_DAYS, config.MAX_GRACE_DAYS),
        notice_days=_clamp_days(data.get("notice_days"), config.DEFAULT_NOTICE_DAYS, 1, 30),
        required=data.get("required") is not False,
    )


def canonical(data: Dict[str, Any]) -> bytes:
    """The exact bytes that are signed: the notice without its signature, keys sorted."""
    body = {key: value for key, value in data.items() if key != "signature"}
    return json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def verify_notice(data: Dict[str, Any], public_key_hex: str) -> bool:
    """True when `data` carries a valid signature made with the matching private key."""
    try:
        signature = bytes.fromhex(str(data.get("signature") or ""))
        return ed25519.verify(bytes.fromhex(public_key_hex), canonical(data), signature)
    except ValueError:
        return False


def fetch(url: str = config.UPDATE_URL, timeout: float = 6.0,
          _open: Callable[..., Any] = urllib.request.urlopen,
          public_key: str = "") -> FetchResult:
    """Download the notice. Problems never raise: they only give kind='error'.

    With a public key set (the default for released builds) a notice must carry a valid
    signature, otherwise it is thrown away. With no key the notice is shown, but any download
    offer in it is dropped, so nothing can ever be installed from an unsigned notice.
    """
    public_key = public_key or config.UPDATE_PUBLIC_KEY
    if not (url.startswith("https://") and "YOUR-" not in url):
        return FetchResult("none")
    try:
        request = urllib.request.Request(url, headers={
            "User-Agent": f"{config.APP_NAME}/{config.VERSION}", "Cache-Control": "no-cache"})
        with _open(request, timeout=timeout) as response:
            raw = response.read(config.MAX_NOTICE_BYTES + 1)
            stamp = response.headers.get("Date") if getattr(response, "headers", None) else None
        server_time = None
        if stamp:
            try:
                server_time = parsedate_to_datetime(stamp).astimezone(timezone.utc)
            except (TypeError, ValueError):
                server_time = None
        if len(raw) > config.MAX_NOTICE_BYTES:
            return FetchResult("error")
        data = json.loads(raw.decode("utf-8"))
        if isinstance(data, dict) and data.get("version") and data.get("published"):
            if public_key:
                if not verify_notice(data, public_key):
                    return FetchResult("error", server_time=server_time)
            else:
                data = {k: v for k, v in data.items() if k not in ("download", "sha256", "signature")}
            return FetchResult("notice", data, server_time)
        return FetchResult("error", server_time=server_time)
    except urllib.error.HTTPError as err:
        return FetchResult("none" if err.code == 404 else "error")
    except Exception:
        return FetchResult("error")


def _version_of(result: FetchResult) -> Tuple[int, ...]:
    return parse_version((result.data or {}).get("version", ""))


def fetch_any(urls: Tuple[str, ...] = config.UPDATE_URLS, timeout: float = 6.0,
              _open: Callable[..., Any] = urllib.request.urlopen, public_key: str = "") -> FetchResult:
    """Look at every update address and use the newest valid notice.

    A notice from any address is only used if its signature is valid, so the order does not matter for
    safety. If no address has a notice: "none" when at least one answered that there is none (404),
    otherwise "error" (nothing could be reached).
    """
    results = [fetch(url, timeout, _open, public_key) for url in urls]
    notices = [r for r in results if r.kind == "notice"]
    if notices:
        best = max(notices, key=_version_of)
        times = [r.server_time for r in results if r.server_time]
        return FetchResult("notice", best.data, max(times) if times else None)
    if any(r.kind == "none" for r in results):
        return FetchResult("none")
    return next((r for r in results if r.server_time), FetchResult("error"))


class UpdateManager:
    """Keeps the last notice and answers: show a box? is this version paused?"""

    def __init__(self, store, installed: str = config.VERSION,
                 lang: Callable[[], str] = lambda: "en",
                 clock: Callable[[], datetime] = utcnow) -> None:
        self.store, self.installed, self.lang, self._clock = store, installed, lang, clock

    # The clock can never go backwards: turning the PC clock back does not extend the deadline.
    def now(self) -> datetime:
        now = self._clock()
        seen = parse_time(self.store.update.get("last_seen"))
        if seen and seen > now:
            now = seen
        else:
            self.store.update["last_seen"] = now.isoformat()
        return now

    def apply(self, result: FetchResult) -> None:
        state = self.store.update
        if result.server_time:
            seen = parse_time(state.get("last_seen"))
            if seen is None or result.server_time > seen:
                state["last_seen"] = result.server_time.isoformat()
        if result.kind == "notice":
            old = state.get("raw") or {}
            if old.get("version") != result.data.get("version") or old.get("published") != result.data.get("published"):
                state["first_seen"] = self.now().isoformat()
                state["last_popup"] = ""
            state["raw"] = result.data
        elif result.kind == "none":
            state.pop("raw", None)  # the server says there is no notice
        if result.kind != "error":
            state["last_check"] = self._clock().isoformat()
        self.store.save()

    # ---------------------------------------------------------------- state
    def notice(self) -> Optional[Notice]:
        parsed = parse_notice(self.store.update.get("raw"), self.lang())
        if parsed and parse_version(parsed.version) > parse_version(self.installed):
            return parsed
        return None

    def first_seen(self) -> datetime:
        """When this user first saw this notice. Saved the first time it is asked for."""
        seen = parse_time(self.store.update.get("first_seen"))
        if seen is None:
            seen = self.now()
            self.store.update["first_seen"] = seen.isoformat()
            self.store.save()
        return seen

    def deadline(self) -> Optional[datetime]:
        """When the old version stops working. A notice with "required": false has none."""
        notice = self.notice()
        if notice is None or not notice.required:
            return None
        return self.first_seen() + timedelta(days=notice.grace_days)

    def days_left(self) -> Optional[float]:
        end = self.deadline()
        return None if end is None else (end - self.now()).total_seconds() / 86400

    def locked(self) -> bool:
        left = self.days_left()
        return left is not None and left <= 0

    def popup_due(self) -> bool:
        notice = self.notice()
        if notice is None or self.locked():
            return False
        last = self.store.update.get("last_popup")
        if last:
            try:
                if (self.now().date() - date.fromisoformat(last)).days < config.POPUP_EVERY_DAYS:
                    return False
            except ValueError:
                pass
        age = (self.now() - self.first_seen()).total_seconds() / 86400
        return age < notice.notice_days

    def mark_popup(self) -> None:
        self.store.update["last_popup"] = self.now().date().isoformat()
        self.store.save()

    def fetch_due(self) -> bool:
        last = parse_time(self.store.update.get("last_check"))
        return last is None or self._clock() - last >= timedelta(hours=config.CHECK_EVERY_HOURS)

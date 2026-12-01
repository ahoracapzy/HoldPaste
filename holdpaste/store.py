"""Everything HoldPaste remembers lives in one small JSON file on this computer."""
from __future__ import annotations

import csv
import io
import json
import os
import re
import shutil
import sys
import tempfile
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from . import config, smartvars, winapi

VAR_PATTERN = re.compile(r"\{\{\s*([A-Za-z0-9_\-]+)\s*\}\}")
TOKEN_PATTERN = re.compile(r"\{\{([^{}]+)\}\}")
NAME_ONLY = re.compile(r"[A-Za-z0-9_\-]+")
MAX_IMPORT_ROWS = 2000
MAX_IMPORT_BYTES = 10_000_000      # a bigger file is refused instead of being read into memory
MAX_TEXT_CHARS = 20000

DEFAULT_SETTINGS: Dict[str, Any] = {
    "language": "auto",
    "hotkey": list(winapi.DEFAULT_HOTKEY),
    "hold_ms": 150,
    "panel_width": 400,
    "max_rows": 7,
    "position": "cursor",       # cursor | center
    "copy_button": "right",     # right | left
    "clear_after": 30,          # seconds, for sensitive snippets (0 = never)
    "show_hint": True,
    "panel_order": "mine",      # mine | used
    "number_keys": False,       # press 1-9 while holding the hotkey to copy that text
    "autostart": False,
    "onboarded": False,
    "paused": False,
    "history": False,           # remember recent copies (text only, in memory, never saved)
    "skip_fullscreen": False,   # do not open the panel over a full-screen app (games, videos)
    "ignore_apps": "",          # program names where the hotkey is ignored, e.g. "game.exe, mstsc.exe"
}


PORTABLE_MARKER = "HoldPaste.portable"
BUILTIN_VARIABLES = ("date", "time", "datetime", "clipboard")


def app_dir() -> Path:
    """The folder the program lives in (next to the .exe, or the source folder)."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def portable() -> bool:
    """Portable mode: an empty file named HoldPaste.portable next to the program keeps all data there."""
    return (app_dir() / PORTABLE_MARKER).exists()


def data_dir() -> Path:
    override = os.environ.get("HOLDPASTE_DATA_DIR")       # used by the tests, so they can never touch real data
    if override:
        return Path(override)
    if portable():
        return app_dir() / "HoldPasteData"
    if sys.platform.startswith("win"):
        return Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / "HoldPaste"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "HoldPaste"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "holdpaste"


def _new_id() -> str:
    return uuid.uuid4().hex[:8]


def _starter() -> Dict[str, Any]:
    texts = [
        "Right-click this snippet to copy it, then paste it anywhere with Ctrl+V.",
        "Click inside any snippet to edit it. Use + New snippet to add your own.",
        "Thanks for your message! I'll get back to you as soon as I can.",
    ]
    return {
        "version": 1,
        "groups": [],
        "snippets": [{"id": _new_id(), "title": "", "text": t, "group": "", "sensitive": False}
                     for t in texts],
        "variables": {"target": ""},
        "active_group": "all",
        "settings": dict(DEFAULT_SETTINGS),
        "update": {},
        "stats": {"copies": 0, "chars": 0},
    }


class Store:
    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = Path(path) if path else data_dir() / "data.json"
        self.first_run = not self.path.exists()
        self.data: Dict[str, Any] = self._load()

    # ------------------------------------------------------------ loading
    def _read(self, path: Path) -> Optional[Dict[str, Any]]:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return data if isinstance(data, dict) else None
        except (OSError, ValueError):
            return None

    def _load(self) -> Dict[str, Any]:
        raw = self._read(self.path) or self._read(self.path.with_suffix(".bak"))
        base = _starter() if raw is None else _starter_empty()
        if raw is None:
            return base
        for key in ("groups", "snippets"):
            if isinstance(raw.get(key), list):
                base[key] = [x for x in raw[key] if isinstance(x, dict) and x.get("id")]
        for key in ("variables", "update"):
            if isinstance(raw.get(key), dict):
                base[key] = raw[key]
        if isinstance(raw.get("settings"), dict):
            base["settings"].update(raw["settings"])
        if isinstance(raw.get("stats"), dict):
            for key in ("copies", "chars"):
                try:
                    base["stats"][key] = max(0, int(raw["stats"].get(key, 0)))
                except (TypeError, ValueError):
                    pass
        if isinstance(raw.get("active_group"), str):
            base["active_group"] = raw["active_group"]
        base["variables"].setdefault("target", "")
        return base

    def save(self) -> None:
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            if self.path.exists():
                shutil.copy2(self.path, self.path.with_suffix(".bak"))
            fd, tmp = tempfile.mkstemp(dir=self.path.parent, suffix=".tmp")
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(self.data, handle, indent=2, ensure_ascii=False)
            os.replace(tmp, self.path)
        except OSError:
            pass  # saving is best effort; the app keeps working

    # ----------------------------------------------------------- settings
    def get(self, key: str) -> Any:
        return self.data["settings"].get(key, DEFAULT_SETTINGS.get(key))

    def set(self, key: str, value: Any) -> None:
        self.data["settings"][key] = value
        self.save()

    @property
    def update(self) -> Dict[str, Any]:
        return self.data["update"]

    # ------------------------------------------------------------- groups
    @property
    def groups(self) -> List[Dict[str, str]]:
        return self.data["groups"]

    def group_name(self, gid: str) -> str:
        for group in self.groups:
            if group["id"] == gid:
                return group.get("name", "")
        return ""

    def add_group(self, name: str) -> str:
        gid = "g_" + _new_id()
        self.groups.append({"id": gid, "name": name.strip() or "Group"})
        self.save()
        return gid

    def rename_group(self, gid: str, name: str) -> None:
        for group in self.groups:
            if group["id"] == gid and name.strip():
                group["name"] = name.strip()
        self.save()

    def delete_group(self, gid: str) -> None:
        self.data["groups"] = [g for g in self.groups if g["id"] != gid]
        for snippet in self.snippets_all:
            if snippet.get("group") == gid:
                snippet["group"] = ""
        if self.active_group == gid:
            self.data["active_group"] = "all"
        self.save()

    @property
    def active_group(self) -> str:
        gid = self.data.get("active_group", "all")
        return gid if gid == "all" or any(g["id"] == gid for g in self.groups) else "all"

    @active_group.setter
    def active_group(self, gid: str) -> None:
        self.data["active_group"] = gid
        self.save()

    # ----------------------------------------------------------- snippets
    @property
    def snippets_all(self) -> List[Dict[str, Any]]:
        return self.data["snippets"]

    def snippets(self, gid: str = "all", query: str = "") -> List[Dict[str, Any]]:
        q = query.strip().lower()
        out = []
        for s in self.snippets_all:
            if gid != "all" and s.get("group", "") != gid:
                continue
            if q and q not in (s.get("title", "") + "\n" + s.get("text", "")).lower():
                continue
            out.append(s)
        return out

    def get_snippet(self, sid: str) -> Optional[Dict[str, Any]]:
        return next((s for s in self.snippets_all if s["id"] == sid), None)

    def add_snippet(self, gid: str = "", title: str = "", text: str = "") -> str:
        sid = _new_id()
        group = "" if gid == "all" else gid
        self.snippets_all.append({"id": sid, "title": title, "text": text,
                                  "group": group, "sensitive": False})
        self.save()
        return sid

    def update_snippet(self, sid: str, **fields: Any) -> None:
        snippet = self.get_snippet(sid)
        if snippet is not None:
            snippet.update({k: v for k, v in fields.items() if k in ("title", "text", "group", "sensitive", "uses")})
            self.save()

    def delete_snippet(self, sid: str) -> None:
        self.data["snippets"] = [s for s in self.snippets_all if s["id"] != sid]
        self.save()

    def move_snippet(self, sid: str, direction: int) -> None:
        """Swap with the previous/next snippet that is in the same group."""
        items = self.snippets_all
        index = next((i for i, s in enumerate(items) if s["id"] == sid), None)
        if index is None:
            return
        group = items[index].get("group", "")
        step = -1 if direction < 0 else 1
        j = index + step
        while 0 <= j < len(items):
            if items[j].get("group", "") == group:
                items[index], items[j] = items[j], items[index]
                self.save()
                return
            j += step

    # ---------------------------------------------------------- variables
    @property
    def variables(self) -> Dict[str, str]:
        return self.data["variables"]

    def set_variables(self, values: Dict[str, str]) -> None:
        values = {k: v for k, v in values.items() if VAR_PATTERN.fullmatch("{{" + k + "}}")}
        values.setdefault("target", self.variables.get("target", ""))
        self.data["variables"] = values
        self.save()

    def render(self, text: str, clipboard: Optional[Callable[[], str]] = None,
               now: Optional[datetime] = None,
               answers: Optional[Dict[str, str]] = None) -> Tuple[str, List[str]]:
        """Fill in {{...}} placeholders. Unknown or empty ones are left as they are.

        Built in (no setup): {{date}} {{date+7}} {{time}} {{datetime}} {{weekday}} {{uuid}} and
        friends (see smartvars.py) always; {{clipboard}} only when a `clipboard` function is passed (so a
        preview never reads or shows the clipboard). {{ask:Label}} is filled from `answers`; without an
        answer it stays as it is. A variable you define yourself with the same name wins.
        """
        missing: List[str] = []
        moment = now or datetime.now()

        def swap(match: "re.Match[str]") -> str:
            inner = match.group(1).strip()
            ask = smartvars.parse_ask(inner)
            if ask is not None:
                if answers is not None and ask.label in answers:
                    return answers[ask.label]
                return match.group(0)
            if NAME_ONLY.fullmatch(inner):
                name = inner
                if name not in self.variables:
                    key = name.lower()
                    value = smartvars.builtin_value(key, moment)
                    if value is not None:
                        return value
                    if key == "clipboard" and clipboard is not None:
                        return clipboard() or ""
                value = self.variables.get(name, "")
                if value == "":
                    if name not in missing and name in self.variables:
                        missing.append(name)
                    return match.group(0)
                return value
            value = smartvars.builtin_value(inner, moment)
            return value if value is not None else match.group(0)

        return TOKEN_PATTERN.sub(swap, text), missing

    def find_asks(self, text: str) -> List[smartvars.Ask]:
        """The {{ask:...}} questions in a text, in order, without repeats."""
        return smartvars.find_asks(text)

    # ------------------------------------------------------------- stats
    def record_copy(self, sid: str, chars: int) -> None:
        """Count one copy (for "most used first" and the time-saved note) and save once."""
        snippet = self.get_snippet(sid)
        if snippet is not None:
            snippet["uses"] = int(snippet.get("uses", 0)) + 1
        stats = self.data["stats"]
        stats["copies"] = int(stats.get("copies", 0)) + 1
        stats["chars"] = int(stats.get("chars", 0)) + max(0, int(chars))
        self.save()

    @property
    def copies(self) -> int:
        return int(self.data["stats"].get("copies", 0))

    def minutes_saved(self) -> int:
        """A modest estimate: the characters pasted, divided by a slow typing speed."""
        return int(self.data["stats"].get("chars", 0)) // config.TYPING_CHARS_PER_MIN

    # ----------------------------------------------------------- backups
    def backup_dir(self) -> Path:
        return self.path.parent / "backups"

    def backup_daily(self, keep: int = config.BACKUPS_KEPT, today: Optional[date] = None) -> Optional[Path]:
        """Keep one copy of the data file per day (the last `keep` days). Never raises."""
        if not self.path.exists():
            return None
        folder = self.backup_dir()
        target = folder / f"data-{(today or date.today()).isoformat()}.json"
        try:
            if target.exists():
                return None
            folder.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.path, target)
            old = sorted(folder.glob("data-????-??-??.json"))
            for stale in old[:-keep] if keep > 0 else old:
                stale.unlink()
            return target
        except OSError:
            return None

    # ------------------------------------------------------- import/export
    def export_to(self, path: Path) -> None:
        payload = {"holdpaste": 1, "groups": self.groups, "snippets": self.snippets_all,
                   "variables": {k: v for k, v in self.variables.items() if k != "target"}}
        Path(path).write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

    def add_texts_group(self, name: str, texts) -> str:
        """Add several texts to the group `name` (made if missing). Returns the group id."""
        gid = next((g["id"] for g in self.groups if g["name"].lower() == name.lower()), "") or self.add_group(name)
        for text in texts:
            self.add_snippet(gid, text=text)
        return gid

    def import_from(self, path: Path) -> int:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or not isinstance(raw.get("snippets"), list):
            raise ValueError("not a HoldPaste file")
        by_name = {g["name"].lower(): g["id"] for g in self.groups}
        names = {g["id"]: g.get("name", "") for g in raw.get("groups", []) if isinstance(g, dict)}
        count = 0
        for item in raw["snippets"]:
            if not isinstance(item, dict) or not str(item.get("text", "")).strip():
                continue
            gname = names.get(item.get("group", ""), "")
            gid = ""
            if gname:
                gid = by_name.get(gname.lower()) or self.add_group(gname)
                by_name[gname.lower()] = gid
            self.snippets_all.append({"id": _new_id(), "title": str(item.get("title", ""))[:200],
                                      "text": str(item["text"]), "group": gid,
                                      "sensitive": bool(item.get("sensitive", False))})
            count += 1
        self.save()
        return count

    def import_any(self, path: Path) -> int:
        """Import a HoldPaste file (.json, also a daily backup), a CSV file, or a plain text file."""
        path = Path(path)
        if path.stat().st_size > MAX_IMPORT_BYTES:
            raise ValueError("the file is too big to import")
        if path.suffix.lower() == ".json":
            return self.import_from(path)
        data = path.read_bytes()
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:          # Excel on a Arabic Windows saves CSV in this old encoding
            text = data.decode("cp1256", errors="replace")
        if path.suffix.lower() == ".csv":
            rows = parse_csv_rows(text)
        else:
            rows = [("", "", item) for item in parse_text_blocks(text)]
        by_name = {g["name"].lower(): g["id"] for g in self.groups}
        count = 0
        for group_name, title, body in rows[:MAX_IMPORT_ROWS]:
            gid = ""
            if group_name:
                gid = by_name.get(group_name.lower()) or self.add_group(group_name[:40])
                by_name[group_name.lower()] = gid
            self.snippets_all.append({"id": _new_id(), "title": title[:200], "text": body[:MAX_TEXT_CHARS],
                                      "group": gid, "sensitive": False})
            count += 1
        self.save()
        return count


def parse_text_blocks(text: str) -> List[str]:
    """Texts from a plain file: split by lines that hold only `---`, or one text per line if there are none."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if any(line.strip() == "---" for line in lines):
        blocks, current = [], []
        for line in lines + ["---"]:
            if line.strip() == "---":
                blocks.append("\n".join(current).strip())
                current = []
            else:
                current.append(line)
        return [b for b in blocks if b]
    return [line.strip() for line in lines if line.strip()]


def parse_csv_rows(text: str) -> List[Tuple[str, str, str]]:
    """(group, title, text) rows from a CSV file. A header row with `text` (or `snippet`), and optionally
    `group` and `title` (or `name`), picks the columns; without a header the first column is the text."""
    sample = text[:4096]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    rows = [row for row in csv.reader(io.StringIO(text), dialect) if any(cell.strip() for cell in row)]
    if not rows:
        return []
    header = [cell.strip().lower() for cell in rows[0]]
    text_col = next((i for i, name in enumerate(header) if name in ("text", "snippet", "content")), None)
    if text_col is None:
        return [("", "", row[0].strip()) for row in rows if row and row[0].strip()]
    group_col = header.index("group") if "group" in header else None
    title_col = next((i for i, name in enumerate(header) if name in ("title", "name")), None)

    def cell(row: List[str], index: Optional[int]) -> str:
        return row[index].strip() if index is not None and index < len(row) else ""

    return [(cell(row, group_col), cell(row, title_col), cell(row, text_col)) for row in rows[1:]
            if cell(row, text_col)]


def _starter_empty() -> Dict[str, Any]:
    base = _starter()
    base["groups"], base["snippets"] = [], []
    return base

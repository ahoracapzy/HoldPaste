"""Remove empty snippets from your real HoldPaste data (close HoldPaste first).

    python tools/clean_empty.py

Earlier test runs could leave blank cards in the data folder. This keeps a copy of data.json next to it
(data.json.before-clean) and then deletes only the snippets that have no text at all.
"""
import json
import os
import shutil
import sys
from pathlib import Path


def data_file() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(base) / "HoldPaste" / "data.json"


def main() -> int:
    path = data_file()
    if not path.exists():
        print("No data file found at", path)
        return 1
    data = json.loads(path.read_text(encoding="utf-8"))
    snippets = data.get("snippets", [])
    keep = [s for s in snippets if str(s.get("text", "")).strip()]
    removed = len(snippets) - len(keep)
    if removed == 0:
        print("Nothing to clean: no empty snippets.")
        return 0
    shutil.copy2(path, path.with_name("data.json.before-clean"))
    data["snippets"] = keep
    temp = path.with_name("data.json.tmp")
    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temp, path)
    print(f"Removed {removed} empty snippets, kept {len(keep)}. A copy of the old file: data.json.before-clean")
    return 0


if __name__ == "__main__":
    sys.exit(main())

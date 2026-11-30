#!/usr/bin/env python3
"""Change the GitHub user name used in every link of the project.

    python tools/set_owner.py YOUR-GITHUB-NAME

The project is prepared for the GitHub user `ahoracapzy`. If your account has another name,
run this once, before the first release. It rewrites links in the text files of this folder.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OLD = "ahoracapzy"
SKIP_DIRS = {".git", "dist", "build", "__pycache__", ".venv", "venv"}
SUFFIXES = {".py", ".md", ".yml", ".yaml", ".iss", ".sh", ".cff", ".json", ".txt", ".toml", ""}


def main() -> int:
    if len(sys.argv) != 2 or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", sys.argv[1]):
        print(__doc__)
        return 2
    new, changed = sys.argv[1], 0
    for path in ROOT.rglob("*"):
        if (not path.is_file() or SKIP_DIRS & set(path.relative_to(ROOT).parts) or path.suffix not in SUFFIXES
                or path.name == Path(__file__).name):
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        if OLD in text:
            path.write_text(text.replace(OLD, new), encoding="utf-8")
            changed += 1
    print(f"Done: {changed} files now use the GitHub name '{new}'.")
    print("Also run:  python -m unittest discover -s tests")
    return 0


if __name__ == "__main__":
    sys.exit(main())

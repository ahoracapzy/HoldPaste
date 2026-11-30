#!/usr/bin/env python3
"""Point the app at YOUR update server (for anyone who forks or builds this project).

    python tools/set_server.py updates.example.com
    python tools/set_server.py updates.example.com --path holdpaste

The app then looks for  https://updates.example.com/holdpaste/update.json  first, and only that
server (plus the project's GitHub repository) may offer downloads. Run it once, before building.
After that, new keys are made with `python tools/setup_keys.py` and updates are sent with
`python tools/publish_update.py --from server ...` (see docs/RELEASING.md).
"""
import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "holdpaste" / "config.py"
HOST = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+")


def apply(text: str, host: str, path: str) -> str:
    """Return config.py text with the server address replaced."""
    text, n1 = re.subn(r'^UPDATE_SERVER = "[^"]*"', f'UPDATE_SERVER = "https://{host}/"', text, count=1, flags=re.M)
    text, n2 = re.subn(r'^UPDATE_FOLDER = "[^"]*"', f'UPDATE_FOLDER = "{path}"', text, count=1, flags=re.M)
    if n1 != 1 or n2 != 1:
        raise ValueError("config.py does not look as expected; edit UPDATE_SERVER and UPDATE_FOLDER by hand")
    return text


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("host", help="your domain, for example updates.example.com")
    ap.add_argument("--path", default="holdpaste", help="folder on the server (default: holdpaste)")
    args = ap.parse_args()
    host = args.host.lower().removeprefix("https://").strip("/")
    path = args.path.strip("/")
    if not HOST.fullmatch(host) or not re.fullmatch(r"[A-Za-z0-9._-]+(/[A-Za-z0-9._-]+)*", path):
        ap.error("the domain or the folder name has unusual characters")
    text = CONFIG.read_text(encoding="utf-8")
    CONFIG.write_text(apply(text, host, path), encoding="utf-8")
    print(f"Done: updates are now looked for at https://{host}/{path}/update.json")
    print("Also run:  python -m unittest discover -s tests")
    return 0


if __name__ == "__main__":
    sys.exit(main())

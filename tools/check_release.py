#!/usr/bin/env python3
"""Stops a release build that is not ready. Used by the release workflow; run it by hand too:

    python tools/check_release.py v1.0.0
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from holdpaste import config  # noqa: E402


def check(tag: str = "") -> list:
    problems = []
    if tag and tag.lstrip("vV") != config.VERSION:
        problems.append(f"tag {tag} does not match VERSION {config.VERSION} in holdpaste/config.py")
    if not re.fullmatch(r"[0-9a-f]{64}", config.UPDATE_PUBLIC_KEY or ""):
        problems.append("UPDATE_PUBLIC_KEY in holdpaste/config.py is empty. Run `python tools/setup_keys.py` "
                        "once and paste the public key, otherwise updates cannot be signed.")
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    if not re.search(rf"^## \[?{re.escape(config.VERSION)}\]?\b", changelog, re.M):
        problems.append(f"CHANGELOG.md has no section for {config.VERSION}")
    if any("YOUR-" in url for url in config.UPDATE_URLS):
        problems.append("UPDATE_URLS still has a placeholder")
    if not all(url.startswith("https://") for url in config.UPDATE_URLS):
        problems.append("UPDATE_URLS must all start with https://")
    return problems


def missing_images() -> list:
    """Pictures the README shows but that are not in docs/images yet (make them with tools/make_screenshots.py)."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    names = sorted(set(re.findall(r"\(docs/images/([\w.-]+)\)", readme)))
    return [name for name in names if not (ROOT / "docs" / "images" / name).is_file()]


def main() -> int:
    problems = check(sys.argv[1] if len(sys.argv) > 1 else "")
    gone = missing_images()
    if gone:
        problems.append(f"README pictures are missing ({', '.join(gone[:4])}{'...' if len(gone) > 4 else ''}). "
                        "Run `python tools/make_screenshots.py` on Windows.")
    for problem in problems:
        print("NOT READY:", problem)
    if not problems:
        print(f"Release {config.VERSION} looks ready.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

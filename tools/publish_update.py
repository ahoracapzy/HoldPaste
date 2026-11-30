#!/usr/bin/env python3
"""Make the signed update notice that every installed HoldPaste looks for. Run it on YOUR computer.

Two ways to deliver the new exe (the notice is signed either way, see docs/RELEASING.md):

  A) From YOUR OWN SERVER (VPS), no GitHub needed:

         python tools/publish_update.py --from server --exe dist/HoldPaste.exe --notes "Faster panel\\nBug fixes"
         bash tools/upload_vps.sh          # copies site/holdpaste/* to the server

  B) From the GitHub release (after the release exists):

         python tools/publish_update.py --notes "Faster panel\\nBug fixes"
         git add update && git commit -m notice && git push

Both write update/update.json (the copy GitHub serves as a fallback). With `--from server` the same
signed notice is also written to site/holdpaste/ together with a copy of the exe, ready to upload.

For B the SHA-256 is read from the release (HoldPaste.exe.sha256); `--exe dist/HoldPaste.exe` works too.
By default old versions pause 10 days after each user first sees the update (`--grace-days`); add `--optional` to never pause anyone.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from holdpaste import config, ed25519, updater  # noqa: E402

KEY_FILE = ROOT / "holdpaste-update-private.key"


def release_base(version: str) -> str:
    return f"{config.HOMEPAGE}/releases/download/v{version}"


def server_base() -> str:
    """The folder on your own server that holds update.json and the exes (from UPDATE_URLS[0])."""
    return config.UPDATE_URLS[0].rsplit("/", 1)[0]


def download_url(version: str, source: str = "github") -> str:
    if source == "server":
        return f"{server_base()}/HoldPaste-{version}.exe"
    return f"{release_base(version)}/HoldPaste.exe"


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def parse_sha_file(text: str) -> str:
    match = re.search(r"\b([0-9a-fA-F]{64})\b", text)
    if not match:
        raise ValueError("no SHA-256 found in the checksum file")
    return match.group(1).lower()


def fetch_release_sha(version: str) -> str:
    url = f"{release_base(version)}/HoldPaste.exe.sha256"
    request = urllib.request.Request(url, headers={"User-Agent": "HoldPaste-publish"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return parse_sha_file(response.read(4096).decode("utf-8", "replace"))


def build_notice(version: str, sha256: str, secret: Optional[bytes], title: str = "", notes: str = "",
                 required: bool = True, grace_days: int = config.DEFAULT_GRACE_DAYS,
                 notice_days: int = config.DEFAULT_NOTICE_DAYS, now: Optional[datetime] = None,
                 source: str = "github") -> dict:
    """The notice dictionary, signed when a private key is given."""
    if not re.fullmatch(r"[0-9a-f]{64}", sha256):
        raise ValueError("the SHA-256 must be 64 hex characters")
    data = {
        "version": version,
        "published": (now or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "notice_days": notice_days,
        "title": title or f"HoldPaste {version} is here",
        "notes": notes.replace("\\n", "\n"),
        "url": f"{config.HOMEPAGE}/releases/latest",
        "download": download_url(version, source),
        "sha256": sha256,
    }
    data["required"] = bool(required)
    data["grace_days"] = grace_days
    if not config.link_allowed(data["download"]):
        raise ValueError("the download address is not allowed by ALLOWED_LINK_PREFIXES in holdpaste/config.py")
    if secret is not None:
        if config.UPDATE_PUBLIC_KEY and ed25519.public_key(secret).hex() != config.UPDATE_PUBLIC_KEY:
            raise ValueError("this private key does not match UPDATE_PUBLIC_KEY in holdpaste/config.py")
        data["signature"] = ed25519.sign(secret, updater.canonical(data)).hex()
    elif config.UPDATE_PUBLIC_KEY:
        raise ValueError("holdpaste/config.py has a public key, so the notice must be signed")
    return data


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", default=config.VERSION, help="default: VERSION from holdpaste/config.py")
    ap.add_argument("--title", default="")
    ap.add_argument("--notes", default="", help="what is new (use \\n for a new line)")
    ap.add_argument("--optional", action="store_true", help="never pause old versions (default: they pause after the grace period)")
    ap.add_argument("--grace-days", type=int, default=config.DEFAULT_GRACE_DAYS)
    ap.add_argument("--notice-days", type=int, default=config.DEFAULT_NOTICE_DAYS)
    ap.add_argument("--from", dest="source", choices=("github", "server"), default="github",
                    help="where installed apps download the new exe: the GitHub release (default) or your own server")
    ap.add_argument("--exe", help="the new exe (required with --from server; with github it only gives the checksum)")
    ap.add_argument("--sha256", help="give the checksum by hand")
    ap.add_argument("--key", default=os.environ.get("HOLDPASTE_SIGN_KEY", str(KEY_FILE)))
    ap.add_argument("--out", default=str(ROOT / "update"))
    ap.add_argument("--site", default=str(ROOT / "site" / "holdpaste"), help="with --from server: folder to upload")
    args = ap.parse_args()
    if args.source == "server" and not args.exe:
        ap.error("--from server needs --exe dist/HoldPaste.exe (the file that will be uploaded)")
    if args.exe and not Path(args.exe).is_file():
        ap.error(f"file not found: {args.exe}")
    if not config.MIN_GRACE_DAYS <= args.grace_days <= config.MAX_GRACE_DAYS:
        ap.error(f"--grace-days must be between {config.MIN_GRACE_DAYS} and {config.MAX_GRACE_DAYS}")

    try:
        if args.sha256:
            digest = args.sha256.strip().lower()
        elif args.exe:
            digest = sha256_of(Path(args.exe))
        else:
            print(f"Reading the checksum of release v{args.version} from GitHub ...")
            digest = fetch_release_sha(args.version)
        key_path = Path(args.key)
        if not key_path.is_file():
            print(f"Private key not found: {key_path}\nRun `python tools/setup_keys.py` once (or pass --key).")
            return 1
        notice = build_notice(args.version, digest, bytes.fromhex(key_path.read_text().strip()), args.title,
                              args.notes, not args.optional, args.grace_days, args.notice_days,
                              source=args.source)
    except (ValueError, OSError) as err:
        print("Could not make the notice:", err)
        print("Is the GitHub release published, with HoldPaste.exe and HoldPaste.exe.sha256 attached?")
        return 1

    text = json.dumps(notice, indent=2, ensure_ascii=False) + "\n"
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "update.json").write_text(text, encoding="utf-8")
    print(f"Written: {out / 'update.json'}  (version {args.version}, signed, "
          f"{'optional' if args.optional else 'pauses old versions after ' + str(args.grace_days) + ' days'}, download from {args.source})")
    if args.source == "server":
        site = Path(args.site)
        site.mkdir(parents=True, exist_ok=True)
        (site / "update.json").write_text(text, encoding="utf-8")
        target = site / f"HoldPaste-{args.version}.exe"
        shutil.copyfile(args.exe, target)
        print(f"Ready to upload: {site}  (update.json + {target.name})")
        print("Next: bash tools/upload_vps.sh   (see docs/RELEASING.md), then optionally push update/update.json to GitHub")
    else:
        print("Next: git add update && git commit -m \"update notice\" && git push")
    return 0


if __name__ == "__main__":
    sys.exit(main())

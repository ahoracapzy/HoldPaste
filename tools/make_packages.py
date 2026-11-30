#!/usr/bin/env python3
"""Make the package-manager files for a release (winget and Scoop). Run after the release exists:

    python tools/make_packages.py --setup-sha256 <hash of HoldPaste-Setup.exe> --exe-sha256 <hash of HoldPaste.exe>

The hashes are in the .sha256 files attached to the GitHub release. Files go to ./dist/packages/.

winget: copy dist/packages/winget/... into a fork of github.com/microsoft/winget-pkgs under
        manifests/a/ahoracapzy/HoldPaste/<version>/ and open a pull request (or use `wingetcreate`).
Scoop:  put dist/packages/scoop/holdpaste.json into your own bucket repository.
After that people can install with  winget install ahoracapzy.HoldPaste  or  scoop install holdpaste.
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from holdpaste import config  # noqa: E402

PKG = "ahoracapzy.HoldPaste"
REPO = "https://github.com/ahoracapzy/HoldPaste"
SHORT = "Free snippet manager for Windows: hold a key, see all your saved texts, right-click to copy, release."
LONG = ("HoldPaste is a free, open-source notepad for the texts you paste again and again. Hold a hotkey, "
        "a panel shows all your saved texts next to the mouse, right-click one to copy it, let go and the "
        "panel disappears. Silent, never takes focus, no keylogger, 11 languages.")
TAGS = ["snippet-manager", "snippets", "clipboard", "text-expander", "canned-responses", "productivity",
        "copy-paste", "hotkey", "notepad", "prompt-manager"]


def winget_files(version: str, setup_hash: str) -> dict:
    head = f"PackageIdentifier: {PKG}\nPackageVersion: {version}\n"
    tail = "ManifestVersion: 1.6.0\n"
    tags = "".join(f"- {t}\n" for t in TAGS)
    return {
        f"{PKG}.yaml": head + "DefaultLocale: en-US\nManifestType: version\n" + tail,
        f"{PKG}.installer.yaml": head + (
            "InstallerType: inno\nScope: user\nInstallModes:\n- interactive\n- silent\n- silentWithProgress\n"
            "UpgradeBehavior: install\nInstallers:\n- Architecture: x64\n"
            f"  InstallerUrl: {REPO}/releases/download/v{version}/HoldPaste-Setup.exe\n"
            f"  InstallerSha256: {setup_hash.upper()}\n") + "ManifestType: installer\n" + tail,
        f"{PKG}.locale.en-US.yaml": head + (
            "PackageLocale: en-US\nPublisher: ahoracapzy\n"
            f"PublisherUrl: https://github.com/ahoracapzy\nPublisherSupportUrl: {REPO}/issues\n"
            f"PackageName: HoldPaste\nPackageUrl: {REPO}\nLicense: MIT\nLicenseUrl: {REPO}/blob/main/LICENSE\n"
            f"ShortDescription: {SHORT}\nDescription: {LONG}\nMoniker: holdpaste\nTags:\n{tags}"
            "ManifestType: defaultLocale\n") + tail,
    }


def scoop_manifest(version: str, exe_hash: str) -> dict:
    return {
        "version": version,
        "description": SHORT,
        "homepage": REPO,
        "license": "MIT",
        "architecture": {"64bit": {"url": f"{REPO}/releases/download/v{version}/HoldPaste.exe",
                                   "hash": exe_hash.lower()}},
        "bin": "HoldPaste.exe",
        "shortcuts": [["HoldPaste.exe", "HoldPaste"]],
        "checkver": "github",
        "autoupdate": {"architecture": {"64bit": {"url": f"{REPO}/releases/download/v$version/HoldPaste.exe"}}},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", default=config.VERSION)
    ap.add_argument("--setup-sha256", required=True)
    ap.add_argument("--exe-sha256", required=True)
    ap.add_argument("--out", default="dist/packages")
    args = ap.parse_args()
    for name in (args.setup_sha256, args.exe_sha256):
        if not re.fullmatch(r"[0-9a-fA-F]{64}", name):
            ap.error("a SHA-256 hash must be 64 hex characters")
    out = Path(args.out)
    winget = out / "winget" / "manifests" / "a" / "ahoracapzy" / "HoldPaste" / args.version
    winget.mkdir(parents=True, exist_ok=True)
    for name, text in winget_files(args.version, args.setup_sha256).items():
        (winget / name).write_text(text, encoding="utf-8")
    scoop = out / "scoop"
    scoop.mkdir(parents=True, exist_ok=True)
    (scoop / "holdpaste.json").write_text(
        json.dumps(scoop_manifest(args.version, args.exe_sha256), indent=2) + "\n", encoding="utf-8")
    print(f"Written to {out}/ (winget: {winget}, scoop: {scoop / 'holdpaste.json'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())

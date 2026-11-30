#!/usr/bin/env python3
"""One-time setup of the key that signs update notices. Safe to run again at any time.

    python tools/setup_keys.py

* No key yet:  makes `holdpaste-update-private.key` (keep it secret, back it up, never upload it)
               and writes the matching PUBLIC key into holdpaste/config.py.
* Key exists:  only checks that the private key and config.py belong together.
It never replaces an existing key (that would stop old installs from updating).
"""
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from holdpaste import ed25519  # noqa: E402

KEY_FILE = ROOT / "holdpaste-update-private.key"
CONFIG = ROOT / "holdpaste" / "config.py"
LINE = re.compile(r'^UPDATE_PUBLIC_KEY = "([0-9a-fA-F]*)"', re.M)


def main() -> int:
    text = CONFIG.read_text(encoding="utf-8")
    match = LINE.search(text)
    if not match:
        print("holdpaste/config.py has no UPDATE_PUBLIC_KEY line. Something is wrong with the file.")
        return 1
    in_config = match.group(1).lower()

    if KEY_FILE.exists():
        secret = bytes.fromhex(KEY_FILE.read_text().strip())
        public = ed25519.public_key(secret).hex()
        if in_config and in_config != public:
            print("STOP: holdpaste-update-private.key does not match UPDATE_PUBLIC_KEY in holdpaste/config.py.")
            print("Do not generate a new key if apps are already installed: put the right key file back.")
            return 1
        if not in_config:
            CONFIG.write_text(LINE.sub(f'UPDATE_PUBLIC_KEY = "{public}"', text, count=1), encoding="utf-8")
            print("Public key written to holdpaste/config.py.")
        else:
            print("Signing keys are set up and match.")
        return 0

    if in_config:
        print("STOP: config.py already has a public key, but holdpaste-update-private.key is missing here.")
        print("Put your private key file in the project folder. Making a new one would break updates.")
        return 1

    secret = ed25519.new_secret()
    KEY_FILE.write_text(secret.hex() + "\n")
    try:
        os.chmod(KEY_FILE, 0o600)
    except OSError:
        pass
    CONFIG.write_text(LINE.sub(f'UPDATE_PUBLIC_KEY = "{ed25519.public_key(secret).hex()}"', text, count=1),
                      encoding="utf-8")
    print("Created holdpaste-update-private.key and wrote the public key into holdpaste/config.py.")
    print("  -> Back the key file up now (USB stick or password manager). Never upload it anywhere.")
    print("  -> Commit holdpaste/config.py (the .gitignore already keeps the key file out of git).")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Fixed settings of the app."""

APP_NAME = "HoldPaste"
VERSION = "1.0.0"

# Where the signed update notice (update.json) is looked for, in this order (HTTPS only).
# The first address is your own server; the second is the project's GitHub repository, so updates
# can also be published with nothing but a `git push` (see docs/RELEASING.md). Each notice is signed,
# so it does not matter which of the two a notice came from.
UPDATE_SERVER = "https://holdpaste.nettfreedaily.xyz/"      # your own server (change it with tools/set_server.py)
UPDATE_FOLDER = "holdpaste"                                # the folder on it that holds update.json
UPDATE_URLS = (
    f"{UPDATE_SERVER}{UPDATE_FOLDER}/update.json",
    "https://raw.githubusercontent.com/ahoracapzy/HoldPaste/main/update/update.json",
)
UPDATE_URL = UPDATE_URLS[0]

# The PUBLIC half of the key that signs update notices (64 hex characters). The matching private
# key stays on the author's own computer, never on the web server. Create the pair with
# `python tools/setup_keys.py`, paste the public key here, then build the release.
# While this is empty the app still shows notices, but never offers "Update now".
UPDATE_PUBLIC_KEY = "5dfd887a8542f95730dc2fbba27a3ac28c908cd946d90032e99763e4a68db034"

# the only places an update link is allowed to point to.
# A link in update.json that does not start with one of these is ignored.
ALLOWED_LINK_PREFIXES = (
    "https://github.com/ahoracapzy/HoldPaste/",
    UPDATE_SERVER,
    "https://raw.githubusercontent.com/ahoracapzy/HoldPaste/",
)

HOMEPAGE = "https://github.com/ahoracapzy/HoldPaste"

CHECK_EVERY_HOURS = 6        # how often the notice file is downloaded
DEFAULT_GRACE_DAYS = 10      # days from the moment THIS user first sees an update until the old version is paused
DEFAULT_NOTICE_DAYS = 10     # days during which the update box pops up (every POPUP_EVERY_DAYS days)
MIN_GRACE_DAYS = 3           # smallest grace period a notice may ask for
MAX_GRACE_DAYS = 60
POPUP_EVERY_DAYS = 2        # the update box pops up every other day

MAX_NOTICE_BYTES = 16 * 1024
MAX_DOWNLOAD_BYTES = 150 * 1024 * 1024   # an update file bigger than this is refused


# Recent copies (opt-in): text only, kept in memory, never written to disk.
HISTORY_LIMIT = 10           # how many recent copies are remembered
HISTORY_IN_PANEL = 5         # how many of them the hold-to-open panel shows
HISTORY_MAX_CHARS = 5000     # a longer copy is ignored

BACKUPS_KEPT = 7             # automatic daily backups of the texts
TYPING_CHARS_PER_MIN = 200   # used for the "time saved" estimate (about 40 words a minute)


def update_configured() -> bool:
    return any(url.startswith("https://") and "YOUR-" not in url for url in UPDATE_URLS)


def link_allowed(url: str) -> bool:
    return bool(url) and url.startswith("https://") and "YOUR-" not in url and any(
        url.startswith(prefix) for prefix in ALLOWED_LINK_PREFIXES
    )

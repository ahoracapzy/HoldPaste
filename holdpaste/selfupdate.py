"""Install a new version from your own server, only after the user presses "Update now".

Steps: download the new exe next to the running one, check its SHA-256 against the value in
update.json, swap the files, start the new version, quit the old one. Any problem stops the
process before anything is changed and the user is offered the normal browser download.
"""
from __future__ import annotations

import hashlib
import os
import subprocess
import sys
import urllib.request
from pathlib import Path
from typing import Callable, Optional

from . import config

CHUNK = 64 * 1024


class UpdateError(Exception):
    """A readable reason why the in-app update could not be done."""


def running_exe() -> Optional[Path]:
    """The .exe that is running right now, or None when started from source."""
    if getattr(sys, "frozen", False) and sys.platform.startswith("win"):
        return Path(sys.executable)
    return None


def can_install(notice) -> bool:
    return bool(notice and notice.download and notice.sha256 and running_exe() is not None)


def download(url: str, expected_sha256: str, dest: Path,
             progress: Callable[[int, int], None] = lambda done, total: None,
             _open: Callable[..., object] = urllib.request.urlopen) -> None:
    """Download `url` to `dest`. The file is kept only if its SHA-256 matches."""
    if not config.link_allowed(url):
        raise UpdateError("the download address is not allowed")
    request = urllib.request.Request(url, headers={"User-Agent": f"{config.APP_NAME}/{config.VERSION}"})
    digest = hashlib.sha256()
    done = 0
    try:
        with _open(request, timeout=20) as response, open(dest, "wb") as out:
            total = int(response.headers.get("Content-Length") or 0) if getattr(response, "headers", None) else 0
            if total > config.MAX_DOWNLOAD_BYTES:
                raise UpdateError("the file is too big")
            while True:
                block = response.read(CHUNK)
                if not block:
                    break
                done += len(block)
                if done > config.MAX_DOWNLOAD_BYTES:
                    raise UpdateError("the file is too big")
                digest.update(block)
                out.write(block)
                progress(done, total)
    except UpdateError:
        _remove(dest)
        raise
    except OSError as err:
        _remove(dest)
        raise UpdateError(f"download failed ({err.__class__.__name__})") from err
    if done == 0 or digest.hexdigest() != expected_sha256.lower():
        _remove(dest)
        raise UpdateError("the downloaded file does not match its checksum")


def _remove(path: Path) -> None:
    try:
        Path(path).unlink()
    except OSError:
        pass


def swap_files(current: Path, new: Path) -> Path:
    """Rename the running exe out of the way and put the new one in its place.

    Windows lets you rename a running program, just not overwrite it. Returns the old file.
    If anything fails the original is put back.
    """
    old = current.with_name(current.name + ".old")
    _remove(old)
    try:
        os.replace(current, old)
    except OSError as err:
        raise UpdateError("this folder is not writable") from err
    try:
        os.replace(new, current)
    except OSError as err:
        try:
            os.replace(old, current)
        except OSError:
            pass
        raise UpdateError("could not put the new file in place") from err
    return old


def restart_command(exe: Path) -> str:
    """The command line that waits ~3 seconds and then starts `exe`.

    It is passed to Windows as text (not through a script file), so folder names in any language
    work, for example a user name written in Cyrillic, Arabic or Chinese letters.
    """
    return f'cmd /d /s /c "ping -n 4 127.0.0.1 >nul & start "" "{exe}""'


def restart_helper(exe: Path) -> None:
    """Start a tiny detached command that launches the new exe once this process has gone."""
    env = dict(os.environ, PYINSTALLER_RESET_ENVIRONMENT="1")
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    subprocess.Popen(restart_command(exe), env=env, creationflags=flags, close_fds=True)


def cleanup_old() -> None:
    """Called at start-up: remove the previous version left by the last update."""
    exe = running_exe()
    if exe is not None:
        _remove(exe.with_name(exe.name + ".old"))
        _remove(exe.with_name(exe.name + ".new"))


def install(notice, progress: Callable[[int, int], None] = lambda d, t: None) -> None:
    """Download, verify and swap. Raises UpdateError. The caller restarts the app."""
    exe = running_exe()
    if exe is None:
        raise UpdateError("automatic update only works in the installed .exe")
    new = exe.with_name(exe.name + ".new")
    try:
        new.touch()                      # fail early when the folder is read-only
    except OSError as err:
        raise UpdateError("this folder is not writable") from err
    download(notice.download, notice.sha256, new, progress)
    swap_files(exe, new)

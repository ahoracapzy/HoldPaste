#!/usr/bin/env bash
# Test and build HoldPaste on your own Windows PC. Run in Git Bash from the project folder:
#
#     bash tools/build_local.sh
#
# Needs Python 3.10+ from python.org. Result: dist/HoldPaste.exe (+ .sha256, + HoldPaste-Setup.exe if Inno Setup is installed).
# Every step stops the script on the first problem, so "Done" at the end means everything passed.
set -euo pipefail
cd "$(dirname "$0")/.."

PY=python
command -v python >/dev/null 2>&1 || PY="py -3"
$PY --version
$PY -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" || { echo "Python 3.10 or newer is needed."; exit 1; }
$PY -c "import tkinter" || { echo "tkinter is missing: reinstall Python from python.org (keep 'tcl/tk' ticked)."; exit 1; }
if tasklist 2>/dev/null | grep -qi "HoldPaste.exe"; then
    echo "HoldPaste is running. Quit it from the tray icon first, then run this again."; exit 1
fi

echo "== 1/10 install the packages"
$PY -m pip install --quiet --upgrade pip
$PY -m pip install --quiet -r requirements.txt pyinstaller

echo "== 2/10 signing key (made once, then only checked)"
$PY tools/setup_keys.py

echo "== 3/10 unit tests"
$PY -m unittest discover -s tests

echo "== 4/10 open every window once (about 30 seconds, windows will flash)"
$PY tools/smoke_gui.py

echo "== 5/10 README pictures (made only if missing; set REFRESH_SHOTS=1 to redo them)"
if [ "${REFRESH_SHOTS:-0}" = "1" ] || ! ls docs/images/*.png >/dev/null 2>&1; then
    echo "Taking real screenshots of every window. Do not touch the mouse for about a minute."
    $PY tools/make_screenshots.py
else
    echo "docs/images already exists: skipped."
fi

echo "== 6/10 release readiness"
$PY tools/check_release.py

echo "== 7/10 icon and exe details"
$PY tools/make_icon.py holdpaste.ico
$PY tools/make_version_info.py version_info.txt

echo "== 8/10 build the exe"
$PY -m PyInstaller --noconfirm --clean --onefile --windowed --noupx \
    --name HoldPaste --icon holdpaste.ico --version-file version_info.txt \
    --hidden-import pystray._win32 \
    --exclude-module unittest --exclude-module pydoc --exclude-module doctest \
    --exclude-module numpy --exclude-module sqlite3 --exclude-module setuptools \
    --exclude-module pkg_resources --exclude-module PIL.ImageQt --exclude-module PIL.ImageTk \
    run_holdpaste.py
[ -f dist/HoldPaste.exe ] || { echo "dist/HoldPaste.exe was not made"; exit 1; }

echo "== 9/10 start the BUILT exe once with a throw-away data folder"
TESTDIR="$(mktemp -d)"
OUT="$TESTDIR/selftest.txt"
START=$(date +%s.%N)
APPDATA="$(cygpath -w "$TESTDIR")" ./dist/HoldPaste.exe --background --selftest "$(cygpath -w "$OUT")" &
EXE_PID=$!
for _ in $(seq 1 80); do [ -s "$OUT" ] && break; sleep 0.25; done
if [ ! -s "$OUT" ]; then
    taskkill //F //IM HoldPaste.exe //T >/dev/null 2>&1 || true
    echo "FAIL: the built exe did not start within 20 seconds."; exit 1
fi
END=$(date +%s.%N)
wait "$EXE_PID" 2>/dev/null || true
cat "$OUT"
$PY - "$START" "$END" <<'PYEOF'
import sys
seconds = float(sys.argv[2]) - float(sys.argv[1]) - 1.2     # the self-test waits 1.2 s on purpose
print(f"The exe was ready {seconds:.1f} s after launch (onefile exe, first run on this PC).")
if seconds > 5:
    print("That is slow. Antivirus scanning a brand-new exe is the usual reason; the second start is faster.")
PYEOF
grep -q "^ok " "$OUT" || { echo "FAIL: unexpected self-test result"; exit 1; }
rm -rf "$TESTDIR"

echo "== 10/10 checksums and installer"
ISCC="/c/Program Files (x86)/Inno Setup 6/ISCC.exe"
if [ -f "$ISCC" ]; then
    VERSION=$($PY -c "from holdpaste import config; print(config.VERSION)")
    "$ISCC" "//DAppVersion=$VERSION" installer/HoldPaste.iss >/dev/null && echo "Installer built: dist/HoldPaste-Setup.exe"
else
    echo "(Inno Setup is not installed: skipping the installer. The exe alone is enough to publish.)"
fi
$PY - <<'PYEOF'
import hashlib, pathlib
for name in ("HoldPaste.exe", "HoldPaste-Setup.exe"):
    path = pathlib.Path("dist") / name
    if path.exists():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        (path.parent / (name + ".sha256")).write_text(f"{digest}  {name}\n", encoding="ascii")
        print(f"{name}  {path.stat().st_size / 1e6:.1f} MB  SHA-256 {digest}")
PYEOF

echo
echo "Done. Everything passed. Next: see docs/RELEASING.md"

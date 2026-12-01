#!/usr/bin/env bash
# Try the whole update chain once, without touching this project folder.
#
#     bash tools/try_update.sh
#
# It copies the project to a temporary folder, calls the copy version 1.0.1 (or the number you give as the
# first argument), builds it, and writes a SIGNED update notice for your own server. It does NOT upload anything:
# the last lines tell you the one command that does.
# Afterwards, start the OLD exe (the one built from the real project) and it should offer "Update now".
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT="$(pwd)"
NEW="${1:-1.0.1}"
TMP="${TMPDIR:-/tmp}/holdpaste-try-update"
rm -rf "$TMP"
mkdir -p "$TMP"

echo "== copying the project to $TMP"
tar --exclude=./dist --exclude=./build --exclude=./site --exclude=./.git --exclude='__pycache__' \
    --exclude=./HoldPaste.spec -cf - . | (cd "$TMP" && tar -xf -)
cd "$TMP"

echo "== the copy is called version $NEW"
sed -i "s/^VERSION = \".*\"/VERSION = \"$NEW\"/" holdpaste/config.py
grep -n '^VERSION' holdpaste/config.py
printf '# Changelog\n\n## %s\n\nUpdate test.\n' "$NEW" > CHANGELOG.new
tail -n +2 CHANGELOG.md >> CHANGELOG.new
mv CHANGELOG.new CHANGELOG.md

echo "== building the test version (about 2 minutes)"
bash tools/build_local.sh

echo "== writing the signed update notice"
python tools/publish_update.py --from server --exe dist/HoldPaste.exe --version "$NEW" \
    --title "HoldPaste $NEW (update test)" --notes "This is only a test of the update.\nNothing else changed."

echo
echo "Ready. Nothing was uploaded yet."
echo "To send it to your server, run these two lines (the second needs the folder printed first):"
echo "  cd $TMP"
echo "  HP_SSH=hpdeploy@31.210.36.37 HP_KEY=~/.ssh/holdpaste_deploy HP_DIR=/var/www/holdpaste-site/holdpaste bash tools/upload_vps.sh"
echo "Your real project folder ($ROOT) was not changed."

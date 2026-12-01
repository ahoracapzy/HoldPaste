#!/usr/bin/env bash
# Send the new update to YOUR server (VPS). Run in Git Bash after `publish_update.py --from server`:
#
#     HP_SSH=hpdeploy@YOUR.VPS.IP HP_DIR=/var/www/holdpaste-site/holdpaste bash tools/upload_vps.sh
#
# HP_SSH  = the SSH login of your server (user@address)
# HP_DIR  = the folder on the server that is served at https://holdpaste.nettfreedaily.xyz/holdpaste/
# HP_PORT = SSH port if it is not 22 (optional)
# HP_KEY  = path of a private SSH key file (optional)
# The exe goes first and update.json last, so no user is ever told about a file that is not there yet.
set -euo pipefail
cd "$(dirname "$0")/.."

: "${HP_SSH:?Set HP_SSH, for example HP_SSH=hpdeploy@203.0.113.10}"
: "${HP_DIR:?Set HP_DIR, for example HP_DIR=/var/www/holdpaste-site/holdpaste}"
SITE="site/holdpaste"

OPTS=(-o BatchMode=no -o StrictHostKeyChecking=accept-new)
[ -n "${HP_KEY:-}" ] && OPTS+=(-i "$HP_KEY")
SSH_OPTS=("${OPTS[@]}" -p "${HP_PORT:-22}")
SCP_OPTS=("${OPTS[@]}" -P "${HP_PORT:-22}")

[ -f "$SITE/update.json" ] || { echo "Nothing to upload. Run: python tools/publish_update.py --from server --exe dist/HoldPaste.exe"; exit 1; }
EXE=$(ls -t "$SITE"/HoldPaste-*.exe | head -n 1)
echo "Uploading $(basename "$EXE") and update.json to $HP_SSH:$HP_DIR"

ssh "${SSH_OPTS[@]}" "$HP_SSH" "mkdir -p '$HP_DIR'"
scp "${SCP_OPTS[@]}" "$EXE" "$HP_SSH:$HP_DIR/"
scp "${SCP_OPTS[@]}" "$SITE/update.json" "$HP_SSH:$HP_DIR/update.json.tmp"
ssh "${SSH_OPTS[@]}" "$HP_SSH" "cd '$HP_DIR' && mv -f update.json.tmp update.json && chmod 644 update.json HoldPaste-*.exe"

echo
echo "Done. Check it: curl -s https://holdpaste.nettfreedaily.xyz/holdpaste/update.json"

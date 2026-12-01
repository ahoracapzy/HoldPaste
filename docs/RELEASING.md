# Releasing HoldPaste (and sending updates)

Two independent ways to get a new version to people. Use either or both. Installed apps check **both** update addresses
(your VPS first, then GitHub), and every notice is signed, so it does not matter which one delivers it.

```
You (Git Bash)                        VPS                      GitHub
  build_local.sh  -> dist/HoldPaste.exe
  publish_update.py --from server ----> upload_vps.sh ------->  (optional) git push update/update.json
                                        /holdpaste/update.json
                                        /holdpaste/HoldPaste-X.exe
```

## 0. One time only

1. `python tools/set_owner.py YOUR-GITHUB-NAME` if your GitHub name is not `ahoracapzy` (it rewrites all links).
2. `python tools/setup_keys.py` creates the signing key and writes the public key into `holdpaste/config.py`.
   **Back up `holdpaste-update-private.key`** and never upload it (`.gitignore` already blocks it).
3. Set up the VPS once: [`server/README.md`](../server/README.md).

## 0b. The README pictures (once, then whenever a window changes)

`bash tools/build_local.sh` takes them automatically when `docs/images/` is empty. To redo them: `REFRESH_SHOTS=1 bash tools/build_local.sh`
or just `python tools/make_screenshots.py`. They are real screenshots with numbered arrows; the numbers match the lists in `README.md`.
Look at every picture before you publish, and commit `docs/images/`. `tools/check_release.py` refuses a release while a picture the README shows is missing.

## 1. Before every release

1. Raise `VERSION` in `holdpaste/config.py`, add a `## X.Y.Z` section to `CHANGELOG.md`.
2. `bash tools/build_local.sh`. It stops at the first problem; "Done" at the end means: tests passed, every window opened,
   the built exe started and closed by itself, checksum written. Close HoldPaste first if it is running.

## 2A. Deliver from your own server (no GitHub needed)

```
python tools/publish_update.py --from server --exe dist/HoldPaste.exe --notes "What is new\nSecond line"
HP_SSH=hpdeploy@YOUR.VPS.IP HP_DIR=/var/www/holdpaste-site/holdpaste bash tools/upload_vps.sh
curl -s https://holdpaste.nettfreedaily.xyz/holdpaste/update.json
```

Installed apps notice the update within a few hours and offer **Update now**.
Old versions pause 10 days after each user first sees the update (add `--optional` to avoid that).

## 2B. Publish on GitHub

Zero CI runs (recommended while the account is new): build locally, then create the release yourself.

```
gh release create v1.0.0 dist/HoldPaste.exe dist/HoldPaste.exe.sha256 dist/HoldPaste-Setup.exe dist/HoldPaste-Setup.exe.sha256 \
   --title "HoldPaste 1.0.0" --notes-file CHANGELOG.md
```

(or use the web page: Releases, Draft a new release, drag the files in.) To keep the GitHub update channel current, after step 2A:

```
git add update && git commit -m "update notice" && git push
```

One CI run: pushing a tag builds, tests and publishes the release for you (`git tag v1.0.0 && git push origin v1.0.0`).
The workflow starts **only** for tags and when you press "Run workflow"; ordinary pushes never start it.

If you deliver from GitHub only (no VPS): after the release exists, `python tools/publish_update.py --notes "..."` reads the checksum
from the release and writes `update/update.json`; commit and push it.

## 3. If something goes wrong

- **Wrong notice published:** delete `update.json` on the VPS and from `update/` in the repository (a 404 clears it in the apps), or publish a corrected one.
- **Lost the signing key:** installed apps cannot be updated automatically any more. Ship a new release by hand with a new public key; users reinstall once.
- **Switching VPS or domain:** `python tools/set_server.py new.example.org`, build, and send that release from the **old** address one last time.

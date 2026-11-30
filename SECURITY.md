# Security policy

HoldPaste is a small local program. It keeps your texts in `%APPDATA%\HoldPaste\data.json`, installs no keyboard hook,
and makes one kind of network request: it downloads the signed `update.json` from the project's own server (or from GitHub as a fallback).

## Reporting a problem

If you find a security problem, please **do not** open a public issue. Use GitHub's
"Report a vulnerability" button on the **Security** tab of this repository, or open an issue that says only
"security report, please contact me" without details, and the maintainer will reach out.

Please include the HoldPaste version, your Windows version, and the steps to reproduce.

## What the project promises

- No keystroke logging: the app only asks Windows whether your chosen hotkey is currently held down.
- No cloud: texts never leave your computer.
- Updates are never installed without you pressing **Update now**. A downloaded file is used only if its SHA-256
  matches the checksum in the update notice, and only from addresses listed in `holdpaste/config.py`.
- Every release comes with SHA-256 checksums. Releases are built from this repository by the workflow in `.github/workflows/build.yml` or, equivalently, by `tools/build_local.sh` on the maintainer's own PC, which also starts the built exe once as a self-check.
- **Update notices are signed.** `update.json` carries an Ed25519 signature made with a private key that stays on the author's own computer. The app trusts only notices that verify against the public key built into it (`UPDATE_PUBLIC_KEY` in `holdpaste/config.py`). Unsigned or altered notices are discarded, so a hacked web server cannot lock your app, shorten the deadline or point it to another file.
- The only keys the app ever reads are your chosen hotkey and, only if you switch on "Press 1-9 while holding to copy" and only while the panel is open, the nine number keys. Nothing is recorded.

## Threat model in short

| If this is compromised | What an attacker can do | Why it stays limited |
|---|---|---|
| The update web server (VPS) or the GitHub repository's `update/` folder | Replace files on it | They cannot sign a notice, so apps ignore it. A swapped exe would fail the signed SHA-256. The two channels are independent, so losing one does not stop updates. |
| The network (Wi-Fi, ISP) | Read or block the update request | HTTPS protects it; blocking only means no notice is seen. |
| A user's `data.json` | Read that user's texts | It is a local file in the user's own profile, like any notes app. Mark secrets as "sensitive" so they are kept out of clipboard history. |
| The author's GitHub account | Publish a new release with a new public key | Mitigated by 2FA/passkey and branch protection. Apps still accept only notices signed by the original key, so they cannot be pushed to a different build through update notices. Keep the private signing key off GitHub and off the server. |
| The private signing key | Sign fake updates | Keep it offline, with a backup. If it ever leaks, ship a new release by hand with a new public key. |

Antivirus note: some tools are cautious about any program that reads key state or is packaged with PyInstaller. The source is open and builds come from the workflow in `.github/workflows/build.yml`. If your antivirus flags a release, please check the SHA-256 and report a false positive to the vendor.

## Hardening details

- Links in a notice are opened or downloaded only if they start with an address listed in `holdpaste/config.py`; everything else is ignored.
- Old versions pause only 10 days after each user first sees an update (the count is per user), with a box every other day before that. The date is always shown in advance, and a notice with `"required": false` never pauses anything.
- The in-app updater downloads next to the running exe, verifies the checksum, swaps the files, and puts the old file back if anything fails.
- Imported files are size-limited, and text such as `{{...}}` is only ever replaced by the built-in fields or your own variables: it is never executed.

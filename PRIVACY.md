# Privacy

HoldPaste is built so that **your texts never leave your computer**. This page says exactly what is stored and what is sent.

## What is stored on your computer

| What | Where | Notes |
|---|---|---|
| Your texts, groups, variables and settings | `%APPDATA%\HoldPaste\data.json` (a `.bak` copy is kept next to it) | In portable mode: the `HoldPasteData` folder next to the program. Delete the folder to erase everything. |
| Error log | `%APPDATA%\HoldPaste\error.log` | Only Python error tracebacks, never your texts. It stays on your computer. You can send a part of it if you report a bug, nobody reads it for you. |
| Automatic backups | `%APPDATA%\HoldPaste\backups\` | One copy of `data.json` per day, the last 7 days. Delete the folder any time. |
| Usage counters | inside `data.json` | How many copies you made and how many characters were pasted, for the "time saved" line. Never sent anywhere. |
| Update state | inside `data.json` | The last update notice, when it was first seen, when it was last checked. |
| Start with Windows (optional) | `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` | Only if you tick the box. Removed when you untick it or uninstall. |

## What is sent over the network

One kind of request, every few hours while the program runs: a plain `GET` of the small signed file `update.json` from
**`https://holdpaste.nettfreedaily.xyz/holdpaste/update.json`** (the project's own server) and, as a fallback, from the project's
repository on GitHub (`raw.githubusercontent.com`).

- It contains no texts, no settings, no account, no identifier and no cookie. The `User-Agent` says `HoldPaste/<version>`.
- Like any web request, it reaches the server (and GitHub) together with your IP address. The project's own server is set up **without access logs**; GitHub keeps its own logs under its own policy.
- If you choose **Update now**, the new program file is downloaded from the address in the signed notice (the project's server or its GitHub release) and checked against a signed SHA-256 before anything is replaced.
- Nothing else is ever sent: no analytics, no crash reports, no telemetry.

You can block these servers in your firewall. HoldPaste keeps working; you simply never see update notices.

## Keyboard and clipboard

- HoldPaste installs **no keyboard hook** and records nothing you type. Several times per second it asks Windows whether your chosen hotkey is held down.
- If you turn on "Press 1-9 while holding to copy", it also checks the nine number keys, only while the panel is open.
- It writes to the clipboard only when you copy a text. Texts marked **sensitive** are kept out of Windows clipboard history and cleared after the time you set.
- It reads the clipboard only for the built-in `{{clipboard}}` variable (when you copy a text that contains it), when you choose **Save clipboard as a new text** in the tray menu, and, **only if you turn on "Remember recent copies"**, to list your last few copies.
- **Recent copies are off by default.** When on, up to 10 recent text copies are kept **in memory only**: never written to disk, never in the backups, cleared when you quit or press Clear. Longer texts are skipped, and anything a password manager marks as private is never read or kept. Turning the setting off clears the list at once.
- A clipboard marked private by a password manager is never saved by any feature.

## Your control

Export your data, delete it, or move it any time: Settings, Backup, or just delete the folder above.

Questions or concerns: open an [issue](../../issues) or use the private **Security** report on this repository.

# HoldPaste: free snippet manager and text expander alternative for Windows

[![Release](https://img.shields.io/github/v/release/ahoracapzy/HoldPaste?label=download&color=5b7cfa)](../../releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
![Platform: Windows 10/11](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-blue)
![No keylogger, no account, no ads](https://img.shields.io/badge/privacy-no%20keylogger%20%7C%20no%20account-brightgreen)

**English** · [Español](#español) · [Français](#français) · [Deutsch](#deutsch) · [Português](#português) · [Русский](#русский) · [中文](#中文) · [日本語](#日本語) · [한국어](#한국어) · [العربية](#العربية) · [Türkçe](#türkçe)

**HoldPaste is a free, open-source snippet manager and copy-paste helper for Windows 10 and 11. Hold a hotkey, see all your saved texts next to the mouse, right-click one to copy it, let go, and paste with `Ctrl+V`.** No abbreviations to remember, no keyboard hook, no account, no cloud.

Use it for canned responses, email templates, terminal commands, ChatGPT / Claude / Gemini prompts, signatures, addresses, links and report templates: anything you would otherwise dig out of a notes app or retype. It runs quietly in the tray and never takes focus away from the app you are working in.

**[Download HoldPaste for Windows](../../releases/latest)** · [Features](#features) · [Screenshots](#screenshots-every-part-explained) · [FAQ](#faq) · [Privacy](#privacy-and-trust)

![HoldPaste main window: your saved snippets as cards with Copy buttons, groups, search and ready-made packs](docs/images/01-main-window.png)

## What is HoldPaste?

HoldPaste is a **text snippet manager**, **clipboard helper** and **canned-response keeper** in one small program. You keep the texts you reuse (replies, commands, prompts, templates) as cards in a simple notepad. Whenever you need one, hold a key: a panel shows every card at once, you right-click the one you want, and it is on your clipboard. Release the key and paste anywhere, in any app, any language.

It is a **text expander alternative for people who do not want to type shortcuts**. A text expander replaces an abbreviation such as `;sig` while you type, so it has to watch your keystrokes and you must remember every abbreviation. HoldPaste works the other way round: you *see* your texts and click one.

## How it works

1. Hold **Left Ctrl + Left Alt** (or the keys you choose) in any app. The panel appears next to the mouse and shows all your saved texts.
2. **Right-click** the text you want. It is copied and its card flashes green.
3. Let go of the keys. The panel hides. Press **`Ctrl+V`**.

## Who uses it

- **Customer support and sales:** canned replies, order-status answers, polite "no" templates, follow-ups.
- **Developers, sysadmins and DevOps:** shell commands, Git one-liners, SQL queries, Docker and Kubernetes snippets, config blocks.
- **AI power users:** a personal prompt library for ChatGPT, Claude, Gemini and Copilot, with `{{ask:Topic}}` for the part that changes.
- **Freelancers, writers, recruiters, teachers:** email templates, invoices notes, feedback comments, signatures, links.
- **Bug bounty hunters and pentesters:** payloads, recon commands and report templates (use only on systems you are allowed to test).
- **Everyone else:** addresses, IBANs, form answers, meeting links, phrases in any language.

## Features

**Everyday use**

- **Hold to open, release to close.** No window to manage. The panel shows all your snippets at once, in full.
- **A simple notepad.** Type your snippets into cards; they save by themselves. Groups, search, and a small menu to move, protect or delete.
- **Fill-in templates.** Put `{{ask:Name}}` or `{{ask:Day|Friday}}` in a snippet and HoldPaste asks for the value in a small box next to the mouse when you copy it. Ideal for replies, invoices and prompts that change a little each time.
- **Smart fields, no setup.** `{{date}}`, `{{date+7}}` (a week from now), `{{date-1}}`, `{{time}}`, `{{datetime}}`, `{{weekday}}`, `{{uuid}}` and `{{clipboard}}`, plus your own variables such as `{{target}}`.
- **Recent copies (optional, off by default).** Turn it on and the panel also lists your last few copies so you can copy one again or keep it as a snippet. Text only, in memory only, never written to disk.
- **Ready-made packs.** Everyday replies, fill-in templates, AI prompts, developer commands and security testing, one click each.
- **Save what you just copied.** Tray menu, **Save clipboard as a new text**.
- **Number keys (optional).** Pick a snippet with one key while you hold the hotkey.

**Safe and considerate**

- **Never steals focus.** The panel is a no-activate overlay, so your cursor stays where you were typing.
- **Game and remote-desktop friendly.** Name the programs where the hotkey must stay quiet (for example `game.exe, mstsc.exe`) or skip all full-screen programs.
- **Sensitive snippets.** Kept out of Windows clipboard history and cleared from the clipboard after the time you choose.
- **Automatic daily backup.** The last 7 days are kept next to your data; restore any of them with Import.
- **Import from anywhere.** `.json` (HoldPaste), `.csv` (columns `text`, optional `group`, `title`) or plain `.txt` (one text per line, or blocks separated by `---`). Older Excel encodings are handled.

**Install and update**

- **Installer or single file.** `HoldPaste-Setup.exe` (current user only, no admin rights, with uninstaller) or the portable `HoldPaste.exe`. Add an empty file named `HoldPaste.portable` next to the exe to keep all data in one folder (USB stick friendly).
- **Signed updates with Update now.** Updates come from the project's own server or from GitHub, are checked with a signature and a SHA-256 checksum, and install only when you press the button.
- **11 interface languages:** English, Español, Français, Deutsch, Português, Русский, 中文, 日本語, 한국어, العربية, Türkçe.
- **Free and open source** under the MIT license.

## How HoldPaste compares

| | **HoldPaste** | Text expanders (Espanso, TextExpander, PhraseExpress) | Clipboard history (Windows `Win+V`, Ditto) | A notes app |
|---|---|---|---|---|
| How you insert a text | Hold a key, right-click, `Ctrl+V` | Type an abbreviation | Open history, pick | Open app, find, copy |
| Needs to watch your typing | **No** | Yes, to detect abbreviations | No | No |
| Things to remember | Just one hotkey | Every abbreviation | Nothing | Where you saved it |
| Stores | Texts you chose to keep | Texts you chose to keep | Everything you copy | Texts you wrote |
| Fill-in fields for each use | Yes (`{{ask:...}}`) | Often, in paid or advanced setups | No | No |
| Price | Free, MIT open source | Free or paid, depending on the tool | Free | Free or paid |

They solve different problems and work well together: use HoldPaste for the texts you *choose* to keep, and a clipboard history for everything you copy by accident.

### Looking for an alternative to another tool?

- **Beeftext, Espanso, PhraseExpress, TextExpander, AutoHotkey hotstrings:** these replace abbreviations while you type. HoldPaste needs no abbreviations: hold a key, see every saved text, right-click one.
- **QuickTextPaste and other hotkey paste tools:** HoldPaste is also a free Windows tool that pastes predefined text with a hotkey, but it shows all your texts as a panel next to the mouse, with groups, search, fill-in fields and 11 languages.
- **Ditto, CopyQ, Windows `Win+V`:** these remember everything you copy. HoldPaste keeps only the texts you chose to save, so nothing sensitive is stored by accident.

## Screenshots: every part explained

All pictures are real screenshots of HoldPaste. The numbered arrows match the lists below each picture.

### The main window: your notepad of snippets

![HoldPaste main window with numbered markers on the hotkey hint, settings, groups, search, a snippet card, Copy button, card menu, new snippet, packs and footer](docs/images/01-main-window.png)

1. **Hotkey hint.** Reminds you which keys to hold (default Left Ctrl + Left Alt).
2. **Settings.** Hotkey, language, panel look, variables, backup and updates.
3. **Groups.** Click a group to show only its snippets. **New group** adds one; with a group selected, **⋯** renames or deletes it. The panel can show one group only (Settings, Panel).
4. **Search.** Filters your snippets as you type.
5. **A snippet card.** Click and type. Multi-line is fine. It saves automatically. Use `{{ask:Name}}` for fill-in fields.
6. **Copy.** Copies the snippet, same as right-clicking it in the panel. Fill-in fields are asked first.
7. **⋯ menu.** Move up or down, move to a group, mark as sensitive, or delete.
8. **New snippet.** Adds an empty card.
9. **Ready-made packs.** Adds a group such as Everyday replies, AI prompts, Developer commands or Fill-in templates.
10. **Check for updates.** Looks for a new version right now.
11. **Time saved.** After a few copies HoldPaste shows how many pastes you made and a modest estimate of typing time saved.
12. **Recent copies.** Appears only if you turn on recent copies. Opens the list of your last copies.

### The panel: hold the keys to see everything

![HoldPaste panel with all saved snippets, number keys, a recent copies section and a hint at the bottom](docs/images/02-panel.png)

1. **A snippet card.** Right-click it to copy (or left-click, if you chose that). Fill-in fields are filled in at that moment.
2. **Number.** If you turn on *Press 1-9 while holding to copy*, press that number key instead of clicking.
3. **Recent copies.** An optional section with your last copies, off by default.
4. **A recent copy.** Right-click to copy it again exactly as it was.
5. **Hint line.** Tells you how to copy and how to close the panel. You can hide it in Settings.

![The panel right after copying: the card has a green outline and the hint line says Copied](docs/images/03-panel-copied.png)

1. **Green outline.** The card you copied. Let go of the keys and press `Ctrl+V` in any app.
2. **Confirmation.** The hint line briefly says **Copied**.

### Fill-in questions: one snippet, many uses

![HoldPaste question box asking for a name and an order number when a snippet with fill-in fields is copied](docs/images/04-fill-in-box.png)

When a snippet contains `{{ask:Label}}` or `{{ask:Label|default}}`, a small box opens next to the mouse.

1. **Hint.** The box asks for the values this snippet needs.
2. **A field.** The label tells you what to type. Press **Enter** in a field to finish.
3. **A field with a default.** `{{ask:Order number|A-1042}}` starts with `A-1042` already filled in.
4. **OK.** Copies the finished text. **Esc** or **Cancel** copies nothing.

### Recent copies: copy again, or keep it

![HoldPaste recent copies window with Copy, Save as snippet and remove buttons](docs/images/05-recent-copies.png)

1. **Privacy note.** Recent copies live in memory only and disappear when HoldPaste quits.
2. **A recent copy.** Text you copied earlier. Passwords from password managers are never listed.
3. **Copy.** Puts it on the clipboard again, exactly as it was.
4. **Save as snippet.** Turns it into a permanent card in your notepad.
5. **✕.** Removes this one from the list.
6. **Clear recent copies.** Empties the whole list.

### Settings

#### General: hotkey, language, start-up

![HoldPaste settings, General tab: hotkey, language, start with Windows and recent copies](docs/images/06-settings-general.png)

1. **Your hotkey.** Default Left Ctrl + Left Alt.
2. **Change.** Click it, then hold the keys you want. Use two keys, or one safe key (Ctrl, Alt, Shift, Win or an F key) held for about a second.
3. **Language.** 11 languages, or Automatic to follow Windows.
4. **Start with Windows.** HoldPaste starts quietly in the tray.
5. **Remember recent copies.** Off by default.
6. **What it keeps.** Text only, in memory only, never saved to disk.

#### Panel: how the panel looks and behaves

![HoldPaste settings, Panel tab: position, copy button, order, width, hold delay, number keys and programs where the hotkey stays quiet](docs/images/07-settings-panel.png)

1. **Position.** Next to the mouse, or in the middle of the screen.
2. **Copy with.** Right-click (default) or left-click.
3. **Panel shows.** All snippets, or one group.
4. **Order.** Your own order, or most used first.
5. **Width.** Make the panel narrower or wider.
6. **Hold delay.** How long you hold the keys before the panel opens. A small delay avoids opening it during normal shortcuts.
7. **Clear sensitive snippets after.** Seconds until a sensitive snippet is removed from the clipboard (0 = never).
8. **Press 1-9 while holding to copy.** Optional. Number keys are checked only while the panel is open.
9. **Don't open over full-screen apps.** Keeps the panel out of games and videos.
10. **Never open in these programs.** For example `game.exe, mstsc.exe`.
11. **Preview.** Shows the panel for 10 seconds without holding any key.

#### Variables: your own fill-in values

![HoldPaste settings, Variables tab: write name = value and use double curly braces in a snippet](docs/images/08-settings-variables.png)

1. **How it works.** Write `{{name}}` in a snippet; when you copy it, it is replaced by the value you set here.
2. **Your list.** One variable per line, like `target = example.com`.
3. **Built-in fields.** `{{date}}`, `{{date+7}}`, `{{time}}`, `{{datetime}}`, `{{weekday}}`, `{{uuid}}`, `{{clipboard}}`, plus `{{ask:Name}}` to be asked each time.

#### Backup: keep your snippets safe or move them

![HoldPaste settings, Backup tab: export, import, automatic daily backups and the backup folder](docs/images/09-settings-backup.png)

1. **Export.** Saves all snippets and groups to one file.
2. **Import.** Adds snippets from `.json`, `.csv` or `.txt`, for example on a new computer.
3. **Automatic backup.** A copy is saved once a day; the last 7 days are kept.
4. **Open backup folder.** Shows the daily copies. Import can read them.

#### Updates: signed updates from the project's own server

![HoldPaste settings, Updates tab: status, check for updates and how updates work](docs/images/10-settings-updates.png)

1. **Status.** Tells you whether you are up to date and when HoldPaste last checked.
2. **Check for updates.** Looks right now.
3. **How it works.** A notice with release notes appears when a new version exists. **Update now** installs it after a safety check. The notes box appears every other day for 10 days (counted per user from the first time the app sees the update); after that the app opens only once it is updated.

#### About: version, links and help for bug reports

![HoldPaste settings, About tab: project page, report a problem, copy diagnostic info and open data folder](docs/images/11-settings-about.png)

1. **Project page.** Opens this repository.
2. **Report a problem.** Opens a new issue form.
3. **Copy diagnostic info.** Version, Windows version and non-private settings. Your snippets are never included.
4. **Open data folder.** Shows where your data file and backups live.

### First start

![HoldPaste welcome window: choose ready-made packs, start with Windows, recent copies](docs/images/12-welcome.png)

1. **Starter packs.** Optional. You can add or remove any text later.
2. **A pack.** The number in brackets is how many snippets it adds.
3. **Start with Windows.** Recommended: HoldPaste waits quietly in the tray.
4. **Recent copies.** Optional, off unless you tick it.
5. **Got it.** Closes the window; HoldPaste keeps running in the tray.

### Updates

![HoldPaste main window with an update banner showing the new version, Details and Update now](docs/images/13-update-banner.png)

1. **Update banner.** Shows the new version with **Details** and **Update now**.
2. **Check for updates.** Look again at any time.

![HoldPaste update box with release notes, Later and Update now buttons](docs/images/14-update-box.png)

1. **Title.** What the release is called.
2. **Release notes.** What changed.
3. **Later.** Closes the box. Nothing is installed.
4. **Update now.** Downloads the file, checks its signature and SHA-256, replaces the program and restarts it.

### The tray icon

HoldPaste lives in the notification area. Right-click its icon for: **Open HoldPaste**, **Save clipboard as a new text**, **Recent copies** and **Clear recent copies** (only when turned on), **Pause**, and **Quit**.

## Quick start

1. Download **`HoldPaste-Setup.exe`** or **`HoldPaste.exe`** from the [Releases](../../releases) page and verify the checksum (see below).
2. Run it. A short welcome lets you pick ready-made packs. If Windows shows a blue "Windows protected your PC" box, see the SmartScreen note below.
3. Type or paste your snippets into the cards, close the window, and HoldPaste keeps running in the tray. Hold **Left Ctrl + Left Alt** anywhere to try it.

## FAQ

### What is a good free snippet manager for Windows?
HoldPaste is a free, open-source snippet manager for Windows 10 and 11 that you operate with one held hotkey and a right-click, with no abbreviations to learn. If you prefer typing short codes, a text expander may suit you better; the comparison table above shows the difference.

### Is there a text expander alternative that does not need typed shortcuts?
Yes. HoldPaste shows all your saved texts when you hold a hotkey, and you click the one you need. Nothing watches your typing.

### Is there a free Beeftext or QuickTextPaste alternative for Windows 10 and 11?
Yes. HoldPaste is free and open source (MIT) and runs on Windows 10 and 11. Like QuickTextPaste it pastes predefined text with a hotkey, and unlike abbreviation-based tools such as Beeftext it needs no shortcuts: you hold the hotkey, see all your texts next to the mouse, and right-click one.

### Is there a snippet popup menu that appears at the mouse pointer?
Yes. While you hold the hotkey, HoldPaste shows a panel with all your saved texts right next to the mouse pointer, without taking focus away from the app you are typing in. Right-click a text to copy it, release the keys, and press `Ctrl+V`.

### How do I quickly copy and paste saved text on Windows?
Save the text as a card in HoldPaste. Next time, hold **Left Ctrl + Left Alt**, right-click the card, let go, and press **`Ctrl+V`**.

### How do I save ChatGPT, Claude or Gemini prompts and reuse them?
Keep each prompt as a card, for example in a group called "Prompts". Use `{{ask:Topic}}` or `{{clipboard}}` for the part that changes. The *AI prompts* pack gives you a starting set.

### Can I use it for canned responses in customer support?
Yes. Keep replies in a "Support" group and use `{{ask:Name}}` and `{{ask:Order number}}` so each reply is personal in two seconds.

### Is HoldPaste safe? Is it a keylogger or a virus?
No keylogger: HoldPaste installs no keyboard hook and records nothing you type. Several times per second it asks Windows whether your chosen hotkey is held down. That is all. The source is open and every release has a SHA-256 checksum. Some antivirus tools are cautious about unsigned or PyInstaller-packaged programs; compare the checksum and read the source.

### Does it work offline? Does it send my texts anywhere?
It works fully offline. Your texts live in one local file, `%APPDATA%\HoldPaste\data.json`. The only network request is the small signed update-notice file (details in [PRIVACY.md](PRIVACY.md)).

### Does it work in my terminal, browser, chat app or editor?
Yes, anywhere you can press `Ctrl+V`.

### Why does the panel not appear in my game?
Exclusive full-screen programs hide every overlay. Use borderless-window mode, or add the game to "Never open in these programs" in Settings, Panel.

### How is it different from a clipboard manager?
A clipboard manager stores everything you copy. HoldPaste stores the texts you chose to keep. The optional recent-copies list is small, in memory only, and off unless you turn it on.

### Can I run it from a USB stick? How do I uninstall or move it?
Put `HoldPaste.exe` and an empty `HoldPaste.portable` file in one folder. To uninstall, use Windows Settings, Apps. To move your snippets: Settings, Backup, Export, then Import on the other computer.

## Privacy and trust

- **No keystroke logging.** No keyboard hook, no account, no telemetry.
- **Your texts stay on your computer.** What is stored and what is sent: [PRIVACY.md](PRIVACY.md).
- **Signed updates.** Every update notice is signed (Ed25519) with a private key that lives only on the maintainer's own computer. The app holds the public key and ignores anything unsigned or altered, so a hacked server cannot push a fake update. A downloaded file must also match the signed SHA-256. Nothing is installed until you press **Update now**.
- **Fair update deadline.** Every user gets 10 days from the first time their app sees an update, with a notes box every other day. The deadline is always shown in advance; after it the old version opens only once updated.
- **Open source.** Read it, build it, change it. Security policy and threat model: [SECURITY.md](SECURITY.md).

## Install and verify

Download `HoldPaste.exe` and `HoldPaste.exe.sha256` from [Releases](../../releases), then compare the hash in PowerShell:

```powershell
(Get-FileHash .\HoldPaste.exe -Algorithm SHA256).Hash.ToLower()
```

It must match the value in `HoldPaste.exe.sha256` (or `HoldPaste-Setup.exe.sha256` for the installer).

### Windows SmartScreen warning

The first time you run a new, small program, Windows may show **"Windows protected your PC"**. It appears for every download that is not signed with a paid certificate and not yet widely seen. It does not mean a virus was found. Click **More info**, then **Run anyway**, after checking the SHA-256 as shown above.

Free code signing for open-source projects is being applied for; see the [code signing policy](CODE_SIGNING_POLICY.md).

## Build from source

Requires Python 3.10+ on Windows. In Git Bash, from the project folder:

```
bash tools/build_local.sh
```

It installs the packages, runs the tests, opens every window once as a self-check, takes the README screenshots if they are missing, builds `dist/HoldPaste.exe`, starts the built file once to prove it works, and writes the checksum. Releasing and sending updates: [docs/RELEASING.md](docs/RELEASING.md) and [server/README.md](server/README.md).

## Limitations

- Windows only for now.
- The exe is not code-signed yet, so SmartScreen shows a warning.
- The panel cannot appear over exclusive full-screen programs.
- Avoid hotkeys that clash with the language-switch shortcut (`Ctrl+Shift`, `Alt+Shift`).

## Contributing and license

Bug reports, translations and small improvements are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). MIT license: see [LICENSE](LICENSE).

---

<!-- Other languages below. Each block is a short, natural-language summary with the words people search for in that language. -->

## Español

**HoldPaste es un gestor de fragmentos de texto (snippets) gratuito y de código abierto para Windows 10 y 11. Mantén pulsada una combinación de teclas, mira todos tus textos guardados junto al ratón, haz clic derecho en uno para copiarlo, suelta y pega con `Ctrl+V`.** Sin abreviaturas que memorizar, sin keylogger, sin cuenta y sin nube.

Úsalo para respuestas rápidas de atención al cliente, plantillas de correo, comandos de terminal, prompts de ChatGPT, Claude y Gemini, firmas, direcciones y enlaces. Es una **alternativa a los expansores de texto** para quien no quiere escribir atajos, y un buen complemento del historial del portapapeles.

### Cómo funciona
1. Mantén pulsadas **Ctrl izquierdo + Alt izquierdo** (o tus propias teclas) en cualquier programa. El panel aparece junto al ratón.
2. Haz **clic derecho** en el texto que necesitas: queda copiado.
3. Suelta las teclas y pulsa **`Ctrl+V`**.

### Funciones
- Plantillas con campos que te pregunta al copiar: `{{ask:Nombre}}`, y campos automáticos como `{{date+7}}`, `{{weekday}}` o `{{uuid}}`.
- Notas con grupos y búsqueda, packs listos (respuestas, prompts de IA, comandos de desarrollo).
- Copias recientes opcionales: solo texto, solo en memoria, desactivadas por defecto.
- Copia de seguridad diaria automática; importa desde JSON, CSV y TXT.
- No roba el foco; puedes desactivarlo en juegos y escritorio remoto.
- Textos sensibles que se borran del portapapeles; actualizaciones firmadas; 11 idiomas; instalador o archivo portátil.

### Preguntas frecuentes
- **¿Es un keylogger?** No. No instala ningún gancho de teclado ni registra lo que escribes: solo pregunta a Windows si tu combinación de teclas está pulsada.
- **¿Envía mis textos a algún sitio?** No. Todo se guarda en un archivo local. Lo único que se descarga es un pequeño aviso de actualización firmado.
- **¿En qué se diferencia de un expansor de texto?** El expansor sustituye abreviaturas mientras escribes; HoldPaste te muestra tus textos y eliges uno con un clic.

**[Descargar HoldPaste para Windows](../../releases/latest)**

## Français

**HoldPaste est un gestionnaire de snippets (extraits de texte) gratuit et open source pour Windows 10 et 11. Maintenez un raccourci, voyez tous vos textes enregistrés près de la souris, faites un clic droit sur l'un d'eux pour le copier, relâchez, puis collez avec `Ctrl+V`.** Pas d'abréviations à retenir, pas de keylogger, pas de compte, pas de cloud.

Pratique pour les réponses types du support client, les modèles d'e-mails, les commandes de terminal, les prompts ChatGPT, Claude et Gemini, les signatures, adresses et liens. C'est une **alternative aux expanseurs de texte** pour ceux qui ne veulent pas taper de raccourcis, et le complément idéal d'un historique du presse-papiers.

### Comment ça marche
1. Maintenez **Ctrl gauche + Alt gauche** (ou vos propres touches) dans n'importe quelle application. Le panneau apparaît près de la souris.
2. Faites un **clic droit** sur le texte voulu : il est copié.
3. Relâchez les touches et appuyez sur **`Ctrl+V`**.

### Fonctions
- Modèles avec champs à remplir au moment de copier : `{{ask:Prénom}}`, et champs automatiques comme `{{date+7}}`, `{{weekday}}` ou `{{uuid}}`.
- Bloc-notes avec groupes et recherche, packs prêts à l'emploi (réponses, prompts IA, commandes de développement).
- Copies récentes optionnelles : texte seulement, en mémoire seulement, désactivées par défaut.
- Sauvegarde quotidienne automatique ; import depuis JSON, CSV et TXT.
- Ne vole jamais le focus ; peut rester silencieux dans les jeux et le bureau à distance.
- Textes sensibles effacés du presse-papiers ; mises à jour signées ; 11 langues ; installateur ou version portable.

### Questions fréquentes
- **Est-ce un keylogger ?** Non. Aucun hook clavier, rien de ce que vous tapez n'est enregistré : le programme demande seulement à Windows si votre raccourci est enfoncé.
- **Mes textes sont-ils envoyés quelque part ?** Non. Tout reste dans un fichier local. Seul un petit avis de mise à jour signé est téléchargé.
- **Quelle différence avec un expanseur de texte ?** Un expanseur remplace des abréviations pendant que vous tapez ; HoldPaste affiche vos textes et vous cliquez sur celui qu'il vous faut.

**[Télécharger HoldPaste pour Windows](../../releases/latest)**

## Deutsch

**HoldPaste ist ein kostenloser Open-Source-Snippet-Manager (Textbaustein-Manager) für Windows 10 und 11. Tastenkombination gedrückt halten, alle gespeicherten Textbausteine neben der Maus sehen, mit Rechtsklick kopieren, loslassen und mit `Strg+V` einfügen.** Keine Kürzel zum Merken, kein Keylogger, kein Konto, keine Cloud.

Gedacht für Antwortvorlagen im Kundensupport, E-Mail-Vorlagen, Terminal-Befehle, Prompts für ChatGPT, Claude und Gemini, Signaturen, Adressen und Links. Es ist eine **Alternative zu Textexpandern** für alle, die keine Kürzel tippen möchten, und eine sinnvolle Ergänzung zum Verlauf der Zwischenablage.

### So funktioniert es
1. In einem beliebigen Programm **linke Strg + linke Alt** (oder eigene Tasten) gedrückt halten. Das Panel erscheint neben der Maus.
2. Mit **Rechtsklick** den gewünschten Text kopieren.
3. Tasten loslassen und **`Strg+V`** drücken.

### Funktionen
- Vorlagen mit Eingabefeldern beim Kopieren: `{{ask:Name}}`, dazu automatische Felder wie `{{date+7}}`, `{{weekday}}` oder `{{uuid}}`.
- Notizblock mit Gruppen und Suche, fertige Pakete (Antworten, KI-Prompts, Entwickler-Befehle).
- Optionaler Verlauf der letzten Kopien: nur Text, nur im Arbeitsspeicher, standardmäßig aus.
- Automatische tägliche Sicherung; Import aus JSON, CSV und TXT.
- Stiehlt nie den Fokus; in Spielen und Remote-Desktop abschaltbar.
- Sensible Texte werden aus der Zwischenablage gelöscht; signierte Updates; 11 Sprachen; Installer oder portable Datei.

### Häufige Fragen
- **Ist das ein Keylogger?** Nein. Es gibt keinen Tastatur-Hook und nichts von dem, was Sie tippen, wird aufgezeichnet. Das Programm fragt Windows nur, ob Ihre Tastenkombination gedrückt ist.
- **Werden meine Texte irgendwohin gesendet?** Nein. Alles liegt in einer lokalen Datei. Heruntergeladen wird nur eine kleine, signierte Update-Mitteilung.
- **Wie unterscheidet es sich von einem Textexpander?** Ein Textexpander ersetzt Kürzel während des Tippens; HoldPaste zeigt Ihre Texte, und Sie klicken den passenden an.

**[HoldPaste für Windows herunterladen](../../releases/latest)**

## Português

**O HoldPaste é um gerenciador de snippets (trechos de texto) gratuito e de código aberto para Windows 10 e 11. Mantenha pressionada uma combinação de teclas, veja todos os seus textos salvos ao lado do mouse, clique com o botão direito em um para copiar, solte e cole com `Ctrl+V`.** Sem abreviações para decorar, sem keylogger, sem conta e sem nuvem.

Use para respostas prontas de atendimento ao cliente, modelos de e-mail, comandos de terminal, prompts do ChatGPT, Claude e Gemini, assinaturas, endereços e links. É uma **alternativa aos expansores de texto** para quem não quer digitar atalhos e um ótimo complemento ao histórico da área de transferência.

### Como funciona
1. Mantenha pressionadas **Ctrl esquerdo + Alt esquerdo** (ou suas próprias teclas) em qualquer programa. O painel aparece ao lado do mouse.
2. Clique com o **botão direito** no texto desejado: ele é copiado.
3. Solte as teclas e pressione **`Ctrl+V`**.

### Recursos
- Modelos com campos perguntados na hora de copiar: `{{ask:Nome}}`, além de campos automáticos como `{{date+7}}`, `{{weekday}}` e `{{uuid}}`.
- Bloco de notas com grupos e busca, pacotes prontos (respostas, prompts de IA, comandos de desenvolvimento).
- Cópias recentes opcionais: apenas texto, apenas na memória, desligadas por padrão.
- Backup diário automático; importação de JSON, CSV e TXT.
- Nunca rouba o foco; pode ficar quieto em jogos e área de trabalho remota.
- Textos sensíveis apagados da área de transferência; atualizações assinadas; 11 idiomas; instalador ou versão portátil.

### Perguntas frequentes
- **É um keylogger?** Não. Não há gancho de teclado e nada do que você digita é gravado: o programa apenas pergunta ao Windows se a sua combinação de teclas está pressionada.
- **Meus textos são enviados para algum lugar?** Não. Tudo fica em um arquivo local. Só é baixado um pequeno aviso de atualização assinado.
- **Qual a diferença para um expansor de texto?** O expansor troca abreviações enquanto você digita; o HoldPaste mostra seus textos e você clica no que precisa.

**[Baixar o HoldPaste para Windows](../../releases/latest)**

## Русский

**HoldPaste — бесплатный менеджер сниппетов (шаблонов текста) с открытым исходным кодом для Windows 10 и 11. Удерживайте сочетание клавиш, увидите все сохранённые тексты рядом с мышью, кликните правой кнопкой по нужному, чтобы скопировать, отпустите клавиши и вставьте через `Ctrl+V`.** Не нужно запоминать сокращения, нет кейлоггера, аккаунта и облака.

Подходит для готовых ответов в поддержке, шаблонов писем, команд терминала, промптов для ChatGPT, Claude и Gemini, подписей, адресов и ссылок. Это **альтернатива расширителям текста** для тех, кто не хочет набирать сокращения, и хорошее дополнение к истории буфера обмена.

### Как это работает
1. В любой программе удерживайте **левый Ctrl + левый Alt** (или свои клавиши). Панель появится рядом с мышью.
2. Кликните **правой кнопкой** по нужному тексту — он скопирован.
3. Отпустите клавиши и нажмите **`Ctrl+V`**.

### Возможности
- Шаблоны с вопросами при копировании: `{{ask:Имя}}`, а также автоматические поля `{{date+7}}`, `{{weekday}}`, `{{uuid}}`.
- Блокнот с группами и поиском, готовые наборы (ответы, промпты для ИИ, команды разработчика).
- Необязательные недавние копии: только текст, только в памяти, по умолчанию выключены.
- Автоматическая ежедневная резервная копия; импорт из JSON, CSV и TXT.
- Не забирает фокус; можно отключить в играх и удалённом рабочем столе.
- Чувствительные тексты удаляются из буфера обмена; подписанные обновления; 11 языков; установщик или портативный файл.

### Частые вопросы
- **Это кейлоггер?** Нет. Клавиатурных хуков нет, то, что вы печатаете, не записывается: программа лишь спрашивает у Windows, удерживается ли ваше сочетание клавиш.
- **Отправляются ли мои тексты куда-либо?** Нет. Всё хранится в локальном файле. Скачивается только небольшое подписанное уведомление об обновлении.
- **Чем отличается от расширителя текста?** Расширитель подменяет сокращения во время набора; HoldPaste показывает ваши тексты, и вы нажимаете на нужный.

**[Скачать HoldPaste для Windows](../../releases/latest)**

## 中文

**HoldPaste 是适用于 Windows 10 和 11 的免费开源文本片段（snippet）管理器。按住快捷键，鼠标旁就会显示你保存的所有常用文本，右键点击即可复制，松开按键后用 `Ctrl+V` 粘贴。** 无需记缩写，没有键盘记录，无需账号，不用云。

适合客服快捷回复、邮件模板、终端命令、ChatGPT / Claude / Gemini 提示词（prompt）、签名、地址和链接。它是**文本扩展工具的替代方案**，适合不想输入缩写的人，也是剪贴板历史的好搭档。

### 使用方法
1. 在任意程序中按住 **左 Ctrl + 左 Alt**（或你自定义的按键），面板会出现在鼠标旁边。
2. **右键点击**需要的文本，即可复制。
3. 松开按键，按 **`Ctrl+V`** 粘贴。

### 功能
- 复制时弹出填空：`{{ask:姓名}}`，以及自动字段 `{{date+7}}`、`{{weekday}}`、`{{uuid}}`。
- 带分组和搜索的记事本，内置模板包（常用回复、AI 提示词、开发命令）。
- 可选的“最近复制”：仅文本、仅存于内存，默认关闭。
- 每日自动备份；可从 JSON、CSV、TXT 导入。
- 不抢焦点；可在游戏和远程桌面中保持安静。
- 敏感文本会从剪贴板清除；带签名的更新；11 种语言；安装版或便携版。

### 常见问题
- **这是键盘记录器吗？** 不是。它不安装键盘钩子，也不记录你输入的内容，只是询问 Windows 你的快捷键是否被按住。
- **我的文本会被上传吗？** 不会。所有内容保存在本地文件中，只会下载一个很小的带签名更新通知。
- **和文本扩展工具有什么区别？** 文本扩展工具在你打字时替换缩写；HoldPaste 直接显示你的文本，点一下即可。

**[下载适用于 Windows 的 HoldPaste](../../releases/latest)**

## 日本語

**HoldPaste は、Windows 10 / 11 向けの無料・オープンソースのスニペット管理ツールです。ホットキーを押し続けると、保存した定型文がマウスの横にすべて表示され、右クリックでコピー、キーを離して `Ctrl+V` で貼り付けられます。** 略語を覚える必要はなく、キーロガーも、アカウントも、クラウドも使いません。

カスタマーサポートの定型文、メールのテンプレート、ターミナルのコマンド、ChatGPT・Claude・Gemini のプロンプト、署名、住所、リンクに便利です。略語を入力したくない人のための**テキスト展開ツールの代わり**であり、クリップボード履歴の良い補完にもなります。

### 使い方
1. 任意のアプリで **左Ctrl + 左Alt**（または好みのキー）を押し続けます。マウスの横にパネルが表示されます。
2. 使いたい文を**右クリック**するとコピーされます。
3. キーを離して **`Ctrl+V`** で貼り付けます。

### 主な機能
- コピー時に入力欄が開くテンプレート：`{{ask:名前}}`。自動フィールド `{{date+7}}`、`{{weekday}}`、`{{uuid}}` も使えます。
- グループと検索付きのメモ帳、すぐ使えるパック（返信文、AI プロンプト、開発コマンド）。
- 任意の「最近のコピー」：テキストのみ、メモリ上のみ、初期設定はオフ。
- 毎日の自動バックアップ。JSON・CSV・TXT からのインポート。
- フォーカスを奪わず、ゲームやリモートデスクトップでは無効にできます。
- 機密テキストはクリップボードから消去。署名付きアップデート。11 言語。インストーラー版とポータブル版。

### よくある質問
- **キーロガーですか？** いいえ。キーボードフックは使わず、入力内容も記録しません。ホットキーが押されているかを Windows に確認するだけです。
- **テキストはどこかに送信されますか？** いいえ。すべてローカルのファイルに保存されます。ダウンロードされるのは署名付きの小さな更新通知だけです。
- **テキスト展開ツールとの違いは？** テキスト展開は入力中に略語を置き換えますが、HoldPaste は保存した文を表示し、クリックで選べます。

**[Windows 版 HoldPaste をダウンロード](../../releases/latest)**

## 한국어

**HoldPaste는 Windows 10/11용 무료 오픈소스 텍스트 스니펫 관리자입니다. 단축키를 누르고 있으면 저장해 둔 상용구가 마우스 옆에 모두 나타나고, 오른쪽 클릭으로 복사한 뒤 키를 놓고 `Ctrl+V`로 붙여넣으면 됩니다.** 약어를 외울 필요가 없고, 키로거도, 계정도, 클라우드도 없습니다.

고객 응대 답변, 이메일 템플릿, 터미널 명령어, ChatGPT·Claude·Gemini 프롬프트, 서명, 주소, 링크에 유용합니다. 약어 입력이 싫은 사람을 위한 **텍스트 확장기 대안**이며, 클립보드 기록과 함께 쓰기에도 좋습니다.

### 사용 방법
1. 아무 프로그램에서나 **왼쪽 Ctrl + 왼쪽 Alt**(또는 원하는 키)를 누르고 있으면 마우스 옆에 패널이 나타납니다.
2. 원하는 텍스트를 **오른쪽 클릭**하면 복사됩니다.
3. 키를 놓고 **`Ctrl+V`**를 누릅니다.

### 주요 기능
- 복사할 때 값을 묻는 템플릿: `{{ask:이름}}`, 그리고 `{{date+7}}`, `{{weekday}}`, `{{uuid}}` 같은 자동 필드.
- 그룹과 검색이 있는 메모장, 바로 쓰는 팩(답변, AI 프롬프트, 개발 명령어).
- 선택 기능인 '최근 복사': 텍스트만, 메모리에만 저장, 기본값은 꺼짐.
- 매일 자동 백업, JSON·CSV·TXT 가져오기.
- 포커스를 빼앗지 않으며 게임과 원격 데스크톱에서는 끌 수 있습니다.
- 민감한 텍스트는 클립보드에서 삭제, 서명된 업데이트, 11개 언어, 설치 버전과 휴대용 버전.

### 자주 묻는 질문
- **키로거인가요?** 아닙니다. 키보드 후크를 설치하지 않고 입력 내용을 기록하지 않습니다. 단축키가 눌려 있는지 Windows에 물어볼 뿐입니다.
- **내 텍스트가 어딘가로 전송되나요?** 아니요. 모든 것은 로컬 파일에 저장되며, 내려받는 것은 서명된 작은 업데이트 알림뿐입니다.
- **텍스트 확장기와 무엇이 다른가요?** 텍스트 확장기는 입력하는 동안 약어를 바꿔 주지만, HoldPaste는 저장한 텍스트를 보여 주고 클릭해서 고릅니다.

**[Windows용 HoldPaste 다운로드](../../releases/latest)**

<div dir="rtl">

## العربية

**HoldPaste مدير مقتطفات نصية (Snippets) مجاني ومفتوح المصدر لنظام ويندوز 10 و11. اضغط باستمرار على اختصار لوحة المفاتيح لترى كل نصوصك المحفوظة بجانب المؤشر، انقر بزر الفأرة الأيمن على النص لنسخه، ثم اترك المفاتيح والصق بالضغط على `Ctrl+V`.** لا اختصارات تحتاج إلى حفظها، ولا برنامج تسجيل لوحة المفاتيح، ولا حساب، ولا سحابة.

مناسب للردود الجاهزة في خدمة العملاء، وقوالب البريد الإلكتروني، وأوامر الطرفية، ونصوص ChatGPT وClaude وGemini، والتوقيعات والعناوين والروابط. وهو **بديل لأدوات توسيع النص** لمن لا يريد كتابة الاختصارات، ومكمّل جيد لسجل الحافظة.

### طريقة العمل
1. في أي برنامج، اضغط باستمرار على **Ctrl الأيسر + Alt الأيسر** (أو مفاتيحك الخاصة). تظهر اللوحة بجانب المؤشر.
2. انقر بزر الفأرة **الأيمن** على النص المطلوب فيُنسخ.
3. اترك المفاتيح ثم اضغط **`Ctrl+V`**.

### المزايا
- قوالب بحقول تُسأل عنها عند النسخ: `{{ask:الاسم}}`، وحقول تلقائية مثل `{{date+7}}` و`{{weekday}}` و`{{uuid}}`.
- دفتر ملاحظات بمجموعات وبحث، وحزم جاهزة (ردود، نصوص للذكاء الاصطناعي، أوامر للمطورين).
- «النسخ الأخيرة» اختيارية: نص فقط، في الذاكرة فقط، ومعطّلة افتراضيًا.
- نسخة احتياطية يومية تلقائية، واستيراد من JSON وCSV وTXT.
- لا يسرق التركيز، ويمكن إيقافه في الألعاب وسطح المكتب البعيد.
- النصوص الحساسة تُمسح من الحافظة، وتحديثات موقّعة، و11 لغة، ونسخة تثبيت أو نسخة محمولة.

### أسئلة شائعة
- **هل هو برنامج تسجيل لوحة المفاتيح؟** لا. لا يستخدم أي خُطّاف للوحة المفاتيح ولا يسجّل ما تكتبه؛ يسأل ويندوز فقط إن كان اختصارك مضغوطًا.
- **هل تُرسل نصوصي إلى أي مكان؟** لا. كل شيء محفوظ في ملف محلي، ولا يُنزَّل سوى إشعار تحديث صغير موقّع.
- **ما الفرق عن أداة توسيع النص؟** أداة التوسيع تستبدل الاختصارات أثناء الكتابة، أما HoldPaste فيعرض نصوصك وتنقر على ما تحتاجه.

**[تنزيل HoldPaste لنظام ويندوز](../../releases/latest)**

</div>

## Türkçe

**HoldPaste, Windows 10 ve 11 için ücretsiz ve açık kaynaklı bir metin parçacığı (snippet) yöneticisidir. Bir kısayol tuşunu basılı tutun, kayıtlı tüm metinlerinizi fare imlecinin yanında görün, birine sağ tıklayarak kopyalayın, tuşları bırakın ve `Ctrl+V` ile yapıştırın.** Ezberlenecek kısaltma yok, keylogger yok, hesap yok, bulut yok.

Müşteri desteği için hazır yanıtlar, e-posta şablonları, terminal komutları, ChatGPT, Claude ve Gemini komutları (prompt), imzalar, adresler ve bağlantılar için idealdir. Kısaltma yazmak istemeyenler için bir **metin genişletici alternatifidir** ve pano geçmişini güzel tamamlar.

### Nasıl çalışır
1. Herhangi bir programda **sol Ctrl + sol Alt** tuşlarını (veya kendi seçtiğiniz tuşları) basılı tutun. Panel fare imlecinin yanında açılır.
2. İstediğiniz metne **sağ tıklayın**, kopyalanır.
3. Tuşları bırakın ve **`Ctrl+V`** tuşuna basın.

### Özellikler
- Kopyalarken değer soran şablonlar: `{{ask:Ad}}`, ayrıca `{{date+7}}`, `{{weekday}}`, `{{uuid}}` gibi otomatik alanlar.
- Gruplu ve aramalı not defteri, hazır paketler (yanıtlar, yapay zekâ komutları, geliştirici komutları).
- İsteğe bağlı "son kopyalananlar": yalnızca metin, yalnızca bellekte, varsayılan olarak kapalı.
- Günlük otomatik yedek; JSON, CSV ve TXT dosyalarından içe aktarma.
- Odağı çalmaz; oyunlarda ve uzak masaüstünde sessiz kalacak şekilde ayarlanabilir.
- Hassas metinler panodan silinir; imzalı güncellemeler; 11 dil; kurulum veya taşınabilir sürüm.

### Sık sorulan sorular
- **Keylogger mı?** Hayır. Klavye kancası yoktur ve yazdığınız hiçbir şey kaydedilmez; program yalnızca kısayol tuşunuzun basılı olup olmadığını Windows'a sorar.
- **Metinlerim bir yere gönderiliyor mu?** Hayır. Her şey yerel bir dosyada durur. Yalnızca küçük, imzalı bir güncelleme bildirimi indirilir.
- **Metin genişleticiden farkı nedir?** Metin genişletici siz yazarken kısaltmaları değiştirir; HoldPaste metinlerinizi gösterir, ihtiyacınız olana tıklarsınız.

**[HoldPaste'i Windows için indir](../../releases/latest)**

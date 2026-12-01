# Launch checklist: getting HoldPaste found

Everything here is for the maintainer. Nothing in the app depends on it.

## 1. GitHub "About" box (repository page, the gear icon)

**Description** (keep it plain and literal; this is what search engines and AI assistants read first):

> Free, open-source snippet manager and text expander alternative for Windows 10/11. Hold a hotkey, right-click a saved text to copy it, paste with Ctrl+V. Fill-in templates, recent copies, daily backup, signed updates. No keylogger, no account. 11 languages.

**Website:** `https://ahoracapzy.github.io/HoldPaste/` (after enabling GitHub Pages: Settings, Pages, Deploy from branch `main`, folder `/docs`).

**Topics** (add all that apply):
GitHub allows 20. These are the 20 to use (name, description and topics weigh most in GitHub search):
`snippet-manager` `snippets` `text-snippets` `text-expander` `clipboard-manager` `canned-responses` `email-templates` `text-templates` `copy-paste` `productivity` `windows` `windows-10` `windows-11` `hotkey` `prompt-manager` `chatgpt-prompts` `python` `tkinter` `open-source` `privacy`

**Social preview** (Settings, General, Social preview): upload a 1280x640 picture. A crop of `docs/images/02-panel.png` on a plain background works well.

## 2. Release page text (first release)

> **HoldPaste 1.0.0** is a free snippet manager for Windows 10/11. Hold a hotkey, right-click a saved text, release, paste with Ctrl+V.
>
> - Fill-in templates (`{{ask:Name}}`), smart fields (`{{date+7}}`, `{{weekday}}`, `{{uuid}}`)
> - Optional recent copies (memory only), automatic daily backup, import from JSON / CSV / TXT
> - No keyboard hook, no account, no cloud. Signed updates. 11 languages.
>
> Download `HoldPaste-Setup.exe` (installer) or `HoldPaste.exe` (portable) and check the SHA-256 in the `.sha256` files.

Releases are indexed by search engines: keep the title literal (name + what it is) and attach both exe files.

## 3. Where to list it (free, one time each, be honest in every description)

- **winget** and **Scoop**: `python tools/make_packages.py` prepares the manifests (see that file's header).
- **AlternativeTo** (many people search "X alternatives" there and on Google): add HoldPaste as a new app, category Text Expanders, platform Windows, license MIT, then mark it as an alternative to Beeftext, QuickTextPaste, PhraseExpress, Espanso, TextExpander, Simple Snippets - Text Library and Ditto. Use the one-line English description from section 4.
- **Product Hunt**, **Hacker News (Show HN)**, **Reddit** (for example r/windows, r/software, r/productivity, r/sideproject): read each community's self-promotion rules first, say you made it, describe what it does, and answer questions. One post per community.
- **Awesome lists** on GitHub for productivity or clipboard tools: send a pull request that follows the list's format.
- **Downloads sites** (MajorGeeks, Softpedia, Neowin software): submit the portable exe; they run their own virus scans.
- Write about it once in a place you own (a blog or a dev.to post) with real use cases: search engines like a page that explains a problem and its solution better than a list of features.

## 4. Short descriptions for posts and store pages (one line each)

- **English:** Free Windows snippet manager: hold a hotkey, right-click a saved text, paste. No typing shortcuts, no keylogger.
- **Español:** Gestor de snippets gratuito para Windows: mantén una tecla, clic derecho en un texto y pega. Sin atajos que memorizar ni keylogger.
- **Français :** Gestionnaire de snippets gratuit pour Windows : maintenez une touche, clic droit sur un texte, collez. Sans abréviations ni keylogger.
- **Deutsch:** Kostenloser Textbaustein-Manager für Windows: Taste halten, Text mit Rechtsklick kopieren, einfügen. Keine Kürzel, kein Keylogger.
- **Português:** Gerenciador de snippets gratuito para Windows: segure uma tecla, clique com o botão direito num texto e cole. Sem atalhos, sem keylogger.
- **Русский:** Бесплатный менеджер сниппетов для Windows: удерживайте клавишу, правый клик по тексту, вставьте. Без сокращений и кейлоггера.
- **中文：** 免费的 Windows 文本片段管理器：按住快捷键，右键点击文本，粘贴。无需记缩写，没有键盘记录。
- **日本語：** Windows 向け無料スニペット管理ツール。キーを押し続け、定型文を右クリックして貼り付け。略語もキーロガーも不要。
- **한국어:** Windows용 무료 스니펫 관리자: 키를 누른 채 상용구를 오른쪽 클릭해 붙여넣기. 약어도 키로거도 필요 없음.
- **العربية:** مدير مقتطفات نصية مجاني لويندوز: اضغط على اختصار، انقر بالزر الأيمن على النص، ثم الصق. بلا اختصارات ولا تسجيل للوحة المفاتيح.
- **Türkçe:** Windows için ücretsiz snippet yöneticisi: tuşu basılı tutun, metne sağ tıklayın, yapıştırın. Kısaltma yok, keylogger yok.

Suggested hashtags: `#Windows #Productivity #OpenSource #CopyPaste #ChatGPT #Snippets`

## 5. First upload to a new GitHub account (keep the account calm)

New accounts are watched more closely. A few habits keep things quiet:

1. Turn on two-factor sign-in (a passkey or an authenticator app) **before** anything else.
2. Upload the project as **one commit** (one drag-and-drop upload on github.com, or one `git push` of a single commit), not as dozens of small pushes.
3. Do not start Actions until you need a release: `build.yml` runs only for a `v*` tag or a manual "Run workflow", and `codeql.yml` is manual. Build locally with `bash tools/build_local.sh` and attach the files to the release yourself.
4. Create **one** release (not several in a row), then wait a few days before adding packages or posting links in other places.
5. Use a real profile (name, photo, short bio) and, in Settings, Emails, keep your address private and use GitHub's no-reply address for commits.
6. Do not star, follow or comment in bulk, and do not ask others to. Let people find the project through the places listed above.

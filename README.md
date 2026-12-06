# Bufferly

<p align="center"><img src="assets/icon.png" width="112" alt="Bufferly icon"></p>

**English** · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [简体中文](README.zh.md)

A cross-platform tabbed notepad for storing DevOps scratch text. Runs on
**Linux, Windows and macOS** (Python 3 + PySide6/Qt). Text is saved
automatically and the window can stay on top of other windows.

## Features

- Multiple tabs, each with its own **name**, **color** and highlighting language.
- A close button at the right edge of every tab; double-click it to rename.
- Unique tab names: duplicates get numbered automatically — `Buffer`,
  `Buffer (2)`, `Buffer (3)`.
- Drag tabs with the mouse, including into the other pane when the screen is split.
- The tab color is the tab background; change it with a right-click on the name.
- **Automatic language detection** from the content (YAML, JSON, Shell, Python,
  XML, SQL, TOML, INI, Markdown) — works while typing and via the **Detect
  language** button. The list also includes Dockerfile, Terraform/HCL,
  PowerShell, Nginx, Makefile, JavaScript, TypeScript, Go and C#. A manual
  choice disables auto-detection for that tab.
- Syntax highlighting via **Pygments** (the same code on every OS).
- Line numbers and current-line highlighting in the editor.
- **Markdown preview** in a split window: the **Preview** button or `Ctrl+M`;
  the preview updates as you type and follows the current theme.
- **Quick Markdown formatting**: bold, italic, headings, lists, quotes, links,
  code and horizontal rules.
- Autosave 0.7 s after typing and when the window closes.
- **Always on top** option — the window behaves like a sticky note.
- **Background opacity** presets (30–100%) in **Settings**: the background
  becomes translucent while the text stays opaque and crisp. The setting is
  remembered.
- Paste text and images from the clipboard directly into a note (`Ctrl+V`;
  `Ctrl+Shift+V` forces an image).
- Copy the whole current tab to the clipboard.
- **Search and replace** across all buffers at once (`Ctrl+F` / `Ctrl+H`):
  a match list with jump-to and highlighting, replace one or all, regular
  expressions, case sensitivity, whole words, and current-tab-only search.
- **Open and save regular files** (`Ctrl+O`, `Ctrl+Shift+S`) and drag files into
  the window: text opens in a new tab with syntax highlighting by extension,
  an image is added as a screenshot.
- When saving, the extension is chosen from the buffer's language; you can
  change it to any other in the dialog.
- **Reopen a closed tab** (`Ctrl+Shift+T`) and close tabs with the middle mouse button.
- Cursor position, scroll position, selected screenshot, pane sizes and the
  maximized state are restored between runs.
- Line/word/character counter and save status.
- App theme (system / light / dark), remembered on exit.
- Font size (9–32 pt), including `Ctrl+wheel` and `Ctrl++` / `Ctrl+-`;
  reset with `Ctrl+0`. The setting is remembered on exit.
- Tab text and names stay bright even when the window is not focused.
- Only one instance can run at a time, so two windows never overwrite each
  other's `notes.json`.
- A corrupted `notes.json` is saved as `notes.corrupt-YYYYMMDD-HHMMSS.json`
  with a warning instead of being overwritten by the next crash.
- **Multilingual interface**: English (default), Russian, Spanish, German,
  French and Simplified Chinese. On first launch the app detects the language
  from your system locale and asks you to confirm it; the language can be
  changed at any time in **Settings → Interface language**.

## Quick start

Python 3.9+ is required.

**Linux / macOS:**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python devops-notepad.py
```

**Windows (PowerShell):**

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python devops-notepad.py
```

## Installation

### Linux / macOS

```bash
chmod +x install.sh
./install.sh             # launcher + menu entry (Linux) or .app (macOS)
./install.sh --autostart # also start with the session
./install.sh --hotkey    # also bind Ctrl+Alt+N (Linux/GNOME)
```

Flags can be combined: `./install.sh --autostart --hotkey`.
Installation goes into your home directory and needs no `sudo`. The script
creates a dedicated virtual environment so the system Python stays untouched.

### Windows

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

With autostart:

```powershell
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Autostart
```

The script creates a virtual environment in `%LOCALAPPDATA%\Bufferly`, a Start
menu shortcut and, optionally, an autostart entry.

## Prebuilt binaries

Bufferly can be packaged with PyInstaller, so Python is not needed on the
target machine.

### Download

GitHub Actions builds Linux, Windows and macOS binaries when a `v*` tag is
pushed (for example `v2.2.20`) or manually via **Actions → Build binaries →
Run workflow**. Files appear in the run artifacts, and for tags in the GitHub
Release.

- `...-onedir.tar.gz` / `.zip` — a folder with the app, fastest startup
  (recommended);
- `...-onefile...` / `.exe` — a single file that unpacks to a temporary folder
  at startup and takes a little longer to launch;
- on macOS both archives contain a `.app`.

Long lines wrap to the window width in all tabs; wrapping can be disabled in
**Settings → Word wrap** and the setting is remembered between runs.

The Linux binary targets glibc 2.35+ (Ubuntu 22.04 or newer) — a requirement of
PySide6 itself. The macOS build in CI is Apple Silicon (`arm64`); for Intel,
build on an Intel Mac or add `macos-15-intel` to the workflow matrix.

### Build it yourself

Linux/macOS:

```bash
./build.sh
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -File .\build.ps1
```

The scripts create a `.build-venv` environment, install PyInstaller and put the
result in `dist/`. The Windows binary must be built on Windows and the macOS
binary on macOS. A finished binary can be checked with
`Bufferly --check` (exit code `0` means everything is in place).

### Signing and warnings

- Windows SmartScreen may warn if the binary is not signed.
- macOS Gatekeeper: for an unsigned `.app`, right-click → **Open**, or run
  `xattr -dr com.apple.quarantine Bufferly.app`.
- Linux: the same system libraries as for the pip version are required
  (`libxcb-cursor0` etc.).

## Keyboard shortcuts

| Keys | Action |
| --- | --- |
| `Ctrl+N` | new tab |
| `Ctrl+O` | open a file in a new tab |
| `Ctrl+Shift+S` | save the current buffer to a file |
| `Ctrl+S` | save now |
| `Ctrl+W` | close the tab (the last tab is cleared instead) |
| `Ctrl+Shift+T` | reopen the last closed tab |
| `Ctrl+Shift+C` | copy the tab text |
| `Ctrl+F` | open the search and replace panel |
| `Ctrl+H` | open the panel focused on the replace field |
| `F3` / `Shift+F3` | find next / previous |
| `Ctrl+Alt+C` | copy the current screenshot to the clipboard |
| `Ctrl+PageUp` / `Ctrl+PageDown` | previous / next tab |
| `Ctrl+M` | toggle the Markdown preview |
| `Ctrl+Shift+H` | show/hide the second pane with an independent buffer |
| `Ctrl+V` | paste text; an image is added only if there is no text in the clipboard |
| `Ctrl+Shift+V` | paste an image from the clipboard as a screenshot |
| `Ctrl+B` | bold |
| `Ctrl+I` | italic |
| `Ctrl+K` | link |
| `Ctrl++` / `Ctrl+-` / `Ctrl+0` | increase / decrease / reset the font |
| `Ctrl+wheel` | smoothly change the font size |
| `F1` | keyboard shortcut help |
| `F2` | rename the tab (focus the name field) |
| `Esc` | close the search panel |
| `Ctrl+Q` | quit |

Double-clicking a tab name also focuses the rename field. The middle mouse
button closes a tab. Right-clicking a tab opens a menu: rename, color, move to
the other pane, close.

Theme, font size and background opacity are configured in **Settings** and
remembered on exit.

## Search and replace

The panel opens with `Ctrl+F` (find field) or `Ctrl+H` (replace field focused),
and from the **Edit** menu. If text was selected in the editor before opening,
it is inserted into the search field. `Enter` and the **Find** button jump to
the next match; double-clicking a row in the list opens the right tab and
selects the match. `Esc` closes the panel.

Flags: **case sensitive**, **whole word**, **Regex** (Python regular
expressions) and **in all tabs** (on by default). When the last flag is off,
only the current buffer is searched. All matches are highlighted in the editor,
the current one more brightly. **Replace** changes the current match and jumps
to the next; **Replace all** changes every match, including in the other pane.
The list and counter update automatically while typing and after edits. The
results pane can be resized with the splitter.

## Screenshots and split screen

- **Screenshots** are stored not in `notes.json` but as separate files in the
  `screenshots/` folder next to `notes.json`; the note keeps a relative link.
  Add a screenshot via **File → Screenshots → Add screenshot…** (or drag an
  image into the window), **Paste from clipboard** (`Ctrl+V`; if the clipboard
  contains text, the text is pasted, while `Ctrl+Shift+V` always pastes an
  image), or **Take window screenshot**. **Remove screenshot** deletes the link
  and only deletes the file if no other tab references it.
  **Clear screenshots in bulk…** opens a list of the current tab's screenshots:
  tick the group you want (or **Select all**) and click **Clear**.
  **Clear all screenshots…** removes every screenshot in the tab after a
  confirmation. Screenshot files are deleted only when nothing references them
  any more. The same actions are available in **File → Screenshots** and in the
  image right-click menu.
- **Copying a screenshot to other apps** — `Ctrl+Alt+C`, the **Copy screenshot
  to clipboard** item in **File → Screenshots**, right-click on the image, or
  `Ctrl+C` while the image itself has focus. A real PNG image (plus a file link)
  is placed on the clipboard, so it can be pasted into a messenger, document or
  graphics editor.
- Switching between screenshots of one note — the **◀ / ▶** arrows in the
  screenshot pane, the **Next/Previous screenshot** menu, or right-click on the
  image. Next to the arrows is a `Screenshot 2/5` counter; with a single
  screenshot the arrows are hidden.
- **Split screen** (**View** menu):
  - **editor + Markdown preview** — `Ctrl+M`;
  - **text + screenshot** — **Text + screenshot**, shows the current screenshot
    next to the note;
  - **two different buffers side by side** — **Two buffers side by side**
    (`Ctrl+Shift+H`), two independent tab panes. Drag a tab onto the tab strip or
    the text of the second pane; **Move to other pane** does the same from the
    menu and the tab right-click menu. When the second pane is turned off, its
    tabs move to the left pane automatically and remain editable — buffers never
    disappear. When it is turned back on, they return to their places in the
    right pane; the layout is remembered, including between runs.

Screenshot state, the selected frame, panes, opacity and split mode are saved in
`notes.json`. Files with no remaining references (for example after a tab is
deleted) are removed automatically, but only after 7 days — fresh images are
left alone in case the action is undone.

## Markdown

The preview opens with the **Preview** button in the top bar or `Ctrl+M`. The
editor and preview share the window and the divider can be dragged. The preview
updates 0.3 s after typing and uses the current theme colors. The scroll
position is preserved on refresh.

The menu with the letter **B** inserts markup: bold, italic, strikethrough,
heading, bulleted and numbered lists, quote, link, inline and block code, and a
horizontal rule. If text is selected, the markup wraps the selection; otherwise
markers are inserted with the cursor placed for the text.

External links from the preview open in the system browser. Tables, code
blocks, quotes and `- [ ]` / `- [x]` checklists are supported (shown as ☐ and
☑).

The preview is optional: without the `markdown` library it shows the source
text in a plain block while everything else keeps working. Syntax highlighting
is optional too — without `Pygments` the editor works as a plain text editor.

## Where data is stored

All tabs live in a single JSON file, `notes.json`:

| OS | Path |
| --- | --- |
| Linux | `~/.config/bufferly/notes.json` |
| macOS | `~/Library/Application Support/bufferly/notes.json` |
| Windows | `%APPDATA%\bufferly\notes.json` |

On the first launch the old `andrometaculasters` configuration folder is
migrated to `bufferly` automatically, so existing notes and settings are kept.
If the old instance is still running, the app keeps using the old folder until
it exits.

On Linux/macOS the file is created with `600` permissions, since the buffer may
contain secrets. Writes are atomic (temporary file + `os.replace`); if the JSON
is corrupted it is renamed to `notes.corrupt-YYYYMMDD-HHMMSS.json` (the last 5
copies are kept), the app shows a warning and starts fresh. Only one instance
can run at a time, which protects the file from being overwritten by two
windows. The format is compatible with the old GTK version, so old tabs and
settings load correctly.

## Interface language

The interface is translated into English, Russian, Spanish, German, French and
Simplified Chinese. English is the default. On first launch Bufferly detects
the language from the system locale and asks whether to keep it; the answer is
saved in `notes.json` under the `language` key. You can change the language at
any time in **Settings → Interface language**; the app offers to restart so the new
language is applied everywhere.

Translation catalogs live in `i18n.py`. English source strings are the keys, so
a missing translation falls back to the original English string.

## Support the project

Bufferly is free and open source. If it saves you time, you can support its
development. GitHub Sponsors, Stripe and PayPal do not work for maintainers in
Russia, so the available options are listed in [DONATE.md](DONATE.md) —
Boosty, DonationAlerts, CloudTips, YooMoney, T-Bank and crypto.

The **Help → Support the project** menu item opens the donation page, and
**Help → Project website** opens the repository.

## Tests and CI

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
```

Tests run Qt in `offscreen` mode and never touch the real configuration folder:
state, search, languages, screenshots, import and tab restore are checked in a
temporary directory. GitHub Actions runs the tests and linter on every push and
pull request (`.github/workflows/tests.yml`), and the binary build additionally
verifies that `APP_VERSION` matches the `v*` tag.

## Dependencies

```bash
pip install -r requirements.txt
```

- **PySide6** — cross-platform UI (Qt 6);
- **Pygments** — syntax highlighting;
- **markdown** — Markdown preview.

Building binaries additionally needs **PyInstaller**; `build.sh` and `build.ps1`
install it automatically.

On Ubuntu/Debian, Qt may need:

```bash
sudo apt install python3-venv libxcb-cursor0 libxkbcommon-x11-0 libegl1
```

If Linux shows `Could not load the Qt platform plugin "xcb"`, install the
packages above. On Wayland, if the window misbehaves, try:

```bash
QT_QPA_PLATFORM=xcb python devops-notepad.py
```

## Project files

- `devops-notepad.py` — the application;
- `i18n.py` — interface translations and locale detection;
- `requirements.txt` — Python dependencies;
- `requirements-dev.txt` — pytest and ruff for tests;
- `tests/` — automated tests for the core logic;
- `install.sh` — installation on Linux/macOS;
- `install.ps1` — installation on Windows;
- `build.sh`, `build.ps1` — binary builds;
- `assets/` — icons and their generator;
- `.github/workflows/build.yml` — binary build in GitHub Actions;
- `.github/workflows/tests.yml` — tests and linter;
- `devops-notepad.desktop` — Linux desktop entry.

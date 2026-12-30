# Bufferly

<p align="center"><img src="assets/icon.png" width="112" alt="Bufferly icon"></p>

**English** · [Русский](README.ru.md) · [Español](README.es.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [简体中文](README.zh.md)

A cross-platform tabbed notepad for storing DevOps scratch text. Runs on
**Linux, Windows and macOS** (Python 3 + PySide6/Qt). Text is saved
automatically, and the window can stay on top of other windows.

## Features

- **Tabs** with names (up to 20 characters), colors and highlighting languages;
  drag them between panes, restore closed tabs and keep the layout between runs.
- **Automatic language detection** and **Pygments** syntax highlighting for
  YAML, JSON, Shell, Python, XML, SQL, TOML, INI, Markdown, Dockerfile,
  Terraform, PowerShell, Nginx, Makefile, JavaScript, TypeScript, Go and C#.
- **Indentation lint** for Python, YAML and Makefile: mixed tabs/spaces and
  wrong indentation are underlined with an explanation. Check reports (for
  example Dockerfile lint, `.env` check, secret scan, Kubernetes audit and
  Compose warnings) also highlight the problem lines in place — hover
  shows the explanation; the text itself is not changed. `F8` / `Shift+F8`
  jump between highlighted problems, frequently used tools can be pinned
  to **Tools → Favorites**, and tool runs can be repeated (`Ctrl+Shift+R`) or
  recorded as macros.
- **Search and replace** across all tabs with regex, case and whole-word
  options, a match list and search history. An interactive **regex assistant**
  (`Ctrl+Shift+G`) offers live match highlighting, capture groups, token
  explanations, templates and replacement previews.
- **Markdown preview** with quick formatting and synchronized scrolling.
- **Screenshots and split screen**: image + text, editor + preview, or two
  independent buffers side by side with diff highlighting.
- **File explorer** on the left: browse folders and open documents with a
  double click; the panel can be collapsed (`Ctrl+Shift+E`).
- **Files and encodings**: open, save and drag files; automatic detection of
  UTF-8/UTF-16, Windows-125x, KOI8-R, CP866, ISO-8859-5 and CJK encodings.
- **DevOps tools** in the **Tools** menu: text cleanup, Base64/URL/hex/HTML,
  YAML/JSON/TOML/CSV/.env conversions, JSON/YAML/XML formatting and validation,
  Kubernetes helpers, Dockerfile lint, Compose/CI summaries, secret scanning,
  network and log analysis, JSON path/flatten/TypeScript/Go/Schema generation
  and JSON diff, HTTP response and access log parsing, User-Agent and crontab
  explanations, `/etc/hosts` and systemd unit checks, `authorized_keys` and
  PEM expiry audits, high-entropy scans, UUID/token/password generation, hashes
  and HMAC, SSH fingerprints, certificate details, chmod and cron helpers,
  JWT decoding, timestamps, tab diff and a ZIP export.
- **iptables rule builder** with a live preview, IPv4/IPv6, NAT, conntrack,
  comments and optional `sudo`; it only generates the command.
- **Password encryption** for individual tabs (Fernet + PBKDF2); only a salt
  and ciphertext are stored in `notes.json`.
- **Snapshots**, automatic backups, recent files and crash recovery for
  `notes.json`.
- **Interface**: light/dark/system themes with four color schemes (Slate, Nord,
  Aurora, Sand), background opacity, always on top, compact mode, editor font,
  accent color, command palette and six languages
  (English, Russian, Spanish, German, French, Simplified Chinese).

## Quick start

Python 3.9+ is required.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python bufferly.py
```

On Windows use `py -3 -m venv .venv` and `.venv\Scripts\Activate.ps1`.
The installer, prebuilt binaries and system dependencies are described in
[install.md](docs/install.md).

## Documentation

| Guide | English | Русский | Contents |
| --- | --- | --- | --- |
| Installation | [install.md](docs/install.md) | [install.ru.md](docs/install.ru.md) | Requirements, installers, binaries, building, dependencies |
| Everyday use | [usage.md](docs/usage.md) | [usage.ru.md](docs/usage.ru.md) | Shortcuts, search, screenshots, split screen, Markdown, language |
| Tools reference | [tools.md](docs/tools.md) | [tools.ru.md](docs/tools.ru.md) | Every command in the **Tools** menu, with examples |
| Data and security | [data.md](docs/data.md) | [data.ru.md](docs/data.ru.md) | Storage, snapshots, crash recovery, encryption, export |
| Development | [development.md](docs/development.md) | [development.ru.md](docs/development.ru.md) | Tests, CI, project layout |

## Support the project

Bufferly is free and open source. If it saves you time, you can support its
development. GitHub Sponsors, Stripe and PayPal do not work for maintainers in
Russia, so the available options are listed in [DONATE.md](DONATE.md) —
Boosty, DonationAlerts, CloudTips, YooMoney, T-Bank and crypto.

The **Help → Support the project** menu item opens the donation page, and
**Help → Project website** opens the repository.

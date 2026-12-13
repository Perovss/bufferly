# Installation and binaries

**English** · [Русский](install.ru.md) · [Back to README](../README.md)

This guide covers running Bufferly from source, installing it on Linux, macOS
and Windows, prebuilt binaries, building your own, and dependencies.

- [Requirements](#requirements)
- [Quick start](#quick-start)
- [Installation](#installation)
- [Prebuilt binaries](#prebuilt-binaries)
- [Build it yourself](#build-it-yourself)
- [Signing and warnings](#signing-and-warnings)
- [Dependencies](#dependencies)

## Requirements

- Python 3.9 or newer.
- Linux, Windows or macOS.
- On Ubuntu/Debian, Qt may need extra system packages; see
  [Dependencies](#dependencies).

## Quick start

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
pushed (for example `v2.3.0`) or manually via **Actions → Build binaries →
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

## Build it yourself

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

## Signing and warnings

- Windows SmartScreen may warn if the binary is not signed.
- macOS Gatekeeper: for an unsigned `.app`, right-click → **Open**, or run
  `xattr -dr com.apple.quarantine Bufferly.app`.
- Linux: the same system libraries as for the pip version are required
  (`libxcb-cursor0` etc.).

## Dependencies

```bash
pip install -r requirements.txt
```

- **PySide6** — cross-platform UI (Qt 6);
- **Pygments** — syntax highlighting;
- **markdown** — Markdown preview;
- **PyYAML** — YAML formatting, validation and YAML ↔ JSON conversion;
- **cryptography** — password encryption for tabs (optional at runtime: without
  it the rest of the app still works, but encryption actions are disabled).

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

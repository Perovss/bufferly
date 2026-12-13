# Development and testing

**English** · [Русский](development.ru.md) · [Back to README](../README.md)

This guide covers tests, CI and the project layout. For dependencies and local
setup see [install.md](install.md).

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

## Project files

- `devops-notepad.py` — the application;
- `i18n.py` — interface translations and locale detection;
- `docs/` — detailed guides: installation, usage, tools, data and development;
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

## Documentation

- [install.md](install.md) — installation, binaries, dependencies;
- [usage.md](usage.md) — shortcuts, search, screenshots, Markdown, language;
- [tools.md](tools.md) — every Tools command in detail (also
  [in Russian](tools.ru.md));
- [data.md](data.md) — storage, snapshots, encryption;
- `development.md` — this file.

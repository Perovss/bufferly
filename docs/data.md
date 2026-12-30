# Data, snapshots and security

**English** · [Русский](data.ru.md) · [Back to README](../README.md)

This guide explains where Bufferly keeps tabs, screenshots and snapshots, how
writes are protected, and how password encryption works.

- [Where data is stored](#where-data-is-stored)
- [Screenshots](#screenshots)
- [Snapshots](#snapshots)
- [Crash recovery](#crash-recovery)
- [Password encryption](#password-encryption)
- [Export](#export)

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
contain secrets. Writes are atomic (temporary file + `os.replace`). Only one
instance can run at a time, which protects the file from being overwritten by
two windows. The format is compatible with the old GTK version, so old tabs and
settings load correctly.

## Screenshots

Screenshots are stored as separate files in the `screenshots/` folder next to
`notes.json`, and the note keeps a relative link. Files with no remaining
references (for example after a tab is deleted) are removed automatically, but
only after 7 days — fresh images are left alone in case the action is undone.

See [usage.md](usage.md#screenshots-and-split-screen) for adding, copying and
clearing screenshots.

## Snapshots

**File → Snapshots** saves and restores the whole tab set. A snapshot copies
`notes.json` into the `snapshots/` folder; the last 20 snapshots are kept. A
snapshot of the current session is created automatically before a restore, so a
mistaken restore can be undone.

## Automatic backups

In addition to manual snapshots, Bufferly periodically copies `notes.json` into
`backups/` as `notes-YYYYMMDD-HHMMSS.json` (owner-only, mode `0600`). Automatic
backups are deduplicated by SHA-256 so no new file is written when the state has
not changed. **Settings → Backups…** lets you enable or disable them, set the
interval (1–1440 minutes, default 10) and the retention period (1–3650 days,
default 30); backups older than the retention period are pruned automatically.
The dialog also has **Back up now** and **Open folder** buttons.

## Crash recovery

If `notes.json` is corrupted, it is renamed to
`notes.corrupt-YYYYMMDD-HHMMSS.json` (the last 5 copies are kept), the app shows
a warning and starts fresh instead of overwriting the damaged file on the next
crash.

## Password encryption

**Tools → Encryption** protects individual tabs with a password. The password
is never written to disk: `notes.json` stores only a random salt and the
encrypted token. Encryption uses Fernet (AES-CBC with authentication) and a key
derived with PBKDF2-HMAC-SHA256 and 200,000 iterations.

- **Encrypt tab…** prompts for the password twice and encrypts the current tab.
- **Lock tab now** clears the editor and makes it read-only.
- **Unlock tab** asks for the password and decrypts the tab in memory.
- **Remove encryption…** asks for the password and stores the text as plaintext
  again.

Encrypted tabs start locked after a restart until the password is entered. The
`cryptography` package is required. Details are in
[tools.md](tools.md#encryption).

## Export

**Tools → Export all tabs…** writes every tab into a ZIP archive with file
extensions derived from the highlighting language. The archive contains only
tab text, without screenshots or encryption metadata. Locked encrypted tabs are
exported as empty files; unlock them first if you need their contents. See
[tools.md](tools.md#export-all-tabs).

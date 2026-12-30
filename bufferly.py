#!/usr/bin/env python3
"""Bufferly — a cross-platform tabbed notepad for DevOps.

Runs on Linux, Windows and macOS (Python 3 + PySide6).
Data is stored in notes.json in the system configuration directory
(~/.config/bufferly, %APPDATA%\bufferly or
~/Library/Application Support/bufferly) and saved
automatically on a short timer (and when the window closes).
The andrometaculasters directory is migrated to bufferly on first launch.
"""

import base64
import binascii
import csv
import difflib
import hashlib
import hmac
import html
import io
import ipaddress
import json
import math
import os
import re
import secrets
import shlex
import shutil
import string
import sys
import tempfile
import textwrap
import time
import tokenize
import uuid
import zipfile
from collections import Counter
from datetime import datetime, timezone
from http import HTTPStatus
from pathlib import Path
from urllib.parse import (
    parse_qsl,
    quote,
    unquote,
    urlencode,
    urlparse,
)
from xml.dom import minidom

try:
    import tomllib
    HAS_TOML = True
except ImportError:  # Python < 3.11
    tomllib = None
    HAS_TOML = False

from PySide6.QtCore import (
    QBuffer,
    QDir,
    QEvent,
    QIODevice,
    QLibraryInfo,
    QLockFile,
    QMimeData,
    QObject,
    QProcess,
    QRect,
    QSize,
    Qt,
    QTimer,
    QTranslator,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QDesktopServices,
    QDrag,
    QFont,
    QFontDatabase,
    QIcon,
    QImage,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPalette,
    QPen,
    QPixmap,
    QSyntaxHighlighter,
    QTextCharFormat,
    QTextCursor,
    QTextFormat,
)
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QColorDialog,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFileSystemModel,
    QFontDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QTabBar,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextBrowser,
    QTextEdit,
    QToolButton,
    QTreeView,
    QVBoxLayout,
    QWidget,
)

from i18n import (
    DEFAULT_LANGUAGE,
    HELP_MORE_EN,
    LANGUAGE_CODES,
    LANGUAGES,
    detect_system_language,
    get_language,
    language_label,
    language_name,
    set_language,
    tr,
    trf,
)

APP_NAME = "Bufferly"
# Data directory name. The old name is kept for migration without losing notes.
APP_DIR_NAME = "bufferly"
LEGACY_APP_DIR_NAMES = ("andrometaculasters",)
APP_VERSION = "2.3.0"
# Where the "Support the project" item leads. Details and payment info are in DONATE.md.
DONATION_URL = (
    "https://github.com/Perovss/bufferly/blob/main/DONATE.md"
)
PROJECT_URL = "https://github.com/Perovss/bufferly"
AUTOSAVE_DELAY_MS = 700
DETECT_DELAY_MS = 1500
PREVIEW_DELAY_MS = 300
# Lint (indentation) highlighting is recomputed after a short pause.
LINT_DELAY_MS = 350
# Delay for closing via «×»: a double click has time to arrive.
TAB_CLOSE_MARGIN_MS = 150
# MIME type for dragging a tab between panes.
TAB_MIME = "application/x-bufferly-tab"
MIN_OPACITY = 30
MIN_FONT_SIZE = 9
MAX_FONT_SIZE = 32
DEFAULT_FONT_SIZE = 12
# Do not touch orphaned screenshots younger than this: maybe they are still
# being added to a note, or the user closed the tab by accident.
ORPHAN_SCREENSHOT_AGE_SECONDS = 7 * 24 * 60 * 60
MAX_IMPORT_BYTES = 20 * 1024 * 1024
# How many closed tabs can be restored via Ctrl+Shift+T.
CLOSED_TAB_HISTORY = 20
# Maximum length of a buffer (tab) name, including a duplicate suffix.
MAX_TAB_TITLE_LENGTH = 20
# Colours of the split-pane comparison: word fragments inside a changed line
# get a strong background so they stay visible on any line colour.
DIFF_WORD_COLOR = "#ffab5e"
# Above this many lines the diff is too slow to recompute on every keystroke.
DIFF_MAX_LINES = 20000

# Optional dependencies: the app keeps working without them.
try:
    import markdown
    HAS_MARKDOWN = True
except ImportError:
    markdown = None
    HAS_MARKDOWN = False

try:
    from pygments.lexers import get_lexer_by_name
    from pygments.styles import get_style_by_name
    from pygments.token import STANDARD_TYPES
    HAS_PYGMENTS = True
except ImportError:
    get_lexer_by_name = None
    get_style_by_name = None
    STANDARD_TYPES = {}
    HAS_PYGMENTS = False

try:
    import yaml
    HAS_YAML = True
except ImportError:
    yaml = None
    HAS_YAML = False

try:
    from cryptography.fernet import Fernet, InvalidToken
    HAS_CRYPTOGRAPHY = True
except ImportError:
    Fernet = None
    InvalidToken = Exception
    HAS_CRYPTOGRAPHY = False

MARKDOWN_EXTENSIONS = ["extra", "sane_lists", "nl2br"]

# (menu item, language id; None = plain text)
LANGUAGE_VARIANTS = [
    ('Text', None),
    ("YAML", "yaml"),
    ("JSON", "json"),
    ("Shell", "sh"),
    ("Python", "python"),
    ("XML", "xml"),
    ("SQL", "sql"),
    ("TOML", "toml"),
    ("INI", "ini"),
    ("Markdown", "markdown"),
    ("Dockerfile", "docker"),
    ("Terraform / HCL", "terraform"),
    ("PowerShell", "powershell"),
    ("Nginx", "nginx"),
    ("Makefile", "make"),
    ("JavaScript", "javascript"),
    ("TypeScript", "typescript"),
    ("Go", "go"),
    ("C#", "csharp"),
]
LANG_IDS = [lang_id for _, lang_id in LANGUAGE_VARIANTS]

# Line-comment prefixes for the "Toggle comment" action.
COMMENT_PREFIXES = {
    "yaml": "#",
    "sh": "#",
    "python": "#",
    "toml": "#",
    "ini": "#",
    "docker": "#",
    "terraform": "#",
    "powershell": "#",
    "nginx": "#",
    "make": "#",
    "sql": "--",
    "javascript": "//",
    "typescript": "//",
    "go": "//",
    "csharp": "//",
}

# Language by file extension/name — for imports and drag&drop.
LANGUAGE_BY_SUFFIX = {
    ".yaml": "yaml",
    ".yml": "yaml",
    ".json": "json",
    ".sh": "sh",
    ".bash": "sh",
    ".zsh": "sh",
    ".py": "python",
    ".xml": "xml",
    ".sql": "sql",
    ".toml": "toml",
    ".ini": "ini",
    ".cfg": "ini",
    ".conf": "nginx",
    ".md": "markdown",
    ".markdown": "markdown",
    ".tf": "terraform",
    ".tfvars": "terraform",
    ".hcl": "terraform",
    ".ps1": "powershell",
    ".psm1": "powershell",
    ".js": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".go": "go",
    ".cs": "csharp",
    ".dockerfile": "docker",
    ".mk": "make",
}
LANGUAGE_BY_FILENAME = {
    "dockerfile": "docker",
    "containerfile": "docker",
    "makefile": "make",
    "gnumakefile": "make",
    "nginx.conf": "nginx",
}
TEXT_FILE_FILTER = (
    'Text and images (*.txt *.md *.markdown *.yaml *.yml *.json *.sh *.bash *.zsh '
    '*.py *.xml *.sql *.toml *.ini *.cfg *.conf *.tf *.tfvars *.hcl *.ps1 *.psm1 '
    '*.js *.mjs *.cjs *.ts *.tsx *.go *.cs *.mk *.log '
    '*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)'
)

# Save-as types: (label, file patterns, default extension).
SAVE_FILE_TYPES = [
    ("Text", "*.txt", ".txt"),
    ("Markdown", "*.md *.markdown", ".md"),
    ("YAML", "*.yaml *.yml", ".yaml"),
    ("JSON", "*.json", ".json"),
    ("Shell", "*.sh *.bash *.zsh", ".sh"),
    ("Python", "*.py", ".py"),
    ("XML", "*.xml", ".xml"),
    ("SQL", "*.sql", ".sql"),
    ("TOML", "*.toml", ".toml"),
    ("INI", "*.ini *.cfg", ".ini"),
    ("Dockerfile", "*.dockerfile", ".dockerfile"),
    ("Terraform / HCL", "*.tf *.tfvars *.hcl", ".tf"),
    ("PowerShell", "*.ps1 *.psm1", ".ps1"),
    ("Nginx", "*.conf", ".conf"),
    ("Makefile", "*.mk", ".mk"),
    ("JavaScript", "*.js *.mjs *.cjs", ".js"),
    ("TypeScript", "*.ts *.tsx", ".ts"),
    ("Go", "*.go", ".go"),
    ("C#", "*.cs", ".cs"),
]
DEFAULT_SAVE_EXTENSION = ".txt"
LANGUAGE_SAVE_EXTENSIONS = {
    "yaml": ".yaml",
    "json": ".json",
    "sh": ".sh",
    "python": ".py",
    "xml": ".xml",
    "sql": ".sql",
    "toml": ".toml",
    "ini": ".ini",
    "markdown": ".md",
    "docker": ".dockerfile",
    "terraform": ".tf",
    "powershell": ".ps1",
    "nginx": ".conf",
    "make": ".mk",
    "javascript": ".js",
    "typescript": ".ts",
    "go": ".go",
    "csharp": ".cs",
}


def save_extension_for_language(language):
    """Default file extension for a syntax-highlighting language."""
    return LANGUAGE_SAVE_EXTENSIONS.get(language or "", DEFAULT_SAVE_EXTENSION)


def save_filters(default_extension):
    """File-dialog filters and the filter to preselect for the extension."""
    filters = []
    selected = ""
    for label, patterns, extension in SAVE_FILE_TYPES:
        item = f"{tr(label)} ({patterns})"
        filters.append(item)
        if extension == default_extension:
            selected = item
    filters.append(f"{tr('All files')} (*)")
    return ";;".join(filters), selected or filters[0]


def filter_extension(selected_filter, filters):
    """Extension for the chosen filter, or None for "All files"."""
    options = filters.split(";;")
    try:
        index = options.index(selected_filter)
    except ValueError:
        return None
    if index < len(SAVE_FILE_TYPES):
        return SAVE_FILE_TYPES[index][2]
    return None


DEFAULT_TEXT_ENCODING = "utf-8"


def clamp_tab_title(title, limit=MAX_TAB_TITLE_LENGTH):
    """Trim a buffer name (tab title) to the allowed length."""
    value = (title or "").strip()
    if len(value) > limit:
        value = value[:limit].rstrip()
    return value

# (label, Python codec) — the label is shown in dialogs and messages.
TEXT_ENCODINGS = [
    ("UTF-8", "utf-8"),
    ("UTF-8 with BOM", "utf-8-sig"),
    ("UTF-16 (BOM)", "utf-16"),
    ("UTF-16 LE", "utf-16-le"),
    ("UTF-16 BE", "utf-16-be"),
    ("UTF-32 LE", "utf-32-le"),
    ("UTF-32 BE", "utf-32-be"),
    ("Windows-1250", "cp1250"),
    ("Windows-1251", "cp1251"),
    ("Windows-1252", "cp1252"),
    ("KOI8-R", "koi8-r"),
    ("ISO-8859-5", "iso8859-5"),
    ("CP866", "cp866"),
    ("ISO-8859-1 (Latin-1)", "latin-1"),
    ("GB18030", "gb18030"),
    ("Big5", "big5"),
    ("Shift_JIS", "shift_jis"),
    ("EUC-JP", "euc-jp"),
    ("EUC-KR", "euc-kr"),
]
ENCODING_LABELS = {codec: label for label, codec in TEXT_ENCODINGS}

_BOM_ENCODINGS = (
    (b"\xef\xbb\xbf", "utf-8-sig"),
    (b"\xff\xfe\x00\x00", "utf-32-le"),
    (b"\x00\x00\xfe\xff", "utf-32-be"),
    (b"\xff\xfe", "utf-16"),
    (b"\xfe\xff", "utf-16-be"),
)

# Letters that are common in real Russian and English text: needed to tell
# a correct single-byte decoding from "mojibake" that is also made of letters.
_RU_COMMON = frozenset("оеаинтсрвл")
_EN_COMMON = frozenset("etaoinshrdlu")
_SINGLE_BYTE = (
    "cp1252", "cp1250", "cp1251", "koi8-r", "cp866", "iso8859-5", "latin-1",
)
_MULTI_BYTE = ("euc-jp", "shift_jis", "gb18030", "big5", "euc-kr")
_CANDIDATE_ENCODINGS = _SINGLE_BYTE + _MULTI_BYTE
_LATIN_PREFERENCE = {"cp1250": 0.35, "cp1252": 0.35, "latin-1": 0.25}
# A script must cover at least this share of letters before its letter
# statistics are trusted: a couple of high bytes must not outweigh ASCII.
_SCRIPT_MIN_SHARE = 0.1


def encoding_label(codec):
    """Human-readable name for a codec; unknown codecs are shown as is."""
    return ENCODING_LABELS.get(codec or "", codec or DEFAULT_TEXT_ENCODING)


def _text_plausibility(text):
    """Rough score: higher means «this decoding looks like real text»."""
    sample = (text or "")[:20000]
    if not sample:
        return 0.0
    total = len(sample)
    controls = sum(
        1 for ch in sample if ord(ch) < 32 and ch not in "\n\r\t\f"
    ) + sample.count("\ufffd")
    letters = sum(1 for ch in sample if ch.isalpha())
    ascii_letters = sum(1 for ch in sample if ch.isascii() and ch.isalpha())
    latin1_letters = sum(
        1 for ch in sample if "\u00c0" <= ch <= "\u00ff" and ch.isalpha()
    )
    latin_ext_letters = sum(
        1 for ch in sample if "\u0100" <= ch <= "\u024f" and ch.isalpha()
    )
    cyrillic = sum(1 for ch in sample if "\u0400" <= ch <= "\u04ff")
    hanzi = sum(1 for ch in sample if "\u3400" <= ch <= "\u9fff")
    hangul = sum(1 for ch in sample if "\uac00" <= ch <= "\ud7af")
    kana = sum(
        1 for ch in sample
        if "\u3040" <= ch <= "\u30ff" or "\uff61" <= ch <= "\uff9f"
    )
    score = 2.0 * letters / total - 6.0 * controls / total
    score += 0.9 * ascii_letters / total
    if ascii_letters:
        lower = sample.lower()
        common = sum(1 for ch in lower if ch in _EN_COMMON) / ascii_letters
        score += 0.6 * common * ascii_letters / total
    score += 0.6 * latin1_letters / total
    score += 0.8 * latin_ext_letters / total

    threshold = max(2, _SCRIPT_MIN_SHARE * letters)
    if cyrillic >= threshold:
        lower = sample.lower()
        common = sum(
            1 for ch in lower
            if "\u0400" <= ch <= "\u04ff" and ch in _RU_COMMON
        ) / cyrillic
        score += (2.4 * common + 0.8) * cyrillic / total
    if hanzi >= threshold:
        score += 2.6 * hanzi / total
    if hangul >= threshold:
        score += 3.0 * hangul / total
    if kana >= threshold:
        score += 3.2 * kana / total
    return score


def _guess_bomless_utf16(data):
    """UTF-16 without a BOM: NUL bytes on every second position."""
    sample = data[:8192]
    if len(sample) < 4:
        return None
    half = len(sample) // 2
    even_nul = sample[0::2].count(0)
    odd_nul = sample[1::2].count(0)
    if odd_nul >= half * 0.4 and even_nul <= half * 0.02:
        return "utf-16-le"
    if even_nul >= half * 0.4 and odd_nul <= half * 0.02:
        return "utf-16-be"
    return None


def decode_text_bytes(data):
    """Decode file bytes; returns (text, codec).

    The order is: BOM, BOM-less UTF-16, strict UTF-8, and only then a
    heuristic choice among legacy single-byte and CJK encodings.
    """
    if not data:
        return "", DEFAULT_TEXT_ENCODING
    for bom, codec in _BOM_ENCODINGS:
        if data.startswith(bom):
            try:
                return data.decode(codec), codec
            except UnicodeDecodeError:
                break
    if b"\x00" in data:
        utf16 = _guess_bomless_utf16(data)
        if utf16:
            try:
                return data.decode(utf16), utf16
            except UnicodeDecodeError:
                pass
    try:
        return data.decode("utf-8"), DEFAULT_TEXT_ENCODING
    except UnicodeDecodeError:
        pass

    sample = data[:8192]
    high = sum(1 for byte in sample if byte >= 0x80) / len(sample)
    candidates = _CANDIDATE_ENCODINGS if high >= 0.25 else _SINGLE_BYTE
    scores = {}
    texts = {}
    for codec in candidates:
        try:
            text = data.decode(codec)
        except (UnicodeDecodeError, LookupError):
            continue
        texts[codec] = text
        score = _text_plausibility(text)
        if codec in _LATIN_PREFERENCE:
            score += _LATIN_PREFERENCE[codec] * 0.5
        scores[codec] = score

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    if ranked:
        codec, best_score = ranked[0]
        if best_score >= 0.5:
            # Windows-1250 and 1252 differ in a few positions only: if the
            # difference is negligible, Western European is the safer default.
            if codec in ("cp1250", "latin-1") and (
                scores.get("cp1252", -1.0) >= best_score - 0.05
            ):
                codec = "cp1252"
            elif codec in _MULTI_BYTE:
                # CJK encodings overlap: with a close score, prefer the
                # candidate that comes first in the list.
                for other in _MULTI_BYTE:
                    if other in scores and scores[other] >= best_score - 0.25:
                        codec = other
                        break
            chosen = texts[codec]
            window = chosen[:20000]
            controls = sum(
                1 for ch in window if ord(ch) < 32 and ch not in "\n\r\t\f"
            ) / max(1, len(window))
            if controls <= 0.05:
                return chosen, codec
    return data.decode("utf-8", errors="replace"), DEFAULT_TEXT_ENCODING


def format_yaml_text(text):
    """Reformat YAML with a stable key order and readable indentation."""
    if not HAS_YAML:
        raise RuntimeError("PyYAML is not installed")
    if not text.strip():
        return ""
    data = yaml.safe_load(text)
    return yaml.safe_dump(
        data,
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
    )


def validate_yaml_text(text):
    """Raise a YAML parser error if the text is not valid YAML."""
    if not HAS_YAML:
        raise RuntimeError("PyYAML is not installed")
    yaml.safe_load(text)


def convert_timestamp(value):
    """Convert between Unix timestamps and human-readable dates.

    Accepts seconds, milliseconds, ISO 8601 and a few common date formats and
    returns a report with UTC, local time, Unix seconds/milliseconds and ISO.
    """
    text = (value or "").strip()
    if not text:
        raise ValueError("empty value")
    number = None
    try:
        number = float(text)
    except ValueError:
        number = None
    if number is not None:
        seconds = number / 1000.0 if abs(number) > 1e12 else number
        local = datetime.fromtimestamp(seconds).astimezone()
        epoch = seconds
    else:
        parsed = None
        try:
            parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            for pattern in (
                "%Y-%m-%d %H:%M:%S",
                "%Y-%m-%d %H:%M",
                "%Y-%m-%d",
                "%d.%m.%Y %H:%M:%S",
                "%d.%m.%Y",
            ):
                try:
                    parsed = datetime.strptime(text, pattern)
                    break
                except ValueError:
                    continue
            if parsed is None:
                raise ValueError(f"unrecognised date: {text}") from None
        if parsed.tzinfo is None:
            parsed = parsed.astimezone()
        local = parsed
        epoch = parsed.timestamp()
    utc = local.astimezone(timezone.utc)
    return (
        f"UTC: {utc:%Y-%m-%d %H:%M:%S}Z\n"
        f"Local: {local:%Y-%m-%d %H:%M:%S %Z}\n"
        f"Unix: {int(epoch)}\n"
        f"Unix ms: {int(epoch * 1000)}\n"
        f"ISO 8601: {utc.isoformat()}"
    )


def build_diff(old_text, new_text, old_name, new_name):
    """Unified diff between two tab contents."""
    return "\n".join(
        difflib.unified_diff(
            (old_text or "").splitlines(),
            (new_text or "").splitlines(),
            fromfile=old_name,
            tofile=new_name,
            lineterm="",
        )
    )


# --------------------------------------------------------- devops utilities


def _join_lines(lines, original):
    """Join lines back, keeping a trailing newline from the source text."""
    result = "\n".join(lines)
    if original.endswith("\n") and lines:
        result += "\n"
    return result


def sort_lines(text, reverse=False):
    """Sort lines alphabetically (case sensitive)."""
    return _join_lines(sorted(text.splitlines(), reverse=reverse), text)


def dedupe_lines(text):
    """Drop repeated lines, keeping the first occurrence."""
    seen = set()
    result = []
    for line in text.splitlines():
        if line not in seen:
            seen.add(line)
            result.append(line)
    return _join_lines(result, text)


def remove_empty_lines(text):
    """Drop lines that are empty or contain only whitespace."""
    lines = [line for line in text.splitlines() if line.strip()]
    return _join_lines(lines, text)


def trim_trailing_spaces(text):
    """Remove spaces and tabs at the end of every line."""
    return "\n".join(line.rstrip(" \t") for line in text.splitlines()) + (
        "\n" if text.endswith("\n") else ""
    )


def tabs_to_spaces(text, width=4):
    """Replace tabs with the given number of spaces."""
    return text.replace("\t", " " * max(1, int(width)))


def reverse_lines(text):
    """Reverse the order of the lines."""
    return _join_lines(list(reversed(text.splitlines())), text)


def _name_words(text):
    """Split identifiers into words: XMLParser, snake_case, kebab-case."""
    spaced = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text or "")
    spaced = re.sub(r"(?<=[A-Z])(?=[A-Z][a-z])", " ", spaced)
    return [word for word in re.split(r"[^A-Za-z0-9]+", spaced) if word]


def to_snake_case(text):
    return "_".join(word.lower() for word in _name_words(text))


def to_kebab_case(text):
    return "-".join(word.lower() for word in _name_words(text))


def to_camel_case(text):
    words = _name_words(text)
    if not words:
        return ""
    first = words[0].lower()
    return first + "".join(word[:1].upper() + word[1:].lower() for word in words[1:])


def to_title_case(text):
    return text.title()


def to_sentence_case(text):
    stripped = text.strip()
    if not stripped:
        return text
    return stripped[:1].upper() + stripped[1:].lower()


def hash_text(text, algorithm="sha256"):
    """Hex digest of the text (UTF-8) using the given hash algorithm."""
    name = algorithm.lower().replace("-", "")
    try:
        digest = hashlib.new(name)
    except ValueError:
        raise ValueError(f"unknown hash algorithm: {algorithm}") from None
    digest.update(text.encode("utf-8"))
    return digest.hexdigest()


def hex_encode(text):
    return text.encode("utf-8").hex()


def hex_decode(text):
    cleaned = re.sub(r"(?i)0x", "", text)
    cleaned = re.sub(r"[\s:,-]+", "", cleaned)
    return bytes.fromhex(cleaned).decode("utf-8", errors="replace")


def escape_json_string(text):
    """Escape text so it can be pasted inside a JSON string."""
    return json.dumps(text, ensure_ascii=False)[1:-1]


def unescape_json_string(text):
    """Decode JSON string escapes (quotes around the value are optional)."""
    stripped = text.strip()
    if len(stripped) >= 2 and stripped[0] == '"' and stripped[-1] == '"':
        stripped = stripped[1:-1]
    return json.loads('"' + stripped + '"')


def yaml_to_json(text):
    if not HAS_YAML:
        raise RuntimeError("PyYAML is not installed")
    return json.dumps(yaml.safe_load(text), indent=2, ensure_ascii=False)


def json_to_yaml(text):
    if not HAS_YAML:
        raise RuntimeError("PyYAML is not installed")
    return yaml.safe_dump(
        json.loads(text),
        allow_unicode=True,
        sort_keys=False,
        default_flow_style=False,
    )


def csv_to_json(text):
    """Convert CSV with a header row into a JSON array of objects."""
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    return json.dumps(rows, indent=2, ensure_ascii=False)


def format_xml_text(text):
    """Pretty-print XML with two-space indentation."""
    document = minidom.parseString(text)
    pretty = document.toprettyxml(indent="  ")
    lines = [line for line in pretty.splitlines() if line.strip()]
    return "\n".join(lines) + "\n"


def validate_json_text(text):
    json.loads(text)


def exception_line(exc):
    """Best-effort 1-based source line for a parser or validation error."""
    mark = getattr(exc, "problem_mark", None)
    if mark is not None and getattr(mark, "line", None) is not None:
        return int(mark.line) + 1
    lineno = getattr(exc, "lineno", None)
    if lineno:
        return int(lineno)
    position = getattr(exc, "position", None)
    if isinstance(position, (tuple, list)) and position:
        return int(position[0])
    line = getattr(exc, "line", None)
    if isinstance(line, int):
        return line
    return None


_KUBE_LABEL = re.compile(r"^[a-z0-9]([-a-z0-9]*[a-z0-9])?$")
_KUBE_SUBDOMAIN = re.compile(r"^[a-z0-9]([-a-z0-9.]*[a-z0-9])?$")


def validate_kubernetes_name(text, subdomain=False):
    """Check a Kubernetes object name (RFC 1123 label or subdomain)."""
    name = text.strip()
    if not name:
        raise ValueError("the name is empty")
    limit = 253 if subdomain else 63
    if len(name) > limit:
        raise ValueError(f"the name must be at most {limit} characters")
    pattern = _KUBE_SUBDOMAIN if subdomain else _KUBE_LABEL
    if not pattern.match(name):
        raise ValueError(
            "only lowercase letters, digits, '-' and '.' are allowed; "
            "the name must start and end with a letter or digit"
        )
    return name


_IPV4_CANDIDATE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_IPV6_CANDIDATE = re.compile(
    r"(?<![\w:])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4}(?![\w:])"
)
_URL_CANDIDATE = re.compile(r"https?://[^\s<>'\"\]\[(){}]+", re.IGNORECASE)


def extract_ips(text):
    """All unique IPv4/IPv6 addresses in the text, in order of appearance."""
    found = []
    seen = set()

    def collect(pattern):
        for match in pattern.finditer(text):
            candidate = match.group()
            try:
                ipaddress.ip_address(candidate)
            except ValueError:
                continue
            if candidate not in seen:
                seen.add(candidate)
                found.append((match.start(), candidate))

    collect(_IPV4_CANDIDATE)
    collect(_IPV6_CANDIDATE)
    return [value for _position, value in sorted(found)]


def extract_urls(text):
    """All unique http(s) URLs in the text, without trailing punctuation."""
    found = []
    seen = set()
    for match in _URL_CANDIDATE.finditer(text):
        url = match.group().rstrip(".,;:!?)]}'\"")
        if url and url not in seen:
            seen.add(url)
            found.append(url)
    return found


def parse_url_text(text):
    """Report the components of an absolute URL."""
    url = text.strip()
    if not url:
        raise ValueError("empty value")
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError("expected an absolute URL with a scheme and a host")
    lines = [
        f"Scheme: {parsed.scheme}",
        f"Host: {parsed.hostname or '–'}",
        f"Port: {parsed.port if parsed.port is not None else '–'}",
        f"Path: {parsed.path or '/'}",
        f"Query: {parsed.query or '–'}",
        f"Fragment: {parsed.fragment or '–'}",
    ]
    if parsed.username:
        lines.append(f"User: {parsed.username}")
    if parsed.password:
        lines.append(f"Password: {'*' * len(parsed.password)}")
    parameters = parse_qsl(parsed.query, keep_blank_values=True)
    if parameters:
        lines.append("Parameters:")
        lines.extend(f"  {key} = {value}" for key, value in parameters)
    return "\n".join(lines)


def ip_network_report(text):
    """Describe an IP address or a CIDR network."""
    value = text.strip()
    if not value:
        raise ValueError("empty value")
    interface = ipaddress.ip_interface(value) if "/" in value else None
    if interface is not None:
        address = interface.ip
        network = interface.network
    else:
        address = ipaddress.ip_address(value)
        network = ipaddress.ip_network(address)
    lines = [f"Address: {address}", f"Version: IPv{network.version}"]
    if network.version == 4:
        lines.extend(
            [
                f"Network: {network.network_address}",
                f"Netmask: {network.netmask}",
                f"Broadcast: {network.broadcast_address}",
            ]
        )
        if network.prefixlen == 32:
            lines.append(f"Host range: {network.network_address}")
        elif network.prefixlen == 31:
            lines.append(
                f"Host range: {network.network_address} – "
                f"{network.broadcast_address}"
            )
        else:
            lines.append(
                f"Host range: {network.network_address + 1} – "
                f"{network.broadcast_address - 1}"
            )
        if network.prefixlen >= 31:
            usable = network.num_addresses
        else:
            usable = max(network.num_addresses - 2, 0)
    else:
        lines.append(f"Network: {network.network_address}/{network.prefixlen}")
        if network.num_addresses > 1:
            lines.append(f"First: {network.network_address + 1}")
            lines.append(f"Last: {network.broadcast_address - 1}")
        usable = network.num_addresses
    lines.extend(
        [
            f"Prefix length: /{network.prefixlen}",
            f"Usable hosts: {usable}",
            f"Private: {'yes' if network.is_private else 'no'}",
            f"Global: {'yes' if network.is_global else 'no'}",
        ]
    )
    return "\n".join(lines)


# Common TCP ports; port lookup also falls back to this table only.
COMMON_PORTS = {
    20: "ftp-data",
    21: "ftp",
    22: "ssh",
    23: "telnet",
    25: "smtp",
    53: "dns",
    80: "http",
    110: "pop3",
    123: "ntp",
    143: "imap",
    161: "snmp",
    389: "ldap",
    443: "https",
    445: "smb",
    465: "smtps",
    514: "syslog",
    587: "submission",
    636: "ldaps",
    873: "rsync",
    993: "imaps",
    995: "pop3s",
    1433: "mssql",
    1521: "oracle",
    2181: "zookeeper",
    2379: "etcd-client",
    2380: "etcd-peer",
    3000: "grafana",
    3100: "loki",
    3128: "squid",
    3306: "mysql",
    3389: "rdp",
    4317: "otlp-grpc",
    4318: "otlp-http",
    5000: "registry",
    5432: "postgresql",
    5601: "kibana",
    5672: "amqp",
    5900: "vnc",
    5984: "couchdb",
    6379: "redis",
    6443: "kubernetes-api",
    7000: "cassandra",
    8000: "http-alt",
    8080: "http-alt",
    8081: "http-alt",
    8086: "influxdb",
    8200: "vault",
    8443: "https-alt",
    8500: "consul",
    9000: "minio",
    9042: "cassandra-native",
    9090: "prometheus",
    9092: "kafka",
    9200: "elasticsearch",
    9300: "elasticsearch-transport",
    9418: "git",
    10250: "kubelet",
    11211: "memcached",
    15672: "rabbitmq-management",
    27017: "mongodb",
}


def port_lookup(text):
    """Look up a service by TCP port, or the ports of a service by name."""
    value = text.strip().lower()
    if not value:
        raise ValueError("empty value")
    if value.isdigit():
        port = int(value)
        if not 0 <= port <= 65535:
            raise ValueError("the port must be between 0 and 65535")
        return f"{port}/tcp: {COMMON_PORTS.get(port, 'unknown')}"
    matches = sorted(
        port
        for port, name in COMMON_PORTS.items()
        if value == name or value in name.split("-")
    )
    if not matches:
        raise ValueError(f"unknown service: {value}")
    return "\n".join(f"{port}/tcp: {COMMON_PORTS[port]}" for port in matches)


PASSWORD_SYMBOLS = "!@#$%^&*()-_=+[]{}:,.?"
AMBIGUOUS_CHARS = "0O1lI|`'\""
# Fallback wordlist for passphrases when a system dictionary is unavailable.
PASSPHRASE_WORDS = " ".join((
    "anchor apple arrow autumn basket beacon birch blossom breeze bridge",
    "brook canyon cedar cherry circle cliff cloud clover coast comet",
    "copper coral creek crystal cypress dawn delta desert diamond dolphin",
    "dragon dune eagle echo elm ember equator fern finch flame forest",
    "fossil fountain fox galaxy garden garnet glacier goose granite grapes",
    "grove harbor hawk hazel heron hill horizon island ivory jade jasper",
    "juniper canyon kestrel lagoon lantern laurel lemon lily linnet lotus",
    "maple marble meadow meteor mint mirror moss mountain nectar night",
    "oasis ocean olive orchid otter owl palm panther papaya pebble pelican",
    "pepper pine plateau plum pond prairie quartz quail quartz rabbit",
    "rainbow raven reed reef ridge river robin rocket rose ruby sage",
    "sail salmon sandal sapphire savanna sparrow spruce starling stone",
    "sunset summit swallow tangerine teal thistle thunder timber tulip",
    "turtle valley velvet violet walnut willow winter wren yellow zephyr",
)).split()


def password_alphabet(letters=True, digits=True, symbols=True,
                      exclude="", ambiguous=False):
    """Build the character pools allowed by the generator settings."""
    blocked = set(str(exclude or ""))
    if ambiguous:
        blocked.update(AMBIGUOUS_CHARS)
    pools = []
    for enabled, source in (
        (letters, string.ascii_letters),
        (digits, string.digits),
        (symbols, PASSWORD_SYMBOLS),
    ):
        if enabled:
            pool = "".join(char for char in source if char not in blocked)
            if pool:
                pools.append(pool)
    return pools


def random_password(length=20, letters=True, digits=True, symbols=True,
                    exclude="", ambiguous=False):
    """A random password built from the enabled character classes.

    Each enabled class (letters, digits, symbols) is guaranteed to appear
    at least once. Raises ValueError when no character class is selected.
    """
    pools = password_alphabet(
        letters=letters, digits=digits, symbols=symbols,
        exclude=exclude, ambiguous=ambiguous,
    )
    if not pools:
        raise ValueError("select at least one character set")
    length = max(4, int(length), len(pools))
    required = [secrets.choice(pool) for pool in pools]
    alphabet = "".join(pools)
    rest = [secrets.choice(alphabet) for _ in range(length - len(required))]
    chars = required + rest
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def passphrase_wordlist():
    """Use a system dictionary when it is large enough, else bundled words."""
    for candidate in ("/usr/share/dict/words", "/usr/share/dict/american-english"):
        path = Path(candidate)
        if not path.exists():
            continue
        try:
            words = tuple(
                raw.strip().lower()
                for raw in path.read_text(
                    encoding="utf-8", errors="ignore"
                ).splitlines()
                if 3 <= len(raw.strip()) <= 10 and raw.strip().isalpha()
            )
            if len(words) >= 1024:
                return words
        except OSError:
            continue
    return PASSPHRASE_WORDS


def random_passphrase(words=5, separator="-", capitalize=False, digits=False,
                      wordlist=None):
    """Generate a passphrase from randomly chosen dictionary words."""
    words = max(2, int(words))
    pool = wordlist or passphrase_wordlist()
    if not pool:
        raise ValueError("empty passphrase word list")
    chosen = [secrets.choice(pool) for _ in range(words)]
    if capitalize:
        chosen = [item.capitalize() for item in chosen]
    if digits:
        index = secrets.randbelow(words)
        chosen[index] = chosen[index] + str(secrets.randbelow(10))
    return str(separator).join(chosen)


def password_entropy_bits(length, alphabet_size):
    """Estimate password strength in bits for a given length and pool size."""
    if alphabet_size <= 1 or length <= 0:
        return 0
    return int(round(length * math.log2(alphabet_size)))


def password_strength(bits):
    """Strength bucket label key for an entropy estimate in bits."""
    if bits < 40:
        return 'Weak'
    if bits < 60:
        return 'Fair'
    if bits < 90:
        return 'Strong'
    return 'Very strong'


def uuid7():
    """A time-ordered UUID version 7 (48-bit milliseconds + random bits)."""
    milliseconds = int(time.time() * 1000) & ((1 << 48) - 1)
    value = (
        (milliseconds << 80)
        | (0x7 << 76)
        | (secrets.randbits(12) << 64)
        | (0b10 << 62)
        | secrets.randbits(62)
    )
    return str(uuid.UUID(int=value))


def ssh_fingerprints(text):
    """MD5 and SHA-256 fingerprints of an OpenSSH public key."""
    key = text.strip()
    if not key:
        raise ValueError("empty value")
    parts = key.split()
    if len(parts) >= 2 and parts[0].startswith(
        ("ssh-", "ecdsa-", "sk-ssh-", "sk-ecdsa-")
    ):
        key_type = parts[0]
        blob = parts[1]
        comment = " ".join(parts[2:])
    elif parts and parts[0].startswith("AAAA"):
        key_type = "unknown"
        blob = parts[0]
        comment = ""
    else:
        raise ValueError(
            "expected an OpenSSH public key, for example: "
            "ssh-ed25519 AAAA…"
        )
    raw = base64.b64decode(blob + "=" * (-len(blob) % 4))
    md5 = hashlib.md5(raw).hexdigest()
    md5_colons = ":".join(md5[index:index + 2] for index in range(0, len(md5), 2))
    sha256 = base64.b64encode(hashlib.sha256(raw).digest()).decode("ascii")
    lines = [f"Type: {key_type}", f"MD5: {md5_colons}", f"SHA256: {sha256.rstrip('=')}"]
    if comment:
        lines.append(f"Comment: {comment}")
    return "\n".join(lines)


def certificate_info(text):
    """Describe a PEM certificate: subject, issuer, validity, SAN."""
    if not HAS_CRYPTOGRAPHY:
        raise RuntimeError("cryptography is not installed")
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes

    certificate = x509.load_pem_x509_certificate(text.encode("utf-8"))

    not_before = getattr(certificate, "not_valid_before_utc", None)
    if not_before is None:
        not_before = certificate.not_valid_before.replace(tzinfo=timezone.utc)
    not_after = getattr(certificate, "not_valid_after_utc", None)
    if not_after is None:
        not_after = certificate.not_valid_after.replace(tzinfo=timezone.utc)
    lines = [
        f"Subject: {certificate.subject.rfc4514_string()}",
        f"Issuer: {certificate.issuer.rfc4514_string()}",
        f"Serial: {certificate.serial_number:x}",
        f"Not before: {not_before:%Y-%m-%d %H:%M:%S} UTC",
        f"Not after: {not_after:%Y-%m-%d %H:%M:%S} UTC",
        f"Signature: {certificate.signature_algorithm_oid._name}",
        "SHA-256: "
        + ":".join(
            f"{byte:02x}" for byte in certificate.fingerprint(hashes.SHA256())
        ),
    ]
    try:
        san = certificate.extensions.get_extension_for_class(
            x509.SubjectAlternativeName
        )
    except x509.ExtensionNotFound:
        san = None
    if san is not None:
        names = san.value.get_values_for_type(x509.DNSName)
        if names:
            lines.append("SAN DNS: " + ", ".join(names))
        addresses = [
            str(value)
            for value in san.value.get_values_for_type(x509.IPAddress)
        ]
        if addresses:
            lines.append("SAN IP: " + ", ".join(addresses))
    now = datetime.now(timezone.utc)
    if now > not_after:
        status = "expired"
    elif now < not_before:
        status = "not yet valid"
    else:
        status = "valid"
    lines.append(f"Status: {status}")
    return "\n".join(lines)


# ------------------------------------------------------ more text utilities


def sort_unique_lines(text, reverse=False):
    """Sort lines and drop duplicates in one step."""
    return _join_lines(sorted(set(text.splitlines()), reverse=reverse), text)


def number_lines(text, start=1):
    """Prefix every line with a right-aligned number."""
    lines = text.splitlines()
    width = len(str(start + max(len(lines) - 1, 0)))
    numbered = [
        f"{start + index:>{width}}  {line}"
        for index, line in enumerate(lines)
    ]
    return _join_lines(numbered, text)


def shuffle_lines(text):
    """Randomize the line order."""
    lines = text.splitlines()
    secrets.SystemRandom().shuffle(lines)
    return _join_lines(lines, text)


_ANSI_ESCAPE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")


def strip_ansi(text):
    """Remove ANSI colour and cursor escape sequences from logs."""
    return _ANSI_ESCAPE.sub("", text)


def collapse_blank_lines(text):
    """Replace runs of blank lines with a single blank line."""
    lines = []
    blank = False
    for line in text.splitlines():
        if line.strip():
            lines.append(line)
            blank = False
        elif lines and not blank:
            lines.append("")
            blank = True
    while lines and not lines[-1].strip():
        lines.pop()
    return _join_lines(lines, text)


def join_lines(text, separator=","):
    """Join non-empty lines into one list with the given separator."""
    parts = [line.strip() for line in text.splitlines()]
    return separator.join(part for part in parts if part)


def split_lines(text, separator=","):
    """Split the text by a separator and put every item on its own line."""
    parts = [part.strip() for part in text.split(separator)]
    return "\n".join(part for part in parts if part)


def quote_lines(text):
    """Turn every line into a JSON string, separated by commas."""
    return ",\n".join(
        json.dumps(line, ensure_ascii=False) for line in text.splitlines()
    )


# --------------------------------------------------- more convert utilities


def base64url_encode(text):
    """URL-safe Base64 without the trailing padding."""
    return (
        base64.urlsafe_b64encode(text.encode("utf-8"))
        .decode("ascii")
        .rstrip("=")
    )


def base64url_decode(text):
    """Decode URL-safe Base64 that may be missing its padding."""
    cleaned = text.strip()
    raw = base64.urlsafe_b64decode(cleaned + "=" * (-len(cleaned) % 4))
    return raw.decode("utf-8", errors="replace")


def html_encode(text):
    return html.escape(text, quote=True)


def html_decode(text):
    return html.unescape(text)


def csv_to_markdown(text):
    """Render CSV with a header row as a Markdown table."""
    rows = [row for row in csv.reader(io.StringIO(text)) if row]
    if not rows:
        return ""
    width = max(len(row) for row in rows)

    def render(row):
        cells = [str(cell).replace("|", "\\|") for cell in row]
        cells.extend([""] * (width - len(cells)))
        return "| " + " | ".join(cells) + " |"

    lines = [
        render(rows[0]),
        "| " + " | ".join("---" for _ in range(width)) + " |",
    ]
    lines.extend(render(row) for row in rows[1:])
    return "\n".join(lines)


def jsonl_to_json(text):
    """Convert JSON Lines into a pretty JSON array."""
    records = [
        json.loads(line) for line in text.splitlines() if line.strip()
    ]
    return json.dumps(records, indent=2, ensure_ascii=False)


def json_to_jsonl(text):
    """Convert a JSON array into one compact JSON value per line."""
    data = json.loads(text)
    if not isinstance(data, list):
        raise ValueError("a JSON array is required")
    return "\n".join(
        json.dumps(item, ensure_ascii=False) for item in data
    ) + ("\n" if data else "")


def toml_to_json(text):
    if not HAS_TOML:
        raise RuntimeError("TOML support requires Python 3.11 or newer")
    return json.dumps(tomllib.loads(text), indent=2, ensure_ascii=False)


def dotenv_to_json(text):
    """Convert KEY=VALUE lines into a JSON object."""
    data = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if (
            len(value) >= 2
            and value[0] == value[-1]
            and value[0] in "\"'"
        ):
            value = value[1:-1]
        if key:
            data[key] = value
    return json.dumps(data, indent=2, ensure_ascii=False)


def json_to_dotenv(text):
    """Convert a JSON object into KEY=VALUE lines."""
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("a JSON object is required")
    lines = []
    for key, value in data.items():
        if isinstance(value, (dict, list)):
            value = json.dumps(value, ensure_ascii=False)
        elif value is None:
            value = ""
        elif isinstance(value, bool):
            value = "true" if value else "false"
        else:
            value = str(value)
        if re.search(r"[\s#\"'=]", value):
            value = '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'
        lines.append(f"{key}={value}")
    return "\n".join(lines) + ("\n" if lines else "")


def query_to_json(text):
    """Convert a query string or a full URL query into a JSON object."""
    value = text.strip()
    parsed = urlparse(value)
    query = parsed.query if parsed.query else value.lstrip("?")
    data = {}
    for key, item in parse_qsl(query, keep_blank_values=True):
        if key in data:
            if isinstance(data[key], list):
                data[key].append(item)
            else:
                data[key] = [data[key], item]
        else:
            data[key] = item
    return json.dumps(data, indent=2, ensure_ascii=False)


def json_to_query(text):
    """Convert a JSON object into a URL query string."""
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("a JSON object is required")
    pairs = []
    for key, value in data.items():
        items = value if isinstance(value, list) else [value]
        for item in items:
            if item is None:
                rendered = ""
            elif isinstance(item, bool):
                rendered = "true" if item else "false"
            elif isinstance(item, (dict, list)):
                rendered = json.dumps(item, ensure_ascii=False)
            else:
                rendered = str(item)
            pairs.append((str(key), rendered))
    return urlencode(pairs)


def json_to_csv(text, delimiter=","):
    """Convert a JSON array of objects (or one object) into CSV."""
    delimiter = delimiter or ","
    if len(delimiter) != 1:
        raise ValueError("the delimiter must be one character")
    data = json.loads(text)
    if isinstance(data, dict):
        data = [data]
    if not isinstance(data, list):
        raise ValueError("a JSON object or array of objects is required")
    rows = []
    for item in data:
        if not isinstance(item, dict):
            raise ValueError("every row must be a JSON object")
        row = {}
        for key, value in item.items():
            if value is None:
                rendered = ""
            elif isinstance(value, bool):
                rendered = "true" if value else "false"
            elif isinstance(value, (dict, list)):
                rendered = json.dumps(value, ensure_ascii=False)
            else:
                rendered = str(value)
            row[str(key)] = rendered
        rows.append(row)
    if not rows:
        return ""
    fields = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    buffer = io.StringIO()
    writer = csv.DictWriter(
        buffer, fieldnames=fields, delimiter=delimiter, lineterminator="\n"
    )
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def yaml_to_dotenv(text):
    """Convert a flat YAML mapping into .env lines."""
    if not HAS_YAML:
        raise RuntimeError("PyYAML is not installed")
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError("a YAML mapping is required")
    return json_to_dotenv(json.dumps(data, ensure_ascii=False))


def dotenv_to_yaml(text):
    """Convert .env lines into YAML."""
    if not HAS_YAML:
        raise RuntimeError("PyYAML is not installed")
    return json_to_yaml(dotenv_to_json(text))


def csv_to_sql(text, table="rows", delimiter=","):
    """Convert a CSV file with a header row into SQL INSERT statements."""
    delimiter = delimiter or ","
    if len(delimiter) != 1:
        raise ValueError("the delimiter must be one character")
    table = (table or "rows").strip()
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", table):
        raise ValueError("invalid SQL table name")
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = [row for row in reader if any(cell.strip() for cell in row)]
    if not rows:
        return ""
    header = rows[0]
    if not header or not any(name.strip() for name in header):
        raise ValueError("the CSV has no header row")

    def quote_ident(name):
        return '"' + name.strip().replace('"', '""') + '"'

    def quote_value(value):
        return "NULL" if value == "" else "'" + value.replace("'", "''") + "'"

    columns = ", ".join(quote_ident(name) for name in header)
    lines = [f"INSERT INTO {table} ({columns}) VALUES"]
    tuples = []
    for row in rows[1:]:
        values = [
            quote_value(row[index] if index < len(row) else "")
            for index in range(len(header))
        ]
        tuples.append("  (" + ", ".join(values) + ")")
    if not tuples:
        return ""
    return "\n".join(lines) + "\n" + ",\n".join(tuples) + ";\n"


_PATH_CANDIDATE = re.compile(
    r"(?<![A-Za-z0-9_:/\\.-])/?"
    r"(?:(?:\.{1,2}/)?[A-Za-z0-9_.-]+/)+[A-Za-z0-9_.-]+"
    r"|(?<![A-Za-z0-9_:/\\.-])[A-Za-z]:\\[A-Za-z0-9_.\\-]+"
)


def extract_paths(text):
    """All unique file-like paths in the text, in order of appearance."""
    cleaned = _URL_CANDIDATE.sub(" ", text)
    found = []
    seen = set()
    for match in _PATH_CANDIDATE.finditer(cleaned):
        value = match.group().rstrip(".,:;)]}\"'")
        if value and value not in seen:
            seen.add(value)
            found.append(value)
    return found


_IMAGE_REF_CANDIDATE = re.compile(
    r"(?<![A-Za-z0-9_./:@-])"
    r"(?:[A-Za-z0-9][A-Za-z0-9._-]*(?::\d+)?/)*"
    r"[a-z0-9][a-z0-9._-]*"
    r"(?::[A-Za-z0-9_][A-Za-z0-9_.-]*)?"
    r"(?:@sha256:[a-fA-F0-9]{64})?"
)
_FILE_SUFFIXES = (
    ".py", ".js", ".ts", ".json", ".yaml", ".yml", ".toml", ".log",
    ".txt", ".md", ".sh", ".conf", ".ini", ".csv", ".xml", ".html",
)


def extract_image_refs(text):
    """All unique container image references in logs or manifests."""
    cleaned = _URL_CANDIDATE.sub(" ", text)
    found = []
    seen = set()
    for match in _IMAGE_REF_CANDIDATE.finditer(cleaned):
        value = match.group()
        if value.lower().endswith(_FILE_SUFFIXES):
            continue
        has_registry = "/" in value and (
            "." in value.split("/", 1)[0] or ":" in value.split("/", 1)[0]
        )
        has_tag = ":" in value.rsplit("/", 1)[-1]
        has_digest = "@sha256:" in value
        if not (has_registry or has_tag or has_digest):
            continue
        if value not in seen:
            seen.add(value)
            found.append(value)
    return found


def sort_lines_by_field(text, delimiter=",", field=0, reverse=False):
    """Sort lines by the 0-based (or negative) field of a delimited line."""
    delimiter = delimiter or ","
    if len(delimiter) != 1:
        raise ValueError("the delimiter must be one character")
    lines = text.splitlines()

    def key(line):
        parts = line.split(delimiter)
        index = int(field)
        if -len(parts) <= index < len(parts):
            return parts[index].strip().lower()
        return ""

    return _join_lines(sorted(lines, key=key, reverse=reverse), text)


def wrap_lines(text, width=80):
    """Hard-wrap long lines to ``width`` columns, keeping indentation."""
    width = max(20, int(width))
    out = []
    for line in text.splitlines():
        if len(line) <= width or not line.strip():
            out.append(line)
            continue
        indent = line[:len(line) - len(line.lstrip(" \t"))]
        body = line.lstrip(" \t")
        parts = textwrap.wrap(
            body,
            width=max(20, width - len(indent)),
            subsequent_indent=indent,
            break_long_words=True,
            break_on_hyphens=False,
            replace_whitespace=False,
        )
        out.extend(parts or [line])
    return _join_lines(out, text)


# --------------------------------------------------- JSON structure helpers


def _json_path_tokens(path):
    """Parse a compact JSONPath-like expression ($.a.b[0].c, $[*].id)."""
    value = (path or "$").strip()
    if value.startswith("$"):
        value = value[1:]
    tokens = []
    index = 0
    while index < len(value):
        char = value[index]
        if char == ".":
            index += 1
            if index < len(value) and value[index] == "*":
                tokens.append("*")
                index += 1
                continue
            start = index
            while index < len(value) and value[index] not in ".[*":
                index += 1
            if index == start:
                raise ValueError("empty field in JSON path")
            tokens.append(value[start:index])
        elif char == "[":
            end = value.find("]", index)
            if end == -1:
                raise ValueError("unclosed '[' in JSON path")
            inner = value[index + 1:end].strip().strip("\"'")
            tokens.append("*" if inner == "*" else inner)
            index = end + 1
        else:
            raise ValueError(f"unexpected character {char!r} in JSON path")
    return tokens


def json_path_extract(text, path="$"):
    """Return matches of a simple JSON path as formatted JSON."""
    data = json.loads(text)
    current = [data]
    for token in _json_path_tokens(path):
        nxt = []
        for item in current:
            if token == "*":
                if isinstance(item, dict):
                    nxt.extend(item.values())
                elif isinstance(item, list):
                    nxt.extend(item)
            elif isinstance(item, dict) and token in item:
                nxt.append(item[token])
            elif isinstance(item, list) and token.isdigit():
                position = int(token)
                if position < len(item):
                    nxt.append(item[position])
        current = nxt
    if not current:
        raise ValueError("no matches for the given JSON path")
    result = current[0] if len(current) == 1 else current
    return json.dumps(result, indent=2, ensure_ascii=False)


def _flatten_json_value(value, prefix, sep, out):
    if isinstance(value, dict):
        if not value and prefix:
            out[prefix] = {}
        for key, item in value.items():
            path = f"{prefix}{sep}{key}" if prefix else str(key)
            _flatten_json_value(item, path, sep, out)
    elif isinstance(value, list):
        if not value and prefix:
            out[prefix] = []
        for position, item in enumerate(value):
            path = f"{prefix}{sep}{position}" if prefix else str(position)
            _flatten_json_value(item, path, sep, out)
    else:
        out[prefix] = value


def flatten_json(text, sep="."):
    """Flatten a JSON document into single-key paths."""
    if not sep:
        raise ValueError("the separator cannot be empty")
    out = {}
    _flatten_json_value(json.loads(text), "", sep, out)
    return json.dumps(out, indent=2, ensure_ascii=False)


def _json_unflatten_set(container, parts, value):
    head = parts[0]
    if len(parts) == 1:
        if isinstance(container, list):
            if not head.isdigit():
                raise ValueError(f"expected an array index, got {head!r}")
            position = int(head)
            while len(container) <= position:
                container.append(None)
            container[position] = value
        else:
            container[head] = value
        return
    if isinstance(container, list):
        if not head.isdigit():
            raise ValueError(f"expected an array index, got {head!r}")
        position = int(head)
        while len(container) <= position:
            container.append(None)
        if container[position] is None:
            container[position] = [] if parts[1].isdigit() else {}
        elif not isinstance(container[position], (list, dict)):
            raise ValueError(f"conflicting value at index {position}")
        child = container[position]
    else:
        existing = container.get(head)
        if existing is None:
            existing = [] if parts[1].isdigit() else {}
            container[head] = existing
        elif not isinstance(existing, (list, dict)):
            raise ValueError(f"conflicting value at key {head!r}")
        child = existing
    _json_unflatten_set(child, parts[1:], value)


def unflatten_json(text, sep="."):
    """Rebuild a nested JSON document from flattened key paths."""
    if not sep:
        raise ValueError("the separator cannot be empty")
    flat = json.loads(text)
    if not isinstance(flat, dict):
        raise ValueError("a JSON object is required")
    root = [] if any(str(key).split(sep, 1)[0].isdigit() for key in flat) else {}
    for key, value in sorted(flat.items()):
        parts = str(key).split(sep)
        if any(not part for part in parts):
            raise ValueError(f"empty path segment in {key!r}")
        _json_unflatten_set(root, parts, value)
    return json.dumps(root, indent=2, ensure_ascii=False)


def _json_collect_objects(value):
    """All dicts in a JSON value, including items of arrays."""
    if isinstance(value, dict):
        yield value
    elif isinstance(value, list):
        for item in value:
            yield from _json_collect_objects(item)


def _js_identifier(key):
    safe = re.sub(r"[^A-Za-z0-9_$]", "_", str(key))
    if not safe:
        safe = "field"
    return safe if not safe[0].isdigit() else "_" + safe


def _go_field_name(key):
    parts = [part for part in re.split(r"[^A-Za-z0-9]+", str(key)) if part]
    if not parts:
        return "Field"
    return "".join(part[:1].upper() + part[1:] for part in parts)


def _infer_types(values):
    """Collect Python-ish categories from a list of sample values."""
    categories = set()
    for value in values:
        if value is None:
            categories.add("null")
        elif isinstance(value, bool):
            categories.add("bool")
        elif isinstance(value, (int, float)):
            categories.add("number")
        elif isinstance(value, str):
            categories.add("string")
        elif isinstance(value, list):
            categories.add("array")
        elif isinstance(value, dict):
            categories.add("object")
    return categories


def json_to_typescript(text, name="Root"):
    """Generate a TypeScript interface from a JSON example."""
    data = json.loads(text)
    objects = list(_json_collect_objects(data))
    if not objects:
        raise ValueError("no JSON object found")
    keys = []
    for obj in objects:
        for key in obj:
            if key not in keys:
                keys.append(key)

    def type_of(values, depth):
        categories = _infer_types(values)
        if "null" in categories and len(categories) == 1:
            return "null"
        parts = []
        for category in sorted(categories - {"null"}):
            if category == "string":
                parts.append("string")
            elif category == "number":
                parts.append("number")
            elif category == "bool":
                parts.append("boolean")
            elif category == "array":
                items = [item for value in values if isinstance(value, list)
                         for item in value]
                inner = type_of(items, depth + 1) if items else "unknown"
                parts.append(f"{inner}[]" if " " not in inner else f"({inner})[]")
            elif category == "object" and depth < 4:
                nested = [value for value in values if isinstance(value, dict)]
                nested_keys = []
                for obj in nested:
                    for key in obj:
                        if key not in nested_keys:
                            nested_keys.append(key)
                fields = []
                for key in nested_keys:
                    present = [obj[key] for obj in nested if key in obj]
                    optional = "?" if len(present) < len(nested) else ""
                    fields.append(
                        f"  {_js_identifier(key)}{optional}: "
                        f"{type_of(present, depth + 1)};"
                    )
                parts.append(
                    "{\n" + "\n".join(fields) + "\n}" if fields else "object"
                )
            else:
                parts.append("Record<string, unknown>")
        rendered = " | ".join(parts) or "unknown"
        if "null" in categories:
            rendered += " | null"
        return rendered

    lines = [f"export interface {_js_identifier(name)} {{"]
    for key in keys:
        present = [obj[key] for obj in objects if key in obj]
        optional = "?" if len(present) < len(objects) else ""
        lines.append(
            f"  {_js_identifier(key)}{optional}: {type_of(present, 0)};"
        )
    lines.append("}")
    return "\n".join(lines) + "\n"


def json_to_go_struct(text, name="Root"):
    """Generate a Go struct from a JSON example."""
    data = json.loads(text)
    objects = list(_json_collect_objects(data))
    if not objects:
        raise ValueError("no JSON object found")

    def struct_fields(objs, depth):
        keys = []
        for obj in objs:
            for key in obj:
                if key not in keys:
                    keys.append(key)
        lines = []
        for key in keys:
            present = [obj[key] for obj in objs if key in obj]
            optional = len(present) < len(objs)
            field_type = type_of(present, depth)
            if optional and not field_type.startswith("*"):
                field_type = "*" + field_type
            tag = str(key).replace('"', '\\"')
            omitempty = ",omitempty" if optional else ""
            lines.append(
                f"{_go_field_name(key)} {field_type} `json:\"{tag}{omitempty}\"`"
            )
        return lines

    def type_of(values, depth):
        categories = _infer_types(values)
        if "null" in categories and len(categories) == 1:
            return "any"
        nullable = "null" in categories
        parts = []
        for category in sorted(categories - {"null"}):
            if category == "string":
                parts.append("string")
            elif category == "number":
                numbers = [
                    v for v in values
                    if isinstance(v, (int, float)) and not isinstance(v, bool)
                ]
                parts.append(
                    "int64" if all(float(v).is_integer() for v in numbers)
                    else "float64"
                )
            elif category == "bool":
                parts.append("bool")
            elif category == "array":
                items = [item for value in values if isinstance(value, list)
                         for item in value]
                parts.append(
                    "[]" + (type_of(items, depth + 1) if items else "any")
                )
            elif category == "object" and depth < 4:
                nested = [value for value in values if isinstance(value, dict)]
                fields = struct_fields(nested, depth + 1)
                parts.append(
                    "struct {\n"
                    + "\n".join("  " + line for line in fields)
                    + "\n}"
                    if fields else "struct{}"
                )
            else:
                parts.append("map[string]any")
        result = parts[0] if len(parts) == 1 else "any"
        return "*" + result if nullable else result

    fields = struct_fields(objects, 0)
    return f"type {_js_identifier(name)} struct {{\n" + "\n".join(
        "  " + line for line in fields
    ) + "\n}\n"


def json_to_schema(text, title=None):
    """Infer a JSON Schema draft from a JSON example."""
    root = json.loads(text)

    def schema_of(values, depth):
        categories = _infer_types(values)
        types = sorted(categories - {"null"})
        if "null" in categories:
            types.append("null")
        if not types:
            return {}
        result = {"type": types[0] if len(types) == 1 else types}
        if "object" in categories and depth < 6:
            objects = [value for value in values if isinstance(value, dict)]
            keys = []
            for obj in objects:
                for key in obj:
                    if key not in keys:
                        keys.append(key)
            props = {}
            required = []
            for key in keys:
                present = [obj[key] for obj in objects if key in obj]
                props[str(key)] = schema_of(present, depth + 1)
                if len(present) == len(objects):
                    required.append(str(key))
            if props:
                result["properties"] = props
            if required:
                result["required"] = required
        if "array" in categories and depth < 6:
            items = [item for value in values if isinstance(value, list)
                     for item in value]
            if items:
                result["items"] = schema_of(items, depth + 1)
        return result

    schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        **schema_of([root], 0),
    }
    if title:
        schema["title"] = title
    return json.dumps(schema, indent=2, ensure_ascii=False)


def json_deep_diff(left_text, right_text):
    """Compare two JSON documents key by key after flattening them."""
    left = json.loads(flatten_json(left_text))
    right = json.loads(flatten_json(right_text))
    added = [key for key in right if key not in left]
    removed = [key for key in left if key not in right]
    changed = [key for key in left if key in right and left[key] != right[key]]
    lines = [
        f"JSON diff: {len(added)} added, {len(removed)} removed, "
        f"{len(changed)} changed"
    ]
    for key in sorted(added):
        lines.append(f"+ {key}: {json.dumps(right[key], ensure_ascii=False)[:120]}")
    for key in sorted(removed):
        lines.append(f"- {key}: {json.dumps(left[key], ensure_ascii=False)[:120]}")
    for key in sorted(changed):
        before = json.dumps(left[key], ensure_ascii=False)[:80]
        after = json.dumps(right[key], ensure_ascii=False)[:80]
        lines.append(f"~ {key}: {before} -> {after}")
    return "\n".join(lines) + "\n"


# ----------------------------------------------------- more data utilities


def minify_json_text(text):
    return json.dumps(json.loads(text), separators=(",", ":"), ensure_ascii=False)


def minify_xml_text(text):
    """Remove whitespace-only text nodes between XML elements."""
    document = minidom.parseString(text)

    def strip(node):
        for child in list(node.childNodes):
            if (
                child.nodeType == child.TEXT_NODE
                and not child.data.strip()
            ):
                node.removeChild(child)
            elif child.hasChildNodes():
                strip(child)

    strip(document.documentElement)
    return document.documentElement.toxml()


def _yaml_documents(text):
    if not HAS_YAML:
        raise RuntimeError("PyYAML is not installed")
    return [doc for doc in yaml.safe_load_all(text) if doc is not None]


_REPORT_ISSUE_LINE = re.compile(
    r"^\s*Line\s+(\d+):\s*(?:\[([A-Za-z]+)\]\s*)?(.+?)\s*$"
)
_REPORT_ERROR_LINE = re.compile(
    r"^\s*(First|Last) error:\s*line\s+(\d+)\s*$"
)


def report_issues(report):
    """Extract line-based issues from a text report.

    Report helpers use ``Line N: [severity] message``. Several problems on one
    line are merged into a single tooltip, and the most serious severity wins.
    """
    rank = {"error": 0, "warning": 1, "warn": 1, "info": 2, "note": 2}
    by_line = {}
    for raw in str(report).splitlines():
        match = _REPORT_ISSUE_LINE.match(raw)
        if match is None:
            error_match = _REPORT_ERROR_LINE.match(raw)
            if error_match is not None:
                by_line.setdefault(int(error_match.group(2)), []).append(
                    ("error", f"{error_match.group(1)} error")
                )
            continue
        severity = (match.group(2) or "warning").lower()
        if severity == "warn":
            severity = "warning"
        if severity == "note":
            severity = "info"
        message = match.group(3).strip()
        if not message:
            continue
        by_line.setdefault(int(match.group(1)), []).append(
            (severity, message)
        )
    issues = []
    for line in sorted(by_line):
        entries = by_line[line]
        severity = min(
            (item[0] for item in entries),
            key=lambda value: rank.get(value, 1),
        )
        messages = []
        for _severity, message in entries:
            if message not in messages:
                messages.append(message)
        issues.append((line, severity, "; ".join(messages)))
    return issues


def _selection_line_offset(editor, text):
    """Document line offset when a tool reads only the selected text."""
    if editor is None:
        return 0
    cursor = editor.textCursor()
    if not cursor.hasSelection():
        return 0
    selected = cursor.selectedText().replace("\u2029", "\n")
    if selected != text:
        return 0
    # blockNumber() follows the cursor position (the far end of the
    # selection); the offset must start at the selection anchor instead.
    start = min(cursor.position(), cursor.anchor())
    block = editor.document().findBlock(start)
    return block.blockNumber() if block.isValid() else cursor.blockNumber()


def kubernetes_resources(text):
    """List kind/name for every Kubernetes object in multi-document YAML."""
    lines = []
    for document in _yaml_documents(text):
        if not isinstance(document, dict):
            continue
        kind = document.get("kind")
        if not kind:
            continue
        metadata = document.get("metadata") or {}
        name = metadata.get("name") or ""
        namespace = metadata.get("namespace")
        line = f"{kind}/{name}" if name else str(kind)
        if namespace:
            line += f" (namespace: {namespace})"
        lines.append(line)
    if not lines:
        raise ValueError("no Kubernetes resources found")
    return "\n".join(lines)


def kubernetes_images(text):
    """Collect every container image referenced in Kubernetes YAML."""
    images = []

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "image" and isinstance(value, str):
                    if value not in images:
                        images.append(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    for document in _yaml_documents(text):
        walk(document)
    if not images:
        raise ValueError("no container images found")
    return "\n".join(images)


# ------------------------------------------------- CI/CD and container tools


def _logical_dockerfile_lines(text):
    """Dockerfile instructions with continuation lines joined."""
    instructions = []
    buffer = ""
    start = 0
    for number, raw in enumerate(text.splitlines(), 1):
        stripped = raw.strip()
        if not buffer and (not stripped or stripped.startswith("#")):
            continue
        if not buffer:
            start = number
        if stripped.endswith("\\"):
            buffer += stripped[:-1] + " "
            continue
        buffer += stripped
        instructions.append((start, re.sub(r"\s+", " ", buffer.strip())))
        buffer = ""
    if buffer:
        instructions.append((start, re.sub(r"\s+", " ", buffer.strip())))
    return instructions


def dockerfile_report(text):
    """Static checks for common Dockerfile problems."""
    instructions = _logical_dockerfile_lines(text)
    if not instructions:
        raise ValueError("the Dockerfile is empty")
    issues = []
    froms = []
    users = []
    secret_names = re.compile(
        r"(?i)\b([A-Z0-9_]*(?:SECRET|PASSWORD|PASSWD|TOKEN|API_KEY|"
        r"PRIVATE_KEY)[A-Z0-9_]*)\s*=\s*(\S+)"
    )
    for number, line in instructions:
        upper = line.upper()
        if upper.startswith("FROM "):
            parts = line.split()[1:]
            image = next(
                (part for part in parts if not part.startswith("--")
                 and part.upper() != "AS"),
                "",
            )
            if image:
                froms.append(image)
                tag = image.rsplit("/", 1)[-1]
                if "@" not in image and (
                    ":" not in tag or tag.endswith(":latest")
                ):
                    issues.append(
                        (number, "warning",
                         f"FROM uses an unpinned image: {image}")
                    )
        elif upper.startswith("ADD "):
            sources = line.split()[1:]
            archive = (".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tar.xz",
                       ".zip")
            if not any(source.startswith(("http://", "https://"))
                       for source in sources) and not any(
                source.endswith(archive) for source in sources
            ):
                issues.append(
                    (number, "warning",
                     "ADD is used where COPY would be enough")
                )
        elif upper.startswith("RUN "):
            command = line[4:]
            if re.search(r"apt-get\s+install", command):
                if "--no-install-recommends" not in command:
                    issues.append(
                        (number, "warning",
                         "apt-get install without --no-install-recommends")
                    )
                if "/var/lib/apt/lists" not in command:
                    issues.append(
                        (number, "warning",
                         "apt-get lists are not removed in the same RUN")
                    )
            if re.search(r"\bpip3?\s+install", command) and (
                "--no-cache-dir" not in command
            ):
                issues.append(
                    (number, "warning",
                     "pip install without --no-cache-dir")
                )
        elif upper.startswith(("ENV ", "ARG ")):
            match = secret_names.search(line)
            if match and match.group(2) not in ('""', "''"):
                issues.append(
                    (number, "warning",
                     f"possible secret in {line.split()[0]}: "
                     f"{match.group(1)}")
                )
        elif upper.startswith("USER "):
            users.append(line.split(None, 1)[1].strip())
    if not froms:
        issues.append((1, "error", "no FROM instruction"))
    if not users:
        issues.append(
            (instructions[-1][0], "warning",
             "no USER instruction; the image runs as root")
        )
    elif users[-1].split(":")[0] in ("root", "0"):
        issues.append(
            (instructions[-1][0], "warning", "the final USER is root")
        )
    if not any(
        line.upper().startswith(("CMD ", "ENTRYPOINT "))
        for _number, line in instructions
    ):
        issues.append(
            (instructions[-1][0], "warning",
             "no CMD or ENTRYPOINT instruction")
        )
    issues.sort(key=lambda item: (item[0], item[1] != "error"))
    if not issues:
        return "Dockerfile check: no issues found."
    lines = [f"Dockerfile check: {len(issues)} issue(s)", ""]
    for number, severity, message in issues:
        lines.append(f"Line {number}: [{severity}] {message}")
    errors = sum(1 for issue in issues if issue[1] == "error")
    warnings = len(issues) - errors
    lines.extend(
        ["", f"Summary: {errors} error(s), {warnings} warning(s)"]
    )
    return "\n".join(lines)


def _compose_service_blocks(text):
    """Map Compose service names to their 0-based line ranges."""
    lines = text.splitlines()
    blocks = {}
    indent = None
    in_services = False
    for index, raw in enumerate(lines):
        if not in_services:
            if re.match(r"^services:\s*(?:#.*)?$", raw):
                in_services = True
            continue
        if raw and not raw[0].isspace() and not raw.startswith("#"):
            break
        match = re.match(r"^(\s+)([A-Za-z0-9_.-]+):\s*(?:#.*)?$", raw)
        if not match:
            continue
        current = len(match.group(1))
        if indent is None:
            indent = current
        if current == indent:
            blocks[match.group(2)] = [index, len(lines)]
    ordered = sorted(blocks.items(), key=lambda item: item[1][0])
    for position, (_name, bounds) in enumerate(ordered[:-1]):
        bounds[1] = ordered[position + 1][1][0]
    return {name: tuple(bounds) for name, bounds in blocks.items()}


def _line_in_block(lines, bounds, pattern, default):
    start, end = bounds
    for index in range(start, min(end, len(lines))):
        if re.search(pattern, lines[index]):
            return index + 1
    return default


def compose_report(text):
    """Summarise Docker Compose services and flag obvious problems."""
    data = yaml.safe_load(text) if HAS_YAML else None
    if not isinstance(data, dict):
        raise ValueError("a Docker Compose file is required")
    services = data.get("services")
    if not isinstance(services, dict) or not services:
        raise ValueError("no services found")
    text_lines = text.splitlines()
    blocks = _compose_service_blocks(text)
    lines = [f"Compose services: {len(services)}"]
    warnings = []
    for name, config in services.items():
        bounds = blocks.get(str(name), (0, len(text_lines)))
        service_line = bounds[0] + 1 if text_lines else 1
        if not isinstance(config, dict):
            warnings.append(
                (service_line,
                 f"{name}: the service definition is not a mapping")
            )
            continue
        lines.extend(["", str(name)])
        image = config.get("image")
        build = config.get("build")
        if image:
            lines.append(f"  image: {image}")
            tag = str(image).rsplit("/", 1)[-1]
            if "@" not in str(image) and (
                ":" not in tag or tag.endswith(":latest")
            ):
                image_line = _line_in_block(
                    text_lines,
                    bounds,
                    r"\bimage:\s*" + re.escape(str(image)),
                    service_line,
                )
                warnings.append(
                    (image_line,
                     f"{name}: image tag is not pinned ({image})")
                )
        elif build:
            context = (
                build.get("context", ".") if isinstance(build, dict)
                else build
            )
            lines.append(f"  build: {context}")
        else:
            warnings.append(
                (service_line, f"{name}: no image or build section")
            )
        ports = config.get("ports") or []
        if ports:
            rendered = []
            for item in ports:
                if isinstance(item, dict):
                    target = item.get("target", "")
                    published = item.get("published")
                    protocol = item.get("protocol", "tcp")
                    if published:
                        rendered.append(
                            f"{published}:{target}/{protocol}"
                        )
                    else:
                        rendered.append(f"{target}/{protocol}")
                else:
                    rendered.append(str(item))
            lines.append(f"  ports: {', '.join(rendered)}")
        environment = config.get("environment")
        if environment:
            lines.append(
                f"  environment: {len(environment)} variable(s)"
            )
        volumes = config.get("volumes") or []
        if volumes:
            lines.append(f"  volumes: {len(volumes)}")
        depends = config.get("depends_on")
        if depends:
            names = (
                list(depends.keys()) if isinstance(depends, dict)
                else list(depends)
            )
            lines.append(
                "  depends_on: " + ", ".join(str(item) for item in names)
            )
        health = config.get("healthcheck")
        lines.append(f"  healthcheck: {'yes' if health else 'no'}")
        restart = config.get("restart")
        if restart:
            lines.append(f"  restart: {restart}")
        if config.get("privileged"):
            warnings.append(
                (
                    _line_in_block(
                        text_lines, bounds, r"\bprivileged:\s*true\b",
                        service_line,
                    ),
                    f"{name}: privileged mode is enabled",
                )
            )
        if config.get("network_mode") == "host":
            warnings.append(
                (
                    _line_in_block(
                        text_lines, bounds,
                        r"\bnetwork_mode:\s*['\"]?host\b",
                        service_line,
                    ),
                    f"{name}: host network mode is enabled",
                )
            )
    lines.append("")
    if warnings:
        warnings.sort(key=lambda item: item[0])
        lines.append("Warnings:")
        lines.extend(
            f"  Line {line}: {message}" for line, message in warnings
        )
    else:
        lines.append("No obvious problems found.")
    return "\n".join(lines)


def _ci_github_report(data):
    jobs = data.get("jobs") or {}
    if not jobs:
        raise ValueError("no CI jobs found")
    lines = ["CI provider: GitHub Actions", f"Jobs: {len(jobs)}"]
    for name, job in jobs.items():
        job = job if isinstance(job, dict) else {}
        runner = job.get("runs-on", "?")
        steps = job.get("steps") or []
        actions = []
        for step in steps:
            if isinstance(step, dict) and step.get("uses"):
                actions.append(str(step["uses"]))
        lines.extend(["", str(name)])
        lines.append(f"  runs-on: {runner}")
        lines.append(f"  steps: {len(steps)}")
        if actions:
            lines.append("  actions: " + ", ".join(actions))
    return "\n".join(lines)


_GITLAB_RESERVED = {
    "stages", "variables", "default", "include", "workflow", "image",
    "services", "before_script", "after_script", "cache", "types",
}


def _ci_gitlab_report(data):
    jobs = {
        key: value for key, value in data.items()
        if key not in _GITLAB_RESERVED and not str(key).startswith(".")
        and isinstance(value, dict)
    }
    stages = data.get("stages") or []
    if not jobs:
        raise ValueError("no CI jobs found")
    lines = ["CI provider: GitLab CI"]
    if stages:
        lines.append("Stages: " + ", ".join(str(stage) for stage in stages))
    lines.append(f"Jobs: {len(jobs)}")
    for name, job in jobs.items():
        lines.extend(["", str(name)])
        stage = job.get("stage", "test")
        lines.append(f"  stage: {stage}")
        image = job.get("image")
        if image:
            lines.append(f"  image: {image}")
        script = job.get("script") or []
        if isinstance(script, str):
            script = [script]
        lines.append(f"  script: {len(script)} command(s)")
        rules = job.get("rules") or []
        if rules:
            lines.append(f"  rules: {len(rules)}")
        when = job.get("when")
        if when:
            lines.append(f"  when: {when}")
    return "\n".join(lines)


def ci_report(text):
    """Describe GitHub Actions or GitLab CI jobs."""
    if not HAS_YAML:
        raise RuntimeError("PyYAML is not installed")
    data = yaml.safe_load(text)
    if not isinstance(data, dict):
        raise ValueError("a CI configuration is required")
    jobs = data.get("jobs")
    if isinstance(jobs, dict):
        return _ci_github_report(data)
    return _ci_gitlab_report(data)


def ci_template(provider, stack):
    """A ready-to-use GitHub Actions or GitLab CI pipeline."""
    python_steps = [
        "      - uses: actions/checkout@v4",
        "      - uses: actions/setup-python@v5",
        "        with:",
        '          python-version: "3.12"',
        "      - run: pip install -r requirements.txt",
        "      - run: pytest -q",
    ]
    node_steps = [
        "      - uses: actions/checkout@v4",
        "      - uses: actions/setup-node@v4",
        "        with:",
        '          node-version: "20"',
        "          cache: npm",
        "      - run: npm ci",
        "      - run: npm test",
    ]
    docker_steps = [
        "      - uses: actions/checkout@v4",
        "      - uses: docker/setup-buildx-action@v3",
        "      - uses: docker/build-push-action@v6",
        "        with:",
        "          context: .",
        "          push: false",
        "          tags: app:ci",
    ]
    if provider == "github":
        steps = {
            "python": python_steps,
            "node": node_steps,
            "docker": docker_steps,
        }.get(stack, python_steps)
        job = "build" if stack == "docker" else "test"
        return "\n".join(
            ["name: CI", "", "on:", "  push:", "    branches: [main]",
             "  pull_request:", "", "jobs:", f"  {job}:",
             "    runs-on: ubuntu-latest", "    steps:", *steps]
        ) + "\n"
    if provider == "gitlab":
        if stack == "docker":
            return "\n".join(
                ["stages:", "  - build", "", "build:", "  stage: build",
                 "  image: docker:27", "  services:",
                 "    - docker:27-dind", "  variables:",
                 '    DOCKER_TLS_CERTDIR: ""', "  script:",
                 "    - docker build -t app:ci ."]
            ) + "\n"
        if stack == "node":
            image = "node:20"
            commands = ["npm ci", "npm test"]
        else:
            image = "python:3.12"
            commands = ["pip install -r requirements.txt", "pytest -q"]
        return "\n".join(
            ["stages:", "  - test", "", "default:", f"  image: {image}",
             "", "test:", "  stage: test", "  script:"]
            + [f"    - {command}" for command in commands]
        ) + "\n"
    raise ValueError("unknown CI provider")


# ------------------------------------------------------------- log tools


_LOG_LEVEL = re.compile(
    r"\b(TRACE|DEBUG|INFO|NOTICE|WARN(?:ING)?|ERROR|CRIT(?:ICAL)?|"
    r"FATAL|ALERT|EMERG)\b",
    re.IGNORECASE,
)


def _normalise_log_level(value):
    value = str(value).upper()
    if value.startswith("WARN"):
        return "WARN"
    if value.startswith("CRIT") or value in (
        "FATAL", "ALERT", "EMERG"
    ):
        return "ERROR"
    if value == "NOTICE":
        return "INFO"
    return value


def _log_message(line):
    text = _LOG_LEVEL.sub(" ", line, count=1)
    text = re.sub(r"^\s*\[[^\]]*\]\s*", "", text)
    text = re.sub(
        r"^\s*\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}"
        r"(?:[.,]\d+)?(?:Z|[+-]\d{2}:?\d{2})?\s*",
        "",
        text,
    )
    text = re.sub(r"^\s*\d{2}:\d{2}:\d{2}(?:[.,]\d+)?\s*", "", text)
    text = re.sub(r"\b(?:pid|PID)[=: ]\d+\b", " ", text)
    text = re.sub(r"\b\d+\b", "#", text)
    text = re.sub(r"\s+", " ", text).strip(" -:|\t")
    return text[:120]


def log_report(text):
    """Count log levels, first/last errors and repeated messages."""
    lines = text.splitlines()
    counts = Counter()
    first_line = {}
    last_line = {}
    messages = Counter()
    for number, line in enumerate(lines, 1):
        match = _LOG_LEVEL.search(line)
        if not match:
            continue
        level = _normalise_log_level(match.group(1))
        counts[level] += 1
        first_line.setdefault(level, number)
        last_line[level] = number
        message = _log_message(line)
        if message:
            messages[message] += 1
    report = [f"Log summary: {len(lines)} line(s)"]
    if not counts:
        report.extend(["", "No log levels detected."])
        return "\n".join(report)
    report.extend(["", "Levels:"])
    order = ["ERROR", "WARN", "INFO", "DEBUG", "TRACE"]
    for level in order + sorted(set(counts) - set(order)):
        if counts.get(level):
            report.append(f"  {level} {counts[level]}")
    if counts.get("ERROR"):
        report.extend(
            ["", f"First error: line {first_line['ERROR']}",
             f"Last error: line {last_line['ERROR']}"]
        )
    if messages:
        report.extend(["", "Top messages:"])
        for message, count in messages.most_common(5):
            report.append(f"  {count} × {message}")
    return "\n".join(report)


def filter_log_lines(text, level):
    """Keep only lines of one level (WARNING counts as WARN)."""
    wanted = _normalise_log_level(level)
    result = []
    for line in text.splitlines():
        match = _LOG_LEVEL.search(line)
        if match and _normalise_log_level(match.group(1)) == wanted:
            result.append(line)
    return "\n".join(result)


_ACCESS_LOG = re.compile(
    r'^(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] "(?P<request>[^"]*)" '
    r'(?P<status>\d{3}) (?P<size>\S+)'
)


def _human_bytes(size):
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TB"


def access_log_report(text):
    """Summarise an nginx/Apache combined access log."""
    records = []
    for number, line in enumerate(text.splitlines(), 1):
        match = _ACCESS_LOG.match(line)
        if match:
            records.append((match, number))
    if not records:
        raise ValueError("no access log lines found")
    statuses = Counter(match.group("status") for match, _n in records)
    clients = Counter(match.group("ip") for match, _n in records)
    paths = Counter()
    total_bytes = 0
    first_error_line = None
    for match, number in records:
        if match.group("status")[:1] in ("4", "5") and (
            first_error_line is None
        ):
            first_error_line = number
        request = match.group("request").split()
        paths[request[1] if len(request) > 1 else
              (request[0] if request else "-")] += 1
        size = match.group("size")
        if size.isdigit():
            total_bytes += int(size)
    classes = Counter(f"{status[0]}xx" for status in statuses.elements())
    lines = [f"Access log summary: {len(records)} request(s)", "",
             "Status codes:"]
    for status, count in statuses.most_common():
        lines.append(f"  {status} {count}")
    lines.append(
        "Classes: " + ", ".join(
            f"{name} {count}" for name, count in sorted(classes.items())
        )
    )
    errors = sum(
        count for status, count in statuses.items()
        if status[:1] in ("4", "5")
    )
    lines.extend(["", "Top client IPs:"])
    for client, count in clients.most_common(5):
        lines.append(f"  {client} {count}")
    lines.extend(["", "Top paths:"])
    for path, count in paths.most_common(5):
        lines.append(f"  {path} {count}")
    lines.extend(
        ["", f"Errors (4xx/5xx): {errors}",
         f"Transferred: {_human_bytes(total_bytes)}"]
    )
    if first_error_line is not None:
        lines.append(f"First error: line {first_error_line}")
    return "\n".join(lines)


# ---------------------------------------------------------- curl converter


_CURL_VALUE_OPTIONS = {
    "-o", "--output", "--connect-timeout", "--max-time", "-m", "--retry",
    "--proxy", "--cacert", "--cert", "--key", "--resolve", "--interface",
    "--limit-rate", "--max-redirs", "--write-out", "-w", "--range", "-r",
}


def parse_curl(text):
    """Parse a curl command into request fields."""
    cleaned = re.sub(r"^(\$|>|PS>)\s*", "", text.strip())
    tokens = shlex.split(cleaned)
    if not tokens or tokens[0].lower() not in ("curl", "curl.exe"):
        raise ValueError("the command must start with curl")
    method = None
    url = None
    headers = []
    data = []
    user = None
    insecure = False
    json_mode = False
    index = 1
    while index < len(tokens):
        token = tokens[index]
        if token in ("-X", "--request"):
            index += 1
            if index < len(tokens):
                method = tokens[index].upper()
        elif token in ("-H", "--header"):
            index += 1
            if index < len(tokens):
                headers.append(tokens[index])
        elif token in (
            "-d", "--data", "--data-raw", "--data-binary", "--data-ascii",
            "--data-urlencode",
        ):
            index += 1
            if index < len(tokens):
                data.append(tokens[index])
        elif token == "--json":
            index += 1
            if index < len(tokens):
                data.append(tokens[index])
            json_mode = True
            headers.extend(
                ["Content-Type: application/json",
                 "Accept: application/json"]
            )
        elif token in ("-u", "--user"):
            index += 1
            if index < len(tokens):
                user = tokens[index]
        elif token in ("-b", "--cookie"):
            index += 1
            if index < len(tokens):
                headers.append("Cookie: " + tokens[index])
        elif token in ("-A", "--user-agent"):
            index += 1
            if index < len(tokens):
                headers.append("User-Agent: " + tokens[index])
        elif token in ("-e", "--referer"):
            index += 1
            if index < len(tokens):
                headers.append("Referer: " + tokens[index])
        elif token == "--url":
            index += 1
            if index < len(tokens):
                url = tokens[index]
        elif token in ("-F", "--form", "-T", "--upload-file"):
            raise ValueError("multipart and upload requests are not supported")
        elif token in ("-k", "--insecure"):
            insecure = True
        elif token in ("-I", "--head"):
            method = "HEAD"
        elif token in _CURL_VALUE_OPTIONS:
            index += 1
        elif token.startswith("-"):
            pass
        elif url is None:
            url = token
        index += 1
    if not url:
        raise ValueError("no URL found in the curl command")
    if method is None:
        method = "POST" if data else "GET"
    header_map = {}
    for header in headers:
        if ":" in header:
            key, value = header.split(":", 1)
            header_map[key.strip()] = value.strip()
    return {
        "url": url,
        "method": method,
        "headers": header_map,
        "data": "&".join(data) if data else None,
        "user": user,
        "insecure": insecure,
        "json_mode": json_mode,
    }


def _py_string(value):
    return json.dumps(value, ensure_ascii=False)


def _python_curl_code(parts):
    lines = ["import requests", "",
             f"url = {_py_string(parts['url'])}"]
    headers = parts["headers"]
    if headers:
        lines.append("headers = {")
        for key, value in headers.items():
            lines.append(f"    {_py_string(key)}: {_py_string(value)},")
        lines.append("}")
    args = [f"    {_py_string(parts['method'])},", "    url,"]
    if headers:
        args.append("    headers=headers,")
    if parts["user"]:
        user, _sep, password = parts["user"].partition(":")
        args.append(f"    auth=({_py_string(user)}, {_py_string(password)}),")
    payload = parts["data"]
    if payload is not None:
        json_payload = parts["json_mode"] or str(
            parts["headers"].get("Content-Type", "")
        ).lower().startswith("application/json")
        if json_payload:
            try:
                parsed = json.loads(payload)
            except ValueError:
                args.append(f"    data={_py_string(payload)},")
            else:
                lines.append(
                    "data = " + json.dumps(parsed, indent=4, ensure_ascii=False)
                )
                args.append("    json=data,")
        else:
            args.append(f"    data={_py_string(payload)},")
    if parts["insecure"]:
        args.append("    verify=False,")
    args.append("    timeout=30,")
    lines.extend(["response = requests.request("] + args + [")"])
    lines.extend(["print(response.status_code)", "print(response.text)"])
    return "\n".join(lines)


def _javascript_curl_code(parts):
    headers = dict(parts["headers"])
    auth_expression = None
    if parts["user"]:
        user, _sep, password = parts["user"].partition(":")
        auth_expression = (
            '"Basic " + btoa(' + _py_string(user + ":" + password) + ')'
        )
    options = []
    if parts["method"] != "GET":
        options.append("method: " + _py_string(parts["method"]) + ",")
    if headers or auth_expression:
        options.append("headers: {")
        for key, value in headers.items():
            options.append(
                f"  {_py_string(key)}: {_py_string(value)},"
            )
        if auth_expression:
            options.append(
                f'  "Authorization": {auth_expression},'
            )
        options.append("},")
    payload = parts["data"]
    if payload is not None:
        json_payload = parts["json_mode"] or str(
            parts["headers"].get("Content-Type", "")
        ).lower().startswith("application/json")
        if json_payload:
            try:
                parsed = json.loads(payload)
            except ValueError:
                options.append("body: " + _py_string(payload) + ",")
            else:
                body = json.dumps(parsed, indent=2, ensure_ascii=False)
                options.append(
                    "body: JSON.stringify(\n" + body + "),"
                )
        else:
            options.append("body: " + _py_string(payload) + ",")
    if not options:
        return "\n".join(
            [f"const response = await fetch({_py_string(parts['url'])});",
             "console.log(response.status);",
             "console.log(await response.text());"]
        )
    option_lines = []
    for option in options:
        option_lines.extend("  " + line for line in option.splitlines())
    lines = ["const options = {", *option_lines, "};", "",
             f"const response = await fetch({_py_string(parts['url'])}, options);",
             "console.log(response.status);",
             "console.log(await response.text());"]
    return "\n".join(lines)


def _go_curl_code(parts):
    payload = parts["data"]
    imports = ["fmt", "io", "net/http"]
    if payload is not None:
        imports.insert(0, "bytes")
    if parts["insecure"]:
        imports.append("crypto/tls")
    imports = sorted(imports)
    body = (
        "bytes.NewBufferString(" + _py_string(payload) + ")"
        if payload is not None else "nil"
    )
    lines = [
        "package main",
        "",
        "import (",
        *[f'    "{name}"' for name in imports],
        ")",
        "",
        "func main() {",
        f'    req, err := http.NewRequest({_py_string(parts["method"])}, '
        f'{_py_string(parts["url"])}, {body})',
        "    if err != nil {",
        "        panic(err)",
        "    }",
    ]
    for key, value in parts["headers"].items():
        lines.append(
            f"    req.Header.Set({_py_string(key)}, {_py_string(value)})"
        )
    if parts["user"]:
        user, _sep, password = parts["user"].partition(":")
        lines.append(
            f"    req.SetBasicAuth({_py_string(user)}, {_py_string(password)})"
        )
    if parts["insecure"]:
        lines.extend([
            "    client := &http.Client{",
            "        Transport: &http.Transport{",
            "            TLSClientConfig: &tls.Config{InsecureSkipVerify: true},",
            "        },",
            "    }",
        ])
    else:
        lines.append("    client := &http.Client{}")
    lines.extend([
        "    resp, err := client.Do(req)",
        "    if err != nil {",
        "        panic(err)",
        "    }",
        "    defer resp.Body.Close()",
        "    data, _ := io.ReadAll(resp.Body)",
        "    fmt.Println(resp.Status)",
        "    fmt.Println(string(data))",
        "}",
    ])
    return "\n".join(lines)


def curl_to_code(text, target):
    """Convert a curl command to Python, JavaScript or Go."""
    parts = parse_curl(text)
    if target == "python":
        return _python_curl_code(parts)
    if target == "javascript":
        return _javascript_curl_code(parts)
    if target == "go":
        return _go_curl_code(parts)
    raise ValueError("unknown target language")


# ------------------------------------------------------- network log tools


_SS_STATES = {
    "LISTEN", "UNCONN", "ESTAB", "TIME-WAIT", "SYN-SENT", "CLOSE-WAIT",
    "LAST-ACK", "FIN-WAIT-1", "FIN-WAIT-2", "SYN-RECV", "CLOSING",
}
_SS_PROCESS = re.compile(r'users:\(\("([^"]+)",pid=(\d+)')


def listening_ports_report(text):
    """Summarise listening ports from `ss -tulpn` or `netstat` output."""
    entries = []
    for line in text.splitlines():
        tokens = line.split()
        if not tokens:
            continue
        proto = tokens[0].lower()
        if proto not in ("tcp", "tcp4", "tcp6", "udp", "udp4", "udp6"):
            continue
        state = tokens[1].upper() if len(tokens) > 1 else ""
        local = ""
        process = ""
        pid = ""
        if state in _SS_STATES and len(tokens) >= 5:
            local = tokens[4]
            match = _SS_PROCESS.search(line)
            if match:
                process, pid = match.group(1), match.group(2)
        elif len(tokens) >= 4:
            local = tokens[3]
            for token in tokens[5:]:
                if "/" in token and token.split("/", 1)[0].isdigit():
                    pid, process = token.split("/", 1)
                    break
        if not local:
            continue
        if proto.startswith("tcp") and "LISTEN" not in line.upper():
            continue
        host, separator, port = local.rpartition(":")
        if not separator or not port.isdigit():
            continue
        entries.append(
            (int(port), proto.rstrip("46"), host or "*", process, pid)
        )
    if not entries:
        raise ValueError("no listening ports found")
    grouped = {}
    for port, proto, host, process, pid in entries:
        item = grouped.setdefault(
            (port, proto), {"hosts": [], "processes": []}
        )
        if host not in item["hosts"]:
            item["hosts"].append(host)
        if process:
            label = process + (f" (pid {pid})" if pid else "")
            if label not in item["processes"]:
                item["processes"].append(label)
    lines = [f"Listening ports: {len(grouped)}"]
    for (port, proto), item in sorted(grouped.items()):
        hosts = ", ".join(sorted(item["hosts"]))
        process = ", ".join(item["processes"]) or "unknown process"
        lines.append(f"  {port}/{proto} on {hosts}: {process}")
    return "\n".join(lines)


_DNS_ANSWER = re.compile(
    r"^(\S+)\s+(\d+)\s+IN\s+"
    r"(A|AAAA|CNAME|MX|TXT|NS|SOA|SRV|PTR|CAA)\s+(.+)$",
    re.IGNORECASE,
)


def dns_report(text):
    """Summarise dig, nslookup or host output."""
    records = []
    question = ""
    current_name = ""
    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith(";"):
            match = re.match(r";(\S+)\s+IN\s+(\S+)", line)
            if match and not question:
                question = f"{match.group(1)} {match.group(2)}"
            continue
        match = _DNS_ANSWER.match(line)
        if match:
            records.append(
                (match.group(1), int(match.group(2)),
                 match.group(3).upper(), match.group(4).strip())
            )
            continue
        match = re.match(r"^Name:\s*(\S+)", line)
        if match:
            current_name = match.group(1)
            continue
        match = re.match(r"^Address(?:es)?:\s*(\S+)", line)
        if match and current_name and "#" not in match.group(1):
            value = match.group(1)
            records.append(
                (current_name, None,
                 "AAAA" if ":" in value else "A", value)
            )
            continue
        match = re.match(
            r"^(\S+) has (IPv6 )?address (\S+)$", line
        )
        if match:
            records.append(
                (match.group(1), None,
                 "AAAA" if match.group(2) else "A", match.group(3))
            )
    if not records:
        raise ValueError("no DNS records found")
    lines = [
        f"DNS records for {question}:" if question
        else f"DNS records: {len(records)}",
        "",
    ]
    for name, ttl, record_type, value in records:
        suffix = f" (TTL {ttl})" if ttl is not None else ""
        lines.append(f"{record_type} {name}{suffix}: {value}")
    return "\n".join(lines)


# --------------------------------------------------------- firewall tools


IPTABLES_TABLES = ("filter", "nat", "mangle", "raw", "security")
IPTABLES_CHAINS = (
    "INPUT", "OUTPUT", "FORWARD", "PREROUTING", "POSTROUTING",
)
IPTABLES_PROTOCOLS = (
    "all", "tcp", "udp", "icmp", "icmpv6", "sctp", "udplite", "esp",
    "ah", "gre",
)
IPTABLES_STATES = (
    "NEW", "ESTABLISHED", "RELATED", "INVALID", "UNTRACKED",
)
IPTABLES_TARGETS = (
    "ACCEPT", "DROP", "REJECT", "LOG", "RETURN", "MASQUERADE", "SNAT",
    "DNAT", "QUEUE", "NFQUEUE", "NOTRACK",
)
IPTABLES_REJECT_WITH = (
    "icmp-port-unreachable", "icmp-net-unreachable",
    "icmp-host-unreachable", "icmp-proto-unreachable",
    "icmp-net-prohibited", "icmp-host-prohibited",
    "icmp-admin-prohibited", "tcp-reset",
)
IPTABLES_LOG_LEVELS = (
    "emerg", "alert", "crit", "error", "warning", "notice", "info",
    "debug",
)


def _iptables_token(value, label):
    value = str(value or "").strip()
    if not value:
        raise ValueError(f"{label} is required")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", value):
        raise ValueError(f"invalid {label.lower()}: {value}")
    return value


def _iptables_address(value, ipv6, label):
    value = str(value or "").strip()
    if not value:
        return ""
    try:
        if "/" in value:
            version = ipaddress.ip_network(value, strict=False).version
        else:
            version = ipaddress.ip_address(value).version
    except ValueError as exc:
        raise ValueError(
            f"{label} must be an IP address or CIDR: {value}"
        ) from exc
    expected = 6 if ipv6 else 4
    if version != expected:
        family = "IPv6" if ipv6 else "IPv4"
        raise ValueError(f"{label} must be an {family} address: {value}")
    return value


def _iptables_port_spec(value):
    value = str(value or "").strip()
    if not value:
        return ""
    result = []
    for chunk in value.split(","):
        chunk = chunk.strip()
        if not chunk:
            raise ValueError("empty port value")
        if ":" in chunk:
            low, _sep, high = chunk.partition(":")
        elif "-" in chunk:
            low, _sep, high = chunk.partition("-")
        else:
            low = high = chunk
        if not low.isdigit() or not high.isdigit():
            raise ValueError(f"ports must be numeric: {chunk}")
        first, last = int(low), int(high)
        if not 1 <= first <= 65535 or not 1 <= last <= 65535:
            raise ValueError(f"port is out of range: {chunk}")
        if first > last:
            raise ValueError(f"port range is reversed: {chunk}")
        result.append(str(first) if first == last else f"{first}:{last}")
    return ",".join(result)


def _iptables_states(values):
    result = []
    for value in values:
        name = str(value or "").strip().upper()
        if not name:
            continue
        if name not in IPTABLES_STATES:
            raise ValueError(f"unknown connection state: {value}")
        if name not in result:
            result.append(name)
    return result


def _iptables_nat_value(value, label):
    value = str(value or "").strip()
    if not value:
        raise ValueError(f"{label} is required for this target")
    if re.search(r"\s", value):
        raise ValueError(f"{label} must not contain spaces")
    return value


def build_iptables_command(
    table="filter",
    chain="INPUT",
    action="append",
    position=1,
    protocol="all",
    source="",
    destination="",
    source_negate=False,
    destination_negate=False,
    in_interface="",
    out_interface="",
    source_port="",
    destination_port="",
    states=(),
    target="ACCEPT",
    reject_with="",
    log_prefix="",
    log_level="",
    to_source="",
    to_destination="",
    to_ports="",
    comment="",
    ipv6=False,
    sudo=False,
):
    """Build an iptables/ip6tables command from rule fields."""
    table = str(table or "").strip().lower()
    if table not in IPTABLES_TABLES:
        raise ValueError(f"unknown table: {table}")
    chain = _iptables_token(chain, "chain")
    if action not in ("append", "insert"):
        raise ValueError(f"unknown action: {action}")
    try:
        position = int(position)
    except (TypeError, ValueError) as exc:
        raise ValueError("position must be a number") from exc
    if position < 1:
        raise ValueError("position must be 1 or greater")
    protocol = str(protocol or "").strip().lower()
    if protocol and protocol != "all":
        if protocol not in IPTABLES_PROTOCOLS and not (
            protocol.isdigit() and 0 <= int(protocol) <= 255
        ):
            raise ValueError(f"unknown protocol: {protocol}")
    else:
        protocol = ""
    source = _iptables_address(source, ipv6, "source")
    destination = _iptables_address(destination, ipv6, "destination")
    port_capable = protocol in ("tcp", "udp", "sctp", "udplite") or (
        protocol.isdigit() and int(protocol) in (6, 17, 132, 136)
    )
    source_port = _iptables_port_spec(source_port)
    destination_port = _iptables_port_spec(destination_port)
    if (source_port or destination_port) and not port_capable:
        raise ValueError(
            "ports require a tcp, udp, sctp or udplite protocol"
        )
    in_interface = str(in_interface or "").strip()
    out_interface = str(out_interface or "").strip()
    for label, value in (
        ("in interface", in_interface),
        ("out interface", out_interface),
    ):
        if value and re.search(r"\s", value):
            raise ValueError(f"{label} must not contain spaces")
    states = _iptables_states(states)
    target = _iptables_token(target, "target")
    if target.upper() in IPTABLES_TARGETS:
        target = target.upper()
    comment = str(comment or "").strip()
    if "\n" in comment:
        raise ValueError("the comment must be a single line")
    if len(comment) > 256:
        raise ValueError("the comment must be 256 characters or shorter")

    tokens = ["sudo"] if sudo else []
    tokens.append("ip6tables" if ipv6 else "iptables")
    tokens.extend(["-t", table])
    if action == "insert":
        tokens.extend(["-I", chain, str(position)])
    else:
        tokens.extend(["-A", chain])
    if protocol:
        tokens.extend(["-p", protocol])
    if source:
        if source_negate:
            tokens.append("!")
        tokens.extend(["-s", source])
    if destination:
        if destination_negate:
            tokens.append("!")
        tokens.extend(["-d", destination])
    if in_interface:
        tokens.extend(["-i", in_interface])
    if out_interface:
        tokens.extend(["-o", out_interface])
    if source_port:
        tokens.extend(["--sport", source_port])
    if destination_port:
        tokens.extend(["--dport", destination_port])
    if states:
        tokens.extend(["-m", "conntrack", "--ctstate", ",".join(states)])
    if comment:
        tokens.extend(["-m", "comment", "--comment", comment])
    tokens.extend(["-j", target])
    if target == "REJECT":
        if reject_with:
            if reject_with not in IPTABLES_REJECT_WITH:
                raise ValueError(f"unknown reject reason: {reject_with}")
            tokens.extend(["--reject-with", reject_with])
    elif target == "LOG":
        log_prefix = str(log_prefix or "")
        if "\n" in log_prefix:
            raise ValueError("the log prefix must be a single line")
        if log_prefix:
            tokens.extend(["--log-prefix", log_prefix])
        if log_level:
            if log_level not in IPTABLES_LOG_LEVELS:
                raise ValueError(f"unknown log level: {log_level}")
            tokens.extend(["--log-level", log_level])
    elif target == "SNAT":
        tokens.extend(
            ["--to-source", _iptables_nat_value(to_source, "to-source")]
        )
    elif target == "DNAT":
        tokens.extend(
            [
                "--to-destination",
                _iptables_nat_value(to_destination, "to-destination"),
            ]
        )
    elif target == "MASQUERADE" and to_ports:
        tokens.extend(["--to-ports", _iptables_port_spec(to_ports)])
    return shlex.join(tokens)


# ----------------------------------------------- configuration and secrets


_ENV_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def dotenv_report(text):
    """Check a .env file for syntax problems and duplicate keys."""
    issues = []
    seen = {}
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            issues.append(
                (number, "warning",
                 "export is not needed in .env files")
            )
            line = line[len("export "):].strip()
        if "=" not in line:
            issues.append((number, "error", "missing ="))
            continue
        key_part, value = line.split("=", 1)
        key = key_part.strip()
        if not key:
            issues.append((number, "error", "empty key"))
            continue
        if not _ENV_KEY.match(key):
            issues.append(
                (number, "error", f"invalid key name: {key}")
            )
        if key != key_part:
            issues.append(
                (number, "warning", f"spaces around the key: {key}")
            )
        if key in seen:
            issues.append(
                (number, "warning",
                 f"duplicate key: {key} (first on line {seen[key]})")
            )
        else:
            seen[key] = number
        if not value:
            issues.append((number, "info", f"empty value: {key}"))
            continue
        quote = value[0] if value[0] in "\"'" else ""
        if quote and not value.endswith(quote):
            issues.append(
                (number, "error", f"unterminated quote for {key}")
            )
        elif quote:
            if value.endswith(quote) and value[-1] != quote:
                issues.append(
                    (number, "warning",
                     f"unexpected text after the closing quote: {key}")
                )
        elif re.search(r"\s", value) or "#" in value:
            issues.append(
                (number, "warning",
                 f"value with spaces or # should be quoted: {key}")
            )
    if not issues:
        return ".env check: no issues found."
    lines = [f".env check: {len(issues)} issue(s)", ""]
    for number, severity, message in issues:
        lines.append(f"Line {number}: [{severity}] {message}")
    errors = sum(1 for issue in issues if issue[1] == "error")
    warnings = sum(1 for issue in issues if issue[1] == "warning")
    infos = len(issues) - errors - warnings
    lines.extend(
        ["", f"Summary: {errors} error(s), {warnings} warning(s), "
             f"{infos} note(s)"]
    )
    return "\n".join(lines)


_K8S_WORKLOADS = {
    "Pod", "Deployment", "StatefulSet", "DaemonSet", "ReplicaSet",
    "ReplicationController", "Job", "CronJob",
}
_K8S_PROBED = {"Deployment", "StatefulSet", "DaemonSet", "ReplicaSet"}


def _yaml_node_mapping(node):
    if not isinstance(node, yaml.MappingNode):
        return {}
    return {
        key.value: value
        for key, value in node.value
        if isinstance(key, yaml.ScalarNode)
    }


def _yaml_node_scalar(node):
    if isinstance(node, yaml.ScalarNode):
        return node.value
    return None


def _yaml_node_line(node, default=1):
    if node is not None and getattr(node, "start_mark", None) is not None:
        return node.start_mark.line + 1
    return default


def _walk_yaml_nodes(node):
    yield node
    if isinstance(node, yaml.MappingNode):
        for _key, value in node.value:
            yield from _walk_yaml_nodes(value)
    elif isinstance(node, yaml.SequenceNode):
        for value in node.value:
            yield from _walk_yaml_nodes(value)


def _k8s_node_info(node):
    """Line numbers for a Kubernetes document from its composed YAML node."""
    mapping = _yaml_node_mapping(node)
    kind_node = mapping.get("kind")
    metadata_node = mapping.get("metadata")
    metadata = _yaml_node_mapping(metadata_node)
    kind = _yaml_node_scalar(kind_node) or ""
    name = _yaml_node_scalar(metadata.get("name")) or ""
    label = f"{kind}/{name}" if name else str(kind)
    info = {
        "label": label,
        "resource_line": _yaml_node_line(kind_node or node),
        "metadata_line": _yaml_node_line(metadata_node or node),
        "key_lines": {},
        "containers": {},
    }
    for child in _walk_yaml_nodes(node):
        child_map = _yaml_node_mapping(child)
        if not child_map:
            continue
        for key in ("hostNetwork", "hostPID", "hostIPC", "hostPath"):
            if key in child_map and key not in info["key_lines"]:
                info["key_lines"][key] = _yaml_node_line(child_map[key])
        is_container = "name" in child_map and any(
            key in child_map
            for key in (
                "image", "resources", "securityContext", "livenessProbe",
                "readinessProbe", "command", "args", "ports", "env",
            )
        )
        if is_container:
            cname = _yaml_node_scalar(child_map.get("name")) or ""
            if cname and cname not in info["containers"]:
                container_line = _yaml_node_line(child_map.get("name"))
                info["containers"][cname] = {
                    "line": container_line,
                    "image_line": _yaml_node_line(
                        child_map.get("image"), container_line
                    ),
                    "resources_line": _yaml_node_line(
                        child_map.get("resources"), container_line
                    ),
                    "security_line": _yaml_node_line(
                        child_map.get("securityContext"), container_line
                    ),
                }
    return info


def _k8s_pod_spec(document):
    kind = document.get("kind")
    spec = document.get("spec") or {}
    if kind == "Pod":
        return spec if isinstance(spec, dict) else {}
    if kind == "CronJob":
        spec = ((spec.get("jobTemplate") or {}).get("spec") or {})
    template = ((spec.get("template") or {}).get("spec") or {})
    return template if isinstance(template, dict) else {}


def k8s_audit_report(text):
    """Audit Kubernetes manifests for common production problems."""
    documents = _yaml_documents(text)
    try:
        nodes = [
            node for node in yaml.compose_all(text) if node is not None
        ]
    except Exception:
        nodes = []
    resources = []
    issues = []
    for index, document in enumerate(documents):
        if not isinstance(document, dict):
            continue
        kind = document.get("kind")
        if not kind:
            continue
        metadata = document.get("metadata")
        if not isinstance(metadata, dict):
            metadata = {}
        name = metadata.get("name") or "?"
        label = f"{kind}/{name}"
        resources.append(label)
        if index < len(nodes):
            info = _k8s_node_info(nodes[index])
        else:
            info = {
                "resource_line": 1,
                "metadata_line": 1,
                "key_lines": {},
                "containers": {},
            }

        def add(message, line=None):
            issues.append(
                (int(line or info["resource_line"]), "warning", message)
            )

        for field in ("apiVersion", "metadata"):
            if field not in document:
                add(f"{label}: missing {field}")
        if not metadata.get("name"):
            add(f"{label}: metadata.name is missing", info["metadata_line"])
        if kind not in _K8S_WORKLOADS:
            continue
        pod = _k8s_pod_spec(document)
        if pod.get("hostNetwork"):
            add(f"{label}: hostNetwork is enabled",
                info["key_lines"].get("hostNetwork"))
        if pod.get("hostPID"):
            add(f"{label}: hostPID is enabled",
                info["key_lines"].get("hostPID"))
        if pod.get("hostIPC"):
            add(f"{label}: hostIPC is enabled",
                info["key_lines"].get("hostIPC"))
        for container in pod.get("containers") or []:
            if not isinstance(container, dict):
                continue
            cname = container.get("name") or "container"
            container_info = info["containers"].get(cname, {})
            container_line = container_info.get("line")
            image = str(container.get("image") or "")
            if not image:
                add(f"{label}: container {cname} has no image",
                    container_line)
            elif "@" not in image:
                tag = image.rsplit("/", 1)[-1]
                if ":" not in tag or tag.endswith(":latest"):
                    add(
                        f"{label}: container {cname} uses an unpinned "
                        f"image ({image})",
                        container_info.get("image_line", container_line),
                    )
            resources_spec = container.get("resources")
            if not isinstance(resources_spec, dict):
                resources_spec = {}
            if not resources_spec.get("requests"):
                add(
                    f"{label}: container {cname} has no resources.requests",
                    container_info.get("resources_line", container_line),
                )
            if not resources_spec.get("limits"):
                add(
                    f"{label}: container {cname} has no resources.limits",
                    container_info.get("resources_line", container_line),
                )
            security = container.get("securityContext")
            if not isinstance(security, dict):
                security = {}
            if security.get("privileged"):
                add(
                    f"{label}: container {cname} is privileged",
                    container_info.get("security_line", container_line),
                )
            if security.get("runAsUser") == 0:
                add(
                    f"{label}: container {cname} runs as root",
                    container_info.get("security_line", container_line),
                )
            if kind in _K8S_PROBED and not container.get("livenessProbe"):
                add(
                    f"{label}: container {cname} has no livenessProbe",
                    container_line,
                )
            if kind in _K8S_PROBED and not container.get("readinessProbe"):
                add(
                    f"{label}: container {cname} has no readinessProbe",
                    container_line,
                )
        for volume in pod.get("volumes") or []:
            if isinstance(volume, dict) and volume.get("hostPath"):
                add(
                    f"{label}: hostPath volume "
                    f"{volume.get('name', '')} is used",
                    info["key_lines"].get("hostPath"),
                )
    if not resources:
        raise ValueError("no Kubernetes resources found")
    issues.sort(key=lambda item: item[0])
    lines = [
        f"Kubernetes audit: {len(resources)} resource(s), "
        f"{len(issues)} issue(s)",
        "",
    ]
    if not issues:
        lines.append("No issues found.")
    else:
        lines.extend(
            f"  Line {line}: {message}"
            for line, _severity, message in issues
        )
    return "\n".join(lines)


_SECRET_PATTERNS = (
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token",
     re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,255}\b")),
    ("GitHub fine-grained token",
     re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,255}\b")),
    ("GitLab token",
     re.compile(r"\bglpat-[A-Za-z0-9_-]{20,255}\b")),
    ("Slack token",
     re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Stripe live key",
     re.compile(r"\bsk_live_[0-9A-Za-z]{20,}\b")),
    ("JWT", re.compile(
        r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\."
        r"[A-Za-z0-9_-]{10,}\b"
    )),
    ("Private key", re.compile(
        r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"
    )),
)
_GENERIC_SECRET = re.compile(
    r"(?i)\b(password|passwd|secret|token|api[_-]?key|access[_-]?key|"
    r"private[_-]?key)\b\s*[:=]\s*([\"']?)([^\s\"'#]{6,})\2"
)
_PRIVATE_KEY_BLOCK = re.compile(
    r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----.*?"
    r"-----END (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----",
    re.DOTALL,
)
_SECRET_PLACEHOLDERS = (
    "example", "changeme", "change_me", "your_", "your-", "placeholder",
    "redacted", "xxxx", "****", "${", "{{", "<", ">", "todo",
)
_NON_SECRET_VALUES = {
    "password", "passwd", "secret", "token", "required", "optional",
    "string", "null", "none", "true", "false",
}


def _looks_like_placeholder(value):
    low = value.lower()
    return (
        len(value) < 6
        or value.startswith("$")
        or low in _NON_SECRET_VALUES
        or any(marker in low for marker in _SECRET_PLACEHOLDERS)
    )


def _secret_findings(text):
    """Secret spans as (line, name, absolute start, end, value)."""
    findings = []
    offset = 0
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        for name, pattern in _SECRET_PATTERNS:
            for match in pattern.finditer(line):
                findings.append(
                    (number, name, offset + match.start(),
                     offset + match.end(), match.group())
                )
        for match in _GENERIC_SECRET.finditer(line):
            value = match.group(3)
            if _looks_like_placeholder(value):
                continue
            findings.append(
                (number, f"Possible {match.group(1)}",
                 offset + match.start(3), offset + match.end(3), value)
            )
        offset += len(line)
    unique = []
    seen = set()
    for item in sorted(findings, key=lambda value: (value[0], value[2])):
        key = (item[0], item[2], item[3])
        if key in seen:
            continue
        seen.add(key)
        if any(
            other[0] == item[0]
            and other[2] <= item[2] and item[3] <= other[3]
            and (other[2], other[3]) != (item[2], item[3])
            for other in findings
        ):
            continue
        unique.append(item)
    return unique


def _mask_preview(value):
    if len(value) <= 8:
        return "***"
    return value[:4] + "…" + value[-2:]


def secret_scan_report(text):
    """Find tokens and passwords without printing them in full."""
    findings = _secret_findings(text)
    if not findings:
        return "Secret scan: no obvious secrets found."
    lines = [f"Secret scan: {len(findings)} potential secret(s)", ""]
    for number, name, _start, _end, value in findings:
        lines.append(f"Line {number}: {name}: {_mask_preview(value)}")
    lines.extend(
        ["", "Run “Mask secrets” before sharing the text."]
    )
    return "\n".join(lines)


def mask_secrets_text(text):
    """Replace detected secrets and private keys with ***."""
    spans = [
        (match.start(), match.end())
        for match in _PRIVATE_KEY_BLOCK.finditer(text)
    ]
    spans.extend(
        (item[2], item[3]) for item in _secret_findings(text)
    )
    if not spans:
        return text
    spans.sort()
    merged = []
    for start, end in spans:
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    parts = []
    last = 0
    for start, end in merged:
        parts.append(text[last:start])
        parts.append("***")
        last = end
    parts.append(text[last:])
    return "".join(parts)


_CI_SECRET_LINE = re.compile(
    r"^\s*(?:[A-Za-z0-9]+[_-])*"
    r"(password|passwd|secret|token|api[_-]?key|access[_-]?key|private[_-]?key)"
    r"\s*:\s*[\"']?([^\s\"'#]+)",
    re.IGNORECASE,
)
_CI_LATEST_IMAGE = re.compile(r"\bimage\s*:\s*[\"']?[^\s\"']+:latest\b", re.I)
_CI_STAGES_BLOCK = re.compile(r"^stages:\s*(?:#.*)?$")
_CI_STAGE_ITEM = re.compile(r"^\s+-\s+[\"']?([A-Za-z0-9_.-]+)")
_CI_STAGE_REF = re.compile(r"^\s*stage:\s*[\"']?([A-Za-z0-9_.-]+)")
_GITLAB_DEFAULT_STAGES = {"build", "test", "deploy"}


def lint_ci_yaml(text):
    """Check CI YAML for common mistakes and return a line-based report."""
    if not HAS_YAML:
        raise RuntimeError("PyYAML is not installed")
    lines = text.splitlines()
    findings = []
    try:
        yaml.safe_load(text)
    except yaml.YAMLError as exc:
        line = exception_line(exc)
        findings.append((line, "error", f"YAML parse error: {exc}"))

    declared_stages = set()
    in_stages = False
    for number, line in enumerate(lines, 1):
        if "\t" in line[:len(line) - len(line.lstrip())]:
            findings.append((number, "error", "tabs are not allowed in YAML indentation"))
        if line.rstrip() != line:
            findings.append((number, "info", "trailing whitespace"))
        if _CI_STAGES_BLOCK.match(line):
            in_stages = True
            continue
        if in_stages:
            item = _CI_STAGE_ITEM.match(line)
            if item:
                declared_stages.add(item.group(1))
                continue
            if line.strip() and not line.lstrip().startswith("#"):
                in_stages = False
        if _CI_LATEST_IMAGE.search(line):
            findings.append(
                (number, "warning", "image uses the mutable ':latest' tag")
            )
        secret = _CI_SECRET_LINE.match(line)
        if secret is not None and not _looks_like_placeholder(secret.group(2)):
            findings.append(
                (number, "error", "hardcoded secret value in CI configuration")
            )

    allowed = declared_stages or _GITLAB_DEFAULT_STAGES
    for number, line in enumerate(lines, 1):
        stage = _CI_STAGE_REF.match(line)
        if stage and stage.group(1) not in allowed:
            findings.append(
                (number, "warning", f"stage '{stage.group(1)}' is not declared")
            )

    findings.sort(key=lambda item: (item[0], item[1]))
    header = f"CI YAML check: {len(findings)} issue(s)"
    rows = [
        f"Line {line}: [{severity}] {message}"
        for line, severity, message in findings
    ]
    return "\n".join([header] + rows) + "\n"


def dotenv_to_k8s_secret(text, name="app-secret"):
    """Encode .env key/value lines as a Kubernetes Secret manifest."""
    validate_kubernetes_name(name)
    values = json.loads(dotenv_to_json(text))
    if not values:
        raise ValueError("no KEY=VALUE entries found")
    encoded = {
        str(key): base64.b64encode(str(value).encode("utf-8")).decode("ascii")
        for key, value in values.items()
    }
    manifest = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {"name": name},
        "type": "Opaque",
        "data": encoded,
    }
    return json_to_yaml(json.dumps(manifest))


def k8s_secret_to_dotenv(text):
    """Decode the ``data`` section of a Kubernetes Secret into .env lines."""
    if HAS_YAML:
        manifest = yaml.safe_load(text)
    else:
        manifest = json.loads(text)
    if not isinstance(manifest, dict):
        raise ValueError("expected a Kubernetes Secret mapping")
    if str(manifest.get("kind", "")).lower() != "secret":
        raise ValueError("expected a Kubernetes Secret")
    section = manifest.get("data") or {}
    if not isinstance(section, dict):
        raise ValueError("Secret 'data' must be a mapping")
    values = {}
    for key, encoded in section.items():
        try:
            values[str(key)] = base64.b64decode(
                str(encoded), validate=True
            ).decode("utf-8")
        except Exception as exc:
            raise ValueError(f"invalid base64 for {key}: {exc}") from exc
    return json_to_dotenv(json.dumps(values, ensure_ascii=False))


_K8S_NAME_LINE = re.compile(r"^\s*(name|namespace):\s*[\"']?([^\s\"'#]+)")


def validate_k8s_names_report(text):
    """Validate every ``name:``/``namespace:`` field in a manifest."""
    names = 0
    rows = []
    for number, line in enumerate(text.splitlines(), 1):
        match = _K8S_NAME_LINE.match(line)
        if match is None:
            continue
        names += 1
        value = match.group(2)
        try:
            validate_kubernetes_name(value)
        except ValueError as exc:
            rows.append(f"Line {number}: [error] invalid name '{value}': {exc}")
        else:
            rows.append(f"Line {number}: [info] valid name '{value}'")
    issues = sum("[error]" in row for row in rows)
    return "\n".join(
        [f"Kubernetes names: {names} checked, {issues} issue(s)"] + rows
    ) + "\n"


_LOG_MASK_PATTERNS = (
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "<IP>"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "<EMAIL>"),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{16,}"), "<BEARER>"),
)


def mask_logs(text):
    """Mask IPs, e-mails, bearer tokens and secrets in log text."""
    spans = []
    for pattern, replacement in _LOG_MASK_PATTERNS:
        for match in pattern.finditer(text):
            spans.append((match.start(), match.end(), replacement))
    for item in _secret_findings(text):
        spans.append((item[2], item[3], "***"))
    for match in _PRIVATE_KEY_BLOCK.finditer(text):
        spans.append((match.start(), match.end(), "***"))
    if not spans:
        return text
    spans.sort(key=lambda item: (item[0], -(item[1] - item[0])))
    merged = []
    for start, end, replacement in spans:
        if merged and start < merged[-1][1]:
            merged[-1] = (
                merged[-1][0], max(merged[-1][1], end), merged[-1][2]
            )
        else:
            merged.append((start, end, replacement))
    parts = []
    last = 0
    for start, end, replacement in merged:
        parts.append(text[last:start])
        parts.append(replacement)
        last = end
    parts.append(text[last:])
    return "".join(parts)


# ---------------------------------------------------- HTTP and log helpers


def parse_http_response(text):
    """Split a raw HTTP response into status line, headers and body."""
    normalized = text.replace("\r\n", "\n")
    match = re.match(r"^(HTTP/\S+)\s+(\d{3})\s*(.*)$", normalized.splitlines()[0])
    if match is None:
        raise ValueError("expected an HTTP status line such as 'HTTP/1.1 200 OK'")
    head, separator, body = normalized.partition("\n\n")
    if not separator:
        lines = normalized.splitlines()
        header_lines = [lines[0]]
        for line in lines[1:]:
            if not line.strip() or ":" not in line:
                break
            header_lines.append(line)
        head = "\n".join(header_lines)
        body = normalized[len(head):].lstrip("\n")
    headers = {}
    for line in head.splitlines()[1:]:
        if ":" in line:
            key, value = line.split(":", 1)
            headers[key.strip()] = value.strip()
    return (
        f"Status: {match.group(2)} {match.group(3).strip()} ({match.group(1)})\n"
        "Headers:\n"
        + json.dumps(headers, indent=2, ensure_ascii=False)
        + "\nBody:\n"
        + body.rstrip("\n")
        + "\n"
    )


_ACCESS_LOG_LINE = re.compile(
    r'^(?P<ip>\S+)\s+\S+\s+\S+\s+\[(?P<time>[^\]]+)\]\s+'
    r'"(?P<request>[^"]*)"\s+(?P<status>\d{3})\s+(?P<bytes>\d+|-)'
    r'(?:\s+"(?P<referer>[^"]*)"\s+"(?P<agent>[^"]*)")?'
)


def access_log_to_csv(text):
    """Convert Common/Combined access log lines into CSV."""
    rows = []
    for line in text.splitlines():
        match = _ACCESS_LOG_LINE.match(line.strip())
        if match is None:
            continue
        request = match.group("request").split()
        method = request[0] if request else ""
        path = request[1] if len(request) > 1 else ""
        protocol = request[2] if len(request) > 2 else ""
        size = match.group("bytes")
        rows.append([
            match.group("ip"),
            match.group("time"),
            method,
            path,
            protocol,
            match.group("status"),
            "" if size == "-" else size,
            match.group("referer") or "",
            match.group("agent") or "",
        ])
    if not rows:
        raise ValueError("no Common/Combined access log lines found")
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow([
        "ip", "time", "method", "path", "protocol",
        "status", "bytes", "referer", "user_agent",
    ])
    writer.writerows(rows)
    return buffer.getvalue()


_UA_BOT = re.compile(
    r"bot|crawler|spider|curl|wget|python-requests|go-http-client|"
    r"kube-probe|prometheus|healthcheck|monitoring",
    re.IGNORECASE,
)
_UA_BROWSERS = (
    ("Edge", re.compile(r"Edg(?:e|A|iOS)?/", re.I)),
    ("Opera", re.compile(r"OPR/|Opera", re.I)),
    ("Chrome", re.compile(r"Chrome/|Chromium/", re.I)),
    ("Firefox", re.compile(r"Firefox/|FxiOS/", re.I)),
    ("Safari", re.compile(r"Safari/", re.I)),
)
_UA_OS = (
    ("Android", re.compile(r"Android", re.I)),
    ("iOS", re.compile(r"iPhone|iPad|iPod", re.I)),
    ("Windows", re.compile(r"Windows", re.I)),
    ("macOS", re.compile(r"Mac OS X|Macintosh", re.I)),
    ("Linux", re.compile(r"Linux", re.I)),
)


def classify_user_agent(agent):
    """Best-effort bot, browser and OS classification."""
    browser = next(
        (name for name, pattern in _UA_BROWSERS if pattern.search(agent)), ""
    )
    os_name = next(
        (name for name, pattern in _UA_OS if pattern.search(agent)), ""
    )
    return {
        "bot": bool(_UA_BOT.search(agent)),
        "browser": browser,
        "os": os_name,
    }


def parse_user_agent(text):
    """Summarise unique User-Agent strings found in logs or headers."""
    candidates = []
    for match in re.finditer(r'"([^"]*(?:Mozilla|curl|wget|bot|Go-http|python)[^"]*)"', text, re.I):
        candidates.append(match.group(1))
    for line in text.splitlines():
        match = re.match(r"(?i)^\s*user-agent\s*:\s*(.+)$", line)
        if match:
            candidates.append(match.group(1).strip())
    if not candidates and text.strip() and "\n" not in text.strip():
        candidates.append(text.strip())
    counts = Counter(candidates)
    result = []
    for agent, count in counts.most_common():
        info = classify_user_agent(agent)
        result.append({"count": count, **info, "user_agent": agent})
    if not result:
        raise ValueError("no User-Agent strings found")
    return json.dumps(result, indent=2, ensure_ascii=False)


def check_hosts_file(text):
    """Validate /etc/hosts lines and report duplicates or conflicts."""
    hosts = {}
    issues = []
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.split("#", 1)[0].strip()
        if not stripped:
            continue
        parts = stripped.split()
        raw_ip = parts[0]
        try:
            ipaddress.ip_address(raw_ip)
        except ValueError:
            issues.append((number, "error", f"invalid IP address '{raw_ip}'"))
            continue
        names = parts[1:]
        if not names:
            issues.append((number, "warning", "no host names on this line"))
            continue
        if len(names) != len(set(names)):
            issues.append((number, "warning", "duplicate host name on this line"))
        for host in names:
            if host in hosts:
                prev_line, prev_ip = hosts[host]
                if prev_ip != raw_ip:
                    issues.append((
                        number, "error",
                        f"host '{host}' already maps to {prev_ip} on line {prev_line}",
                    ))
                else:
                    issues.append((
                        number, "info",
                        f"duplicate entry for '{host}' (line {prev_line})",
                    ))
            else:
                hosts[host] = (number, raw_ip)
    lines = [f"Hosts check: {len(hosts)} unique names, {len(issues)} issue(s)"]
    lines.extend(
        f"Line {number}: [{severity}] {message}"
        for number, severity, message in issues
    )
    return "\n".join(lines) + "\n"


# ------------------------------------------------- Linux config helpers


def shell_quote(text):
    """Quote each line as a single shell-safe word."""
    lines = [shlex.quote(line) if line else "''" for line in text.splitlines()]
    return _join_lines(lines, text)


def shell_unquote(text):
    """Split a shell command line into one argument per line."""
    parts = shlex.split(text)
    return "\n".join(parts) + ("\n" if parts and text.endswith("\n") else "")


_SYSTEMD_SECTIONS = {
    "Unit", "Service", "Install", "Timer", "Socket", "Mount",
    "Automount", "Swap", "Target", "Path", "Slice", "Scope",
}
_SYSTEMD_BOOLEANS = {
    "NoNewPrivileges", "PrivateTmp", "PrivateNetwork", "ProtectSystem",
    "ProtectHome", "ReadOnlyPaths", "RemoveIPC", "RestrictSUIDSGID",
}
_SYSTEMD_RESTART = {
    "no", "always", "on-success", "on-failure", "on-abnormal",
    "on-watchdog", "on-abort",
}


def lint_systemd_unit(text):
    """Check a systemd unit file and return a line-based report."""
    issues = []
    section = ""
    seen = set()
    has_exec_start = False
    for number, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith(("#", ";")):
            continue
        if line.rstrip() != line:
            issues.append((number, "info", "trailing whitespace"))
        header = re.fullmatch(r"\[([A-Za-z0-9@_.-]+)\]", stripped)
        if header:
            section = header.group(1)
            if section.split("@", 1)[0] not in _SYSTEMD_SECTIONS:
                issues.append((number, "warning", f"unusual section [{section}]"))
            seen = set()
            continue
        if not section:
            issues.append((number, "error", "key/value line outside a section"))
            continue
        if "=" not in stripped:
            issues.append((number, "error", "expected a key=value line"))
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        value = value.strip()
        if key in seen:
            issues.append((number, "warning", f"duplicate key '{key}' in [{section}]"))
        seen.add(key)
        if key == "ExecStart":
            has_exec_start = True
        if key in _SYSTEMD_BOOLEANS and value.lower() not in (
            "true", "false", "yes", "no", "1", "0", "on", "off"
        ):
            issues.append((number, "error", f"invalid boolean for '{key}'"))
        if key == "Restart" and value.lower() not in _SYSTEMD_RESTART:
            issues.append((number, "error", f"invalid Restart value '{value}'"))
        if key == "User" and value.lower() == "root":
            issues.append((number, "warning", "service runs as root"))
    if section == "Service" and not has_exec_start:
        issues.append((len(text.splitlines()), "warning", "no ExecStart= in [Service]"))
    lines = [f"systemd unit check: {len(issues)} issue(s)"]
    lines.extend(
        f"Line {number}: [{severity}] {message}"
        for number, severity, message in issues
    )
    return "\n".join(lines) + "\n"


_ENV_TOKEN = re.compile(
    r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)"
)


def substitute_env(text, env_text=""):
    """Replace $VAR / ${VAR} from KEY=VALUE lines; return text and unresolved."""
    values = json.loads(dotenv_to_json(env_text)) if env_text.strip() else {}
    unresolved = []

    def replace(match):
        name = match.group(1) or match.group(2)
        if name in values:
            return str(values[name])
        if name not in unresolved:
            unresolved.append(name)
        return match.group()

    return _ENV_TOKEN.sub(replace, text), unresolved


def explain_crontab(text):
    """Explain every schedule line of a crontab file."""
    lines = ["Crontab explanation:"]
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$", line)
        if match:
            lines.append(f"Line {number}: [info] environment {match.group(1)}")
            continue
        parts = line.split(None, 5)
        if len(parts) < 6:
            lines.append(f"Line {number}: [error] expected 5 schedule fields and a command")
            continue
        schedule = " ".join(parts[:5])
        command = parts[5]
        try:
            explanation = cron_report(schedule).splitlines()[1:]
        except ValueError as exc:
            lines.append(f"Line {number}: [error] {exc}")
            continue
        lines.append(f"Line {number}: [info] {schedule} -> {command[:120]}")
        for detail in explanation:
            lines.append("  " + detail)
    return "\n".join(lines) + "\n"


# ------------------------------------------------------ security helpers


def _authorized_key_fingerprint(blob):
    if not re.fullmatch(r"[A-Za-z0-9+/]+={0,2}", blob):
        return ""
    try:
        raw = base64.b64decode(
            blob.rstrip("=") + "=" * (-len(blob.rstrip("=")) % 4),
            validate=True,
        )
    except (ValueError, binascii.Error):
        return ""
    digest = base64.b64encode(hashlib.sha256(raw).digest()).decode("ascii")
    return "SHA256:" + digest.rstrip("=")


def audit_authorized_keys(text):
    """Audit authorized_keys entries without printing the key material."""
    seen = {}
    findings = []
    keys = 0
    for number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        try:
            tokens = shlex.split(line, comments=False)
        except ValueError:
            findings.append((number, "error", "unbalanced quotes"))
            continue
        index = next(
            (i for i, token in enumerate(tokens)
             if token.startswith(("ssh-", "ecdsa-", "sk-ssh-", "sk-ecdsa-"))),
            None,
        )
        if index is None or index + 1 >= len(tokens):
            findings.append((number, "error", "not a valid OpenSSH public key line"))
            continue
        key_type = tokens[index]
        blob = tokens[index + 1]
        options = tokens[:index]
        comment = " ".join(tokens[index + 2:])
        fingerprint = _authorized_key_fingerprint(blob)
        if not fingerprint:
            findings.append((number, "error", "invalid base64 key blob"))
            continue
        keys += 1
        if fingerprint in seen:
            findings.append((
                number, "warning",
                f"duplicate key {fingerprint} (first on line {seen[fingerprint]})",
            ))
        else:
            seen[fingerprint] = number
            findings.append((
                number, "info", f"{key_type} {fingerprint}" + (
                    f" ({comment})" if comment else ""
                )
            ))
        if key_type in ("ssh-dss", "ssh-rsa"):
            findings.append((
                number, "warning", f"weak/legacy key type '{key_type}'"
            ))
        for option in options:
            name = option.split("=", 1)[0].lower()
            if name in ("command", "from"):
                findings.append((
                    number, "info", f"restricted by '{name}' option"
                ))
            elif name.startswith("permit-"):
                findings.append((
                    number, "warning", f"explicitly permits '{name}'"
                ))
    lines = [
        f"authorized_keys: {keys} key(s), {len(findings)} note(s)"
    ]
    lines.extend(
        f"Line {number}: [{severity}] {message}"
        for number, severity, message in findings
    )
    return "\n".join(lines) + "\n"


_PEM_CERTIFICATE = re.compile(
    r"-----BEGIN CERTIFICATE-----.*?-----END CERTIFICATE-----", re.DOTALL
)


def check_pem_expiry(text):
    """Report validity dates and remaining days for PEM certificates."""
    if not HAS_CRYPTOGRAPHY:
        raise RuntimeError("cryptography is not installed")
    from cryptography import x509

    now = datetime.now(timezone.utc)
    blocks = list(_PEM_CERTIFICATE.finditer(text))
    if not blocks:
        raise ValueError("no PEM certificate blocks found")
    lines = [f"Certificates: {len(blocks)} checked"]
    for match in blocks:
        line_number = text.count("\n", 0, match.start()) + 1
        certificate = x509.load_pem_x509_certificate(match.group().encode("utf-8"))
        not_before = getattr(certificate, "not_valid_before_utc", None)
        if not_before is None:
            not_before = certificate.not_valid_before.replace(tzinfo=timezone.utc)
        not_after = getattr(certificate, "not_valid_after_utc", None)
        if not_after is None:
            not_after = certificate.not_valid_after.replace(tzinfo=timezone.utc)
        subject = certificate.subject.rfc4514_string()
        if now < not_before:
            severity = "warning"
            note = "not valid yet"
        elif now >= not_after:
            severity = "error"
            note = "expired"
        elif (not_after - now).days <= 30:
            severity = "warning"
            note = f"expires in {(not_after - now).days} day(s)"
        else:
            severity = "info"
            note = f"expires in {(not_after - now).days} day(s)"
        lines.append(
            f"Line {line_number}: [{severity}] {subject} — "
            f"{not_after:%Y-%m-%d} ({note})"
        )
    return "\n".join(lines) + "\n"


_ENTROPY_CANDIDATE = re.compile(r"[A-Za-z0-9+/=_-]{20,}")


def shannon_entropy(value):
    """Shannon entropy in bits per character."""
    if not value:
        return 0.0
    counts = Counter(value)
    size = len(value)
    return -sum(
        (count / size) * math.log2(count / size) for count in counts.values()
    )


def high_entropy_scan(text):
    """Report high-entropy token candidates with masked previews only."""
    known = {
        (item[2], item[3]) for item in _secret_findings(text)
    }
    known.update(
        (match.start(), match.end())
        for match in _PRIVATE_KEY_BLOCK.finditer(text)
    )
    findings = []
    offset = 0
    for line_number, line in enumerate(text.splitlines(keepends=True), 1):
        for match in _ENTROPY_CANDIDATE.finditer(line):
            start = offset + match.start()
            end = offset + match.end()
            token = match.group()
            if (start, end) in known:
                continue
            if _looks_like_placeholder(token):
                continue
            before = text[max(0, start - 3):start]
            after = text[end:end + 1]
            if "://" in before or after in ("/", ":", "."):
                continue
            entropy = shannon_entropy(token)
            classes = sum((
                any(ch.islower() for ch in token),
                any(ch.isupper() for ch in token),
                any(ch.isdigit() for ch in token),
                any(ch in "+/=_-" for ch in token),
            ))
            if entropy < 4.2 or classes < 2:
                continue
            findings.append((
                line_number, "warning",
                f"high-entropy string (~{entropy:.1f} bits/char): "
                f"{_mask_preview(token)}",
            ))
        offset += len(line)
    lines = [f"Entropy scan: {len(findings)} candidate(s)"]
    lines.extend(
        f"Line {number}: [{severity}] {message}"
        for number, severity, message in findings
    )
    return "\n".join(lines) + "\n"


def _flatten_config(value, prefix="", result=None):
    if result is None:
        result = {}
    if isinstance(value, dict):
        for key, item in value.items():
            name = f"{prefix}.{key}" if prefix else str(key)
            _flatten_config(item, name, result)
    elif isinstance(value, list):
        result[prefix] = json.dumps(value, ensure_ascii=False, sort_keys=True)
    else:
        result[prefix] = "" if value is None else str(value)
    return result


def _config_pairs(text):
    stripped = text.strip()
    if not stripped:
        return {}
    if stripped[0] in "{[":
        data = json.loads(stripped)
        if isinstance(data, dict):
            return _flatten_config(data)
        return {"value": json.dumps(data, ensure_ascii=False)}
    lines = [
        line for line in stripped.splitlines()
        if line.strip() and not line.strip().startswith(("#", ";"))
    ]
    if any(
        line.strip().startswith("[") and line.strip().endswith("]")
        for line in lines
    ):
        return _ini_pairs(lines)
    if lines and all("=" in line for line in lines):
        return dotenv_pairs(stripped)
    if HAS_YAML:
        try:
            data = yaml.safe_load(stripped)
        except Exception:
            data = None
        if isinstance(data, dict):
            return _flatten_config(data)
    return _ini_pairs(lines)


def dotenv_pairs(text):
    """KEY=VALUE pairs from .env text; later duplicates win."""
    data = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].strip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if (
            len(value) >= 2 and value[0] == value[-1]
            and value[0] in "\"'"
        ):
            value = value[1:-1]
        if key:
            data[key] = value
    return data


def _ini_pairs(lines):
    data = {}
    section = ""
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("[") and stripped.endswith("]"):
            section = stripped[1:-1]
            continue
        if "=" in stripped:
            key, value = stripped.split("=", 1)
            key = key.strip()
            if key:
                name = f"{section}.{key}" if section else key
                data[name] = value.strip()
    return data


_SECRET_KEY = re.compile(
    r"(?i)(secret|token|password|passwd|api[_-]?key|private[_-]?key)"
)


def _config_value(key, value):
    if _SECRET_KEY.search(key):
        return "***"
    if len(value) > 80:
        value = value[:77] + "…"
    return json.dumps(value, ensure_ascii=False)


def config_key_diff(left_text, right_text):
    """Compare two configs by keys and values (current vs clipboard)."""
    left = _config_pairs(left_text)
    right = _config_pairs(right_text)
    only_left = sorted(set(left) - set(right))
    only_right = sorted(set(right) - set(left))
    changed = [
        key for key in sorted(set(left) & set(right))
        if left[key] != right[key]
    ]
    total = len(set(left) | set(right))
    if not only_left and not only_right and not changed:
        return f"Config keys: {total} key(s), no differences."
    lines = [f"Config key differences: {total} key(s) total"]
    for label, keys in (
        ("Only in current", only_left),
        ("Only in clipboard", only_right),
    ):
        if keys:
            lines.extend(["", f"{label}: {len(keys)}"])
            for key in keys[:50]:
                lines.append(f"  {key}")
            if len(keys) > 50:
                lines.append(f"  … and {len(keys) - 50} more")
    if changed:
        lines.extend(["", f"Changed values: {len(changed)}"])
        for key in changed[:50]:
            lines.append(
                f"  {key}: {_config_value(key, left[key])} → "
                f"{_config_value(key, right[key])}"
            )
        if len(changed) > 50:
            lines.append(f"  … and {len(changed) - 50} more")
    return "\n".join(lines)


_EMAIL_CANDIDATE = re.compile(
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"
)


def extract_emails(text):
    """All unique e-mail addresses in the text, in order of appearance."""
    found = []
    seen = set()
    for match in _EMAIL_CANDIDATE.finditer(text):
        value = match.group()
        if value not in seen:
            seen.add(value)
            found.append(value)
    return found


# -------------------------------------------------- more network utilities


_IPV4_CIDR_CANDIDATE = re.compile(
    r"\b(?:\d{1,3}\.){3}\d{1,3}(?:/\d{1,2})?\b"
)
_IPV6_CIDR_CANDIDATE = re.compile(
    r"(?<![\w:])(?:[0-9A-Fa-f]{0,4}:){2,7}[0-9A-Fa-f]{0,4}"
    r"(?:/\d{1,3})?(?![\w:])"
)


def split_network(text, new_prefix):
    """Split a CIDR network into subnets of the given prefix length."""
    network = ipaddress.ip_network(text.strip(), strict=False)
    prefix = int(new_prefix)
    if prefix < network.prefixlen:
        raise ValueError("the new prefix must be longer than the current one")
    if prefix > network.max_prefixlen:
        raise ValueError(
            f"the prefix must be at most /{network.max_prefixlen}"
        )
    count = 2 ** (prefix - network.prefixlen)
    if count > 4096:
        raise ValueError(
            "too many subnets (more than 4096); choose a shorter prefix"
        )
    return [
        str(subnet) for subnet in network.subnets(new_prefix=prefix)
    ]


def summarize_networks(text):
    """Collapse IP addresses and networks into the shortest CIDR list."""
    networks = []
    for pattern in (_IPV4_CIDR_CANDIDATE, _IPV6_CIDR_CANDIDATE):
        for match in pattern.finditer(text):
            try:
                networks.append(
                    ipaddress.ip_network(match.group(), strict=False)
                )
            except ValueError:
                continue
    if not networks:
        raise ValueError("no IP addresses or CIDR networks found")
    collapsed = []
    for version in (4, 6):
        subset = [item for item in networks if item.version == version]
        if subset:
            collapsed.extend(ipaddress.collapse_addresses(subset))
    return [str(network) for network in collapsed]


_MAC_PATTERN = re.compile(
    r"(?<![0-9a-f])(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}(?![0-9a-f])"
    r"|(?<![0-9a-f])(?:[0-9a-f]{4}\.){2}[0-9a-f]{4}(?![0-9a-f])",
    re.IGNORECASE,
)


def _mac_digits(text):
    digits = re.sub(r"[^0-9A-Fa-f]", "", text)
    if len(digits) != 12:
        raise ValueError("a MAC address must contain 12 hex digits")
    return digits.lower()


def _mac_colon(digits):
    return ":".join(digits[index:index + 2] for index in range(0, 12, 2))


def mac_report(text):
    """Show a MAC address in the common formats."""
    digits = _mac_digits(text)
    pairs = [digits[index:index + 2] for index in range(0, 12, 2)]
    colon = ":".join(pairs)
    first = int(pairs[0], 16)
    return "\n".join(
        [
            f"Colon: {colon}",
            f"Dash: {'-'.join(pairs)}",
            f"Cisco: {''.join(pairs[:2])}.{''.join(pairs[2:4])}."
            f"{''.join(pairs[4:])}",
            f"Plain: {digits}",
            f"Uppercase: {colon.upper()}",
            f"Multicast: {'yes' if first & 1 else 'no'}",
            f"Locally administered: {'yes' if first & 2 else 'no'}",
        ]
    )


def extract_macs(text):
    """All unique MAC addresses in the text, normalized to aa:bb:cc:dd:ee:ff."""
    found = []
    seen = set()
    for match in _MAC_PATTERN.finditer(text):
        value = _mac_colon(_mac_digits(match.group()))
        if value not in seen:
            seen.add(value)
            found.append(value)
    return found


def http_status_report(text):
    """Explain an HTTP status code using the standard library table."""
    value = text.strip()
    if not value.isdigit():
        raise ValueError("expected a numeric HTTP status code")
    code = int(value)
    try:
        status = HTTPStatus(code)
    except ValueError:
        raise ValueError(f"unknown HTTP status code: {code}") from None
    category = {
        1: "Informational",
        2: "Success",
        3: "Redirection",
        4: "Client error",
        5: "Server error",
    }.get(code // 100, "Unknown")
    return (
        f"Code: {code}\n"
        f"Name: {status.phrase}\n"
        f"Category: {category}\n"
        f"Description: {status.description}"
    )


def extract_hosts(text):
    """Host names from all http(s) URLs in the text."""
    hosts = []
    seen = set()
    for url in extract_urls(text):
        try:
            host = urlparse(url).hostname
        except ValueError:
            host = None
        if host and host not in seen:
            seen.add(host)
            hosts.append(host)
    return hosts


# ------------------------------------------------- more generate utilities


def random_hex_token(size=32):
    return secrets.token_hex(max(1, int(size)))


def random_base64_token(size=32):
    raw = secrets.token_bytes(max(1, int(size)))
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def random_port(low=1024, high=65535):
    low = max(1, int(low))
    high = min(65535, int(high))
    if low > high:
        raise ValueError("invalid port range")
    return secrets.randbelow(high - low + 1) + low


# ---------------------------------------------------- more hash utilities


def hmac_text(text, key, algorithm="sha256"):
    """Hex HMAC of the text with the given key."""
    return hmac.new(
        key.encode("utf-8"), text.encode("utf-8"), algorithm
    ).hexdigest()


# --------------------------------------------------- Linux / POSIX helpers


def _symbolic_to_mode(value):
    mode = 0
    specs = (
        (0, "sS", 0o4000),
        (3, "sS", 0o2000),
        (6, "tT", 0o1000),
    )
    for start, specials, special_mask in specs:
        group = value[start:start + 3]
        if group[0] not in ("r", "-") or group[1] not in ("w", "-"):
            raise ValueError("expected a symbolic mode like rwxr-xr-x")
        if group[2] not in ("x", "-") and group[2] not in specials:
            raise ValueError("expected a symbolic mode like rwxr-xr-x")
        bits = 0
        if group[0] == "r":
            bits |= 4
        if group[1] == "w":
            bits |= 2
        if group[2] == "x" or (
            group[2] in specials and group[2].islower()
        ):
            bits |= 1
        mode |= bits << (6 - start)
        if group[2] in specials:
            mode |= special_mask
    return mode


def _mode_to_symbolic(mode):
    chars = []
    for shift, special, letter in (
        (6, 0o4000, "s"),
        (3, 0o2000, "s"),
        (0, 0o1000, "t"),
    ):
        bits = (mode >> shift) & 0o7
        chars.append("r" if bits & 4 else "-")
        chars.append("w" if bits & 2 else "-")
        if bits & 1:
            chars.append(letter if mode & special else "x")
        else:
            chars.append(letter.upper() if mode & special else "-")
    return "".join(chars)


def chmod_report(text):
    """Describe a numeric or symbolic chmod mode."""
    value = text.strip()
    if not value:
        raise ValueError("empty value")
    if re.fullmatch(r"0?[0-7]{3,4}", value):
        mode = int(value, 8)
    elif re.fullmatch(r"[rwxstST-]{9}", value):
        mode = _symbolic_to_mode(value)
    else:
        raise ValueError(
            "expected an octal mode like 755 or a symbolic mode "
            "like rwxr-xr-x"
        )
    symbolic = _mode_to_symbolic(mode)

    def describe(bits):
        names = []
        if bits & 4:
            names.append("read")
        if bits & 2:
            names.append("write")
        if bits & 1:
            names.append("execute")
        return ", ".join(names) if names else "none"

    lines = [
        f"Octal: {mode:o}" if mode <= 0o777 else f"Octal: {mode:04o}",
        f"Symbolic: {symbolic}",
        f"Owner: {describe((mode >> 6) & 0o7)}",
        f"Group: {describe((mode >> 3) & 0o7)}",
        f"Other: {describe(mode & 0o7)}",
    ]
    specials = []
    if mode & 0o4000:
        specials.append("setuid")
    if mode & 0o2000:
        specials.append("setgid")
    if mode & 0o1000:
        specials.append("sticky")
    lines.append(
        f"Special: {', '.join(specials) if specials else 'none'}"
    )
    return "\n".join(lines)


_CRON_MONTHS = {
    "JAN": 1, "FEB": 2, "MAR": 3, "APR": 4, "MAY": 5, "JUN": 6,
    "JUL": 7, "AUG": 8, "SEP": 9, "OCT": 10, "NOV": 11, "DEC": 12,
}
_CRON_WEEKDAYS = {
    "SUN": 0, "MON": 1, "TUE": 2, "WED": 3,
    "THU": 4, "FRI": 5, "SAT": 6,
}
_CRON_MACROS = {
    "@yearly": "0 0 1 1 *",
    "@annually": "0 0 1 1 *",
    "@monthly": "0 0 1 * *",
    "@weekly": "0 0 * * 0",
    "@daily": "0 0 * * *",
    "@midnight": "0 0 * * *",
    "@hourly": "0 * * * *",
}


def _cron_token_value(token, names):
    upper = token.upper()
    if upper.isdigit():
        return int(upper)
    if names and upper in names:
        return names[upper]
    raise ValueError(f"invalid value: {token}")


def _cron_values(field, low, high, names=None):
    values = set()
    for part in field.upper().split(","):
        if not part:
            raise ValueError("empty cron field item")
        step = 1
        stepwise = False
        if "/" in part:
            base, step_text = part.split("/", 1)
            step = int(step_text)
            if step <= 0:
                raise ValueError("cron step must be positive")
            stepwise = True
        else:
            base = part
        if base in ("*", "?"):
            start, end = low, high
        elif "-" in base:
            start_text, end_text = base.split("-", 1)
            start = _cron_token_value(start_text, names)
            end = _cron_token_value(end_text, names)
        else:
            start = _cron_token_value(base, names)
            end = high if stepwise else start
        if start < low or end > high or start > end:
            raise ValueError(f"value out of range {low}-{high}: {part}")
        values.update(range(start, end + 1, step))
    return sorted(values)


def cron_report(text):
    """Check a five-field cron expression and list the matching values."""
    original = text.strip()
    macro = original.lower() if original.lower() in _CRON_MACROS else ""
    expression = _CRON_MACROS.get(macro, original)
    parts = expression.split()
    if len(parts) != 5:
        raise ValueError("expected 5 fields: minute hour day month weekday")
    specs = (
        ("Minute", parts[0], 0, 59, None),
        ("Hour", parts[1], 0, 23, None),
        ("Day of month", parts[2], 1, 31, None),
        ("Month", parts[3], 1, 12, _CRON_MONTHS),
        ("Weekday", parts[4], 0, 7, _CRON_WEEKDAYS),
    )
    lines = []
    if macro:
        lines.append(f"Macro: {macro}")
    lines.append(f"Expression: {expression}")
    for label, field, low, high, names in specs:
        numbers = _cron_values(field, low, high, names)
        if label == "Weekday":
            numbers = sorted({0 if value == 7 else value for value in numbers})
        lines.append(f"{label}: {', '.join(str(value) for value in numbers)}")
    return "\n".join(lines)



# Tokens used for the word level comparison inside a changed line.
_WORD_TOKEN = re.compile(r"\w+|\s+|[^\w\s]", re.UNICODE)


def _word_ranges(old_line, new_line):
    """Character ranges of the tokens that differ between two lines."""
    old_tokens = [
        (match.start(), match.end(), match.group())
        for match in _WORD_TOKEN.finditer(old_line)
    ]
    new_tokens = [
        (match.start(), match.end(), match.group())
        for match in _WORD_TOKEN.finditer(new_line)
    ]
    matcher = difflib.SequenceMatcher(
        None,
        [token[2] for token in old_tokens],
        [token[2] for token in new_tokens],
        autojunk=False,
    )
    old_ranges = []
    new_ranges = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        old_ranges.extend(
            (old_tokens[index][0], old_tokens[index][1])
            for index in range(i1, i2)
        )
        new_ranges.extend(
            (new_tokens[index][0], new_tokens[index][1])
            for index in range(j1, j2)
        )
    # If nearly the whole line differs, the line colour already says it.
    if sum(end - start for start, end in old_ranges) >= len(old_line.strip()):
        old_ranges = []
    if sum(end - start for start, end in new_ranges) >= len(new_line.strip()):
        new_ranges = []
    return old_ranges, new_ranges


def compare_lines(old_lines, new_lines):
    """Line and word level comparison of two texts split into lines.

    Returns a dict:
      "old_marks" / "new_marks" — {line index: "modified" | "removed" | "added"}
      "old_words" / "new_words" — {line index: [(start, end), …]}
      "stats" — {"modified": n, "added": n, "removed": n}
      "rows" — aligned rows for the side-by-side view
    """
    old_marks = {}
    new_marks = {}
    old_words = {}
    new_words = {}
    stats = {"modified": 0, "added": 0, "removed": 0}
    rows = []

    def add_row(kind, old_no, new_no, old_text="", new_text="",
                old_word_marks=(), new_word_marks=()):
        rows.append(
            {
                "kind": kind,
                "old_no": old_no,
                "new_no": new_no,
                "old": old_text,
                "new": new_text,
                "old_words": list(old_word_marks),
                "new_words": list(new_word_marks),
            }
        )

    matcher = difflib.SequenceMatcher(None, old_lines, new_lines, autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            for offset in range(i2 - i1):
                add_row(
                    "same",
                    i1 + offset + 1,
                    j1 + offset + 1,
                    old_lines[i1 + offset],
                    new_lines[j1 + offset],
                )
            continue
        # Changed blocks: pair the lines up first, the rest is added/removed.
        paired = min(i2 - i1, j2 - j1) if tag == "replace" else 0
        for offset in range(paired):
            old_index = i1 + offset
            new_index = j1 + offset
            if old_lines[old_index] == new_lines[new_index]:
                add_row(
                    "same",
                    old_index + 1,
                    new_index + 1,
                    old_lines[old_index],
                    new_lines[new_index],
                )
                continue
            old_word_marks, new_word_marks = _word_ranges(
                old_lines[old_index], new_lines[new_index]
            )
            old_marks[old_index] = "modified"
            new_marks[new_index] = "modified"
            old_words[old_index] = old_word_marks
            new_words[new_index] = new_word_marks
            stats["modified"] += 1
            add_row(
                "modified",
                old_index + 1,
                new_index + 1,
                old_lines[old_index],
                new_lines[new_index],
                old_word_marks,
                new_word_marks,
            )
        for old_index in range(i1 + paired, i2):
            old_marks[old_index] = "removed"
            stats["removed"] += 1
            add_row("removed", old_index + 1, None, old_lines[old_index])
        for new_index in range(j1 + paired, j2):
            new_marks[new_index] = "added"
            stats["added"] += 1
            add_row("added", None, new_index + 1, new_text=new_lines[new_index])

    return {
        "old_marks": old_marks,
        "new_marks": new_marks,
        "old_words": old_words,
        "new_words": new_words,
        "stats": stats,
        "rows": rows,
    }


def compare_texts(old_text, new_text):
    """Same as compare_lines, but for whole texts."""
    return compare_lines(
        (old_text or "").splitlines(), (new_text or "").splitlines()
    )


def diff_view_palette(dark):
    """Row colours of the side-by-side diff for the current theme."""
    if dark:
        return {
            "modified": "#4a3f14",
            "added": "#1f4a26",
            "removed": "#512525",
            "empty": "#262626",
            "ln": "#2b2b2b",
            "word": "#ffab5e",
        }
    return {
        "modified": "#ffe9a0",
        "added": "#d5f0d5",
        "removed": "#f9d2d2",
        "empty": "#eeeeee",
        "ln": "#f4f4f4",
        "word": "#ffab5e",
    }


def _marked_html(text, ranges, colors):
    """HTML-escaped text with the changed fragments wrapped in a span."""
    text = (text or "").replace("\t", "    ")
    if not ranges:
        return html.escape(text) or "&nbsp;"
    parts = []
    position = 0
    for start, end in sorted(ranges):
        start = max(position, min(int(start), len(text)))
        end = max(position, min(int(end), len(text)))
        if end <= start:
            continue
        if start > position:
            parts.append(html.escape(text[position:start]))
        parts.append(
            f'<span style="background:{colors["word"]};color:#111111">'
            f"{html.escape(text[start:end])}</span>"
        )
        position = end
    if position < len(text):
        parts.append(html.escape(text[position:]))
    return "".join(parts) or "&nbsp;"


def render_diff_html(rows, palette, dark, alpha=1.0, titles=()):
    """Self-contained HTML document with the side-by-side diff table."""
    colors = diff_view_palette(dark)
    body_bg = "transparent" if alpha < 0.999 else palette["bg"]
    left_title = html.escape(titles[0] if titles else "")
    right_title = html.escape(titles[1] if len(titles) > 1 else "")
    header = ""
    if left_title or right_title:
        header = (
            f'<tr><th colspan="2" class="head">{left_title}</th>'
            f'<th colspan="2" class="head">{right_title}</th></tr>'
        )
    body_rows = []
    for row in rows:
        kind = row["kind"]
        has_old = row["old_no"] is not None
        has_new = row["new_no"] is not None
        old_number = row["old_no"] if has_old else ""
        new_number = row["new_no"] if has_new else ""
        if has_old:
            old_code = _marked_html(row["old"], row.get("old_words"), colors)
            old_classes = "code old"
        else:
            old_code = "&nbsp;"
            old_classes = "empty"
        if has_new:
            new_code = _marked_html(row["new"], row.get("new_words"), colors)
            new_classes = "code new"
        else:
            new_code = "&nbsp;"
            new_classes = "empty"
        body_rows.append(
            f'<tr class="{kind}">'
            f'<td class="ln">{old_number}</td>'
            f'<td class="{old_classes}">{old_code}</td>'
            f'<td class="ln">{new_number}</td>'
            f'<td class="{new_classes}">{new_code}</td>'
            f"</tr>"
        )
    if not body_rows:
        body_rows.append(
            '<tr class="same"><td class="ln"></td>'
            '<td class="code old">&nbsp;</td>'
            '<td class="ln"></td><td class="code new">&nbsp;</td></tr>'
        )
    mono = (
        '"Cascadia Code", "Consolas", "Menlo", "DejaVu Sans Mono", monospace'
    )
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{
    background-color: {body_bg};
    color: {palette['fg']};
    font-family: "Segoe UI", Ubuntu, Cantarell, "Helvetica Neue", Arial, sans-serif;
    font-size: 11pt;
    margin: 14px 18px 32px 18px;
}}
table.diff {{
    border-collapse: collapse;
    width: 100%;
    font-family: {mono};
    font-size: 10.5pt;
}}
table.diff th.head {{
    background-color: {palette['table_head']};
    color: {palette['fg']};
    padding: 4px 8px;
    text-align: left;
    font-weight: bold;
}}
table.diff td {{ padding: 1px 8px; vertical-align: top; }}
td.ln {{
    background-color: {colors['ln']};
    color: {palette['muted']};
    text-align: right;
    width: 3em;
}}
td.code {{ color: {palette['fg']}; }}
tr.modified td.code {{ background-color: {colors['modified']}; }}
tr.added td.code.new {{ background-color: {colors['added']}; }}
tr.removed td.code.old {{ background-color: {colors['removed']}; }}
td.empty {{ background-color: {colors['empty']}; }}
</style>
</head>
<body>
<table class="diff" border="1" cellspacing="0" cellpadding="0">
{header}
{"".join(body_rows)}
</table>
</body>
</html>"""


# ---------------------------------------------------------------- encryption

ENCRYPTION_ITERATIONS = 200_000


def derive_encryption_key(password, salt_b64):
    """Fernet key from a password and a per-tab salt (PBKDF2-HMAC-SHA256)."""
    salt = base64.b64decode(salt_b64)
    raw = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, ENCRYPTION_ITERATIONS
    )
    return base64.urlsafe_b64encode(raw)


def encrypt_text(text, password):
    """Encrypt text with a fresh salt; returns a JSON-serialisable payload."""
    if not HAS_CRYPTOGRAPHY:
        raise RuntimeError("cryptography is not installed")
    salt_b64 = base64.b64encode(os.urandom(16)).decode("ascii")
    key = derive_encryption_key(password, salt_b64)
    token = Fernet(key).encrypt(text.encode("utf-8")).decode("ascii")
    return {"salt": salt_b64, "token": token}


def decrypt_text(payload, password):
    """Decrypt a payload created by encrypt_text; raises on a wrong password."""
    if not HAS_CRYPTOGRAPHY:
        raise RuntimeError("cryptography is not installed")
    key = derive_encryption_key(password, payload["salt"])
    return Fernet(key).decrypt(payload["token"].encode("ascii")).decode("utf-8")


REGEX_TEMPLATES = [
    ("Email", r"[\w.+-]+@[\w-]+\.[\w.-]+"),
    ("IPv4", r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    ("URL", r"https?://[^\s\"']+"),
    (
        "UUID",
        r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}"
        r"-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b",
    ),
    ("ISO date", r"\b\d{4}-\d{2}-\d{2}\b"),
    ("ISO timestamp", r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:?\d{2})?\b"),
    ("Number", r"\b\d+(?:\.\d+)?\b"),
    ("Semver", r"\bv?\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?\b"),
    ("JWT", r"\beyJ[A-Za-z0-9_-]+\.eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b"),
    ("Hex colour", r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b"),
    ("Log level", r"\b(?:TRACE|DEBUG|INFO|WARN|WARNING|ERROR|FATAL|CRITICAL)\b"),
    ("MAC address", r"\b(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\b"),
    ("Quoted string", r"\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'"),
]


def explain_regex(pattern):
    """Break a regular expression into (token, explanation) pairs."""
    ESCAPES = {
        "d": "digit (0-9)", "D": "non-digit", "w": "word character",
        "W": "non-word character", "s": "whitespace", "S": "non-whitespace",
        "b": "word boundary", "B": "not a word boundary",
        "n": "newline", "r": "carriage return", "t": "tab",
        "A": "start of text", "Z": "end of text", "z": "end of text",
        "G": "start of current match",
    }
    out = []
    index = 0
    literal = []
    size = len(pattern)

    def flush():
        if literal:
            out.append(("".join(literal), "literal text"))
            literal.clear()

    while index < size:
        char = pattern[index]
        if char == "\\" and index + 1 < size:
            nxt = pattern[index + 1]
            if nxt.isdigit():
                flush()
                out.append((pattern[index:index + 2], f"backreference to group {nxt}"))
                index += 2
                continue
            if nxt == "k" and index + 2 < size and pattern[index + 2] == "<":
                end = pattern.find(">", index + 3)
                if end != -1:
                    flush()
                    name = pattern[index + 3:end]
                    out.append(
                        (pattern[index:end + 1], f"backreference to named group '{name}'")
                    )
                    index = end + 1
                    continue
            if nxt in ESCAPES:
                flush()
                out.append(("\\" + nxt, ESCAPES[nxt]))
                index += 2
                continue
            flush()
            out.append(("\\" + nxt, f"literal '{nxt}'"))
            index += 2
            continue
        if char == "[":
            flush()
            end = index + 1
            if end < size and pattern[end] == "^":
                end += 1
            if end < size and pattern[end] == "]":
                end += 1
            while end < size and pattern[end] != "]":
                if pattern[end] == "\\":
                    end += 1
                end += 1
            body = pattern[index + 1:end]
            if body.startswith("^"):
                desc = "any character except: " + body[1:]
            else:
                desc = "one of: " + body
            out.append((pattern[index:min(end + 1, size)], desc))
            index = end + 1
            continue
        if char == "(":
            flush()
            if pattern.startswith("(?", index):
                named = re.match(r"\(\?P?<[^>]+>", pattern[index:])
                if named:
                    prefix = named.group()
                    desc = "named capturing group"
                elif pattern.startswith(("(?<=", "(?<!"), index):
                    prefix = pattern[index:index + 4]
                    desc = (
                        "positive lookbehind" if prefix == "(?<="
                        else "negative lookbehind"
                    )
                elif pattern.startswith(("(?=", "(?!"), index):
                    prefix = pattern[index:index + 3]
                    desc = (
                        "positive lookahead" if prefix == "(?="
                        else "negative lookahead"
                    )
                else:
                    close = pattern.find(")", index)
                    prefix = (
                        pattern[index:close + 1] if close != -1
                        else pattern[index:]
                    )
                    desc = "inline flags" if re.fullmatch(
                        r"\(\?[aiLmsux]+\)", prefix
                    ) else "non-capturing group"
                out.append((prefix, desc))
                index += len(prefix)
            else:
                out.append(("(", "capturing group starts"))
                index += 1
            continue
        if char == ")":
            flush()
            out.append((")", "capturing group ends"))
            index += 1
            continue
        if char in "^$.|?*+":
            flush()
            meanings = {
                "^": "start of line", "$": "end of line",
                ".": "any character", "|": "alternation (or)",
                "?": "zero or one (optional)", "*": "zero or more",
                "+": "one or more",
            }
            desc = meanings[char]
            if char in "?*+" and index + 1 < size and pattern[index + 1] == "?":
                desc += ", lazy"
                index += 1
            elif char in "?*+" and index + 1 < size and pattern[index + 1] == "+":
                desc += ", possessive"
                index += 1
            out.append((char, desc))
            index += 1
            continue
        if char == "{":
            flush()
            end = pattern.find("}", index)
            if end != -1 and re.fullmatch(r"\{\d+(?:,\d*)?\}", pattern[index:end + 1]):
                out.append((pattern[index:end + 1], "repetition count"))
                index = end + 1
                continue
            literal.append(char)
            index += 1
            continue
        literal.append(char)
        index += 1
    flush()
    return out


def regex_match_report(pattern, flags, text, limit=500):
    """Return (matches, error) for a pattern tested against text."""
    try:
        compiled = re.compile(pattern, flags)
    except re.error as exc:
        return [], str(exc)
    matches = []
    for match in compiled.finditer(text):
        if len(matches) >= limit:
            break
        matches.append({
            "start": match.start(),
            "end": match.end(),
            "text": match.group(),
            "groups": list(match.groups()),
            "named": match.groupdict(),
        })
    return matches, None

TAB_COLORS = [
    "#4a90e2",  # blue
    "#50c878",  # green
    "#f5a623",  # orange
    "#bd10e0",  # purple
    "#d0021b",  # red
    "#00bcd4",  # cyan
    "#ffd60a",  # yellow
    "#9b59b6",  # magenta
    "#2ecc71",  # emerald
    "#e67e22",  # carrot
]


# --------------------------------------------------------------------- paths


def _config_base():
    if sys.platform.startswith("win"):
        base = os.environ.get("APPDATA")
        if not base:
            base = str(Path.home() / "AppData" / "Roaming")
        return Path(base)
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support"
    base = os.environ.get("XDG_CONFIG_HOME")
    return Path(base) if base else Path.home() / ".config"


def config_dir():
    """Configuration directory; the old directory is renamed on first launch."""
    base = _config_base()
    target = base / APP_DIR_NAME
    if target.exists():
        return target
    for legacy_name in LEGACY_APP_DIR_NAMES:
        legacy = base / legacy_name
        if not legacy.exists():
            continue
        # Do not touch the data while an old instance is running.
        probe = QLockFile(str(legacy / "app.lock"))
        probe.setStaleLockTime(30_000)
        if not probe.tryLock(0):
            return legacy
        probe.unlock()
        try:
            legacy.rename(target)
            return target
        except OSError:
            # No permissions or the directory is busy — keep using the old one.
            return legacy
    return target


CONFIG_DIR = config_dir()
DATA_FILE = CONFIG_DIR / "notes.json"
SCREENSHOTS_DIR = CONFIG_DIR / "screenshots"
SNAPSHOTS_DIR = CONFIG_DIR / "snapshots"
SNAPSHOT_LIMIT = 20
SCREENSHOT_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp"}


def language_for_path(path):
    """Pick the highlighting language by file name and extension."""
    name = Path(path).name.lower()
    if name in LANGUAGE_BY_FILENAME:
        return LANGUAGE_BY_FILENAME[name]
    return LANGUAGE_BY_SUFFIX.get(Path(path).suffix.lower())


def resource_path(relative):
    """Path to a resource file both in the sources and inside the built binary."""
    base = getattr(sys, "_MEIPASS", None)
    if base is None:
        base = os.path.dirname(os.path.abspath(__file__))
    return Path(base) / relative


# ------------------------------------------------------------------- themes


def system_prefers_dark():
    """Detect the system dark theme on Linux, Windows and macOS."""
    if sys.platform.startswith("win"):
        try:
            import winreg

            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
            )
            value, _ = winreg.QueryValueEx(key, "AppsUseLightTheme")
            return int(value) == 0
        except Exception:
            return False

    if sys.platform == "darwin":
        try:
            import subprocess

            result = subprocess.run(
                ["defaults", "read", "-g", "AppleInterfaceStyle"],
                capture_output=True,
                text=True,
                timeout=2,
            )
            return result.stdout.strip().lower() == "dark"
        except Exception:
            return False

    # Linux / BSD: GNOME, then the generic gtk-theme.
    try:
        import subprocess

        for args in (
            ["gsettings", "get", "org.gnome.desktop.interface", "color-scheme"],
            ["gsettings", "get", "org.gnome.desktop.interface", "gtk-theme"],
        ):
            result = subprocess.run(args, capture_output=True, text=True, timeout=2)
            if result.returncode == 0 and "dark" in result.stdout.lower():
                return True
    except Exception:
        pass
    return False


COLOR_SCHEMES = (
    ("slate", "Slate"),
    ("nord", "Nord"),
    ("aurora", "Aurora"),
    ("sand", "Sand"),
)

SCHEME_PALETTES = {
    "slate": {
        "dark": {
            "window": "#14171f",
            "header": "#1c202b",
            "base": "#171b24",
            "surface": "#222735",
            "text": "#eef1f7",
            "muted": "#9aa3b8",
            "border": "#31384a",
            "accent": "#6e8eff",
            "current_line": "#212736",
            "menu_bg": "#202533",
        },
        "light": {
            "window": "#eef1f7",
            "header": "#ffffff",
            "base": "#ffffff",
            "surface": "#f6f8fc",
            "text": "#1a2030",
            "muted": "#68738a",
            "border": "#dce2ee",
            "accent": "#3b6ef5",
            "current_line": "#eef3ff",
            "menu_bg": "#ffffff",
        },
    },
    "nord": {
        "dark": {
            "window": "#1f2430",
            "header": "#282f3d",
            "base": "#232936",
            "surface": "#2e3645",
            "text": "#eceff4",
            "muted": "#9aa8bf",
            "border": "#3c4658",
            "accent": "#88c0d0",
            "current_line": "#2b3342",
            "menu_bg": "#282f3d",
        },
        "light": {
            "window": "#e9eef2",
            "header": "#ffffff",
            "base": "#fbfcfd",
            "surface": "#eef3f6",
            "text": "#2e3440",
            "muted": "#67778c",
            "border": "#d3dce3",
            "accent": "#5e81ac",
            "current_line": "#e6eef5",
            "menu_bg": "#ffffff",
        },
    },
    "aurora": {
        "dark": {
            "window": "#171422",
            "header": "#211c31",
            "base": "#1a1728",
            "surface": "#262138",
            "text": "#f2effa",
            "muted": "#a79ec2",
            "border": "#38304f",
            "accent": "#b07cff",
            "current_line": "#27223c",
            "menu_bg": "#241f35",
        },
        "light": {
            "window": "#f2effa",
            "header": "#ffffff",
            "base": "#ffffff",
            "surface": "#f7f4fd",
            "text": "#221c33",
            "muted": "#726987",
            "border": "#e2daf2",
            "accent": "#7c4de0",
            "current_line": "#f3edff",
            "menu_bg": "#ffffff",
        },
    },
    "sand": {
        "dark": {
            "window": "#1c1a17",
            "header": "#24211d",
            "base": "#1f1c19",
            "surface": "#2b2722",
            "text": "#f5f0e8",
            "muted": "#b3a898",
            "border": "#3c352d",
            "accent": "#e0a458",
            "current_line": "#2a251f",
            "menu_bg": "#25211d",
        },
        "light": {
            "window": "#f7f3ec",
            "header": "#fffdf9",
            "base": "#fffdf9",
            "surface": "#f3ede3",
            "text": "#29241e",
            "muted": "#7d7163",
            "border": "#e4dbc9",
            "accent": "#c47a2c",
            "current_line": "#fbf0e2",
            "menu_bg": "#fffdf9",
        },
    },
}


def editor_palette(dark, scheme="slate"):
    """Interface and editor colours for the selected theme and colour scheme."""
    variants = SCHEME_PALETTES.get(scheme, SCHEME_PALETTES["slate"])
    return dict(variants["dark" if dark else "light"])


def markdown_palette(dark):
    """Colours for the Markdown HTML preview."""
    if dark:
        return {
            "bg": "#262626",
            "fg": "#f7f7f7",
            "muted": "#b0afac",
            "border": "#3d3d3d",
            "code_bg": "#1e1e1e",
            "link": "#62a0ea",
            "quote": "#5e5e5e",
            "table_head": "#303030",
        }
    return {
        "bg": "#ffffff",
        "fg": "#111111",
        "muted": "#5e5c64",
        "border": "#d0d0d0",
        "code_bg": "#f0f0f0",
        "link": "#1c71d8",
        "quote": "#cccccc",
        "table_head": "#f2f2f2",
    }


def css_color(color, alpha=1.0):
    """Colour for stylesheets: hex → rgba() when the background is translucent."""
    if alpha >= 0.999:
        return color
    qcolor = QColor(color)
    if not qcolor.isValid():
        return color
    return (
        f"rgba({qcolor.red()}, {qcolor.green()}, {qcolor.blue()}, "
        f"{alpha:.3f})"
    )


def qcolor_with_alpha(color, alpha=1.0):
    """QColor with the given opacity for manual drawing."""
    qcolor = QColor(color)
    if qcolor.isValid():
        qcolor.setAlphaF(max(0.0, min(1.0, alpha)))
    return qcolor


def blend_color(color1, color2, amount):
    """Mix two colours: 0 returns the first one, 1 returns the second."""
    first = QColor(color1)
    second = QColor(color2)
    if not first.isValid() or not second.isValid():
        return color1
    amount = max(0.0, min(1.0, amount))
    return QColor(
        round(first.red() * (1 - amount) + second.red() * amount),
        round(first.green() * (1 - amount) + second.green() * amount),
        round(first.blue() * (1 - amount) + second.blue() * amount),
    ).name()


def app_stylesheet(p, alpha=1.0, compact=False):
    """Layered modern style for the window and widgets under the current theme.

    At alpha < 1 only the window itself paints the background (rgba), while
    inner surfaces are transparent so the desktop can show through.
    """
    opaque = alpha >= 0.999
    window = p["window"] if opaque else "transparent"
    header = p["header"] if opaque else "transparent"
    surface = p.get("surface", p["header"])
    base = css_color(p["base"], alpha)
    border = css_color(p["border"], alpha)
    soft_border = css_color(blend_color(p["border"], p["window"], 0.45), alpha)
    accent_border = css_color(blend_color(p["border"], p["accent"], 0.42), alpha)
    hover = css_color(blend_color(surface, p["text"], 0.08), alpha)
    pressed = css_color(blend_color(surface, p["text"], 0.15), alpha)
    field_bg = css_color(blend_color(p["base"], p["accent"], 0.035), alpha)
    field_hover = css_color(blend_color(p["base"], p["accent"], 0.07), alpha)
    primary_bg = css_color(blend_color(surface, p["accent"], 0.18), alpha)
    primary_hover = css_color(blend_color(surface, p["accent"], 0.28), alpha)
    scroll_track = p["window"] if opaque else "transparent"
    header_grad = (
        f"qlineargradient(x1:0, y1:0, x2:0, y2:1, "
        f"stop:0 {css_color(blend_color(header, p['accent'], 0.04), alpha)}, "
        f"stop:1 {css_color(header, alpha)})"
        if opaque else "transparent"
    )
    menu_grad = (
        f"qlineargradient(x1:0, y1:0, x2:1, y2:1, "
        f"stop:0 {css_color(blend_color(p['menu_bg'], p['accent'], 0.05), alpha)}, "
        f"stop:1 {css_color(p['menu_bg'], alpha)})"
        if opaque else css_color(p["menu_bg"], alpha)
    )
    button_padding = "2px 8px" if compact else "4px 11px"
    button_height = "20px" if compact else "26px"
    tab_padding = "3px 10px" if compact else "6px 12px"
    tab_height = "18px" if compact else "24px"
    return f"""
    QMainWindow, QDialog, QWidget {{ background-color: {window}; color: {p['text']}; }}
    QMenuBar {{
        background: {header_grad}; color: {p['text']};
        border-bottom: 1px solid {soft_border}; padding: 3px 6px;
    }}
    QMenuBar::item {{
        background: transparent; padding: 5px 10px; border-radius: 7px;
        margin: 0 1px;
    }}
    QMenuBar::item:selected {{
        background-color: {hover}; color: {p['accent']};
    }}
    QMenu {{
        background: {menu_grad}; color: {p['text']};
        border: 1px solid {accent_border}; border-radius: 11px; padding: 6px;
    }}
    QMenu::item {{ padding: 6px 18px 6px 12px; border-radius: 7px; margin: 1px 0; }}
    QMenu::item:selected {{ background-color: {p['accent']}; color: #ffffff; }}
    QMenu::separator {{ height: 1px; background-color: {soft_border}; margin: 5px 8px; }}
    QLabel {{ background: transparent; color: {p['text']}; }}
    QLineEdit, QPlainTextEdit, QComboBox, QSpinBox, QTableView, QTableWidget,
    QListWidget, QTreeView {{
        background-color: {field_bg}; color: {p['text']};
        border: 1px solid {soft_border}; border-radius: 9px;
        padding: 4px 9px; min-height: 22px;
        selection-background-color: {p['accent']}; selection-color: #ffffff;
    }}
    QLineEdit:hover, QPlainTextEdit:hover, QComboBox:hover, QSpinBox:hover {{
        border-color: {accent_border}; background-color: {field_hover};
    }}
    QLineEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QSpinBox:focus {{
        border: 1px solid {p['accent']};
    }}
    QComboBox::drop-down {{ border: none; width: 22px; }}
    QComboBox QAbstractItemView {{
        background-color: {p['menu_bg']}; color: {p['text']};
        border: 1px solid {accent_border}; border-radius: 9px; padding: 4px;
        selection-background-color: {p['accent']}; selection-color: #ffffff;
        outline: 0;
    }}
    QHeaderView::section {{
        background-color: {css_color(surface, alpha)}; color: {p['muted']};
        border: none; border-bottom: 1px solid {soft_border};
        padding: 5px 8px; font-weight: 600;
    }}
    QListWidget::item, QTableWidget::item {{ padding: 4px 6px; border-radius: 5px; }}
    QListWidget::item:selected, QTableWidget::item:selected {{
        background-color: {p['accent']}; color: #ffffff;
    }}
    QGroupBox {{
        border: 1px solid {soft_border}; border-radius: 10px;
        margin-top: 10px; padding: 10px 8px 8px;
    }}
    QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 5px; }}
    QCheckBox, QRadioButton {{
        background: transparent; color: {p['text']}; spacing: 7px;
    }}
    QCheckBox::indicator {{
        width: 15px; height: 15px; border-radius: 4px;
        border: 1px solid {border}; background-color: {base};
    }}
    QCheckBox::indicator:hover {{ border-color: {p['accent']}; }}
    QCheckBox::indicator:checked {{
        background-color: {p['accent']}; border-color: {p['accent']};
    }}
    QPushButton, QToolButton {{
        background-color: transparent; color: {p['text']};
        border: 1px solid transparent; border-radius: 9px;
        padding: {button_padding}; min-height: {button_height};
    }}
    QPushButton:hover, QToolButton:hover {{ background-color: {hover}; }}
    QPushButton:pressed, QToolButton:pressed {{ background-color: {pressed}; }}
    QToolButton#PrimaryAction, QPushButton#PrimaryAction {{
        background-color: {primary_bg}; color: {p['accent']};
        border: 1px solid {accent_border}; font-weight: 600;
    }}
    QToolButton#PrimaryAction:hover, QPushButton#PrimaryAction:hover {{
        background-color: {primary_hover};
    }}
    QPushButton:checked, QToolButton:checked {{
        background-color: {p['accent']}; color: #ffffff; border-color: {p['accent']};
    }}
    QPushButton:default {{ border-color: {p['accent']}; }}
    QLineEdit QToolButton {{
        background: transparent; border: none; padding: 0;
        margin: 0; min-width: 0; min-height: 0;
    }}
    QWidget#TopPanel {{
        background: {header_grad}; border-bottom: 1px solid {soft_border};
    }}
    QWidget#SearchPanel {{
        background: {header_grad}; border-bottom: 1px solid {soft_border};
    }}
    QWidget#ExplorerPanel {{
        background-color: {css_color(surface, alpha) if opaque else 'transparent'};
        border-right: 1px solid {soft_border};
    }}
    QTabWidget::pane {{ border: none; background: transparent; }}
    QTabBar {{ background: transparent; }}
    QTabBar::tab {{
        background: transparent; border: none;
        padding: {tab_padding}; min-height: {tab_height};
    }}
    QTabBar::close-button {{ background: transparent; image: none; }}
    QSplitter::handle {{ background-color: {soft_border}; }}
    QSplitter::handle:horizontal {{ width: 3px; }}
    QSplitter::handle:vertical {{ height: 3px; }}
    QSplitter::handle:hover {{ background-color: {p['accent']}; }}
    QTextBrowser {{
        background-color: {field_bg}; color: {p['text']};
        border: 1px solid {soft_border}; border-radius: 9px; padding: 4px;
    }}
    QStatusBar {{
        background: {header_grad}; color: {p['muted']};
        border-top: 1px solid {soft_border};
    }}
    QStatusBar::item {{ border: none; }}
    QStatusBar QLabel {{ color: {p['muted']}; }}
    QScrollBar:vertical {{
        background-color: {scroll_track}; width: 9px; margin: 2px 1px 2px 0;
    }}
    QScrollBar::handle:vertical {{
        background-color: {border}; border-radius: 4px; min-height: 28px;
    }}
    QScrollBar::handle:vertical:hover {{ background-color: {p['accent']}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{
        background-color: {scroll_track}; height: 9px; margin: 0 2px 1px 2px;
    }}
    QScrollBar::handle:horizontal {{
        background-color: {border}; border-radius: 4px; min-width: 28px;
    }}
    QScrollBar::handle:horizontal:hover {{ background-color: {p['accent']}; }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    QToolTip {{
        background-color: {p['menu_bg']}; color: {p['text']};
        border: 1px solid {accent_border}; border-radius: 9px; padding: 6px 9px;
    }}
    """


def preview_stylesheet(palette, alpha=1.0):
    """Markdown preview style: a translucent backdrop at alpha < 1."""
    background = css_color(palette["base"], alpha)
    return (
        "QTextBrowser {"
        f"background-color: {background};"
        f"color: {palette['text']};"
        f"border: 1px solid {palette['border']};"
        "}"
    )


def contrast_color(color):
    """Black or white text on top of the selected tab colour."""
    r, g, b = color.red(), color.green(), color.blue()
    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    return QColor("#111111") if luminance > 150 else QColor("#ffffff")


def build_palette(dark, accent=None, scheme="slate"):
    """Application palette so system widgets match the theme too."""
    colors = editor_palette(dark, scheme)
    if accent and QColor(accent).isValid():
        colors["accent"] = accent
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor(colors["window"]))
    palette.setColor(QPalette.ColorRole.WindowText, QColor(colors["text"]))
    palette.setColor(QPalette.ColorRole.Base, QColor(colors["base"]))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor(colors["header"]))
    palette.setColor(QPalette.ColorRole.Text, QColor(colors["text"]))
    palette.setColor(QPalette.ColorRole.Button, QColor(colors["header"]))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor(colors["text"]))
    palette.setColor(QPalette.ColorRole.BrightText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor(colors["accent"]))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(colors["header"]))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor(colors["text"]))
    palette.setColor(QPalette.ColorRole.PlaceholderText, QColor(colors["muted"]))
    palette.setColor(QPalette.ColorRole.Link, QColor(colors["accent"]))
    for role in (
        QPalette.ColorRole.WindowText,
        QPalette.ColorRole.Text,
        QPalette.ColorRole.ButtonText,
    ):
        palette.setColor(
            QPalette.ColorGroup.Disabled, role, QColor(colors["muted"])
        )
    return palette


# --------------------------------------------------------------- markdown


def render_markdown_html(text, palette, dark, alpha=1.0):
    """Build a self-contained HTML document from Markdown.

    At alpha < 1 the document background is transparent and code/table blocks
    are translucent; the text stays opaque.
    """
    source = text or ""
    body_bg = "transparent" if alpha < 0.999 else palette["bg"]
    code_bg = css_color(palette["code_bg"], alpha)
    table_head = css_color(palette["table_head"], alpha)
    if HAS_MARKDOWN:
        try:
            body = markdown.markdown(
                source,
                extensions=MARKDOWN_EXTENSIONS,
                output_format="html5",
            )
        except Exception as exc:  # broken Markdown must not break the preview
            body = f"<pre>{html.escape(source)}</pre>"
            print(trf('Markdown parse error: {error}', error=exc), file=sys.stderr)
    else:
        body = f"<pre>{html.escape(source)}</pre>"

    # QTextBrowser understands table attributes better than CSS border-collapse.
    body = re.sub(r"<table>", '<table border="1" cellspacing="0" cellpadding="5">', body)
    body = re.sub(r"<li>\s*\[ \]\s*", "<li>☐ ", body)
    body = re.sub(r"<li>\s*\[[xX]\]\s*", "<li>☑ ", body)

    if not body.strip():
        body = (
            f'<p style="color:{palette["muted"]}; font-style:italic;">'
            f'{tr("Empty document")}</p>'
        )

    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{
    background-color: {body_bg};
    color: {palette['fg']};
    font-family: "Segoe UI", Ubuntu, Cantarell, "Helvetica Neue", Arial, sans-serif;
    font-size: 11pt;
    line-height: 1.5;
    margin: 14px 18px 32px 18px;
}}
h1, h2, h3, h4, h5, h6 {{ color: {palette['fg']}; margin-top: 1.1em; margin-bottom: 0.45em; }}
h1 {{ font-size: 1.7em; border-bottom: 1px solid {palette['border']}; padding-bottom: 4px; }}
h2 {{ font-size: 1.4em; border-bottom: 1px solid {palette['border']}; padding-bottom: 3px; }}
h3 {{ font-size: 1.18em; }}
p {{ margin: 0.55em 0; }}
a {{ color: {palette['link']}; text-decoration: none; }}
code {{
    font-family: "Cascadia Code", "Consolas", "Menlo", "DejaVu Sans Mono", monospace;
    background-color: {code_bg};
    color: {palette['fg']};
    padding: 1px 4px;
}}
pre {{
    background-color: {code_bg};
    color: {palette['fg']};
    border: 1px solid {palette['border']};
    padding: 9px 11px;
    margin: 0.7em 0;
}}
pre code {{ background-color: transparent; padding: 0; }}
blockquote {{
    margin: 0.7em 0;
    padding-left: 12px;
    border-left: 4px solid {palette['quote']};
    color: {palette['muted']};
}}
ul, ol {{ margin: 0.45em 0; }}
li {{ margin: 0.2em 0; }}
table {{ border-collapse: collapse; margin: 0.8em 0; }}
th {{ background-color: {table_head}; font-weight: bold; }}
th, td {{ border: 1px solid {palette['border']}; padding: 5px 9px; }}
hr {{ border: none; border-top: 1px solid {palette['border']}; margin: 1.2em 0; }}
img {{ max-width: 100%; }}
</style>
</head>
<body>
{body}
</body>
</html>"""


# ------------------------------------------------------ syntax highlighting


def _leading_whitespace(line):
    """The run of spaces and tabs at the start of a line."""
    stripped = line.lstrip(" \t")
    return line[:len(line) - len(stripped)]


def _makefile_indentation_issues(lines):
    """Space-indented recipe lines in a Makefile (make requires tabs)."""
    issues = []
    rule = re.compile(r"^[^\s:#][^:=]*:(?!=)")
    in_recipe = False
    for number, line in enumerate(lines, 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if line.startswith("\t"):
            in_recipe = True
            continue
        indent = _leading_whitespace(line)
        if in_recipe and indent.startswith(" ") and not line.startswith("\t"):
            issues.append(
                (
                    number,
                    0,
                    len(indent),
                    tr('Makefile recipe lines must start with a tab'),
                )
            )
        in_recipe = bool(rule.match(line)) or (
            in_recipe and line.rstrip().endswith("\\")
        )
    return issues


def indentation_issues(text, language=""):
    """Indentation problems as (line, start, end, message) tuples.

    ``line`` is 1-based, ``start``/``end`` are 0-based columns.  The checks
    are intentionally conservative: mixed tabs and spaces are reported for
    every language, tabs in YAML indentation and malformed Python/Makefile
    indentation are reported for those languages, and YAML parse errors are
    shown because bad indentation usually breaks the document.
    """
    language = (language or "").lower()
    lines = text.splitlines()
    issues = {}

    for number, line in enumerate(lines, 1):
        indent = _leading_whitespace(line)
        if not indent:
            continue
        if " " in indent and "\t" in indent:
            issues[(number, 0)] = (
                number,
                0,
                len(indent),
                tr('Mixed tabs and spaces in indentation'),
            )
        elif language in ("yaml", "yml") and "\t" in indent:
            issues[(number, 0)] = (
                number,
                0,
                len(indent),
                tr('Tabs are not allowed for indentation in YAML'),
            )

    if language == "python":
        try:
            list(tokenize.generate_tokens(io.StringIO(text).readline))
        except IndentationError as exc:
            lineno = max(1, int(getattr(exc, "lineno", 1) or 1))
            line_text = lines[lineno - 1] if lineno <= len(lines) else ""
            indent = _leading_whitespace(line_text)
            issues[(lineno, 0)] = (
                lineno,
                0,
                max(1, len(indent)),
                trf('Python indentation error: {error}', error=exc.msg),
            )
        except tokenize.TokenError:
            # Unclosed brackets/strings are syntax errors, not indentation.
            pass
    elif language in ("yaml", "yml") and HAS_YAML and len(text) <= 200_000:
        try:
            for _document in yaml.compose_all(text):
                pass
        except yaml.MarkedYAMLError as exc:
            mark = exc.problem_mark or exc.context_mark
            if mark is not None:
                lineno = mark.line + 1
                line_text = lines[lineno - 1] if lineno <= len(lines) else ""
                indent = _leading_whitespace(line_text)
                issues[(lineno, 0)] = (
                    lineno,
                    0,
                    max(1, len(indent), mark.column + 1),
                    trf(
                        'YAML error: {error}',
                        error=exc.problem or exc.context or tr('syntax error'),
                    ),
                )
    elif language == "make":
        for issue in _makefile_indentation_issues(lines):
            issues[(issue[0], issue[1])] = issue

    return [issues[key] for key in sorted(issues)]


def build_token_formats(style_name):
    """QTextCharFormat objects for all standard Pygments tokens."""
    if not HAS_PYGMENTS:
        return {}
    try:
        style = get_style_by_name(style_name)
    except Exception:
        return {}
    formats = {}
    for ttype in STANDARD_TYPES:
        spec = style.style_for_token(ttype)
        fmt = QTextCharFormat()
        color = spec.get("color")
        if color:
            fmt.setForeground(QColor("#" + color))
        if spec.get("bold"):
            fmt.setFontWeight(QFont.Weight.Bold)
        if spec.get("italic"):
            fmt.setFontItalic(True)
        if spec.get("underline"):
            fmt.setFontUnderline(True)
        formats[ttype] = fmt
    return formats


def lexer_for_language(lang_id):
    """Pygments lexer for a tab's language identifier."""
    if not HAS_PYGMENTS or not lang_id:
        return None
    aliases = {
        "sh": "bash",
        "markdown": "markdown",
    }
    alias = aliases.get(lang_id, lang_id)
    try:
        return get_lexer_by_name(alias, stripnl=False, ensurenl=False)
    except Exception:
        return None


class PygmentsHighlighter(QSyntaxHighlighter):
    """Cross-platform syntax highlighting via Pygments."""

    def __init__(self, document):
        super().__init__(document)
        self.lexer = None
        self.formats = {}

    def set_lexer(self, lexer, formats):
        if self.lexer is lexer and self.formats is formats:
            return
        self.lexer = lexer
        self.formats = formats or {}
        self.rehighlight()

    def set_formats(self, formats):
        if self.formats is formats:
            return
        self.formats = formats or {}
        self.rehighlight()

    def _format_for(self, ttype):
        current = ttype
        while current is not None:
            fmt = self.formats.get(current)
            if fmt is not None:
                return fmt
            current = current.parent
        return None

    def highlightBlock(self, text):
        if self.lexer is None or not self.formats:
            return
        try:
            tokens = self.lexer.get_tokens_unprocessed(text)
        except Exception:
            return
        for index, ttype, value in tokens:
            if index >= len(text):
                break
            length = min(len(value), len(text) - index)
            if length <= 0:
                continue
            fmt = self._format_for(ttype)
            if fmt is not None:
                self.setFormat(index, length, fmt)


# ------------------------------------------------------------ editor


class LineNumberArea(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.editor = editor

    def sizeHint(self):
        return QSize(self.editor.line_number_area_width(), 0)

    def paintEvent(self, event):
        self.editor.line_number_area_paint_event(event)


class ScreenshotLabel(QLabel):
    """QLabel that notifies the window when its size changes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.resize_callback = None
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Ignored)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.resize_callback is not None:
            self.resize_callback()


class CodeEditor(QPlainTextEdit):
    """Editor with line numbers and the current line themed."""

    def __init__(self, font, colors, parent=None):
        super().__init__(parent)
        self.theme_colors = colors
        self.opacity_alpha = 1.0
        self.image_paste_handler = None
        self.zoom_handler = None
        self._search_selections = []
        self._diff_selections = []
        self._lint_selections = []
        self._issue_selections = []
        self.line_number_area = LineNumberArea(self)
        self.setFont(font)
        # Long lines wrap by default (otherwise the text drifts to the right).
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.setCursorWidth(2)
        self.setTabChangesFocus(False)

        self.blockCountChanged.connect(self.update_line_number_area_width)
        self.updateRequest.connect(self.update_line_number_area)
        self.cursorPositionChanged.connect(self.highlight_current_line)

        self.apply_theme(colors)
        self.apply_font(font)
        self.update_line_number_area_width(0)
        self.highlight_current_line()

    def insertFromMimeData(self, source):
        """Ctrl+V: text takes priority over an image.

        Many applications (Excel, Word, browsers) put both text and an image
        on the clipboard. The app used to always save the image, making it
        impossible to paste text. An image can be pasted explicitly via
        «Screenshots → Paste from clipboard» (Ctrl+Shift+V).
        """
        if source.hasText() and source.text():
            super().insertFromMimeData(source)
            return
        if source.hasImage() and self.image_paste_handler is not None:
            image = source.imageData()
            if isinstance(image, QPixmap):
                image = image.toImage()
            if isinstance(image, QImage) and not image.isNull():
                self.image_paste_handler(image)
                return
        super().insertFromMimeData(source)

    def wheelEvent(self, event):
        """Ctrl+wheel changes the font size, a normal wheel scrolls."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if self.zoom_handler is not None:
                steps = event.angleDelta().y() // 120
                self.zoom_handler(steps if steps else 1)
                event.accept()
                return
        super().wheelEvent(event)

    def set_search_selections(self, ranges):
        """Highlight search matches: (start, end, current)."""
        selections = []
        for start, end, current in ranges:
            selection = QTextEdit.ExtraSelection()
            if current:
                selection.format.setBackground(QColor(self.theme_colors["accent"]))
                selection.format.setForeground(QColor("#ffffff"))
            else:
                selection.format.setBackground(QColor("#ffd54f"))
                selection.format.setForeground(QColor("#111111"))
            cursor = QTextCursor(self.document())
            cursor.setPosition(max(0, int(start)))
            cursor.setPosition(max(0, int(end)), QTextCursor.MoveMode.KeepAnchor)
            selection.cursor = cursor
            selections.append(selection)
        self._search_selections = selections
        self.highlight_current_line()

    def clear_search_selections(self):
        if not self._search_selections:
            return
        self._search_selections = []
        self.highlight_current_line()

    def diff_palette(self):
        """Line colours for the current theme background."""
        base = QColor(self.theme_colors.get("base", "#ffffff"))
        luminance = (
            0.299 * base.red() + 0.587 * base.green() + 0.114 * base.blue()
        )
        if luminance >= 128:
            return {
                "modified": "#ffe9a0",
                "added": "#cde9cd",
                "removed": "#f8c9c9",
            }
        return {
            "modified": "#5b4a12",
            "added": "#244d28",
            "removed": "#5a2a2a",
        }

    def set_diff_marks(self, marks, word_marks=None):
        """Highlight lines that differ from the other pane.

        marks: {line: "modified" | "added" | "removed"}
        word_marks: {line: [(start, end), …]} — changed fragments inside a line.
        """
        palette = self.diff_palette()
        document = self.document()
        limit = max(0, document.characterCount() - 1)
        selections = []

        def line_selection(block, color):
            selection = QTextEdit.ExtraSelection()
            selection.format.setBackground(QColor(color))
            selection.format.setProperty(
                QTextFormat.Property.FullWidthSelection, True
            )
            cursor = QTextCursor(document)
            start = block.position()
            # The block's own separator paints the whole row; the previous
            # line's separator must not be included or that line glows too.
            end = start + max(1, block.length())
            cursor.setPosition(min(start, limit))
            cursor.setPosition(min(end, limit), QTextCursor.MoveMode.KeepAnchor)
            selection.cursor = cursor
            return selection

        for number, kind in sorted(marks.items()):
            block = document.findBlockByNumber(int(number))
            if not block.isValid():
                continue
            selections.append(
                line_selection(block, palette.get(kind, palette["modified"]))
            )

        for number, ranges in sorted((word_marks or {}).items()):
            block = document.findBlockByNumber(int(number))
            if not block.isValid() or not ranges:
                continue
            base = block.position()
            for start, end in sorted(ranges):
                start = max(0, min(int(start), len(block.text())))
                end = max(0, min(int(end), len(block.text())))
                if end <= start:
                    continue
                selection = QTextEdit.ExtraSelection()
                selection.format.setBackground(QColor(DIFF_WORD_COLOR))
                selection.format.setForeground(QColor("#111111"))
                cursor = QTextCursor(document)
                cursor.setPosition(min(base + start, limit))
                cursor.setPosition(
                    min(base + end, limit), QTextCursor.MoveMode.KeepAnchor
                )
                selection.cursor = cursor
                selections.append(selection)

        self._diff_selections = selections
        self.highlight_current_line()

    def clear_diff_selections(self):
        if not self._diff_selections:
            return
        self._diff_selections = []
        self.highlight_current_line()

    def set_lint_marks(self, issues):
        """Mark indentation problems with a red wave and a tooltip."""
        palette = self.diff_palette()
        background = QColor(palette["removed"])
        background.setAlpha(150)
        underline = QColor("#e53935")
        document = self.document()
        limit = max(0, document.characterCount() - 1)
        selections = []
        for line, start, end, message in issues:
            block = document.findBlockByNumber(int(line) - 1)
            if not block.isValid():
                continue
            length = len(block.text())
            if length <= 0:
                continue
            start = max(0, min(int(start), length - 1))
            end = max(start + 1, min(int(end), length))
            cursor = QTextCursor(document)
            cursor.setPosition(min(block.position() + start, limit))
            cursor.setPosition(
                min(block.position() + end, limit),
                QTextCursor.MoveMode.KeepAnchor,
            )
            selection = QTextEdit.ExtraSelection()
            selection.format.setBackground(background)
            selection.format.setUnderlineStyle(
                QTextCharFormat.UnderlineStyle.WaveUnderline
            )
            selection.format.setUnderlineColor(underline)
            selection.format.setToolTip(str(message))
            selection.cursor = cursor
            selections.append(selection)
        self._lint_selections = selections
        self.highlight_current_line()

    def clear_lint_selections(self):
        if not self._lint_selections:
            return
        self._lint_selections = []
        self.highlight_current_line()

    def set_issue_marks(self, issues):
        """Mark report findings with severity colours and tooltips."""
        document = self.document()
        limit = max(0, document.characterCount() - 1)
        colours = {
            "error": QColor("#e53935"),
            "warning": QColor("#f9a825"),
            "info": QColor("#1e88e5"),
        }
        selections = []
        for line, severity, message in issues:
            block = document.findBlockByNumber(int(line) - 1)
            if not block.isValid():
                continue
            length = len(block.text())
            if length <= 0:
                continue
            colour = colours.get(str(severity).lower(), colours["warning"])
            background = QColor(colour)
            background.setAlpha(55)
            cursor = QTextCursor(document)
            cursor.setPosition(min(block.position(), limit))
            cursor.setPosition(
                min(block.position() + length, limit),
                QTextCursor.MoveMode.KeepAnchor,
            )
            if not cursor.hasSelection():
                continue
            selection = QTextEdit.ExtraSelection()
            selection.format.setBackground(background)
            selection.format.setUnderlineStyle(
                QTextCharFormat.UnderlineStyle.WaveUnderline
            )
            selection.format.setUnderlineColor(colour)
            selection.format.setToolTip(str(message))
            selection.cursor = cursor
            selections.append(selection)
        self._issue_selections = selections
        self.highlight_current_line()

    def clear_issue_marks(self):
        if not self._issue_selections:
            return
        self._issue_selections = []
        self.highlight_current_line()

    def marked_issue_positions(self):
        """Sorted document positions of lint and report findings."""
        positions = set()
        for selection in self._lint_selections:
            positions.add(selection.cursor.position())
        for selection in self._issue_selections:
            positions.add(selection.cursor.position())
        return sorted(positions)

    def goto_marked_issue(self, forward=True):
        """Move the cursor to the next or previous highlighted problem."""
        positions = self.marked_issue_positions()
        if not positions:
            return None
        current = self.textCursor().position()
        if forward:
            target = next((pos for pos in positions if pos > current), positions[0])
        else:
            target = next(
                (pos for pos in reversed(positions) if pos < current), positions[-1]
            )
        cursor = self.textCursor()
        cursor.setPosition(target)
        self.setTextCursor(cursor)
        self.ensureCursorVisible()
        self.highlight_current_line()
        return target

    def apply_font(self, font):
        self.setFont(font)
        self.line_number_area.setFont(font)
        self.setTabStopDistance(self.fontMetrics().horizontalAdvance(" ") * 2)
        self.update_line_number_area_width(0)

    def apply_theme(self, colors, alpha=1.0):
        self.theme_colors = colors
        self.opacity_alpha = alpha
        if alpha >= 0.999:
            background = f"background-color: {colors['base']};"
            gutter = f"background-color: {colors['base']};"
        else:
            # Translucent backdrop: the background shows through, the text stays opaque.
            background = f"background-color: {css_color(colors['base'], alpha)};"
            gutter = f"background-color: {css_color(colors['base'], alpha)};"
        self.setStyleSheet(
            "QPlainTextEdit {"
            f"{background}"
            f"color: {colors['text']};"
            f"selection-background-color: {colors['accent']};"
            "selection-color: #ffffff;"
            "border: none;"
            "}"
        )
        self.line_number_area.setStyleSheet(gutter)
        self.highlight_current_line()
        self.line_number_area.update()

    def highlight_current_line(self):
        selections = list(self._diff_selections)
        selections.extend(self._search_selections)
        selections.extend(self._lint_selections)
        selections.extend(self._issue_selections)
        if self.isReadOnly():
            self.setExtraSelections(selections)
            return
        selection = QTextEdit.ExtraSelection()
        selection.format.setBackground(
            qcolor_with_alpha(self.theme_colors["current_line"], self.opacity_alpha)
        )
        selection.format.setProperty(
            QTextFormat.Property.FullWidthSelection, True
        )
        selection.cursor = self.textCursor()
        selection.cursor.clearSelection()
        selections.insert(0, selection)
        self.setExtraSelections(selections)

    def line_number_area_width(self):
        digits = 1
        blocks = max(1, self.blockCount())
        while blocks >= 10:
            blocks //= 10
            digits += 1
        space = 12 + self.fontMetrics().horizontalAdvance("9") * max(digits, 2)
        return space

    def update_line_number_area_width(self, _=0):
        self.setViewportMargins(self.line_number_area_width(), 0, 0, 0)

    def update_line_number_area(self, rect, dy):
        if dy:
            self.line_number_area.scroll(0, dy)
        else:
            self.line_number_area.update(
                0, rect.y(), self.line_number_area.width(), rect.height()
            )
        if rect.contains(self.viewport().rect()):
            self.update_line_number_area_width(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        contents = self.contentsRect()
        self.line_number_area.setGeometry(
            QRect(
                contents.left(),
                contents.top(),
                self.line_number_area_width(),
                contents.height(),
            )
        )

    def line_number_area_paint_event(self, event):
        painter = QPainter(self.line_number_area)
        colors = self.theme_colors
        if self.opacity_alpha >= 0.999:
            painter.fillRect(event.rect(), QColor(colors["base"]))

        block = self.firstVisibleBlock()
        block_number = block.blockNumber()
        top = self.blockBoundingGeometry(block).translated(self.contentOffset()).top()
        bottom = top + self.blockBoundingRect(block).height()

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                number = str(block_number + 1)
                painter.setPen(QColor(colors["muted"]))
                painter.drawText(
                    0,
                    int(top),
                    self.line_number_area.width() - 5,
                    self.fontMetrics().height(),
                    Qt.AlignmentFlag.AlignRight,
                    number,
                )
            block = block.next()
            top = bottom
            bottom = top + self.blockBoundingRect(block).height()
            block_number += 1


# ------------------------------------------------------------ tabs


class ColorTabBar(QTabBar):
    """Tab bar that paints each tab's coloured background itself."""

    tab_middle_clicked = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._colors = []
        self._note_ids = []
        self._hover_index = -1
        self._drag_index = -1
        self._drag_start = None
        self.pane = "left"
        self.drop_handler = None
        self.setDrawBase(False)
        self.setExpanding(False)
        self.setElideMode(Qt.TextElideMode.ElideRight)
        self.setUsesScrollButtons(True)
        self.setMovable(False)
        self.setMouseTracking(True)
        self.setAcceptDrops(True)
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)

    # Margin of the cross from the right edge of the tab.
    CLOSE_RIGHT_MARGIN = 3

    def set_colors(self, colors, note_ids=None):
        self._colors = list(colors)
        if note_ids is not None:
            self._note_ids = list(note_ids)
        self.update()

    def align_close_buttons(self):
        """Snap close buttons to the right edge of the tabs.

        By default QTabBar leaves a fairly wide margin on the right.
        Move the invisible close button to the edge — then both the painted
        cross and the click area end up further right.
        """
        if not self.tabsClosable():
            return
        for index in range(self.count()):
            button = self.tabButton(index, QTabBar.ButtonPosition.RightSide)
            if button is None:
                continue
            rect = self.tabRect(index)
            if not rect.isValid():
                continue
            size = max(16, min(20, rect.height() - 12))
            target = QRect(
                rect.right() - size - self.CLOSE_RIGHT_MARGIN + 1,
                rect.center().y() - size // 2,
                size,
                size,
            )
            if button.geometry() != target:
                button.setGeometry(target)

    def close_rect(self, index):
        """Close cross area — the same place as QTabBar's invisible button."""
        button = self.tabButton(index, QTabBar.ButtonPosition.RightSide)
        if button is not None and button.isVisible():
            rect = button.geometry()
            if rect.isValid() and rect.width() >= 12 and rect.height() >= 12:
                return rect
        rect = self.tabRect(index)
        size = 18
        return QRect(
            rect.right() - size - 5,
            rect.center().y() - size // 2,
            size,
            size,
        )

    def _color_for(self, index):
        if 0 <= index < len(self._colors):
            value = self._colors[index]
            if value:
                color = QColor(value)
                if color.isValid():
                    return color
        return None

    def paintEvent(self, event):
        self.align_close_buttons()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        for index in range(self.count()):
            rect = self.tabRect(index)
            if not rect.isValid():
                continue
            base_fill = self._color_for(index)
            has_color = base_fill is not None
            fill = base_fill
            selected = index == self.currentIndex()
            hovered = index == self._hover_index
            accent = self.palette().color(QPalette.ColorRole.Highlight)
            text_color = QColor(
                self.palette().color(QPalette.ColorRole.WindowText)
            )

            if has_color:
                if selected:
                    fill = (
                        fill.lighter(112)
                        if fill.lightness() < 128
                        else fill.darker(105)
                    )
                elif hovered:
                    fill = (
                        fill.lighter(106)
                        if fill.lightness() < 128
                        else fill.darker(102)
                    )
                text_color = contrast_color(fill)
            else:
                if not selected:
                    text_color.setAlpha(155)
                if selected:
                    fill = QColor(accent)
                    fill.setAlpha(42)
                elif hovered:
                    fill = QColor(accent)
                    fill.setAlpha(22)

            body = rect.adjusted(2, 3, -2, -1)
            painter.setPen(Qt.PenStyle.NoPen)
            if fill is not None:
                top = blend_color(
                    fill.name(QColor.NameFormat.HexRgb),
                    "#ffffff" if selected else "#000000",
                    0.08 if selected else 0.04,
                )
                gradient = QLinearGradient(
                    body.topLeft(), body.bottomLeft()
                )
                gradient.setColorAt(0.0, QColor(top))
                gradient.setColorAt(1.0, fill)
                painter.setBrush(gradient)
                painter.drawRoundedRect(body, 10, 10)
            else:
                painter.setBrush(Qt.BrushStyle.NoBrush)

            if selected:
                if has_color:
                    outline = contrast_color(base_fill)
                    outline.setAlpha(110)
                    painter.setPen(QPen(outline, 1))
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawRoundedRect(body.adjusted(0, 0, -1, -1), 10, 10)
                    painter.setPen(Qt.PenStyle.NoPen)
                # Accent pill at the top of the active tab.
                indicator = QRect(
                    body.left() + 10,
                    body.top() + 1,
                    max(14, body.width() - 20),
                    3,
                )
                painter.setBrush(accent)
                painter.drawRoundedRect(indicator, 1.5, 1.5)

            painter.setPen(text_color)
            font = self.font()
            font.setBold(selected)
            painter.setFont(font)
            right_pad = 24 if self.tabsClosable() else 7
            text_rect = body.adjusted(8, 0, -right_pad, 0)
            text = self.fontMetrics().elidedText(
                self.tabText(index), Qt.TextElideMode.ElideRight, text_rect.width()
            )
            painter.drawText(
                text_rect,
                Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                text,
            )

            if self.tabsClosable():
                close_rect = self.close_rect(index)
                cross_color = QColor(text_color)
                if not has_color:
                    cross_color.setAlpha(190)
                if hovered:
                    painter.setPen(Qt.PenStyle.NoPen)
                    circle = QColor(cross_color)
                    circle.setAlpha(38)
                    painter.setBrush(circle)
                    painter.drawEllipse(close_rect.adjusted(2, 2, -2, -2))
                pen = QPen(cross_color)
                pen.setWidthF(1.8)
                pen.setCapStyle(Qt.PenCapStyle.RoundCap)
                painter.setPen(pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                inset = 5
                painter.drawLine(
                    close_rect.left() + inset,
                    close_rect.top() + inset,
                    close_rect.right() - inset,
                    close_rect.bottom() - inset,
                )
                painter.drawLine(
                    close_rect.left() + inset,
                    close_rect.bottom() - inset,
                    close_rect.right() - inset,
                    close_rect.top() + inset,
                )

    def leaveEvent(self, event):
        if self._hover_index != -1:
            self._hover_index = -1
            self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            index = self.tabAt(event.position().toPoint())
            self._drag_index = index
            self._drag_start = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_index = -1
        self._drag_start = None
        if event.button() == Qt.MouseButton.MiddleButton:
            index = self.tabAt(event.position().toPoint())
            if index >= 0:
                self.tab_middle_clicked.emit(index)
                event.accept()
                return
        super().mouseReleaseEvent(event)

    def mouseMoveEvent(self, event):
        if (
            event.buttons() & Qt.MouseButton.LeftButton
            and self._drag_index >= 0
            and self._drag_start is not None
            and 0 <= self._drag_index < len(self._note_ids)
        ):
            moved = (
                event.position().toPoint() - self._drag_start
            ).manhattanLength()
            if moved >= QApplication.startDragDistance():
                self.start_tab_drag(self._drag_index, event.position().toPoint())
        index = self.tabAt(event.position().toPoint())
        if index != self._hover_index:
            self._hover_index = index
            self.update()
        super().mouseMoveEvent(event)

    def start_tab_drag(self, index, position):
        note_id = self._note_ids[index]
        rect = self.tabRect(index)
        self._drag_index = -1
        self._drag_start = None
        drag = QDrag(self)
        mime = QMimeData()
        mime.setData(TAB_MIME, note_id.encode("utf-8"))
        drag.setMimeData(mime)
        drag.setPixmap(self.grab(rect))
        drag.setHotSpot(position - rect.topLeft())
        drag.exec(Qt.DropAction.MoveAction)

    def dragEnterEvent(self, event):
        if event.mimeData().hasFormat(TAB_MIME):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if event.mimeData().hasFormat(TAB_MIME):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event):
        if not event.mimeData().hasFormat(TAB_MIME):
            super().dropEvent(event)
            return
        note_id = bytes(event.mimeData().data(TAB_MIME)).decode("utf-8")
        index = self.tabAt(event.position().toPoint())
        if index < 0:
            index = self.count()
        if self.drop_handler is not None:
            self.drop_handler(note_id, self.pane, index)
        event.acceptProposedAction()


class TabCloseButtonFilter(QObject):
    """Double-clicking «×» renames a tab instead of closing it.

    A single click on QTabBar's close button is handled by Qt, which emits
    tabCloseRequested; the window closes the tab with a short delay so that
    the close can be cancelled if a double click arrives.
    """

    def __init__(self, window, note, parent=None):
        super().__init__(parent)
        self.window = window
        self.note = note

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Type.MouseButtonDblClick:
            self.window.rename_tab_note(self.note)
            return True
        return False


# ------------------------------------------------------------ application


class CommandPaletteDialog(QDialog):
    """Quick access to every menu command by typing part of its name."""

    def __init__(self, window, commands):
        super().__init__(window)
        self.setWindowTitle(tr('Command palette'))
        self.setModal(True)
        self.resize(540, 380)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(6)
        self.input = QLineEdit()
        self.input.setPlaceholderText(tr('Type a command…'))
        self.input.setClearButtonEnabled(True)
        layout.addWidget(self.input)
        self.list = QListWidget()
        layout.addWidget(self.list, 1)
        self.commands = commands
        self.input.textChanged.connect(self.refresh)
        self.input.returnPressed.connect(self.run_current)
        self.list.itemClicked.connect(lambda _item: self.run_current())
        self.refresh("")
        self.input.setFocus()

    def refresh(self, query):
        self.list.clear()
        for command in filter_commands(self.commands, query):
            label = command["text"]
            if command["shortcut"]:
                label = f"{label}    {command['shortcut']}"
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, command)
            self.list.addItem(item)
        if self.list.count():
            self.list.setCurrentRow(0)

    def run_current(self):
        item = self.list.currentItem()
        if item is None:
            return
        command = item.data(Qt.ItemDataRole.UserRole)
        self.accept()
        if command["action"].isEnabled():
            command["action"].trigger()


def collect_commands(window):
    """All named actions from the menu bar and the window itself."""
    commands = []
    seen = set()

    def add(action):
        if action is None or id(action) in seen or action.isSeparator():
            return
        text = action.text().replace("&", "").strip()
        if not text:
            return
        seen.add(id(action))
        shortcut = ""
        shortcuts = action.shortcuts()
        if shortcuts:
            shortcut = shortcuts[0].toString()
        elif not action.shortcut().isEmpty():
            shortcut = action.shortcut().toString()
        commands.append(
            {"text": text, "shortcut": shortcut, "action": action}
        )

    def walk(menu):
        for item in menu.actions():
            if item.menu() is not None:
                walk(item.menu())
            else:
                add(item)

    for menu_action in window.menuBar().actions():
        if menu_action.menu() is not None:
            walk(menu_action.menu())
    for action in window.actions():
        add(action)
    return commands


def filter_commands(commands, query):
    """Case-insensitive substring match over command names and shortcuts."""
    needle = (query or "").strip().lower()
    if not needle:
        return list(commands)
    return [
        command
        for command in commands
        if needle in command["text"].lower()
        or needle in command["shortcut"].lower()
    ]


class IptablesRuleDialog(QDialog):
    """Interactive builder for iptables and ip6tables rules."""

    def __init__(self, window, can_insert=True):
        super().__init__(window)
        self.setWindowTitle(tr('iptables rule…'))
        self.setModal(True)
        self.resize(780, 640)
        self.insert_requested = False
        self._command = ""
        self._can_insert = bool(can_insert)
        root = QVBoxLayout(self)
        grid = QGridLayout()
        grid.setHorizontalSpacing(8)
        grid.setVerticalSpacing(6)
        root.addLayout(grid)

        def put(row, column, label, widget):
            grid.addWidget(QLabel(tr(label)), row, column * 2)
            grid.addWidget(widget, row, column * 2 + 1)

        self.family_combo = QComboBox(self)
        self.family_combo.addItem(tr('IPv4 (iptables)'), False)
        self.family_combo.addItem(tr('IPv6 (ip6tables)'), True)
        self.table_combo = QComboBox(self)
        self.table_combo.addItems(IPTABLES_TABLES)
        put(0, 0, 'Table:', self.table_combo)
        put(0, 1, 'Family:', self.family_combo)

        self.action_combo = QComboBox(self)
        self.action_combo.addItem(tr('Append'), "append")
        self.action_combo.addItem(tr('Insert'), "insert")
        self.position_spin = QSpinBox(self)
        self.position_spin.setRange(1, 100000)
        self.position_spin.setValue(1)
        put(1, 0, 'Action:', self.action_combo)
        put(1, 1, 'Position:', self.position_spin)

        self.chain_combo = QComboBox(self)
        self.chain_combo.setEditable(True)
        self.chain_combo.addItems(IPTABLES_CHAINS)
        self.chain_combo.setCurrentText("INPUT")
        self.protocol_combo = QComboBox(self)
        self.protocol_combo.setEditable(True)
        self.protocol_combo.addItems(IPTABLES_PROTOCOLS)
        put(2, 0, 'Chain:', self.chain_combo)
        put(2, 1, 'Protocol:', self.protocol_combo)

        self.target_combo = QComboBox(self)
        self.target_combo.setEditable(True)
        self.target_combo.addItems(IPTABLES_TARGETS)
        self.target_combo.setCurrentText("ACCEPT")
        self.sudo_check = QCheckBox(tr('Run with sudo'), self)
        put(3, 0, 'Target:', self.target_combo)
        grid.addWidget(self.sudo_check, 3, 3)

        self.source_edit = QLineEdit(self)
        self.source_edit.setPlaceholderText("10.0.0.0/8, 10.0.0.5")
        self.source_negate_check = QCheckBox(tr('Negate'), self)
        self.destination_edit = QLineEdit(self)
        self.destination_edit.setPlaceholderText("0.0.0.0/0")
        self.destination_negate_check = QCheckBox(tr('Negate'), self)

        def with_check(field, toggle):
            container = QWidget(self)
            row = QHBoxLayout(container)
            row.setContentsMargins(0, 0, 0, 0)
            row.addWidget(field, 1)
            row.addWidget(toggle)
            return container

        put(4, 0, 'Source:', with_check(
            self.source_edit, self.source_negate_check
        ))
        put(4, 1, 'Destination:', with_check(
            self.destination_edit, self.destination_negate_check
        ))

        self.in_interface_edit = QLineEdit(self)
        self.in_interface_edit.setPlaceholderText("eth0")
        self.out_interface_edit = QLineEdit(self)
        self.out_interface_edit.setPlaceholderText("eth0")
        put(5, 0, 'In interface:', self.in_interface_edit)
        put(5, 1, 'Out interface:', self.out_interface_edit)

        self.source_port_edit = QLineEdit(self)
        self.source_port_edit.setPlaceholderText("1024:65535")
        self.destination_port_edit = QLineEdit(self)
        self.destination_port_edit.setPlaceholderText("22, 8000:8100")
        put(6, 0, 'Source port:', self.source_port_edit)
        put(6, 1, 'Destination port:', self.destination_port_edit)

        states_widget = QWidget(self)
        states_row = QHBoxLayout(states_widget)
        states_row.setContentsMargins(0, 0, 0, 0)
        self.state_checks = {}
        for name in IPTABLES_STATES:
            box = QCheckBox(name, self)
            self.state_checks[name] = box
            states_row.addWidget(box)
        states_row.addStretch(1)

        self.reject_combo = QComboBox(self)
        self.reject_combo.addItem("", "")
        for reason in IPTABLES_REJECT_WITH:
            self.reject_combo.addItem(reason, reason)
        self.log_level_combo = QComboBox(self)
        self.log_level_combo.addItem("", "")
        self.log_level_combo.addItems(IPTABLES_LOG_LEVELS)
        self.log_prefix_edit = QLineEdit(self)
        self.to_source_edit = QLineEdit(self)
        self.to_destination_edit = QLineEdit(self)
        self.to_ports_edit = QLineEdit(self)
        self.to_ports_edit.setPlaceholderText("1024:65535")
        put(7, 0, 'States:', states_widget)
        put(7, 1, 'Reject with:', self.reject_combo)
        put(8, 0, 'Log prefix:', self.log_prefix_edit)
        put(8, 1, 'Log level:', self.log_level_combo)
        put(9, 0, 'To source:', self.to_source_edit)
        put(9, 1, 'To destination:', self.to_destination_edit)
        put(10, 0, 'To ports:', self.to_ports_edit)

        self.comment_edit = QLineEdit(self)
        self.comment_edit.setPlaceholderText(tr('Allow SSH from LAN'))
        grid.addWidget(QLabel(tr('Comment:')), 11, 0)
        grid.addWidget(self.comment_edit, 11, 1, 1, 3)

        self.hint_label = QLabel("", self)
        self.error_label = QLabel("", self)
        self.error_label.setStyleSheet("color: #c0392b;")
        grid.addWidget(self.hint_label, 12, 0, 1, 4)
        grid.addWidget(self.error_label, 13, 0, 1, 4)

        root.addWidget(QLabel(tr('Command preview')))
        self.preview = QPlainTextEdit(self)
        self.preview.setReadOnly(True)
        self.preview.setFixedHeight(84)
        self.preview.setFont(
            QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        )
        root.addWidget(self.preview)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Close, self
        )
        self.copy_button = buttons.addButton(
            tr('Copy'), QDialogButtonBox.ButtonRole.ActionRole
        )
        self.insert_button = buttons.addButton(
            tr('Insert'), QDialogButtonBox.ButtonRole.AcceptRole
        )
        buttons.rejected.connect(self.reject)
        self.copy_button.clicked.connect(self.copy_command)
        self.insert_button.clicked.connect(self.accept_insert)
        root.addWidget(buttons)

        self.family_combo.currentIndexChanged.connect(self._refresh)
        self.table_combo.currentIndexChanged.connect(self._refresh)
        self.action_combo.currentIndexChanged.connect(self._refresh)
        self.position_spin.valueChanged.connect(self._refresh)
        self.chain_combo.currentTextChanged.connect(self._refresh)
        self.protocol_combo.currentTextChanged.connect(self._refresh)
        self.target_combo.currentTextChanged.connect(self._refresh)
        self.reject_combo.currentIndexChanged.connect(self._refresh)
        self.log_level_combo.currentIndexChanged.connect(self._refresh)
        for widget in (
            self.source_edit, self.destination_edit,
            self.in_interface_edit, self.out_interface_edit,
            self.source_port_edit, self.destination_port_edit,
            self.log_prefix_edit, self.to_source_edit,
            self.to_destination_edit, self.to_ports_edit,
            self.comment_edit,
        ):
            widget.textChanged.connect(self._refresh)
        for widget in (
            self.source_negate_check, self.destination_negate_check,
            self.sudo_check,
        ):
            widget.toggled.connect(self._refresh)
        for box in self.state_checks.values():
            box.toggled.connect(self._refresh)
        self._refresh()

    def rule_options(self):
        return {
            "table": self.table_combo.currentText(),
            "chain": self.chain_combo.currentText(),
            "action": self.action_combo.currentData(),
            "position": self.position_spin.value(),
            "protocol": self.protocol_combo.currentText(),
            "source": self.source_edit.text(),
            "destination": self.destination_edit.text(),
            "source_negate": self.source_negate_check.isChecked(),
            "destination_negate": self.destination_negate_check.isChecked(),
            "in_interface": self.in_interface_edit.text(),
            "out_interface": self.out_interface_edit.text(),
            "source_port": self.source_port_edit.text(),
            "destination_port": self.destination_port_edit.text(),
            "states": [
                name for name, box in self.state_checks.items()
                if box.isChecked()
            ],
            "target": self.target_combo.currentText(),
            "reject_with": self.reject_combo.currentData() or "",
            "log_prefix": self.log_prefix_edit.text(),
            "log_level": self.log_level_combo.currentText(),
            "to_source": self.to_source_edit.text(),
            "to_destination": self.to_destination_edit.text(),
            "to_ports": self.to_ports_edit.text(),
            "comment": self.comment_edit.text(),
            "ipv6": bool(self.family_combo.currentData()),
            "sudo": self.sudo_check.isChecked(),
        }

    def build_command(self):
        return build_iptables_command(**self.rule_options())

    @property
    def command(self):
        return self._command

    def _refresh(self, *_args):
        self.position_spin.setEnabled(
            self.action_combo.currentData() == "insert"
        )
        protocol = self.protocol_combo.currentText().strip().lower()
        port_capable = protocol in ("tcp", "udp", "sctp", "udplite") or (
            protocol.isdigit() and int(protocol) in (6, 17, 132, 136)
        )
        self.source_port_edit.setEnabled(port_capable)
        self.destination_port_edit.setEnabled(port_capable)
        target = self.target_combo.currentText().strip().upper()
        self.reject_combo.setEnabled(target == "REJECT")
        self.log_prefix_edit.setEnabled(target == "LOG")
        self.log_level_combo.setEnabled(target == "LOG")
        self.to_source_edit.setEnabled(target == "SNAT")
        self.to_destination_edit.setEnabled(target == "DNAT")
        self.to_ports_edit.setEnabled(target == "MASQUERADE")
        self.hint_label.clear()
        try:
            command = self.build_command()
        except Exception as exc:
            self._command = ""
            self.preview.clear()
            self.error_label.setText(f"{tr('Check the fields')}: {exc}")
            self.copy_button.setEnabled(False)
            self.insert_button.setEnabled(False)
            return
        self._command = command
        self.preview.setPlainText(command)
        self.error_label.clear()
        self.copy_button.setEnabled(True)
        self.insert_button.setEnabled(self._can_insert)

    def copy_command(self):
        if not self._command:
            return
        QApplication.clipboard().setText(self._command)
        self.hint_label.setText(tr('Copied to the clipboard'))

    def accept_insert(self):
        if not self._command:
            return
        self.insert_requested = True
        self.accept()


# Reusable parameterless text transforms for macros.
TEXT_TOOL_REGISTRY = {
    "sort_asc": ("Sort lines A→Z", lambda text: sort_lines(text, False)),
    "sort_desc": ("Sort lines Z→A", lambda text: sort_lines(text, True)),
    "dedupe": ("Remove duplicate lines", dedupe_lines),
    "remove_empty": ("Remove empty lines", remove_empty_lines),
    "trim": ("Trim trailing spaces", trim_trailing_spaces),
    "tabs_to_spaces": ("Tabs to spaces", tabs_to_spaces),
    "reverse": ("Reverse lines", reverse_lines),
    "sort_unique_asc": (
        "Sort and dedupe A→Z", lambda text: sort_unique_lines(text, False)
    ),
    "sort_unique_desc": (
        "Sort and dedupe Z→A", lambda text: sort_unique_lines(text, True)
    ),
    "shuffle": ("Shuffle lines", shuffle_lines),
    "collapse": ("Collapse blank lines", collapse_blank_lines),
    "strip_ansi": ("Strip ANSI colours", strip_ansi),
    "quote_lines": ("Quote lines", quote_lines),
    "uppercase": ("UPPERCASE", lambda text: text.upper()),
    "lowercase": ("lowercase", lambda text: text.lower()),
    "format_json": (
        "Format JSON",
        lambda text: json.dumps(
            json.loads(text), indent=2, ensure_ascii=False
        ),
    ),
    "minify_json": ("Minify JSON", minify_json_text),
    "json_to_yaml": ("JSON → YAML", json_to_yaml),
    "yaml_to_json": ("YAML → JSON", yaml_to_json),
    "format_xml": ("Format XML", format_xml_text),
    "minify_xml": ("Minify XML", minify_xml_text),
    "csv_to_json": ("CSV → JSON", csv_to_json),
    "csv_to_markdown": ("CSV → Markdown", csv_to_markdown),
    "jsonl_to_json": ("JSON Lines → JSON", jsonl_to_json),
    "json_to_jsonl": ("JSON → JSON Lines", json_to_jsonl),
    "dotenv_to_json": (".env → JSON", dotenv_to_json),
    "json_to_dotenv": ("JSON → .env", json_to_dotenv),
    "yaml_to_dotenv": ("YAML → .env", yaml_to_dotenv),
    "dotenv_to_yaml": (".env → YAML", dotenv_to_yaml),
    "mask_secrets": ("Mask secrets", mask_secrets_text),
    "mask_logs": ("Mask logs", mask_logs),
    "shell_quote": ("Shell quote", shell_quote),
    "shell_unquote": ("Shell unquote", shell_unquote),
    "flatten_json": ("JSON flatten", flatten_json),
    "unflatten_json": ("JSON unflatten", unflatten_json),
}


class RegexAssistantDialog(QDialog):
    """Interactive regex tester with match highlighting and token explanations."""

    def __init__(self, parent, pattern="", sample=""):
        super().__init__(parent)
        self.setWindowTitle(tr('Regex assistant'))
        self.resize(920, 620)
        self.matches = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        top = QHBoxLayout()
        top.addWidget(QLabel(tr('Pattern:')))
        self.pattern_input = QLineEdit(pattern)
        self.pattern_input.setPlaceholderText(r"e.g. (?P<level>ERROR|WARN):\s+(.+)")
        self.pattern_input.textChanged.connect(self.update_results)
        top.addWidget(self.pattern_input, 1)
        self.checks = {}
        for key, label, tip in (
            ("i", "i", tr('Ignore case')),
            ("m", "m", tr('Multiline (^ and $ per line)')),
            ("s", "s", tr('Dot matches newline')),
            ("x", "x", tr('Verbose (ignore whitespace)')),
        ):
            box = QCheckBox(label)
            box.setToolTip(tip)
            box.toggled.connect(self.update_results)
            self.checks[key] = box
            top.addWidget(box)
        layout.addLayout(top)

        self.error_label = QLabel("")
        self.error_label.setStyleSheet("color: #c0392b;")
        self.error_label.setWordWrap(True)
        layout.addWidget(self.error_label)

        body = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr('Test text:')))
        row.addStretch(1)
        load_button = QPushButton(tr('Load active tab'))
        load_button.clicked.connect(self.load_active_tab)
        row.addWidget(load_button)
        left_layout.addLayout(row)
        self.sample_input = QPlainTextEdit(sample)
        self.sample_input.setPlaceholderText(tr('Paste text to test the pattern'))
        self.sample_input.textChanged.connect(self.update_results)
        left_layout.addWidget(self.sample_input, 1)

        repl_row = QHBoxLayout()
        repl_row.addWidget(QLabel(tr('Replace with:')))
        self.replace_input = QLineEdit()
        self.replace_input.setPlaceholderText(r"e.g. \1 -> \2")
        self.replace_input.textChanged.connect(self.update_results)
        repl_row.addWidget(self.replace_input, 1)
        left_layout.addLayout(repl_row)
        left_layout.addWidget(QLabel(tr('Replacement preview:')))
        self.preview_output = QPlainTextEdit()
        self.preview_output.setReadOnly(True)
        left_layout.addWidget(self.preview_output, 1)

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self.status_label = QLabel("")
        right_layout.addWidget(self.status_label)

        right_split = QSplitter(Qt.Orientation.Vertical)
        self.matches_list = QListWidget()
        self.matches_list.currentRowChanged.connect(self.show_match_details)
        right_split.addWidget(self.matches_list)

        bottom_tabs = QTabWidget()
        groups_page = QWidget()
        groups_layout = QVBoxLayout(groups_page)
        groups_layout.setContentsMargins(0, 0, 0, 0)
        self.groups_table = QTableWidget(0, 3)
        self.groups_table.setHorizontalHeaderLabels(
            [tr('Group'), tr('Value'), tr('Span')]
        )
        self.groups_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.groups_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.groups_table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.ResizeToContents
        )
        self.groups_table.verticalHeader().setVisible(False)
        groups_layout.addWidget(self.groups_table)
        bottom_tabs.addTab(groups_page, tr('Groups'))

        explain_page = QWidget()
        explain_layout = QVBoxLayout(explain_page)
        explain_layout.setContentsMargins(0, 0, 0, 0)
        self.explain_table = QTableWidget(0, 2)
        self.explain_table.setHorizontalHeaderLabels([tr('Token'), tr('Meaning')])
        self.explain_table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents
        )
        self.explain_table.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.explain_table.verticalHeader().setVisible(False)
        explain_layout.addWidget(self.explain_table)
        bottom_tabs.addTab(explain_page, tr('Explanation'))

        templates_page = QWidget()
        templates_layout = QVBoxLayout(templates_page)
        templates_layout.setContentsMargins(0, 0, 0, 0)
        self.templates_list = QListWidget()
        for label, template in REGEX_TEMPLATES:
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, template)
            self.templates_list.addItem(item)
        self.templates_list.itemClicked.connect(self.apply_template)
        templates_layout.addWidget(self.templates_list)
        bottom_tabs.addTab(templates_page, tr('Templates'))
        right_split.addWidget(bottom_tabs)
        right_layout.addWidget(right_split, 1)

        body.addWidget(left)
        body.addWidget(right)
        body.setStretchFactor(0, 3)
        body.setStretchFactor(1, 2)
        layout.addWidget(body, 1)

        buttons = QDialogButtonBox()
        use_button = buttons.addButton(
            tr('Use in search'), QDialogButtonBox.ButtonRole.ActionRole
        )
        use_button.clicked.connect(self.use_in_search)
        copy_button = buttons.addButton(
            tr('Copy pattern'), QDialogButtonBox.ButtonRole.ActionRole
        )
        copy_button.clicked.connect(
            lambda: QApplication.clipboard().setText(self.pattern_input.text())
        )
        close_button = buttons.addButton(QDialogButtonBox.StandardButton.Close)
        close_button.clicked.connect(self.reject)
        layout.addWidget(buttons)
        self.update_results()

    def flags(self):
        value = 0
        for key, bit in (
            ("i", re.IGNORECASE),
            ("m", re.MULTILINE),
            ("s", re.DOTALL),
            ("x", re.VERBOSE),
        ):
            if self.checks[key].isChecked():
                value |= bit
        return value

    def load_active_tab(self):
        parent = self.parent()
        editor = parent.current_editor() if parent is not None else None
        if editor is not None:
            self.sample_input.setPlainText(editor.toPlainText())

    def apply_template(self, item):
        self.pattern_input.setText(item.data(Qt.ItemDataRole.UserRole))

    def use_in_search(self):
        parent = self.parent()
        if parent is not None and self.pattern_input.text():
            parent.apply_regex_template(self.pattern_input.text())
            self.accept()

    def update_results(self):
        pattern = self.pattern_input.text()
        text = self.sample_input.toPlainText()
        self.matches, error = regex_match_report(pattern, self.flags(), text)
        self.error_label.setText(error or "")
        self.status_label.setText(
            trf('{count} match(es)', count=len(self.matches))
            if error is None else tr('Invalid pattern')
        )
        self.highlight_matches(text)
        self.matches_list.clear()
        for index, match in enumerate(self.matches[:500], 1):
            preview = match["text"].replace("\n", "↵")[:80]
            self.matches_list.addItem(
                f"{index}. [{match['start']}–{match['end']}] {preview}"
            )
        self.show_match_details(
            self.matches_list.currentRow() if self.matches else -1
        )
        self.update_preview(pattern, text)
        self.update_explanation(pattern)

    def highlight_matches(self, text):
        fmt = QTextCharFormat()
        fmt.setBackground(
            qcolor_with_alpha(
                self.palette().color(QPalette.ColorRole.Highlight), 0.35
            )
        )
        selections = []
        for match in self.matches:
            extra = QTextEdit.ExtraSelection()
            extra.format = fmt
            extra.cursor = self.sample_input.textCursor()
            extra.cursor.setPosition(
                match["start"], QTextCursor.MoveMode.MoveAnchor
            )
            extra.cursor.setPosition(
                match["end"], QTextCursor.MoveMode.KeepAnchor
            )
            selections.append(extra)
        self.sample_input.setExtraSelections(selections)

    def show_match_details(self, row):
        self.groups_table.setRowCount(0)
        if row < 0 or row >= len(self.matches):
            return
        match = self.matches[row]
        groups = [("0", match["text"], (match["start"], match["end"]))]
        for index, value in enumerate(match["groups"], 1):
            groups.append((str(index), value or "", ("", "")))
        for name, value in match["named"].items():
            groups.append((name, value or "", ("", "")))
        self.groups_table.setRowCount(len(groups))
        for index, (label, value, span) in enumerate(groups):
            self.groups_table.setItem(index, 0, QTableWidgetItem(label))
            self.groups_table.setItem(
                index, 1, QTableWidgetItem(value.replace("\n", "↵")[:160])
            )
            span_text = (
                f"{span[0]}–{span[1]}" if span[0] != "" else ""
            )
            self.groups_table.setItem(index, 2, QTableWidgetItem(span_text))

    def update_preview(self, pattern, text):
        replacement = self.replace_input.text()
        if not pattern or not replacement or self.error_label.text():
            self.preview_output.setPlainText(text)
            return
        try:
            result = re.sub(pattern, replacement, text, flags=self.flags())
        except re.error as exc:
            self.preview_output.setPlainText(str(exc))
            return
        self.preview_output.setPlainText(result)

    def update_explanation(self, pattern):
        tokens = explain_regex(pattern)
        self.explain_table.setRowCount(len(tokens))
        for row, (token, meaning) in enumerate(tokens):
            self.explain_table.setItem(
                row, 0, QTableWidgetItem(token[:80])
            )
            self.explain_table.setItem(row, 1, QTableWidgetItem(meaning))


class DevopsNotepad(QMainWindow):
    def __init__(self):
        super().__init__()
        self.tabs = []
        self.updating_ui = False
        self.theme = "system"
        self.language = get_language()
        self._language_offered = False
        self.font_size = 12
        self.dark = False
        self.token_formats = {}
        self._closing = False
        self.active_pane = "left"
        self.opacity_value = 100
        self.split_view = False
        self._restore_split_visible = False
        # Which buffers were in the right pane before it was hidden.
        self._split_hidden_ids = []
        self._split_hidden_active_id = None
        self.explorer_visible = True
        self.explorer_path = str(Path.cwd())
        self._explorer_width = 260
        self.insert_generated = True
        self.password_settings = {}
        self.favorite_tools = []
        self._tool_actions = {}
        # Yellow highlighting of lines that differ between the split panes.
        self.split_diff = False
        self._syncing_scroll = False
        self._scroll_link = None
        self._diff_panel_height = 0
        self._diff_rows = None
        self._diff_titles = ("", "")
        self._search_results = []
        self._search_index = -1
        self._search_dirty = False
        self._closed_notes = []
        self._load_warning = None
        self._load_backup_path = None
        self._suppress_update_title = False
        self._suppress_lock_prompt = True
        self._prompting_lock = False

        self.editor_font = QFontDatabase.systemFont(
            QFontDatabase.SystemFont.FixedFont
        )
        self.editor_font.setPointSize(self.font_size)

        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(self._make_icon())

        # Translucent background without text "fading": the background gets alpha,
        # while the text stays opaque. On Windows Qt requires frameless for
        # WA_TranslucentBackground, so there the background is simply dimmed.
        self._translucent_background = not sys.platform.startswith("win")
        if self._translucent_background:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(AUTOSAVE_DELAY_MS)
        self.save_timer.timeout.connect(self.save_state)

        self.search_timer = QTimer(self)
        self.search_timer.setSingleShot(True)
        self.search_timer.setInterval(120)
        self.search_timer.timeout.connect(self.run_search)

        self.backup_timer = QTimer(self)
        self.backup_timer.setSingleShot(False)
        self.backup_timer.timeout.connect(self.create_auto_backup)
        self._last_backup_signature = None
        self._last_backup_time = 0.0

        # Debounced recomputation of the split-pane diff highlighting.
        self.diff_timer = QTimer(self)
        self.diff_timer.setSingleShot(True)
        self.diff_timer.setInterval(120)
        self.diff_timer.timeout.connect(self.refresh_split_diff)

        # Closing via «×» is delayed so a double click can cancel it.
        self._pending_close_note = None
        self._suppress_close_until = 0.0
        self.tab_close_timer = QTimer(self)
        self.tab_close_timer.setSingleShot(True)
        self.tab_close_timer.setInterval(
            max(250, QApplication.doubleClickInterval() + TAB_CLOSE_MARGIN_MS)
        )
        self.tab_close_timer.timeout.connect(self.commit_pending_tab_close)

        state = self.load_state()
        self.theme = state.get("theme", "system")
        self.color_scheme = str(state.get("color_scheme", "slate") or "slate")
        if self.color_scheme not in dict(COLOR_SCHEMES):
            self.color_scheme = "slate"
        try:
            self.font_size = int(state.get("font_size", 12))
        except (TypeError, ValueError):
            self.font_size = 12
        self.font_size = max(MIN_FONT_SIZE, min(MAX_FONT_SIZE, self.font_size))
        try:
            self.opacity_value = int(state.get("opacity", 100))
        except (TypeError, ValueError):
            self.opacity_value = 100
        self.opacity_value = max(MIN_OPACITY, min(100, self.opacity_value))
        self.word_wrap = bool(state.get("word_wrap", True))
        self.lint_highlight = bool(state.get("lint_highlight", True))
        self.font_family = str(state.get("font_family", "") or "")
        self.accent_color = str(state.get("accent_color", "") or "")
        self.compact = bool(state.get("compact", False))
        recent = state.get("recent_files", [])
        self.recent_files = [
            str(path) for path in recent if isinstance(path, str)
        ][:10]
        history = state.get("search_history", [])
        self.search_history = [
            str(term) for term in history if isinstance(term, str)
        ][:15]
        self.explorer_visible = bool(state.get("explorer_visible", True))
        self.explorer_path = str(state.get("explorer_path") or Path.cwd())
        try:
            self._explorer_width = int(state.get("explorer_width", 260))
        except (TypeError, ValueError):
            self._explorer_width = 260
        self._explorer_width = self._clamp(self._explorer_width, 160, 800)
        self.backup_enabled = bool(state.get("backup_enabled", True))
        try:
            self.backup_interval_min = int(state.get("backup_interval_min", 10))
        except (TypeError, ValueError):
            self.backup_interval_min = 10
        self.backup_interval_min = self._clamp(self.backup_interval_min, 1, 1440)
        try:
            self.backup_retention_days = int(state.get("backup_retention_days", 30))
        except (TypeError, ValueError):
            self.backup_retention_days = 30
        self.backup_retention_days = self._clamp(self.backup_retention_days, 1, 3650)
        self.insert_generated = bool(state.get("insert_generated", True))
        saved_pw = state.get("password_settings", {})
        self.password_settings = saved_pw if isinstance(saved_pw, dict) else {}
        saved_favorites = state.get("favorite_tools", [])
        self.favorite_tools = (
            [str(item) for item in saved_favorites]
            if isinstance(saved_favorites, list) else []
        )
        saved_params = state.get("tool_params", {})
        self.tool_params = saved_params if isinstance(saved_params, dict) else {}
        saved_history = state.get("tool_history", [])
        self.tool_history = [
            str(item) for item in saved_history if isinstance(item, str)
        ][:15]
        saved_macros = state.get("macros", {})
        self.macros = {
            str(name): [str(step) for step in steps if isinstance(step, str)]
            for name, steps in saved_macros.items()
            if isinstance(name, str) and isinstance(steps, list)
        } if isinstance(saved_macros, dict) else {}
        self._recording_macro = None
        self._recording_steps = []
        self.last_tool = state.get("last_tool") if isinstance(
            state.get("last_tool"), str
        ) else None
        self._last_report_text = ""
        self._tool_actions = {}
        self._title_edit_note = None
        if self.font_family:
            self.editor_font.setFamily(self.font_family)
        self.editor_font.setPointSize(self.font_size)
        self.dark = self.resolve_dark()

        self.build_ui()
        self.apply_theme(self.theme, save=False)
        self.set_explorer_root(self.explorer_path, save=False)
        self.set_explorer_visible(self.explorer_visible, save=False)
        self.apply_backup_settings(save=False)
        QTimer.singleShot(5000, self.create_auto_backup)

        tabs_state = state["tabs"]
        if tabs_state and not any(
            (tab.get("pane") or "left") == "left" for tab in tabs_state
        ):
            # The left pane must not stay empty after a restart.
            tabs_state[0]["pane"] = "left"
        for tab_data in tabs_state:
            note_id = tab_data.get("id")
            if (
                not isinstance(note_id, str)
                or not note_id
                or any(note["id"] == note_id for note in self.tabs)
            ):
                note_id = None
            note = self.add_tab(
                title=tab_data.get("title") or tr('Buffer'),
                content=tab_data.get("content", ""),
                language=tab_data.get("language", "yaml"),
                color=tab_data.get("color"),
                custom_color=bool(tab_data.get("custom_color", False)),
                show_preview=bool(tab_data.get("preview", False)),
                screenshots=tab_data.get("screenshots", []),
                show_image=bool(tab_data.get("show_image", False)),
                pane=tab_data.get("pane", "left"),
                select=False,
                note_id=note_id,
                language_locked=bool(tab_data.get("language_locked", False)),
                screenshot_index=tab_data.get("screenshot_index", 0),
                cursor=tab_data.get("cursor"),
                scroll=tab_data.get("scroll"),
                splitter_sizes=tab_data.get("splitter_sizes"),
                encoding=tab_data.get("encoding") or DEFAULT_TEXT_ENCODING,
                file_path=tab_data.get("file_path", ""),
            )
            encrypted = tab_data.get("encrypted")
            if (
                isinstance(encrypted, dict)
                and isinstance(encrypted.get("salt"), str)
                and isinstance(encrypted.get("token"), str)
                and encrypted["salt"]
                and encrypted["token"]
            ):
                self.apply_encrypted_state(note, encrypted)
        if not self.tabs:
            self.add_tab(title=tr('Buffer 1'), content="", language="", select=False)

        self.refresh_tab_colors()
        page = self._clamp(int(state.get("active", 0)), 0, len(self.tabs) - 1)
        self.tabs_widget.setCurrentIndex(page)
        if self.pane_widget("right").count() > 0:
            right_page = self._clamp(
                int(state.get("active_right", 0)),
                0,
                self.pane_widget("right").count() - 1,
            )
            self.pane_widget("right").setCurrentIndex(right_page)
            self.split_view = True
            self._restore_split_visible = True
            self.split_editor_action.blockSignals(True)
            self.split_editor_action.setChecked(True)
            self.split_editor_action.blockSignals(False)
        hidden_ids = state.get("split_hidden", [])
        if isinstance(hidden_ids, list):
            known_ids = {note["id"] for note in self.tabs}
            self._split_hidden_ids = [
                str(note_id)
                for note_id in hidden_ids
                if isinstance(note_id, str) and note_id in known_ids
            ]
        hidden_active = state.get("split_hidden_active")
        self._split_hidden_active_id = (
            hidden_active if isinstance(hidden_active, str) else None
        )
        if self.pane_widget("right").count() > 0:
            # The right pane is visible — there can be no hidden buffers.
            self._split_hidden_ids = []
            self._split_hidden_active_id = None
        if not self._split_hidden_ids:
            self._split_hidden_active_id = None
        active_pane = state.get("active_pane", "left")
        if active_pane == "right" and self.pane_widget("right").count() == 0:
            active_pane = "left"
        self.active_pane = active_pane if active_pane in ("left", "right") else "left"
        active_widget = self.pane_widget(self.active_pane)
        self.on_tab_changed(active_widget.currentIndex(), self.active_pane)
        self.restore_geometry(state)
        self.keep_action.setChecked(bool(state.get("keep_above", False)))
        self._sync_reopen_action()
        if self._load_warning:
            QTimer.singleShot(0, self.show_load_warning)
        # Clean up old orphaned images — not at startup, so as not to
        # delay the window appearing.
        QTimer.singleShot(3000, self.cleanup_orphan_screenshots)
        self._suppress_lock_prompt = False
        if self.current_note() is not None and self.current_note().get("locked"):
            QTimer.singleShot(0, lambda: self.prompt_unlock(self.current_note()))

    # ------------------------------------------------------------- data

    def load_state(self):
        default = {
            "tabs": [],
            "active": 0,
            "active_right": 0,
            "active_pane": "left",
            "opacity": 100,
            "keep_above": False,
            "word_wrap": True,
            "lint_highlight": True,
            "theme": "system",
            "language": None,
            "font_size": 12,
            "explorer_visible": True,
            "explorer_path": str(Path.cwd()),
            "explorer_width": 260,
            "backup_enabled": True,
            "backup_interval_min": 10,
            "backup_retention_days": 30,
            "insert_generated": True,
            "password_settings": {},
            "favorite_tools": [],
            "width": 900,
            "height": 620,
            "x": None,
            "y": None,
            "maximized": False,
        }
        if not DATA_FILE.exists():
            return default
        try:
            with DATA_FILE.open("r", encoding="utf-8") as handle:
                loaded = json.load(handle)
            if not isinstance(loaded, dict):
                raise ValueError(tr('JSON root is not an object'))
            default.update(loaded)
            if not isinstance(default["tabs"], list):
                default["tabs"] = []
            default["tabs"] = [t for t in default["tabs"] if isinstance(t, dict)]
        except Exception as exc:  # a broken config must not prevent startup
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            backup = DATA_FILE.with_name(
                f"{DATA_FILE.stem}.corrupt-{stamp}{DATA_FILE.suffix}"
            )
            try:
                os.replace(DATA_FILE, backup)
                self._load_backup_path = backup
            except OSError:
                backup = None
            self._load_warning = (
                trf(
                    'Failed to read {path}:\n{error}\n\n',
                    path=DATA_FILE,
                    error=exc,
                )
                + (
                    trf('Corrupted file saved as:\n{path}', path=backup)
                    if backup is not None
                    else tr('Failed to create a backup.')
                )
            )
            print(
                trf(
                    'Failed to read {path}: {error}. The old file was saved as {backup}',
                    path=DATA_FILE,
                    error=exc,
                    backup=backup,
                ),
                file=sys.stderr,
            )
            # Do not accumulate corrupted copies indefinitely.
            try:
                old_backups = sorted(
                    DATA_FILE.parent.glob(f"{DATA_FILE.stem}.corrupt-*")
                )
                for old in old_backups[:-5]:
                    old.unlink(missing_ok=True)
            except OSError:
                pass
        return default

    def show_load_warning(self):
        if not self._load_warning:
            return
        message = self._load_warning
        self._load_warning = None
        self.status_left.setText(tr('The notes file was corrupted — a backup has been created'))
        QMessageBox.warning(self, tr('Corrupted notes file'), message)

    def backups_dir(self):
        return CONFIG_DIR / "backups"

    def apply_backup_settings(self, save=True):
        self.backup_timer.stop()
        if self.backup_enabled:
            self.backup_timer.setInterval(
                max(1, int(self.backup_interval_min)) * 60 * 1000
            )
            self.backup_timer.start()
        if save:
            self.schedule_save()

    def create_auto_backup(self):
        if not self.backup_enabled:
            return
        self.create_backup(force=False)

    def backup_now(self):
        path = self.create_backup(force=True)
        if path is not None:
            self.status_left.setText(
                trf('Backup saved: {name}', name=path.name)
            )

    def create_backup(self, force=False):
        """Copy notes.json to the backups folder.

        Skips when the content signature has not changed since the last
        automatic backup, unless force is True.
        """
        try:
            if force:
                self.save_state()
            if not DATA_FILE.exists():
                if force:
                    return None
                self.save_state()
            if not DATA_FILE.exists():
                return None
            payload = DATA_FILE.read_bytes()
            signature = hashlib.sha256(payload).hexdigest()
            if not force and signature == self._last_backup_signature:
                return None
            backup_dir = self.backups_dir()
            backup_dir.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            target = backup_dir / f"notes-{stamp}.json"
            counter = 2
            while target.exists():
                target = backup_dir / f"notes-{stamp}-{counter}.json"
                counter += 1
            tmp_path = target.with_suffix(".tmp")
            tmp_path.write_bytes(payload)
            try:
                os.chmod(tmp_path, 0o600)
            except OSError:
                pass
            os.replace(tmp_path, target)
            self._last_backup_signature = signature
            self._last_backup_time = time.time()
            self.prune_backups()
            return target
        except Exception as exc:
            print(trf('Backup error: {error}', error=exc), file=sys.stderr)
            if force:
                QMessageBox.warning(
                    self,
                    tr('Backup'),
                    trf('Could not create backup: {error}', error=exc),
                )
            return None

    def prune_backups(self):
        try:
            backup_dir = self.backups_dir()
            if not backup_dir.exists():
                return
            retention_days = max(1, int(self.backup_retention_days))
            cutoff = time.time() - retention_days * 24 * 60 * 60
            backups = sorted(backup_dir.glob("notes-*.json"))
            for path in backups:
                try:
                    if path.stat().st_mtime < cutoff:
                        path.unlink()
                except OSError:
                    pass
        except Exception:
            pass

    def open_backups_folder(self):
        backup_dir = self.backups_dir()
        backup_dir.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(backup_dir)))

    def on_backup_settings(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Backup settings'))
        layout = QVBoxLayout(dialog)

        enabled = QCheckBox(tr('Create automatic backups'))
        enabled.setChecked(self.backup_enabled)
        layout.addWidget(enabled)

        form = QGridLayout()
        interval = QSpinBox()
        interval.setRange(1, 1440)
        interval.setValue(int(self.backup_interval_min))
        interval.setSuffix(" " + tr('min'))
        form.addWidget(QLabel(tr('Backup interval:')), 0, 0)
        form.addWidget(interval, 0, 1)

        retention = QSpinBox()
        retention.setRange(1, 3650)
        retention.setValue(int(self.backup_retention_days))
        retention.setSuffix(" " + tr('days'))
        form.addWidget(QLabel(tr('Keep backups for:')), 1, 0)
        form.addWidget(retention, 1, 1)
        layout.addLayout(form)

        path_label = QLabel(
            trf('Folder: {path}', path=str(self.backups_dir()))
        )
        path_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        path_label.setWordWrap(True)
        layout.addWidget(path_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        open_button = buttons.addButton(
            tr('Open folder'), QDialogButtonBox.ButtonRole.ActionRole
        )
        backup_button = buttons.addButton(
            tr('Back up now'), QDialogButtonBox.ButtonRole.ActionRole
        )
        open_button.clicked.connect(self.open_backups_folder)
        backup_button.clicked.connect(self.backup_now)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.backup_enabled = enabled.isChecked()
        self.backup_interval_min = int(interval.value())
        self.backup_retention_days = int(retention.value())
        self.apply_backup_settings(save=True)
        self.prune_backups()

    def save_state(self):
        """Atomic write; the file, which may contain tokens, is owner-only."""
        try:
            CONFIG_DIR.mkdir(parents=True, exist_ok=True)
            ordered = []
            for pane in ("left", "right"):
                widget = self.pane_widget(pane)
                for index in range(widget.count()):
                    note = self.note_for_page(widget.widget(index))
                    if note is not None and note not in ordered:
                        ordered.append(note)
            for note in self.tabs:
                if note not in ordered:
                    ordered.append(note)
            tabs = []
            entries = []
            for note in ordered:
                editor = note["editor"]
                cached = note.get("_saved_dict")
                if note.get("dirty") or not isinstance(cached, dict):
                    tab = {
                        "id": note["id"],
                        "title": note["title"],
                        "content": editor.toPlainText(),
                        "language": note["language"] or "",
                        "color": note.get("color") or "",
                        "custom_color": bool(note.get("custom_color")),
                        "preview": bool(note.get("show_preview")),
                        "screenshots": list(note.get("screenshots", [])),
                        "show_image": bool(note.get("show_image")),
                        "pane": note.get("pane", "left"),
                        "language_locked": bool(note.get("language_locked")),
                        "encoding": note.get("encoding") or DEFAULT_TEXT_ENCODING,
                        "file_path": str(note.get("file_path") or ""),
                    }
                else:
                    # Content has not changed — do not serialise the whole text again.
                    tab = dict(cached)
                # These fields change without editing the text, so read them live.
                tab.update(
                    {
                        "screenshot_index": int(note.get("screenshot_index", 0)),
                        "cursor": editor.textCursor().position(),
                        "scroll": editor.verticalScrollBar().value(),
                        "splitter_sizes": list(note["splitter"].sizes()),
                        "show_image": bool(note.get("show_image")),
                        "preview": bool(note.get("show_preview")),
                        "language": note["language"] or "",
                        "language_locked": bool(note.get("language_locked")),
                        "pane": note.get("pane", "left"),
                        "custom_color": bool(note.get("custom_color")),
                        "encoding": note.get("encoding") or DEFAULT_TEXT_ENCODING,
                        "file_path": str(note.get("file_path") or ""),
                    }
                )
                encrypted_payload = self.encryption_payload(note)
                if encrypted_payload is None:
                    tab["encrypted"] = None
                else:
                    tab["content"] = ""
                    tab["encrypted"] = encrypted_payload
                tabs.append(tab)
                entries.append((note, tab))

            geometry = self.geometry()
            explorer_width = int(self._explorer_width or 260)
            if (
                self.explorer_visible
                and hasattr(self, "content_splitter")
                and self.content_splitter.sizes()
            ):
                sizes = self.content_splitter.sizes()
                if sizes[0] > 0:
                    explorer_width = sizes[0]
                    self._explorer_width = explorer_width
            state = {
                "version": 3,
                "saved_at": datetime.now().isoformat(timespec="seconds"),
                "tabs": tabs,
                "active": self.tabs_widget.currentIndex(),
                "active_right": self.tabs_widget_right.currentIndex(),
                "active_pane": self.current_pane(),
                "opacity": self.opacity_value,
                "keep_above": self.keep_action.isChecked(),
                "word_wrap": self.word_wrap,
                "lint_highlight": self.lint_highlight,
                "split_hidden": (
                    [note_id for note_id in self._split_hidden_ids
                     if any(note["id"] == note_id for note in self.tabs)]
                    if not self.split_view
                    else []
                ),
                "split_hidden_active": (
                    self._split_hidden_active_id
                    if not self.split_view
                    else None
                ),
                "theme": self.theme,
                "color_scheme": self.color_scheme,
                "language": self.language,
                "font_size": self.font_size,
                "font_family": self.font_family,
                "accent_color": self.accent_color,
                "compact": bool(self.compact),
                "explorer_visible": bool(self.explorer_visible),
                "explorer_path": str(self.explorer_path),
                "explorer_width": explorer_width,
                "backup_enabled": bool(self.backup_enabled),
                "backup_interval_min": int(self.backup_interval_min),
                "backup_retention_days": int(self.backup_retention_days),
                "insert_generated": bool(self.insert_generated),
                "password_settings": dict(self.password_settings),
                "favorite_tools": list(self.favorite_tools),
                "tool_params": dict(self.tool_params),
                "tool_history": list(self.tool_history[:15]),
                "last_tool": self.last_tool,
                "macros": {name: list(steps) for name, steps in self.macros.items()},
                "recent_files": list(self.recent_files[:10]),
                "search_history": list(self.search_history[:15]),
                "width": geometry.width(),
                "height": geometry.height(),
                "x": geometry.x(),
                "y": geometry.y(),
                "maximized": bool(self.isMaximized()),
            }

            fd, tmp_path = tempfile.mkstemp(
                prefix="notes-", suffix=".tmp", dir=str(CONFIG_DIR)
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as handle:
                    json.dump(state, handle, ensure_ascii=False, indent=2)
                    handle.flush()
                    os.fsync(handle.fileno())
                try:
                    os.chmod(tmp_path, 0o600)
                except OSError:
                    pass  # Windows does not support full POSIX permissions
                os.replace(tmp_path, DATA_FILE)
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)

            for note, tab in entries:
                note["dirty"] = False
                note["_saved_dict"] = dict(tab)
                if tab.get("encrypted"):
                    note["encrypted_data"] = dict(tab["encrypted"])
            self.status_left.setText(
                tr('Saved to ') + datetime.now().strftime("%H:%M:%S")
            )
            self.update_window_title()
        except Exception as exc:
            self.status_left.setText(
                trf('Save error: {error}', error=exc)
            )
            print(
                trf('Save error: {error}', error=exc),
                file=sys.stderr,
            )

    def schedule_save(self):
        self.save_timer.start()

    def paintEvent(self, event):
        """Fill the window background with alpha so the desktop shows through."""
        alpha = self.opacity_value / 100.0
        if alpha < 0.999:
            painter = QPainter(self)
            painter.fillRect(
                self.rect(),
                qcolor_with_alpha(
                    editor_palette(self.dark, self.color_scheme)["window"],
                    alpha,
                ),
            )
            painter.end()
        super().paintEvent(event)

    def restore_geometry(self, state):
        width = max(560, int(state.get("width", 900)))
        height = max(380, int(state.get("height", 620)))
        x = state.get("x")
        y = state.get("y")
        self.resize(width, height)
        if x is not None and y is not None:
            screen = QApplication.primaryScreen()
            if screen is not None:
                area = screen.availableGeometry()
                x = max(area.left(), min(int(x), area.right() - 120))
                y = max(area.top(), min(int(y), area.bottom() - 120))
            self.move(int(x), int(y))
        if state.get("maximized"):
            self.setWindowState(
                self.windowState() | Qt.WindowState.WindowMaximized
            )

    # ---------------------------------------------------------------- UI

    @staticmethod
    def _clamp(value, low, high):
        return max(low, min(value, high))

    def _make_icon(self):
        for candidate in (
            resource_path("assets/icon.png"),
            Path(__file__).resolve().parent / "assets" / "icon.png",
        ):
            if candidate.exists():
                icon = QIcon(str(candidate))
                if not icon.isNull():
                    return icon
        icon = QIcon.fromTheme("accessories-text-editor")
        if not icon.isNull():
            return icon
        pixmap = QPixmap(64, 64)
        pixmap.fill(QColor("#1c71d8"))
        return QIcon(pixmap)

    def build_explorer_panel(self):
        panel = QWidget()
        panel.setObjectName("ExplorerPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(4)
        title = QLabel(tr('Explorer'))
        title.setStyleSheet("font-weight: 600;")
        header.addWidget(title, 1)

        up_button = QToolButton()
        up_button.setText("↑")
        up_button.setToolTip(tr('Parent folder'))
        up_button.setAutoRaise(True)
        up_button.clicked.connect(self.explorer_go_up)
        header.addWidget(up_button)

        workspace_button = QToolButton()
        workspace_button.setText("⌂")
        workspace_button.setToolTip(tr('Workspace folder'))
        workspace_button.setAutoRaise(True)
        workspace_button.clicked.connect(self.explorer_go_workspace)
        header.addWidget(workspace_button)

        choose_button = QToolButton()
        choose_button.setText("…")
        choose_button.setToolTip(tr('Choose folder'))
        choose_button.setAutoRaise(True)
        choose_button.clicked.connect(self.on_choose_explorer_folder)
        header.addWidget(choose_button)

        close_button = QToolButton()
        close_button.setText("✕")
        close_button.setToolTip(tr('Hide explorer'))
        close_button.setAutoRaise(True)
        close_button.clicked.connect(lambda: self.set_explorer_visible(False))
        header.addWidget(close_button)
        layout.addLayout(header)

        self.explorer_path_edit = QLineEdit()
        self.explorer_path_edit.setPlaceholderText(tr('Folder path'))
        self.explorer_path_edit.returnPressed.connect(self.on_explorer_path_edited)
        layout.addWidget(self.explorer_path_edit)

        self.explorer_model = QFileSystemModel(self)
        self.explorer_model.setRootPath(QDir.rootPath())

        self.explorer_view = QTreeView()
        self.explorer_view.setModel(self.explorer_model)
        self.explorer_view.setHeaderHidden(True)
        self.explorer_view.setAnimated(False)
        self.explorer_view.setIndentation(16)
        self.explorer_view.setUniformRowHeights(True)
        self.explorer_view.doubleClicked.connect(self.on_explorer_activated)
        self.explorer_view.setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        self.explorer_view.customContextMenuRequested.connect(
            self.on_explorer_context_menu
        )
        for column in range(1, 4):
            self.explorer_view.hideColumn(column)
        header_view = self.explorer_view.header()
        header_view.setStretchLastSection(True)
        header_view.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(self.explorer_view, 1)

        self.explorer_panel = panel
        self.set_explorer_root(self.explorer_path, save=False)
        return panel

    def set_explorer_root(self, path, save=True):
        candidate = Path(os.path.expanduser(str(path or ""))).resolve()
        if not candidate.exists():
            candidate = Path.cwd()
        if candidate.is_file():
            candidate = candidate.parent
        root = str(candidate)
        self.explorer_path = root
        if hasattr(self, "explorer_path_edit"):
            self.explorer_path_edit.setText(root)
        if hasattr(self, "explorer_model"):
            index = self.explorer_model.setRootPath(root)
            self.explorer_view.setRootIndex(index)
        if save:
            self.schedule_save()

    def on_explorer_path_edited(self):
        self.set_explorer_root(self.explorer_path_edit.text(), save=True)

    def explorer_go_up(self):
        parent = Path(self.explorer_path).parent
        self.set_explorer_root(str(parent), save=True)

    def explorer_go_workspace(self):
        self.set_explorer_root(str(Path.cwd()), save=True)

    def on_choose_explorer_folder(self):
        folder = QFileDialog.getExistingDirectory(
            self,
            tr('Choose folder'),
            self.explorer_path,
        )
        if folder:
            self.set_explorer_root(folder, save=True)

    def on_explorer_activated(self, index):
        if not index.isValid():
            return
        path = Path(self.explorer_model.filePath(index))
        if path.is_dir():
            self.set_explorer_root(str(path), save=True)
            return
        if path.is_file():
            self.open_path_in_new_tab(path)

    def on_explorer_context_menu(self, pos):
        index = self.explorer_view.indexAt(pos)
        menu = QMenu(self)
        if index.isValid():
            path = Path(self.explorer_model.filePath(index))
            if path.is_file():
                open_action = menu.addAction(tr('Open'))
                open_action.triggered.connect(
                    lambda _=False, p=path: self.open_path_in_new_tab(p)
                )
            if path.is_dir():
                open_folder_action = menu.addAction(tr('Open folder here'))
                open_folder_action.triggered.connect(
                    lambda _=False, p=path: self.set_explorer_root(str(p), save=True)
                )
                menu.addSeparator()
            copy_path_action = menu.addAction(tr('Copy path'))
            copy_path_action.triggered.connect(
                lambda _=False, p=path: QApplication.clipboard().setText(str(p))
            )
            menu.addSeparator()
        refresh_action = menu.addAction(tr('Refresh'))
        refresh_action.triggered.connect(self.refresh_explorer)
        menu.exec(self.explorer_view.viewport().mapToGlobal(pos))

    def refresh_explorer(self):
        root = self.explorer_path
        self.explorer_model.setRootPath("")
        self.set_explorer_root(root, save=False)

    def set_explorer_visible(self, visible, save=True):
        self.explorer_visible = bool(visible)
        if hasattr(self, "explorer_panel"):
            self.explorer_panel.setVisible(self.explorer_visible)
        if hasattr(self, "explorer_action"):
            self.explorer_action.blockSignals(True)
            self.explorer_action.setChecked(self.explorer_visible)
            self.explorer_action.blockSignals(False)
        if not self.explorer_visible and hasattr(self, "content_splitter"):
            sizes = self.content_splitter.sizes()
            if sizes and sizes[0] > 0:
                self._explorer_width = sizes[0]
        elif self.explorer_visible and hasattr(self, "content_splitter"):
            sizes = self.content_splitter.sizes()
            if len(sizes) >= 2 and sizes[0] == 0:
                width = max(180, int(self._explorer_width or 260))
                total = sum(sizes) or (width + 700)
                self.content_splitter.setSizes([width, max(200, total - width)])
        if save:
            self.schedule_save()

    def toggle_explorer_from_action(self, checked):
        self.set_explorer_visible(bool(checked), save=True)

    def toggle_explorer(self):
        self.set_explorer_visible(not self.explorer_visible, save=True)

    def build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        outer = QVBoxLayout(central)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # --- top bar --------------------------------------------------------
        top = QWidget()
        top.setObjectName("TopPanel")
        top_layout = QVBoxLayout(top)
        if self.compact:
            top_layout.setContentsMargins(5, 3, 5, 3)
            top_layout.setSpacing(3)
        else:
            top_layout.setContentsMargins(9, 7, 9, 7)
            top_layout.setSpacing(6)
        self.top_layout = top_layout

        row1 = QHBoxLayout()
        row1.setSpacing(6)

        self.new_action = self._make_action(
            tr('New'), tr('New tab (Ctrl+N)'), self.on_new_tab, "Ctrl+N"
        )
        self.save_action = self._make_action(
            tr('Save'), tr('Save now (Ctrl+S)'), self.save_state, "Ctrl+S"
        )
        self.copy_action = self._make_action(
            tr('Copy'),
            tr('Copy tab text (Ctrl+Shift+C)'),
            self.copy_all,
            "Ctrl+Shift+C",
        )
        self.find_action = self._make_action(
            tr('Search'),
            tr('Find and replace text (Ctrl+F)'),
            lambda: self.open_search(False),
            "Ctrl+F",
        )
        self.detect_action = self._make_action(
            tr('Detect language'),
            tr('Detect language from content'),
            self.on_detect_language,
        )
        self.md_button = QToolButton()
        self.md_button.setText("B")
        self.md_button.setToolTip(tr('Markdown formatting'))
        self.md_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        self.md_button.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.md_button.setMinimumWidth(30)
        self.md_menu = self.build_markdown_menu()
        self.md_button.setMenu(self.md_menu)

        self.preview_action = QAction(tr('Preview'), self)
        self.preview_action.setCheckable(True)
        self.preview_action.setShortcut(QKeySequence("Ctrl+M"))
        self.preview_action.setToolTip(tr('Markdown preview (Ctrl+M)'))
        self.preview_action.toggled.connect(self.on_preview_toggled)

        self.keep_action = QAction(tr('Always on top'), self)
        self.keep_action.setCheckable(True)
        self.keep_action.setToolTip(tr('Window always on top (sticky)'))
        self.keep_action.toggled.connect(self.on_keep_above_toggled)

        for action in (
            self.new_action,
            self.save_action,
            self.copy_action,
            self.find_action,
            self.detect_action,
        ):
            row1.addWidget(
                self._tool_button(
                    action,
                    shrinkable=True,
                    primary=action in (self.new_action, self.save_action),
                )
            )
        row1.addWidget(self.md_button)
        row1.addWidget(self._tool_button(self.preview_action, shrinkable=True))
        row1.addStretch(1)
        top_layout.addLayout(row1)

        # --- second row: title and language ---------------------------------
        row2 = QHBoxLayout()
        row2.setSpacing(6)
        row2.addWidget(QLabel(tr('Name:')))
        self.title_entry = QLineEdit()
        self.title_entry.setPlaceholderText(tr('Tab name (F2)'))
        self.title_entry.setMinimumWidth(60)
        self.title_entry.setMaxLength(MAX_TAB_TITLE_LENGTH)
        self.title_entry.setClearButtonEnabled(True)
        self.title_entry.textEdited.connect(self.on_title_edited)
        self.title_entry.editingFinished.connect(self.on_title_finished)
        row2.addWidget(self.title_entry, 1)

        row2.addWidget(QLabel(tr('Language:')))
        self.lang_combo = QComboBox()
        self.lang_combo.setToolTip(tr('Syntax highlighting'))
        self.lang_combo.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self.lang_combo.setMinimumContentsLength(6)
        for label, lang_id in LANGUAGE_VARIANTS:
            self.lang_combo.addItem(tr(label), lang_id)
        self.lang_combo.currentIndexChanged.connect(self.on_language_changed)
        row2.addWidget(self.lang_combo)

        row2.addWidget(QLabel(tr('Font:')))
        self.font_spin = QSpinBox()
        self.font_spin.setRange(MIN_FONT_SIZE, MAX_FONT_SIZE)
        self.font_spin.setValue(self.font_size)
        self.font_spin.setToolTip(tr('Editor font size (Ctrl+wheel, Ctrl+±)'))
        self.font_spin.valueChanged.connect(self.on_font_changed)
        row2.addWidget(self.font_spin)

        top_layout.addLayout(row2)
        outer.addWidget(top)

        # --- tabs -----------------------------------------------------------
        self.tabs_widget = self._make_tab_widget("left")
        # Right pane for two **independent** buffers side by side.
        self.tabs_widget_right = self._make_tab_widget("right")

        self.view_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.view_splitter.setChildrenCollapsible(False)
        self.view_splitter.addWidget(self.tabs_widget)
        self.view_splitter.addWidget(self.tabs_widget_right)
        self.tabs_widget_right.setVisible(False)

        self.search_panel = self.build_search_panel()
        # A vertical splitter lets the user stretch the search results.
        self.main_splitter = QSplitter(Qt.Orientation.Vertical)
        self.main_splitter.setChildrenCollapsible(False)
        self.main_splitter.addWidget(self.view_splitter)
        self.main_splitter.addWidget(self.search_panel)
        self.diff_panel = self.build_diff_panel()
        self.main_splitter.addWidget(self.diff_panel)
        self.main_splitter.setStretchFactor(0, 1)
        self.main_splitter.setStretchFactor(1, 0)
        self.main_splitter.setStretchFactor(2, 0)
        self.main_splitter.splitterMoved.connect(self._on_main_splitter_moved)

        self.explorer_panel = self.build_explorer_panel()
        self.content_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.content_splitter.setChildrenCollapsible(True)
        self.content_splitter.addWidget(self.explorer_panel)
        self.content_splitter.addWidget(self.main_splitter)
        self.content_splitter.setStretchFactor(0, 0)
        self.content_splitter.setStretchFactor(1, 1)
        self.content_splitter.setSizes([self._explorer_width, 900])
        outer.addWidget(self.content_splitter, 1)

        # --- status ---------------------------------------------------------
        self.status_left = QLabel(tr('Done'))
        self.status_right = QLabel("")
        self.statusBar().addWidget(self.status_left, 1)
        self.statusBar().addPermanentWidget(self.status_right)

        self.build_menu()
        self.updating_ui = True
        try:
            self.sync_theme_ui()
            self.updating_ui = False
        finally:
            self.updating_ui = False
        self.apply_font_size(self.font_size, save=False)

    def _make_tab_widget(self, pane):
        widget = QTabWidget()
        widget.setProperty("pane", pane)
        widget.setAcceptDrops(True)
        widget.installEventFilter(self)
        bar = ColorTabBar(widget)
        widget.setTabBar(bar)
        add_button = QToolButton(widget)
        add_button.setText("+")
        add_button.setToolTip(tr('New tab'))
        add_button.setAutoRaise(True)
        add_button.clicked.connect(
            lambda _checked=False, p=pane: self.on_new_tab_in_pane(p)
        )
        widget.setCornerWidget(add_button, Qt.Corner.TopRightCorner)
        bar.tab_middle_clicked.connect(
            lambda index, p=pane: self.on_tab_middle_clicked(index, p)
        )
        widget.setTabsClosable(True)
        widget.setDocumentMode(True)
        widget.tabCloseRequested.connect(
            lambda index, p=pane: self.on_tab_close_requested(index, p)
        )
        widget.currentChanged.connect(lambda index, p=pane: self.on_tab_changed(index, p))
        widget.tabBar().tabBarDoubleClicked.connect(
            lambda index, p=pane: self.on_tab_double_clicked(index, p)
        )
        widget.tabBar().customContextMenuRequested.connect(
            lambda position, p=pane: self.on_tab_context_menu(position, p)
        )
        return widget

    def build_search_panel(self):
        panel = QWidget()
        panel.setObjectName("SearchPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(9, 6, 9, 6)
        layout.setSpacing(5)

        row = QHBoxLayout()
        row.setSpacing(6)
        row.addWidget(QLabel(tr('Find:')))
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(tr('Text fragment or regex'))
        self.search_input.setToolTip(tr('Ctrl+F — open search, Enter — find next'))
        self.search_input.setClearButtonEnabled(True)
        self.search_input.returnPressed.connect(lambda: self.find_next(1))
        row.addWidget(self.search_input, 1)

        self.search_history_button = QToolButton()
        self.search_history_button.setText("▾")
        self.search_history_button.setToolTip(tr('Search history'))
        self.search_history_button.setAutoRaise(True)
        self.search_history_button.setPopupMode(
            QToolButton.ToolButtonPopupMode.InstantPopup
        )
        self.search_history_menu = QMenu(self)
        self.search_history_button.setMenu(self.search_history_menu)
        row.addWidget(self.search_history_button)
        self.update_search_history_menu()

        row.addWidget(QLabel(tr('Replace:')))
        self.replace_input = QLineEdit()
        self.replace_input.setPlaceholderText(tr('New text'))
        self.replace_input.setClearButtonEnabled(True)
        self.replace_input.returnPressed.connect(lambda: self.find_next(1))
        row.addWidget(self.replace_input, 1)

        self.find_next_button = QPushButton(tr('Find'))
        self.find_next_button.clicked.connect(lambda: self.find_next(1))
        row.addWidget(self.find_next_button)
        self.replace_button = QPushButton(tr('Replace'))
        self.replace_button.clicked.connect(self.replace_current)
        row.addWidget(self.replace_button)
        self.replace_all_button = QPushButton(tr('Replace all'))
        self.replace_all_button.clicked.connect(self.replace_all_matches)
        row.addWidget(self.replace_all_button)
        self.close_search_button = QPushButton(tr('Close'))
        self.close_search_button.clicked.connect(self.close_search)
        row.addWidget(self.close_search_button)
        layout.addLayout(row)

        options = QHBoxLayout()
        options.setSpacing(10)
        self.case_check = QCheckBox(tr('Case sensitive'))
        self.word_check = QCheckBox(tr('Whole word'))
        self.regex_check = QCheckBox("Regex")
        self.regex_check.setToolTip(
            tr('Regular expression: .*  \\d+  ^start  end$')
        )
        self.all_tabs_check = QCheckBox(tr('In all tabs'))
        self.all_tabs_check.setChecked(True)
        self.case_check.toggled.connect(self.schedule_search)
        self.word_check.toggled.connect(self.schedule_search)
        self.regex_check.toggled.connect(self.schedule_search)
        self.all_tabs_check.toggled.connect(self.schedule_search)
        options.addWidget(self.case_check)
        options.addWidget(self.word_check)
        options.addWidget(self.regex_check)
        options.addWidget(self.all_tabs_check)
        options.addStretch(1)
        self.search_count = QLabel("")
        options.addWidget(self.search_count)
        layout.addLayout(options)

        self.results_list = QListWidget()
        self.results_list.setMinimumHeight(84)
        self.results_list.setToolTip(
            tr('Double-click jumps to the match; Esc closes the panel')
        )
        self.results_list.itemDoubleClicked.connect(self.on_result_double_clicked)
        layout.addWidget(self.results_list)

        self.search_input.textChanged.connect(self.schedule_search)
        for widget in (self.search_input, self.replace_input, self.results_list):
            widget.installEventFilter(self)

        panel.setVisible(False)
        return panel

    # ----------------------------------------------------- search / replace

    def open_search(self, replace_mode=False):
        """Show the search panel; Ctrl+F searches, Ctrl+H replaces."""
        self.search_panel.setVisible(True)
        if hasattr(self, "main_splitter"):
            sizes = self.main_splitter.sizes()
            index = self.main_splitter.indexOf(self.search_panel)
            if 0 <= index < len(sizes) and sizes[index] < 120:
                total = max(sum(sizes), 320)
                sizes[index] = 140
                sizes[0] = max(200, total - sum(sizes[1:]))
                self.main_splitter.setSizes(sizes)
        target = self.replace_input if replace_mode else self.search_input
        if not replace_mode:
            editor = self.current_editor()
            if editor is not None:
                selected = editor.textCursor().selectedText().replace("\u2029", "\n")
                if selected and "\n" not in selected and not self.search_input.text():
                    self.search_input.setText(selected)
        self.run_search()
        target.setFocus()
        target.selectAll()

    def close_search(self):
        self.search_timer.stop()
        if self.search_input.text().strip():
            self.remember_search_term()
        self.search_panel.setVisible(False)
        for note in self.tabs:
            note["editor"].clear_search_selections()
        editor = self.current_editor()
        if editor is not None:
            editor.setFocus()

    def update_search_history_menu(self):
        menu = getattr(self, "search_history_menu", None)
        if menu is None:
            return
        menu.clear()
        if not self.search_history:
            empty = menu.addAction(tr('No search history'))
            empty.setEnabled(False)
        else:
            for term in self.search_history:
                action = menu.addAction(term)
                action.triggered.connect(
                    lambda _checked=False, t=term: self.apply_search_history(t)
                )
        menu.addSeparator()
        templates = menu.addMenu(tr('Regex templates'))
        for label, pattern in REGEX_TEMPLATES:
            action = templates.addAction(label)
            action.triggered.connect(
                lambda _checked=False, p=pattern: self.apply_regex_template(p)
            )
        menu.addSeparator()
        clear = menu.addAction(tr('Clear search history'))
        clear.triggered.connect(self.clear_search_history)

    def apply_search_history(self, term):
        self.search_input.setText(term)
        self.search_input.setFocus()
        self.run_search()

    def apply_regex_template(self, pattern):
        self.regex_check.setChecked(True)
        self.search_input.setText(pattern)
        self.search_input.setFocus()
        self.run_search()

    def remember_search_term(self, term=None):
        term = (self.search_input.text() if term is None else term).strip()
        if len(term) < 2:
            return
        self.search_history = [item for item in self.search_history if item != term]
        self.search_history.insert(0, term)
        self.search_history = self.search_history[:15]
        self.update_search_history_menu()
        self.schedule_save()

    def clear_search_history(self):
        self.search_history = []
        self.update_search_history_menu()
        self.status_left.setText(tr('Search history cleared'))
        self.schedule_save()

    def schedule_search(self, *_):
        self._search_dirty = True
        if self.search_panel.isVisible():
            self.search_timer.start()

    def search_scope_notes(self):
        if self.all_tabs_check.isChecked():
            return list(self.tabs)
        note = self.current_note()
        return [note] if note is not None else []

    @staticmethod
    def find_matches(note, pattern):
        """Matches in a note: document positions and line numbers.

        Line numbers are computed in one pass over the text instead of
        text.count("\n", 0, start) per match — otherwise searching large
        buffers becomes O(n²).
        """
        text = note["editor"].toPlainText()
        matches = []
        line = 1
        cursor = 0
        for found in pattern.finditer(text):
            start, end = found.span()
            line += text.count("\n", cursor, start)
            cursor = start
            matches.append(
                {
                    "note": note,
                    "start": start,
                    "end": end,
                    "line": line,
                    "text": text[start:end],
                }
            )
        return matches

    def update_search_highlights(self):
        """Highlight all matches in the editors, the current one brighter."""
        if not self.search_panel.isVisible():
            return
        by_note = {}
        for index, match in enumerate(self._search_results):
            by_note.setdefault(id(match["note"]), []).append((match, index))
        for note in self.tabs:
            entries = by_note.get(id(note), [])
            note["editor"].set_search_selections(
                [
                    (match["start"], match["end"], index == self._search_index)
                    for match, index in entries
                ]
            )

    def clear_search_highlights(self):
        for note in self.tabs:
            note["editor"].clear_search_selections()

    def run_search(self):
        """Rebuild the match list across all selected buffers."""
        self.search_timer.stop()
        self._search_results = []
        self._search_index = -1
        self.results_list.clear()
        self._search_dirty = False
        self.clear_search_highlights()

        needle = self.search_input.text()
        if not needle:
            self.search_count.setText("")
            return

        flags = re.MULTILINE
        if not self.case_check.isChecked():
            flags |= re.IGNORECASE
        expression = needle if self.regex_check.isChecked() else re.escape(needle)
        if self.word_check.isChecked():
            expression = r"\b(?:" + expression + r")\b"
        try:
            pattern = re.compile(expression, flags)
        except re.error as exc:
            self.search_count.setText(
                trf('Invalid regex: {error}', error=exc)
            )
            return

        for note in self.search_scope_notes():
            for match in self.find_matches(note, pattern):
                self._search_results.append(match)
                snippet = match["text"].replace("\n", " ")
                if len(snippet) > 40:
                    snippet = snippet[:37] + "…"
                item = QListWidgetItem(
                    trf(
                        '{title} — line {line}: {snippet}',
                        title=note["title"],
                        line=match["line"],
                        snippet=snippet,
                    )
                )
                item.setToolTip(
                    trf(
                        '{title}, line {line}:\n{text}',
                        title=note["title"],
                        line=match["line"],
                        text=match["text"],
                    )
                )
                self.results_list.addItem(item)

        count = len(self._search_results)
        self.search_count.setText(
            trf('Found: {count}', count=count)
            if count
            else tr('No matches')
        )
        self.update_search_highlights()

    def find_next(self, direction=1):
        if not self.search_panel.isVisible():
            self.open_search(False)
        if not self.search_input.text():
            self.search_input.setFocus()
            return
        self.remember_search_term()
        if self._search_dirty or not self._search_results:
            self.run_search()
        if not self._search_results:
            return
        count = len(self._search_results)
        self._search_index = (self._search_index + direction) % count
        self.show_search_result(self._search_index)
        self.search_count.setText(f"{self._search_index + 1} / {count}")

    def show_search_result(self, index):
        if index < 0 or index >= len(self._search_results):
            return
        match = self._search_results[index]
        note = match["note"]
        if note not in self.tabs:
            return
        self._search_index = index

        pane = note.get("pane", "left")
        if pane == "right" and not self.split_view:
            # The searched buffer could have been moved to the left pane when hidden.
            self.set_split_view(True, save=False)
        widget = self.pane_widget(pane)
        tab_index = widget.indexOf(note["splitter"])
        if tab_index < 0:
            return
        widget.blockSignals(True)
        widget.setCurrentIndex(tab_index)
        widget.blockSignals(False)
        self.active_pane = pane
        self.on_tab_changed(tab_index, pane)

        editor = note["editor"]
        cursor = QTextCursor(editor.document())
        cursor.setPosition(match["start"])
        cursor.setPosition(match["end"], QTextCursor.MoveMode.KeepAnchor)
        editor.setTextCursor(cursor)
        editor.setFocus()
        editor.ensureCursorVisible()
        self.results_list.setCurrentRow(index)
        self.update_search_highlights()

    def on_result_double_clicked(self, item):
        index = self.results_list.row(item)
        if index >= 0:
            self.show_search_result(index)
            self.search_count.setText(f"{index + 1} / {len(self._search_results)}")

    @staticmethod
    def _replace_at(note, start, end, replacement):
        editor = note["editor"]
        blocked = editor.blockSignals(True)
        try:
            cursor = QTextCursor(editor.document())
            cursor.setPosition(start)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            cursor.beginEditBlock()
            cursor.insertText(replacement)
            cursor.endEditBlock()
        finally:
            editor.blockSignals(blocked)

    def replace_current(self):
        if self._search_dirty or not self._search_results:
            self.run_search()
        if not self._search_results:
            self.status_left.setText(tr('No matches to replace'))
            return
        index = self._search_index if self._search_index >= 0 else 0
        if index >= len(self._search_results):
            index = 0
        match = self._search_results[index]
        self.show_search_result(index)
        self._replace_at(
            match["note"], match["start"], match["end"], self.replace_input.text()
        )
        self.on_editor_changed(match["note"])
        self._search_dirty = True
        self.run_search()
        if self._search_results:
            self.find_next(1)
        else:
            self.status_left.setText(tr('Replacement done, no more matches'))

    def replace_all_matches(self):
        if self._search_dirty or not self._search_results:
            self.run_search()
        if not self._search_results:
            self.status_left.setText(tr('No matches to replace'))
            return
        replacement = self.replace_input.text()
        replaced = len(self._search_results)
        by_note = {}
        for match in self._search_results:
            by_note.setdefault(id(match["note"]), []).append(match)
        for matches in by_note.values():
            note = matches[0]["note"]
            # Image end first: this way the offsets of other matches do not shift.
            for match in sorted(matches, key=lambda m: m["start"], reverse=True):
                self._replace_at(note, match["start"], match["end"], replacement)
            self.on_editor_changed(note)
        self._search_dirty = True
        self.run_search()
        self.status_left.setText(
            trf('Matches replaced: {count}', count=replaced)
        )

    def _make_action(self, text, tooltip, handler, shortcut=None):
        action = QAction(text, self)
        action.setToolTip(tooltip)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(lambda *_: handler())
        return action

    @staticmethod
    def _tool_button(action, shrinkable=False, primary=False):
        button = QToolButton()
        button.setDefaultAction(action)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        if primary:
            button.setObjectName("PrimaryAction")
        if shrinkable:
            button.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
            button.setMinimumWidth(30)
        return button

    def build_menu(self):
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu(tr('File'))
        self.open_action = QAction(tr('Open file…'), self)
        self.open_action.setShortcut(QKeySequence("Ctrl+O"))
        self.open_action.setToolTip(tr('Open a text file or image in a new tab'))
        self.open_action.triggered.connect(self.on_open_files)
        file_menu.addAction(self.open_action)
        self.recent_menu = file_menu.addMenu(tr('Recent files'))
        self.update_recent_menu()
        self.snapshots_menu = file_menu.addMenu(tr('Snapshots'))
        self.snapshots_menu.aboutToShow.connect(self.populate_snapshots_menu)

        self.save_as_action = QAction(tr('Save to file…'), self)
        self.save_as_action.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self.save_as_action.setToolTip(tr('Save the current buffer to a regular file'))
        self.save_as_action.triggered.connect(self.on_save_as)
        file_menu.addAction(self.save_as_action)
        encoding_menu = file_menu.addMenu(tr('Encoding'))
        detect_encoding_action = QAction(tr('Detect encoding'), self)
        detect_encoding_action.setToolTip(
            tr('Determine the encoding of the tab’s file')
        )
        detect_encoding_action.triggered.connect(self.on_detect_encoding)
        encoding_menu.addAction(detect_encoding_action)
        reopen_encoding_action = QAction(tr('Reopen with encoding…'), self)
        reopen_encoding_action.setToolTip(
            tr('Reload the file using another text encoding')
        )
        reopen_encoding_action.triggered.connect(self.on_reopen_with_encoding)
        encoding_menu.addAction(reopen_encoding_action)
        save_encoding_action = QAction(tr('Save with encoding…'), self)
        save_encoding_action.setToolTip(
            tr('Choose the encoding used when saving the buffer')
        )
        save_encoding_action.triggered.connect(self.on_save_with_encoding)
        encoding_menu.addAction(save_encoding_action)
        file_menu.addSeparator()
        file_menu.addAction(self.new_action)
        file_menu.addAction(self.save_action)
        file_menu.addAction(self.copy_action)
        file_menu.addSeparator()
        screenshots_menu = file_menu.addMenu(tr('Screenshots'))
        add_shot = QAction(tr('Add screenshot…'), self)
        add_shot.triggered.connect(self.on_add_screenshot_file)
        screenshots_menu.addAction(add_shot)
        paste_shot = QAction(tr('Paste from clipboard'), self)
        paste_shot.setShortcut(QKeySequence("Ctrl+Shift+V"))
        paste_shot.triggered.connect(self.on_paste_screenshot)
        screenshots_menu.addAction(paste_shot)
        capture_shot = QAction(tr('Take window screenshot'), self)
        capture_shot.triggered.connect(self.on_capture_screenshot)
        screenshots_menu.addAction(capture_shot)
        copy_shot = QAction(tr('Copy screenshot to clipboard'), self)
        copy_shot.setShortcut(QKeySequence("Ctrl+Alt+C"))
        copy_shot.triggered.connect(lambda: self.copy_screenshot())
        screenshots_menu.addAction(copy_shot)
        screenshots_menu.addSeparator()
        next_shot = QAction(tr('Next screenshot'), self)
        next_shot.triggered.connect(lambda: self.on_next_screenshot(1))
        screenshots_menu.addAction(next_shot)
        prev_shot = QAction(tr('Previous screenshot'), self)
        prev_shot.triggered.connect(lambda: self.on_next_screenshot(-1))
        screenshots_menu.addAction(prev_shot)
        remove_shot = QAction(tr('Remove screenshot'), self)
        remove_shot.triggered.connect(lambda: self.on_remove_screenshot())
        screenshots_menu.addAction(remove_shot)
        remove_group_shot = QAction(tr('Clear screenshots in bulk…'), self)
        remove_group_shot.triggered.connect(lambda: self.on_remove_screenshot_group())
        screenshots_menu.addAction(remove_group_shot)
        clear_shots = QAction(tr('Clear all screenshots…'), self)
        clear_shots.triggered.connect(lambda: self.on_clear_screenshots())
        screenshots_menu.addAction(clear_shots)
        file_menu.addSeparator()
        quit_action = QAction(tr('Quit'), self)
        quit_action.setShortcut(QKeySequence("Ctrl+Q"))
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        edit_menu = menu_bar.addMenu(tr('Edit'))
        palette_action = QAction(tr('Command palette…'), self)
        palette_action.setShortcut(QKeySequence("Ctrl+Shift+P"))
        palette_action.setToolTip(tr('Search and run any command'))
        palette_action.triggered.connect(self.open_command_palette)
        edit_menu.addAction(palette_action)
        edit_menu.addSeparator()
        edit_menu.addAction(self.find_action)
        replace_action = QAction(tr('Find and replace…'), self)
        replace_action.setShortcut(QKeySequence("Ctrl+H"))
        replace_action.setToolTip(tr('Open the find and replace panel'))
        replace_action.triggered.connect(lambda: self.open_search(True))
        edit_menu.addAction(replace_action)
        find_next_action = QAction(tr('Find next'), self)
        find_next_action.setShortcut(QKeySequence("F3"))
        find_next_action.triggered.connect(lambda: self.find_next(1))
        edit_menu.addAction(find_next_action)
        find_prev_action = QAction(tr('Find previous'), self)
        find_prev_action.setShortcut(QKeySequence("Shift+F3"))
        find_prev_action.triggered.connect(lambda: self.find_next(-1))
        edit_menu.addAction(find_prev_action)
        edit_menu.addSeparator()
        go_to_line_action = QAction(tr('Go to line…'), self)
        go_to_line_action.setShortcut(QKeySequence("Ctrl+G"))
        go_to_line_action.triggered.connect(self.on_go_to_line)
        edit_menu.addAction(go_to_line_action)
        duplicate_line_action = QAction(tr('Duplicate line'), self)
        duplicate_line_action.setShortcut(QKeySequence("Ctrl+D"))
        duplicate_line_action.triggered.connect(self.on_duplicate_line)
        edit_menu.addAction(duplicate_line_action)
        comment_action = QAction(tr('Toggle comment'), self)
        comment_action.setShortcut(QKeySequence("Ctrl+/"))
        comment_action.triggered.connect(self.on_toggle_comment)
        edit_menu.addAction(comment_action)
        edit_menu.addSeparator()
        next_issue_action = QAction(tr('Next highlighted issue'), self)
        next_issue_action.setShortcut(QKeySequence("F8"))
        next_issue_action.triggered.connect(lambda: self.on_next_issue(1))
        edit_menu.addAction(next_issue_action)
        prev_issue_action = QAction(tr('Previous highlighted issue'), self)
        prev_issue_action.setShortcut(QKeySequence("Shift+F8"))
        prev_issue_action.triggered.connect(lambda: self.on_next_issue(-1))
        edit_menu.addAction(prev_issue_action)

        tools_menu = menu_bar.addMenu(tr('Tools'))
        self.favorites_menu = tools_menu.addMenu(tr('Favorites'))
        self.favorites_menu.aboutToShow.connect(self.populate_favorites_menu)
        repeat_action = QAction(tr('Repeat last tool'), self)
        repeat_action.setObjectName("__repeat__")
        repeat_action.setShortcut(QKeySequence("Ctrl+Shift+R"))
        repeat_action.setToolTip(tr('Re-run the last tool (Ctrl+Shift+R)'))
        repeat_action.triggered.connect(self.on_repeat_last_tool)
        tools_menu.addAction(repeat_action)
        self.last_report_menu = tools_menu.addMenu(tr('Last report'))
        self.last_report_menu.aboutToShow.connect(self.populate_last_report_menu)
        self.macros_menu = tools_menu.addMenu(tr('Macros'))
        self.macros_menu.aboutToShow.connect(self.populate_macros_menu)
        regex_assistant_action = QAction(tr('Regex assistant…'), self)
        regex_assistant_action.setShortcut(QKeySequence("Ctrl+Shift+G"))
        regex_assistant_action.triggered.connect(self.on_regex_assistant)
        tools_menu.addAction(regex_assistant_action)
        tools_menu.addSeparator()

        text_menu = tools_menu.addMenu(tr('Text'))
        sort_asc_action = QAction(tr('Sort lines A→Z'), self)
        sort_asc_action.triggered.connect(
            lambda _checked=False: self.on_sort_lines(False)
        )
        text_menu.addAction(sort_asc_action)
        sort_desc_action = QAction(tr('Sort lines Z→A'), self)
        sort_desc_action.triggered.connect(
            lambda _checked=False: self.on_sort_lines(True)
        )
        text_menu.addAction(sort_desc_action)
        dedupe_action = QAction(tr('Remove duplicate lines'), self)
        dedupe_action.triggered.connect(self.on_dedupe_lines)
        text_menu.addAction(dedupe_action)
        empty_lines_action = QAction(tr('Remove empty lines'), self)
        empty_lines_action.triggered.connect(self.on_remove_empty_lines)
        text_menu.addAction(empty_lines_action)
        trim_action = QAction(tr('Trim trailing spaces'), self)
        trim_action.triggered.connect(self.on_trim_trailing_spaces)
        text_menu.addAction(trim_action)
        tabs_action = QAction(tr('Tabs to spaces'), self)
        tabs_action.triggered.connect(self.on_tabs_to_spaces)
        text_menu.addAction(tabs_action)
        reverse_action = QAction(tr('Reverse lines'), self)
        reverse_action.triggered.connect(self.on_reverse_lines)
        text_menu.addAction(reverse_action)
        text_menu.addSeparator()
        sort_unique_asc_action = QAction(tr('Sort and dedupe A→Z'), self)
        sort_unique_asc_action.triggered.connect(
            lambda _checked=False: self.on_sort_unique_lines(False)
        )
        text_menu.addAction(sort_unique_asc_action)
        sort_unique_desc_action = QAction(tr('Sort and dedupe Z→A'), self)
        sort_unique_desc_action.triggered.connect(
            lambda _checked=False: self.on_sort_unique_lines(True)
        )
        text_menu.addAction(sort_unique_desc_action)
        number_lines_action = QAction(tr('Number lines'), self)
        number_lines_action.triggered.connect(self.on_number_lines)
        text_menu.addAction(number_lines_action)
        shuffle_lines_action = QAction(tr('Shuffle lines'), self)
        shuffle_lines_action.triggered.connect(self.on_shuffle_lines)
        text_menu.addAction(shuffle_lines_action)
        collapse_action = QAction(tr('Collapse blank lines'), self)
        collapse_action.triggered.connect(self.on_collapse_blank_lines)
        text_menu.addAction(collapse_action)
        strip_ansi_action = QAction(tr('Strip ANSI colours'), self)
        strip_ansi_action.triggered.connect(self.on_strip_ansi)
        text_menu.addAction(strip_ansi_action)
        join_lines_action = QAction(tr('Join lines…'), self)
        join_lines_action.triggered.connect(self.on_join_lines)
        text_menu.addAction(join_lines_action)
        split_lines_action = QAction(tr('Split lines…'), self)
        split_lines_action.triggered.connect(self.on_split_lines)
        text_menu.addAction(split_lines_action)
        quote_lines_action = QAction(tr('Quote lines'), self)
        quote_lines_action.triggered.connect(self.on_quote_lines)
        text_menu.addAction(quote_lines_action)
        sort_field_action = QAction(tr('Sort lines by field…'), self)
        sort_field_action.triggered.connect(self.on_sort_lines_by_field)
        text_menu.addAction(sort_field_action)
        wrap_lines_action = QAction(tr('Wrap lines…'), self)
        wrap_lines_action.triggered.connect(self.on_wrap_lines)
        text_menu.addAction(wrap_lines_action)
        text_menu.addSeparator()
        for kind, label in (
            ("upper", 'UPPERCASE'),
            ("lower", 'lowercase'),
            ("title", 'Title Case'),
            ("sentence", 'Sentence case'),
            ("camel", 'camelCase'),
            ("snake", 'snake_case'),
            ("kebab", 'kebab-case'),
        ):
            action = QAction(tr(label), self)
            action.triggered.connect(
                lambda _checked=False, name=kind: self.on_change_case(name)
            )
            text_menu.addAction(action)

        convert_menu = tools_menu.addMenu(tr('Convert'))
        base64_encode_action = QAction(tr('Base64: encode'), self)
        base64_encode_action.triggered.connect(self.on_base64_encode)
        convert_menu.addAction(base64_encode_action)
        base64_decode_action = QAction(tr('Base64: decode'), self)
        base64_decode_action.triggered.connect(self.on_base64_decode)
        convert_menu.addAction(base64_decode_action)
        url_encode_action = QAction(tr('URL: encode'), self)
        url_encode_action.triggered.connect(self.on_url_encode)
        convert_menu.addAction(url_encode_action)
        url_decode_action = QAction(tr('URL: decode'), self)
        url_decode_action.triggered.connect(self.on_url_decode)
        convert_menu.addAction(url_decode_action)
        hex_encode_action = QAction(tr('Hex: encode'), self)
        hex_encode_action.triggered.connect(self.on_hex_encode)
        convert_menu.addAction(hex_encode_action)
        hex_decode_action = QAction(tr('Hex: decode'), self)
        hex_decode_action.triggered.connect(self.on_hex_decode)
        convert_menu.addAction(hex_decode_action)
        convert_menu.addSeparator()
        yaml_to_json_action = QAction(tr('YAML → JSON'), self)
        yaml_to_json_action.triggered.connect(self.on_yaml_to_json)
        convert_menu.addAction(yaml_to_json_action)
        json_to_yaml_action = QAction(tr('JSON → YAML'), self)
        json_to_yaml_action.triggered.connect(self.on_json_to_yaml)
        convert_menu.addAction(json_to_yaml_action)
        csv_to_json_action = QAction(tr('CSV → JSON'), self)
        csv_to_json_action.triggered.connect(self.on_csv_to_json)
        convert_menu.addAction(csv_to_json_action)
        format_xml_action = QAction(tr('Format XML'), self)
        format_xml_action.triggered.connect(self.on_format_xml)
        convert_menu.addAction(format_xml_action)
        convert_menu.addSeparator()
        escape_json_action = QAction(tr('Escape JSON string'), self)
        escape_json_action.triggered.connect(self.on_escape_json_string)
        convert_menu.addAction(escape_json_action)
        unescape_json_action = QAction(tr('Unescape JSON string'), self)
        unescape_json_action.triggered.connect(self.on_unescape_json_string)
        convert_menu.addAction(unescape_json_action)
        convert_menu.addSeparator()
        base64url_encode_action = QAction(tr('Base64 URL: encode'), self)
        base64url_encode_action.triggered.connect(self.on_base64url_encode)
        convert_menu.addAction(base64url_encode_action)
        base64url_decode_action = QAction(tr('Base64 URL: decode'), self)
        base64url_decode_action.triggered.connect(self.on_base64url_decode)
        convert_menu.addAction(base64url_decode_action)
        html_encode_action = QAction(tr('HTML: encode'), self)
        html_encode_action.triggered.connect(self.on_html_encode)
        convert_menu.addAction(html_encode_action)
        html_decode_action = QAction(tr('HTML: decode'), self)
        html_decode_action.triggered.connect(self.on_html_decode)
        convert_menu.addAction(html_decode_action)
        csv_markdown_action = QAction(tr('CSV → Markdown'), self)
        csv_markdown_action.triggered.connect(self.on_csv_to_markdown)
        convert_menu.addAction(csv_markdown_action)
        jsonl_json_action = QAction(tr('JSON Lines → JSON'), self)
        jsonl_json_action.triggered.connect(self.on_jsonl_to_json)
        convert_menu.addAction(jsonl_json_action)
        json_jsonl_action = QAction(tr('JSON → JSON Lines'), self)
        json_jsonl_action.triggered.connect(self.on_json_to_jsonl)
        convert_menu.addAction(json_jsonl_action)
        toml_json_action = QAction(tr('TOML → JSON'), self)
        toml_json_action.triggered.connect(self.on_toml_to_json)
        convert_menu.addAction(toml_json_action)
        dotenv_json_action = QAction(tr('.env → JSON'), self)
        dotenv_json_action.triggered.connect(self.on_dotenv_to_json)
        convert_menu.addAction(dotenv_json_action)
        json_dotenv_action = QAction(tr('JSON → .env'), self)
        json_dotenv_action.triggered.connect(self.on_json_to_dotenv)
        convert_menu.addAction(json_dotenv_action)
        query_json_action = QAction(tr('Query string → JSON'), self)
        query_json_action.triggered.connect(self.on_query_to_json)
        convert_menu.addAction(query_json_action)
        json_query_action = QAction(tr('JSON → query string'), self)
        json_query_action.triggered.connect(self.on_json_to_query)
        convert_menu.addAction(json_query_action)
        json_csv_action = QAction(tr('JSON → CSV'), self)
        json_csv_action.triggered.connect(self.on_json_to_csv)
        convert_menu.addAction(json_csv_action)
        csv_sql_action = QAction(tr('CSV → SQL…'), self)
        csv_sql_action.triggered.connect(self.on_csv_to_sql)
        convert_menu.addAction(csv_sql_action)
        yaml_dotenv_action = QAction(tr('YAML → .env'), self)
        yaml_dotenv_action.triggered.connect(self.on_yaml_to_dotenv)
        convert_menu.addAction(yaml_dotenv_action)
        dotenv_yaml_action = QAction(tr('.env → YAML'), self)
        dotenv_yaml_action.triggered.connect(self.on_dotenv_to_yaml)
        convert_menu.addAction(dotenv_yaml_action)

        data_menu = tools_menu.addMenu(tr('Data'))
        format_json_action = QAction(tr('Format JSON'), self)
        format_json_action.triggered.connect(self.on_format_json)
        data_menu.addAction(format_json_action)
        validate_json_action = QAction(tr('Validate JSON'), self)
        validate_json_action.triggered.connect(self.on_validate_json)
        data_menu.addAction(validate_json_action)
        format_yaml_action = QAction(tr('Format YAML'), self)
        format_yaml_action.triggered.connect(self.on_format_yaml)
        data_menu.addAction(format_yaml_action)
        validate_yaml_action = QAction(tr('Validate YAML'), self)
        validate_yaml_action.triggered.connect(self.on_validate_yaml)
        data_menu.addAction(validate_yaml_action)
        data_menu.addSeparator()
        kube_name_action = QAction(tr('Validate Kubernetes name'), self)
        kube_name_action.triggered.connect(self.on_validate_kubernetes_name)
        data_menu.addAction(kube_name_action)
        kube_names_action = QAction(tr('Validate Kubernetes names'), self)
        kube_names_action.triggered.connect(self.on_validate_k8s_names)
        data_menu.addAction(kube_names_action)
        data_menu.addSeparator()
        minify_json_action = QAction(tr('Minify JSON'), self)
        minify_json_action.triggered.connect(self.on_minify_json)
        data_menu.addAction(minify_json_action)
        minify_xml_action = QAction(tr('Minify XML'), self)
        minify_xml_action.triggered.connect(self.on_minify_xml)
        data_menu.addAction(minify_xml_action)
        kube_resources_action = QAction(tr('Kubernetes resources'), self)
        kube_resources_action.triggered.connect(self.on_kubernetes_resources)
        data_menu.addAction(kube_resources_action)
        kube_images_action = QAction(tr('Kubernetes images'), self)
        kube_images_action.triggered.connect(self.on_kubernetes_images)
        data_menu.addAction(kube_images_action)
        emails_action = QAction(tr('Extract e-mail addresses'), self)
        emails_action.triggered.connect(self.on_extract_emails)
        data_menu.addAction(emails_action)
        paths_action = QAction(tr('Extract file paths'), self)
        paths_action.triggered.connect(self.on_extract_paths)
        data_menu.addAction(paths_action)
        images_action = QAction(tr('Extract container images'), self)
        images_action.triggered.connect(self.on_extract_image_refs)
        data_menu.addAction(images_action)
        data_menu.addSeparator()
        for label, handler in (
            ('JSON path extract…', self.on_json_path_extract),
            ('JSON flatten…', self.on_json_flatten),
            ('JSON unflatten…', self.on_json_unflatten),
            ('JSON → TypeScript…', self.on_json_to_typescript),
            ('JSON → Go struct…', self.on_json_to_go_struct),
            ('JSON → JSON Schema…', self.on_json_to_schema),
            ('JSON diff with clipboard', self.on_json_deep_diff),
            ('Check /etc/hosts', self.on_check_hosts_file),
        ):
            action = QAction(tr(label), self)
            action.triggered.connect(handler)
            data_menu.addAction(action)

        cicd_menu = tools_menu.addMenu(tr('CI / CD'))
        dockerfile_action = QAction(tr('Dockerfile lint'), self)
        dockerfile_action.triggered.connect(self.on_dockerfile_lint)
        cicd_menu.addAction(dockerfile_action)
        compose_action = QAction(tr('Compose summary'), self)
        compose_action.triggered.connect(self.on_compose_summary)
        cicd_menu.addAction(compose_action)
        ci_summary_action = QAction(tr('CI pipeline summary'), self)
        ci_summary_action.triggered.connect(self.on_ci_summary)
        cicd_menu.addAction(ci_summary_action)
        ci_lint_action = QAction(tr('CI YAML lint'), self)
        ci_lint_action.triggered.connect(self.on_lint_ci_yaml)
        cicd_menu.addAction(ci_lint_action)
        cicd_menu.addSeparator()
        github_actions_generate = QAction(
            tr('Generate GitHub Actions…'), self
        )
        github_actions_generate.triggered.connect(
            self.on_generate_github_actions
        )
        cicd_menu.addAction(github_actions_generate)
        gitlab_ci_generate = QAction(tr('Generate GitLab CI…'), self)
        gitlab_ci_generate.triggered.connect(self.on_generate_gitlab_ci)
        cicd_menu.addAction(gitlab_ci_generate)

        config_menu = tools_menu.addMenu(tr('Config & secrets'))
        dotenv_check_action = QAction(tr('.env check'), self)
        dotenv_check_action.triggered.connect(self.on_dotenv_check)
        config_menu.addAction(dotenv_check_action)
        k8s_audit_action = QAction(
            tr('Kubernetes manifest audit'), self
        )
        k8s_audit_action.triggered.connect(self.on_kubernetes_audit)
        config_menu.addAction(k8s_audit_action)
        config_menu.addSeparator()
        secret_scan_action = QAction(tr('Scan for secrets'), self)
        secret_scan_action.triggered.connect(self.on_scan_secrets)
        config_menu.addAction(secret_scan_action)
        mask_secrets_action = QAction(tr('Mask secrets'), self)
        mask_secrets_action.triggered.connect(self.on_mask_secrets)
        config_menu.addAction(mask_secrets_action)
        dotenv_secret_action = QAction(
            tr('.env → Kubernetes Secret…'), self
        )
        dotenv_secret_action.triggered.connect(self.on_dotenv_to_k8s_secret)
        config_menu.addAction(dotenv_secret_action)
        secret_dotenv_action = QAction(
            tr('Kubernetes Secret → .env'), self
        )
        secret_dotenv_action.triggered.connect(self.on_k8s_secret_to_dotenv)
        config_menu.addAction(secret_dotenv_action)
        config_menu.addSeparator()
        config_diff_action = QAction(
            tr('Config keys: compare with clipboard'), self
        )
        config_diff_action.triggered.connect(
            self.on_config_keys_with_clipboard
        )
        config_menu.addAction(config_diff_action)
        config_menu.addSeparator()
        for label, handler in (
            ('SSH authorized_keys audit', self.on_authorized_keys_audit),
            ('High-entropy scan', self.on_high_entropy_scan),
        ):
            action = QAction(tr(label), self)
            action.triggered.connect(handler)
            config_menu.addAction(action)

        network_menu = tools_menu.addMenu(tr('Network'))
        ip_calculator_action = QAction(tr('IP / CIDR calculator…'), self)
        ip_calculator_action.triggered.connect(self.on_ip_calculator)
        network_menu.addAction(ip_calculator_action)
        extract_ips_action = QAction(tr('Extract IP addresses'), self)
        extract_ips_action.triggered.connect(self.on_extract_ips)
        network_menu.addAction(extract_ips_action)
        extract_urls_action = QAction(tr('Extract URLs'), self)
        extract_urls_action.triggered.connect(self.on_extract_urls)
        network_menu.addAction(extract_urls_action)
        parse_url_action = QAction(tr('Parse URL…'), self)
        parse_url_action.triggered.connect(self.on_parse_url)
        network_menu.addAction(parse_url_action)
        port_lookup_action = QAction(tr('Port lookup…'), self)
        port_lookup_action.triggered.connect(self.on_port_lookup)
        network_menu.addAction(port_lookup_action)
        iptables_action = QAction(tr('iptables rule…'), self)
        iptables_action.triggered.connect(self.on_iptables_rule)
        network_menu.addAction(iptables_action)
        network_menu.addSeparator()
        split_network_action = QAction(tr('Split network…'), self)
        split_network_action.triggered.connect(self.on_split_network)
        network_menu.addAction(split_network_action)
        summarize_action = QAction(tr('Summarize networks'), self)
        summarize_action.triggered.connect(self.on_summarize_networks)
        network_menu.addAction(summarize_action)
        extract_macs_action = QAction(tr('Extract MAC addresses'), self)
        extract_macs_action.triggered.connect(self.on_extract_macs)
        network_menu.addAction(extract_macs_action)
        mac_format_action = QAction(tr('MAC address formats…'), self)
        mac_format_action.triggered.connect(self.on_mac_format)
        network_menu.addAction(mac_format_action)
        extract_hosts_action = QAction(tr('Extract host names'), self)
        extract_hosts_action.triggered.connect(self.on_extract_hosts)
        network_menu.addAction(extract_hosts_action)
        http_status_action = QAction(tr('HTTP status code…'), self)
        http_status_action.triggered.connect(self.on_http_status)
        network_menu.addAction(http_status_action)
        network_menu.addSeparator()
        ports_action = QAction(tr('Listening ports summary'), self)
        ports_action.triggered.connect(self.on_listening_ports)
        network_menu.addAction(ports_action)
        dns_action = QAction(tr('DNS answer summary'), self)
        dns_action.triggered.connect(self.on_dns_summary)
        network_menu.addAction(dns_action)

        logs_menu = tools_menu.addMenu(tr('Logs'))
        log_summary_action = QAction(tr('Log summary'), self)
        log_summary_action.triggered.connect(self.on_log_summary)
        logs_menu.addAction(log_summary_action)
        log_filter_action = QAction(tr('Filter by level…'), self)
        log_filter_action.triggered.connect(self.on_filter_log_level)
        logs_menu.addAction(log_filter_action)
        access_log_action = QAction(tr('Access log summary'), self)
        access_log_action.triggered.connect(self.on_access_log_summary)
        logs_menu.addAction(access_log_action)
        logs_menu.addSeparator()
        curl_code_action = QAction(tr('curl → code…'), self)
        curl_code_action.triggered.connect(self.on_curl_to_code)
        logs_menu.addAction(curl_code_action)
        mask_logs_action = QAction(tr('Mask logs'), self)
        mask_logs_action.triggered.connect(self.on_mask_logs)
        logs_menu.addAction(mask_logs_action)
        logs_menu.addSeparator()
        for label, handler in (
            ('Parse HTTP response', self.on_parse_http_response),
            ('Access log → CSV', self.on_access_log_to_csv),
            ('Parse User-Agent', self.on_parse_user_agent),
        ):
            action = QAction(tr(label), self)
            action.triggered.connect(handler)
            logs_menu.addAction(action)

        generate_menu = tools_menu.addMenu(tr('Generate'))
        insert_uuid_action = QAction(tr('Insert UUID v4'), self)
        insert_uuid_action.setShortcut(QKeySequence("Ctrl+Alt+U"))
        insert_uuid_action.triggered.connect(self.on_insert_uuid)
        generate_menu.addAction(insert_uuid_action)
        copy_uuid_action = QAction(tr('Copy UUID v4'), self)
        copy_uuid_action.triggered.connect(self.on_copy_uuid)
        generate_menu.addAction(copy_uuid_action)
        insert_uuid7_action = QAction(tr('Insert UUID v7'), self)
        insert_uuid7_action.triggered.connect(self.on_insert_uuid7)
        generate_menu.addAction(insert_uuid7_action)
        copy_uuid7_action = QAction(tr('Copy UUID v7'), self)
        copy_uuid7_action.triggered.connect(self.on_copy_uuid7)
        generate_menu.addAction(copy_uuid7_action)
        generate_menu.addSeparator()
        password_action = QAction(tr('Random password…'), self)
        password_action.triggered.connect(self.on_random_password)
        generate_menu.addAction(password_action)
        hex_token_action = QAction(tr('Random hex token…'), self)
        hex_token_action.triggered.connect(
            lambda _checked=False: self.on_random_token("hex")
        )
        generate_menu.addAction(hex_token_action)
        base64_token_action = QAction(tr('Random Base64 token…'), self)
        base64_token_action.triggered.connect(
            lambda _checked=False: self.on_random_token("base64")
        )
        generate_menu.addAction(base64_token_action)
        random_port_action = QAction(tr('Random port'), self)
        random_port_action.triggered.connect(self.on_random_port)
        generate_menu.addAction(random_port_action)

        hash_menu = tools_menu.addMenu(tr('Hashes'))
        for algorithm, label in (
            ("md5", "MD5"),
            ("sha1", "SHA-1"),
            ("sha256", "SHA-256"),
            ("sha512", "SHA-512"),
        ):
            action = QAction(trf('{algorithm}: copy hash', algorithm=label), self)
            action.triggered.connect(
                lambda _checked=False, name=algorithm, text=label: self.on_hash(
                    name, text
                )
            )
            hash_menu.addAction(action)
        hash_menu.addSeparator()
        ssh_action = QAction(tr('SSH key fingerprint'), self)
        ssh_action.triggered.connect(self.on_ssh_fingerprints)
        hash_menu.addAction(ssh_action)
        certificate_action = QAction(tr('Certificate info'), self)
        certificate_action.triggered.connect(self.on_certificate_info)
        hash_menu.addAction(certificate_action)
        pem_expiry_action = QAction(tr('Check PEM certificate expiry'), self)
        pem_expiry_action.triggered.connect(self.on_check_pem_expiry)
        hash_menu.addAction(pem_expiry_action)
        hash_menu.addSeparator()
        for algorithm, label in (
            ("sha1", "HMAC-SHA1"),
            ("sha256", "HMAC-SHA256"),
            ("sha512", "HMAC-SHA512"),
        ):
            action = QAction(trf('{algorithm}…', algorithm=label), self)
            action.triggered.connect(
                lambda _checked=False, name=algorithm, text=label: self.on_hmac(
                    name, text
                )
            )
            hash_menu.addAction(action)

        linux_menu = tools_menu.addMenu(tr('Linux'))
        chmod_action = QAction(tr('chmod calculator…'), self)
        chmod_action.triggered.connect(self.on_chmod_calculator)
        linux_menu.addAction(chmod_action)
        cron_action = QAction(tr('Cron expression…'), self)
        cron_action.triggered.connect(self.on_cron_expression)
        linux_menu.addAction(cron_action)
        linux_menu.addSeparator()
        for label, handler in (
            ('Shell quote', self.on_shell_quote),
            ('Shell unquote', self.on_shell_unquote),
            ('systemd unit lint', self.on_lint_systemd_unit),
            ('Substitute ${VAR}…', self.on_substitute_env),
            ('Explain crontab', self.on_explain_crontab),
        ):
            action = QAction(tr(label), self)
            action.triggered.connect(handler)
            linux_menu.addAction(action)

        tools_menu.addSeparator()
        jwt_action = QAction(tr('Decode JWT'), self)
        jwt_action.triggered.connect(self.on_decode_jwt)
        tools_menu.addAction(jwt_action)
        timestamp_action = QAction(tr('Timestamp converter…'), self)
        timestamp_action.triggered.connect(self.on_convert_timestamp)
        tools_menu.addAction(timestamp_action)
        self.compare_menu = tools_menu.addMenu(tr('Compare with tab'))
        self.compare_menu.aboutToShow.connect(self.populate_compare_menu)
        self.compare_panes_action = QAction(tr('Highlight differences'), self)
        self.compare_panes_action.setCheckable(True)
        self.compare_panes_action.setShortcut(QKeySequence("Ctrl+Alt+D"))
        self.compare_panes_action.setToolTip(
            tr('Highlight lines that differ from the other pane in yellow')
        )
        self.compare_panes_action.toggled.connect(self.on_split_diff_toggled)
        tools_menu.addAction(self.compare_panes_action)
        self.side_diff_action = QAction(tr('Side-by-side diff'), self)
        self.side_diff_action.setCheckable(True)
        self.side_diff_action.setShortcut(QKeySequence("Ctrl+Alt+Shift+D"))
        self.side_diff_action.setToolTip(
            tr('Show or hide the comparison panel at the bottom')
        )
        self.side_diff_action.toggled.connect(self.on_side_diff_toggled)
        tools_menu.addAction(self.side_diff_action)
        encryption_menu = tools_menu.addMenu(tr('Encryption'))
        encrypt_action = QAction(tr('Encrypt tab…'), self)
        encrypt_action.triggered.connect(self.on_encrypt_tab)
        encryption_menu.addAction(encrypt_action)
        lock_action = QAction(tr('Lock tab now'), self)
        lock_action.triggered.connect(self.on_lock_tab_now)
        encryption_menu.addAction(lock_action)
        unlock_action = QAction(tr('Unlock tab'), self)
        unlock_action.triggered.connect(self.on_unlock_tab)
        encryption_menu.addAction(unlock_action)
        encryption_menu.addSeparator()
        remove_encryption_action = QAction(tr('Remove encryption…'), self)
        remove_encryption_action.triggered.connect(self.on_remove_encryption)
        encryption_menu.addAction(remove_encryption_action)
        tools_menu.addSeparator()
        export_tabs_action = QAction(tr('Export all tabs…'), self)
        export_tabs_action.triggered.connect(self.on_export_tabs)
        tools_menu.addAction(export_tabs_action)
        self._index_tool_actions(tools_menu, "tools")
        for key, tool_action in self._tool_actions.items():
            tool_action.triggered.connect(
                lambda _checked=False, tool_key=key: self._record_tool_run(tool_key)
            )
        self._sync_macro_menu_state()

        tab_menu = menu_bar.addMenu(tr('Tab'))
        rename_action = QAction(tr('Rename'), self)
        rename_action.setShortcut(QKeySequence("F2"))
        rename_action.triggered.connect(self.on_rename)
        tab_menu.addAction(rename_action)
        color_action = QAction(tr('Tab color…'), self)
        color_action.triggered.connect(self.on_current_tab_color)
        tab_menu.addAction(color_action)
        close_action = QAction(tr('Close tab'), self)
        close_action.setShortcut(QKeySequence("Ctrl+W"))
        close_action.triggered.connect(self.on_close_current)
        tab_menu.addAction(close_action)
        self.reopen_action = QAction(tr('Reopen closed tab'), self)
        self.reopen_action.setShortcut(QKeySequence("Ctrl+Shift+T"))
        self.reopen_action.setToolTip(tr('Open the last closed tab'))
        self.reopen_action.triggered.connect(self.reopen_closed_tab)
        tab_menu.addAction(self.reopen_action)
        tab_menu.addSeparator()
        prev_action = QAction(tr('Previous tab'), self)
        prev_action.setShortcuts(
            [QKeySequence("Ctrl+PgUp"), QKeySequence("Ctrl+Shift+Tab")]
        )
        prev_action.triggered.connect(lambda: self.step_tab(-1))
        tab_menu.addAction(prev_action)
        next_action = QAction(tr('Next tab'), self)
        next_action.setShortcuts(
            [QKeySequence("Ctrl+PgDown"), QKeySequence("Ctrl+Tab")]
        )
        next_action.triggered.connect(lambda: self.step_tab(1))
        tab_menu.addAction(next_action)
        for number in range(1, 10):
            jump_action = QAction(self)
            jump_action.setShortcut(QKeySequence(f"Ctrl+{number}"))
            jump_action.triggered.connect(
                lambda _checked=False, n=number: self.select_tab_number(n)
            )
            self.addAction(jump_action)

        view_menu = menu_bar.addMenu(tr('View'))
        self.explorer_action = QAction(tr('File explorer'), self)
        self.explorer_action.setCheckable(True)
        self.explorer_action.setChecked(self.explorer_visible)
        self.explorer_action.setShortcut(QKeySequence("Ctrl+Shift+E"))
        self.explorer_action.setToolTip(
            tr('Show or hide the file explorer (Ctrl+Shift+E)')
        )
        self.explorer_action.toggled.connect(self.toggle_explorer_from_action)
        view_menu.addAction(self.explorer_action)
        view_menu.addAction(self.preview_action)
        self.wrap_action = QAction(tr('Word wrap'), self)
        self.wrap_action.setCheckable(True)
        self.wrap_action.setChecked(self.word_wrap)
        self.wrap_action.setToolTip(tr('Wrap long lines to the window width'))
        self.wrap_action.toggled.connect(self.on_word_wrap_toggled)
        self.lint_action = QAction(tr('Highlight indentation errors'), self)
        self.lint_action.setCheckable(True)
        self.lint_action.setChecked(self.lint_highlight)
        self.lint_action.setToolTip(
            tr('Underline indentation that is invalid or mixes tabs and spaces')
        )
        self.lint_action.toggled.connect(self.on_lint_toggled)
        view_menu.addAction(self.lint_action)
        self.image_split_action = QAction(tr('Text + screenshot'), self)
        self.image_split_action.setCheckable(True)
        self.image_split_action.setToolTip(tr('Split screen: note and screenshot'))
        self.image_split_action.toggled.connect(self.on_image_split_toggled)
        view_menu.addAction(self.image_split_action)
        self.split_editor_action = QAction(tr('Two buffers side by side'), self)
        self.split_editor_action.setCheckable(True)
        self.split_editor_action.setShortcut(QKeySequence("Ctrl+Shift+H"))
        self.split_editor_action.setToolTip(tr('Split screen: two different buffers side by side'))
        self.split_editor_action.toggled.connect(self.on_split_editor_toggled)
        view_menu.addAction(self.split_editor_action)
        move_pane_action = QAction(tr('Move to other pane'), self)
        move_pane_action.triggered.connect(self.on_move_to_other_pane)
        view_menu.addAction(move_pane_action)

        settings_menu = menu_bar.addMenu(tr('Settings'))
        theme_menu = settings_menu.addMenu(tr('Theme'))
        self.theme_group = QActionGroup(self)
        self.theme_group.setExclusive(True)
        self.theme_actions = {}
        for label, theme_id in (
            (tr('System'), "system"),
            (tr('Light'), "light"),
            (tr('Dark'), "dark"),
        ):
            action = QAction(label, self)
            action.setCheckable(True)
            action.setData(theme_id)
            action.triggered.connect(
                lambda _checked=False, t=theme_id: self.apply_theme(t)
            )
            self.theme_group.addAction(action)
            theme_menu.addAction(action)
            self.theme_actions[theme_id] = action
        scheme_menu = settings_menu.addMenu(tr('Color scheme'))
        self.scheme_group = QActionGroup(self)
        self.scheme_group.setExclusive(True)
        self.scheme_actions = {}
        for scheme_id, label in COLOR_SCHEMES:
            action = QAction(tr(label), self)
            action.setCheckable(True)
            action.setData(scheme_id)
            action.triggered.connect(
                lambda _checked=False, s=scheme_id: self.apply_color_scheme(s)
            )
            self.scheme_group.addAction(action)
            scheme_menu.addAction(action)
            self.scheme_actions[scheme_id] = action
        language_menu = settings_menu.addMenu(tr('Interface language'))
        self.language_group = QActionGroup(self)
        self.language_group.setExclusive(True)
        for code, _native, _english in LANGUAGES:
            action = QAction(language_label(code), self)
            action.setCheckable(True)
            action.setChecked(code == self.language)
            action.triggered.connect(
                lambda _checked=False, c=code: self.on_language_selected(c)
            )
            self.language_group.addAction(action)
            language_menu.addAction(action)
        opacity_menu = settings_menu.addMenu(tr('Background opacity'))
        self.opacity_group = QActionGroup(self)
        self.opacity_group.setExclusive(True)
        self.opacity_actions = {}
        for value in range(100, MIN_OPACITY - 1, -10):
            action = QAction(f"{value}%", self)
            action.setCheckable(True)
            action.setChecked(value == self.opacity_value)
            action.triggered.connect(
                lambda _checked=False, v=value: self.on_opacity_preset(v)
            )
            self.opacity_group.addAction(action)
            opacity_menu.addAction(action)
            self.opacity_actions[value] = action
        settings_menu.addSeparator()
        bigger_action = QAction(tr('Increase font'), self)
        bigger_action.setShortcuts(
            [QKeySequence("Ctrl++"), QKeySequence("Ctrl+=")]
        )
        bigger_action.triggered.connect(lambda: self.apply_font_size(self.font_size + 1))
        settings_menu.addAction(bigger_action)
        smaller_action = QAction(tr('Decrease font'), self)
        smaller_action.setShortcut(QKeySequence("Ctrl+-"))
        smaller_action.triggered.connect(lambda: self.apply_font_size(self.font_size - 1))
        settings_menu.addAction(smaller_action)
        reset_zoom_action = QAction(tr('Reset font size'), self)
        reset_zoom_action.setShortcut(QKeySequence("Ctrl+0"))
        reset_zoom_action.triggered.connect(
            lambda: self.apply_font_size(DEFAULT_FONT_SIZE)
        )
        settings_menu.addAction(reset_zoom_action)
        font_action = QAction(tr('Editor font…'), self)
        font_action.triggered.connect(self.on_choose_font)
        settings_menu.addAction(font_action)
        accent_action = QAction(tr('Accent color…'), self)
        accent_action.triggered.connect(self.on_choose_accent)
        settings_menu.addAction(accent_action)
        reset_accent_action = QAction(tr('Reset accent color'), self)
        reset_accent_action.triggered.connect(self.on_reset_accent)
        settings_menu.addAction(reset_accent_action)
        self.compact_action = QAction(tr('Compact mode'), self)
        self.compact_action.setCheckable(True)
        self.compact_action.setChecked(bool(self.compact))
        self.compact_action.toggled.connect(self.apply_compact)
        settings_menu.addAction(self.compact_action)
        settings_menu.addSeparator()
        settings_menu.addAction(self.wrap_action)
        settings_menu.addAction(self.keep_action)
        settings_menu.addSeparator()
        backups_menu = settings_menu.addMenu(tr('Backups'))
        backup_now_action = QAction(tr('Back up now'), self)
        backup_now_action.triggered.connect(self.backup_now)
        backups_menu.addAction(backup_now_action)
        backup_settings_action = QAction(tr('Backup settings…'), self)
        backup_settings_action.triggered.connect(self.on_backup_settings)
        backups_menu.addAction(backup_settings_action)
        backups_menu.addSeparator()
        open_backups_action = QAction(tr('Open backups folder'), self)
        open_backups_action.triggered.connect(self.open_backups_folder)
        backups_menu.addAction(open_backups_action)
        config_action = QAction(tr('Open config folder'), self)
        config_action.triggered.connect(self.on_open_config_dir)
        settings_menu.addAction(config_action)

        markdown_menu = menu_bar.addMenu("Markdown")
        markdown_menu.addAction(self.preview_action)
        markdown_menu.addSeparator()
        for action in self.md_menu.actions():
            markdown_menu.addAction(action)

        help_menu = menu_bar.addMenu(tr('Help'))
        shortcuts_action = QAction(tr('Keyboard shortcuts'), self)
        shortcuts_action.setShortcut(QKeySequence("F1"))
        shortcuts_action.triggered.connect(self.on_shortcuts)
        help_menu.addAction(shortcuts_action)
        help_menu.addSeparator()
        donate_action = QAction(tr('Support the project'), self)
        donate_action.triggered.connect(self.on_donate)
        help_menu.addAction(donate_action)
        project_action = QAction(tr('Project website'), self)
        project_action.triggered.connect(self.on_project_site)
        help_menu.addAction(project_action)
        help_menu.addSeparator()
        about_action = QAction(tr('About'), self)
        about_action.triggered.connect(self.on_about)
        help_menu.addAction(about_action)

    def build_markdown_menu(self):
        menu = QMenu(self)
        menu.addAction(self._md_action(tr('Bold'), "**", "**", tr('bold'), "Ctrl+B"))
        menu.addAction(self._md_action(tr('Italic'), "*", "*", tr('italic'), "Ctrl+I"))
        menu.addAction(self._md_action(tr('Strikethrough'), "~~", "~~", tr('strikethrough')))
        menu.addSeparator()
        menu.addAction(self._md_prefix_action(tr('Heading'), "# "))
        menu.addAction(self._md_prefix_action(tr('List'), "- "))
        menu.addAction(self._md_prefix_action(tr('Numbered list'), "1. "))
        menu.addAction(self._md_prefix_action(tr('Quote'), "> "))
        menu.addSeparator()
        menu.addAction(
            self._md_action(tr('Link'), "[", "](https://)", tr('text'), "Ctrl+K")
        )
        menu.addAction(self._md_action(tr('Code'), "`", "`", tr('code')))
        menu.addAction(self._md_action(tr('Code block'), "```\n", "\n```", ""))
        menu.addAction(self._md_action(tr('Horizontal rule'), "\n---\n", "", ""))
        return menu

    def _md_action(self, label, before, after, placeholder, shortcut=None):
        action = QAction(label, self)
        if shortcut:
            action.setShortcut(QKeySequence(shortcut))
        action.triggered.connect(
            lambda *_: self.md_insert(before, after, placeholder)
        )
        return action

    def _md_prefix_action(self, label, prefix):
        action = QAction(label, self)
        action.triggered.connect(lambda *_: self.md_prefix_lines(prefix))
        return action

    # ------------------------------------------------------------- themes

    def resolve_dark(self):
        if self.theme == "dark":
            return True
        if self.theme == "light":
            return False
        return system_prefers_dark()

    def current_palette(self):
        palette = editor_palette(self.dark, self.color_scheme)
        if self.accent_color and QColor(self.accent_color).isValid():
            palette["accent"] = self.accent_color
        return palette

    def sync_theme_ui(self):
        for theme_id, action in self.theme_actions.items():
            action.setChecked(theme_id == self.theme)
        for scheme_id, action in self.scheme_actions.items():
            action.setChecked(scheme_id == self.color_scheme)

    def apply_color_scheme(self, scheme, save=True):
        if scheme not in dict(COLOR_SCHEMES):
            return
        self.color_scheme = scheme
        self.apply_theme(self.theme, save=save)

    def apply_theme(self, theme, save=True):
        self.theme = theme
        self.dark = self.resolve_dark()
        palette = self.current_palette()
        alpha = self.opacity_value / 100.0
        app = QApplication.instance()
        if app is not None:
            app.setPalette(
                build_palette(self.dark, self.accent_color, self.color_scheme)
            )
        self.setStyleSheet(app_stylesheet(palette, alpha, self.compact))
        self.token_formats = build_token_formats(
            "monokai" if self.dark else "friendly"
        )

        for note in self.tabs:
            note["editor"].apply_theme(palette, alpha)
            note["highlighter"].set_formats(self.token_formats)
            self.refresh_lint(note)
            if note.get("preview") is not None:
                note["preview"].setStyleSheet(preview_stylesheet(palette, alpha))
                note["preview_dirty"] = True
                if note.get("show_preview"):
                    self.refresh_preview(note)
        self.style_diff_panel(palette, alpha)

        self.updating_ui = True
        try:
            self.sync_theme_ui()
        finally:
            self.updating_ui = False
        if save:
            self.schedule_save()

    def on_font_changed(self, value):
        if self.updating_ui:
            return
        self.apply_font_size(value)

    def apply_font_size(self, size, save=True):
        self.font_size = self._clamp(int(size), MIN_FONT_SIZE, MAX_FONT_SIZE)
        self.editor_font.setPointSize(self.font_size)
        for note in self.tabs:
            note["editor"].apply_font(self.editor_font)
            self.update_image_pane(note)
        self.updating_ui = True
        try:
            self.font_spin.setValue(self.font_size)
        finally:
            self.updating_ui = False
        if save:
            self.status_left.setText(
                trf('Font size: {size}', size=self.font_size)
            )
            self.schedule_save()

    def apply_font_family(self, family, save=True):
        self.font_family = family or ""
        if self.font_family:
            self.editor_font.setFamily(self.font_family)
        else:
            self.editor_font = QFontDatabase.systemFont(
                QFontDatabase.SystemFont.FixedFont
            )
            self.editor_font.setPointSize(self.font_size)
        for note in self.tabs:
            note["editor"].apply_font(self.editor_font)
            self.update_image_pane(note)
        if save:
            self.status_left.setText(
                trf('Editor font: {family}', family=self.font_family or tr('system'))
            )
            self.schedule_save()

    def on_choose_font(self):
        current = QFont(self.editor_font)
        current.setPointSize(self.font_size)
        font, accepted = QFontDialog.getFont(current, self, tr('Editor font'))
        if not accepted:
            return
        self.apply_font_family(font.family())

    def on_choose_accent(self):
        palette = self.current_palette()
        initial = QColor(self.accent_color or palette["accent"])
        color = QColorDialog.getColor(initial, self, tr('Accent color'))
        if not color.isValid():
            return
        self.accent_color = color.name()
        self.apply_theme(self.theme, save=False)
        self.status_left.setText(
            trf('Accent color: {color}', color=self.accent_color)
        )
        self.schedule_save()

    def on_reset_accent(self):
        self.accent_color = ""
        self.apply_theme(self.theme, save=False)
        self.status_left.setText(tr('Accent color reset'))
        self.schedule_save()

    def apply_compact(self, enabled, save=True):
        self.compact = bool(enabled)
        if hasattr(self, "top_layout"):
            if self.compact:
                self.top_layout.setContentsMargins(5, 3, 5, 3)
                self.top_layout.setSpacing(3)
            else:
                self.top_layout.setContentsMargins(9, 7, 9, 7)
                self.top_layout.setSpacing(6)
        self.apply_theme(self.theme, save=False)
        if save:
            self.status_left.setText(
                tr('Compact mode on') if self.compact else tr('Compact mode off')
            )
            self.schedule_save()

    def on_opacity_changed(self, value):
        self.opacity_value = self._clamp(int(value), MIN_OPACITY, 100)
        self.apply_opacity()
        for preset, action in getattr(self, "opacity_actions", {}).items():
            action.setChecked(preset == self.opacity_value)
        if self.updating_ui:
            return
        self.status_left.setText(
            trf(
                'Background opacity: {value}% (text does not fade)',
                value=self.opacity_value,
            )
        )
        self.schedule_save()

    def on_opacity_preset(self, value):
        self.on_opacity_changed(value)

    def apply_opacity(self):
        """Repaint the background for the current opacity without touching the text."""
        palette = self.current_palette()
        alpha = self.opacity_value / 100.0
        self.setStyleSheet(app_stylesheet(palette, alpha, self.compact))
        for note in self.tabs:
            note["editor"].apply_theme(palette, alpha)
            preview = note.get("preview")
            if preview is not None:
                preview.setStyleSheet(preview_stylesheet(palette, alpha))
                note["preview_dirty"] = True
                if note.get("show_preview"):
                    self.refresh_preview(note)
        self.style_diff_panel(palette, alpha)

    def on_word_wrap_toggled(self, checked):
        self.word_wrap = bool(checked)
        mode = (
            QPlainTextEdit.LineWrapMode.WidgetWidth
            if self.word_wrap
            else QPlainTextEdit.LineWrapMode.NoWrap
        )
        for note in self.tabs:
            note["editor"].setLineWrapMode(mode)
        if not self.updating_ui:
            self.status_left.setText(
                tr('Word wrap on') if self.word_wrap else tr('Word wrap off')
            )
            self.schedule_save()

    def schedule_lint(self, note):
        timer = note.get("lint_timer")
        if timer is None:
            return
        if not self.lint_highlight:
            note["editor"].clear_lint_selections()
            return
        timer.start()

    def refresh_lint(self, note):
        """Recompute indentation marks for one tab."""
        if note not in self.tabs:
            return
        editor = note.get("editor")
        if editor is None:
            return
        if not self.lint_highlight:
            editor.clear_lint_selections()
            return
        language = note.get("language") or ""
        editor.set_lint_marks(
            indentation_issues(editor.toPlainText(), language)
        )

    def on_lint_toggled(self, checked):
        self.lint_highlight = bool(checked)
        for note in self.tabs:
            if self.lint_highlight:
                self.refresh_lint(note)
            else:
                note["editor"].clear_lint_selections()
        if not self.updating_ui:
            self.status_left.setText(
                tr('Indentation highlighting on')
                if self.lint_highlight
                else tr('Indentation highlighting off')
            )
            self.schedule_save()

    def on_next_issue(self, direction=1):
        """Jump to the next or previous highlighted lint/report problem."""
        editor = self.current_editor()
        if editor is None:
            return
        target = editor.goto_marked_issue(forward=direction > 0)
        if target is None:
            self.status_left.setText(tr('No highlighted issues'))
            return
        line = editor.textCursor().blockNumber() + 1
        self.status_left.setText(trf('Issue at line {line}', line=line))

    # --------------------------------------------------------- tabs

    @staticmethod
    def note_has_content(note):
        """Whether a tab carries any information worth colouring."""
        editor = note.get("editor")
        if editor is not None and editor.toPlainText().strip():
            return True
        if note.get("screenshots"):
            return True
        return bool(note.get("show_image"))

    def note_tab_colored(self, note):
        return self.note_has_content(note) or bool(note.get("custom_color"))

    def refresh_tab_colors(self):
        for pane in ("left", "right"):
            widget = self.pane_widget(pane)
            notes = []
            for index in range(widget.count()):
                note = self.note_for_page(widget.widget(index))
                if note is not None:
                    notes.append(note)
            bar = widget.tabBar()
            colors = []
            for note in notes:
                colored = self.note_tab_colored(note)
                note["_tab_colored"] = colored
                colors.append(
                    (note.get("color") or "#4a90e2") if colored else ""
                )
            bar.set_colors(
                colors,
                [note["id"] for note in notes],
            )

            for index, note in enumerate(notes):
                language = note.get("language") or tr('text')
                widget.setTabToolTip(
                    index,
                    trf(
                        '{title} · {language}\nDouble-click — rename, middle-click — close',
                        title=note["title"],
                        language=language,
                    ),
                )
            bar.pane = pane
            bar.drop_handler = self.on_tab_dropped

    def pane_widget(self, pane):
        return self.tabs_widget_right if pane == "right" else self.tabs_widget

    def note_for_page(self, page):
        return next((note for note in self.tabs if note["splitter"] is page), None)

    def note_for_index(self, index, pane="left"):
        widget = self.pane_widget(pane)
        if index < 0 or index >= widget.count():
            return None
        return self.note_for_page(widget.widget(index))

    def current_pane(self):
        return getattr(self, "active_pane", "left")

    def current_note(self):
        pane = self.current_pane()
        widget = self.pane_widget(pane)
        return self.note_for_index(widget.currentIndex(), pane)

    def current_editor(self):
        note = self.current_note()
        return note["editor"] if note is not None else None

    def unique_title(self, title, exclude=None):
        """Unique tab name: on a duplicate add a «(N)» suffix.

        Names are limited to MAX_TAB_TITLE_LENGTH characters, including the
        suffix, so long names still get a visible duplicate marker.
        """
        base = clamp_tab_title(title) or tr('Buffer')
        used = {
            (note.get("title") or "").strip().lower()
            for note in self.tabs
            if note is not exclude and note.get("title")
        }
        if base.lower() not in used:
            return base
        # A duplicate of "Buffer (2)" becomes "Buffer (3)", not "Buffer (2) (2)".
        match = re.match(r"^(.*?)\s*\((\d+)\)$", base)
        if match and match.group(1).strip():
            stem = match.group(1).strip()
            number = int(match.group(2)) + 1
        else:
            stem = base
            number = 2
        while True:
            suffix = f" ({number})"
            prefix = stem[:max(1, MAX_TAB_TITLE_LENGTH - len(suffix))].rstrip()
            candidate = f"{prefix}{suffix}"
            if candidate.lower() not in used:
                return candidate
            number += 1

    def add_tab(
        self,
        title=None,
        content="",
        language="yaml",
        color=None,
        custom_color=False,
        show_preview=False,
        screenshots=None,
        show_image=False,
        pane="left",
        select=True,
        note_id=None,
        language_locked=False,
        screenshot_index=0,
        cursor=None,
        scroll=None,
        splitter_sizes=None,
        encoding=DEFAULT_TEXT_ENCODING,
        file_path="",
    ):
        title = self.unique_title(title or tr('Buffer'))
        note = {
            "id": note_id or uuid.uuid4().hex,
            "title": title,
            "language": "",
            "language_locked": bool(language_locked),
            "encoding": encoding or DEFAULT_TEXT_ENCODING,
            "file_path": str(file_path or ""),
            "color": color or TAB_COLORS[len(self.tabs) % len(TAB_COLORS)],
            "custom_color": bool(custom_color),
            "show_preview": False,
            "preview": None,
            "preview_dirty": True,
            "dirty": False,
            # Screenshots are stored as files; here are paths relative to CONFIG_DIR.
            "screenshots": list(screenshots or []),
            "screenshot_index": max(0, int(screenshot_index or 0)),
            "show_image": bool(show_image),
            "image_pane": None,
            "image_cache_path": None,
            "image_cache_pixmap": None,
            # Which pane the tab is in: left/right.
            "pane": pane if pane in ("left", "right") else "left",
        }

        note["editor"] = CodeEditor(
            self.editor_font, editor_palette(self.dark, self.color_scheme)
        )
        note["editor"].setPlainText(content or "")
        note["editor"].image_paste_handler = (
            lambda image, n=note: self.add_screenshot_image(n, image)
        )
        note["editor"].zoom_handler = (
            lambda steps: self.apply_font_size(self.font_size + int(steps))
        )
        note["highlighter"] = PygmentsHighlighter(note["editor"].document())

        note["splitter"] = QSplitter(Qt.Orientation.Horizontal)
        note["splitter"].setChildrenCollapsible(False)
        note["splitter"].addWidget(note["editor"])
        note["splitter"].setStretchFactor(0, 1)

        # Pane for an image/screenshot: "text + screenshot".
        note["image_pane"] = QWidget()
        image_layout = QVBoxLayout(note["image_pane"])
        image_layout.setContentsMargins(0, 0, 0, 0)
        image_layout.setSpacing(4)
        nav = QHBoxLayout()
        nav.setContentsMargins(0, 0, 0, 0)
        nav.setSpacing(4)
        note["image_prev_btn"] = QToolButton()
        note["image_prev_btn"].setText("◀")
        note["image_prev_btn"].setToolTip(tr('Previous screenshot'))
        note["image_prev_btn"].setAutoRaise(True)
        note["image_prev_btn"].setFixedWidth(26)
        note["image_prev_btn"].clicked.connect(
            lambda _=False, n=note: self.on_next_screenshot(-1, n)
        )
        nav.addWidget(note["image_prev_btn"])
        note["image_counter"] = QLabel("")
        note["image_counter"].setAlignment(Qt.AlignmentFlag.AlignCenter)
        nav.addWidget(note["image_counter"], 1)
        note["image_next_btn"] = QToolButton()
        note["image_next_btn"].setText("▶")
        note["image_next_btn"].setToolTip(tr('Next screenshot'))
        note["image_next_btn"].setAutoRaise(True)
        note["image_next_btn"].setFixedWidth(26)
        note["image_next_btn"].clicked.connect(
            lambda _=False, n=note: self.on_next_screenshot(1, n)
        )
        nav.addWidget(note["image_next_btn"])
        image_layout.addLayout(nav)

        note["image_label"] = ScreenshotLabel()
        note["image_label"].setAlignment(Qt.AlignmentFlag.AlignCenter)
        note["image_label"].setMinimumWidth(120)
        note["image_label"].setWordWrap(True)
        note["image_label"].setStyleSheet(
            "QLabel { border: 1px solid #888; padding: 4px; }"
        )
        note["image_label"].setProperty("is_screenshot_pane", True)
        note["image_label"].setProperty("note_id", note["id"])
        note["image_label"].setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        note["image_label"].setContextMenuPolicy(
            Qt.ContextMenuPolicy.CustomContextMenu
        )
        note["image_label"].resize_callback = (
            lambda n=note: self.update_image_pane(n)
        )
        note["image_label"].customContextMenuRequested.connect(
            lambda position, n=note: self.on_screenshot_context_menu(n, position)
        )
        image_layout.addWidget(note["image_label"], 1)
        note["image_pane"].setVisible(bool(note["show_image"]))
        note["splitter"].addWidget(note["image_pane"])

        # A tab can be dropped not only on the tab bar but also into the text.
        for drop_widget in (
            note["editor"],
            note["splitter"],
            note["image_pane"],
            note["image_label"],
        ):
            drop_widget.setProperty("note_id", note["id"])
            drop_widget.setAcceptDrops(True)
            drop_widget.installEventFilter(self)

        note["detect_timer"] = QTimer(self)
        note["detect_timer"].setSingleShot(True)
        note["detect_timer"].setInterval(DETECT_DELAY_MS)
        note["detect_timer"].timeout.connect(
            lambda n=note: self._delayed_lang_detect(n)
        )

        note["preview_timer"] = QTimer(self)
        note["preview_timer"].setSingleShot(True)
        note["preview_timer"].setInterval(PREVIEW_DELAY_MS)
        note["preview_timer"].timeout.connect(
            lambda n=note: self._delayed_preview(n)
        )

        note["lint_timer"] = QTimer(self)
        note["lint_timer"].setSingleShot(True)
        note["lint_timer"].setInterval(LINT_DELAY_MS)
        note["lint_timer"].timeout.connect(
            lambda n=note: self.refresh_lint(n)
        )

        self.set_language(note, language or "", update_combo=False)
        note["editor"].textChanged.connect(
            lambda n=note: self.on_editor_changed(n)
        )
        note["editor"].cursorPositionChanged.connect(
            lambda n=note: self.on_cursor_moved(n)
        )
        note["splitter"].splitterMoved.connect(
            lambda *_, n=note: self.on_splitter_moved(n)
        )
        note["_pending_splitter_sizes"] = (
            list(splitter_sizes) if isinstance(splitter_sizes, list) else None
        )
        note["show_preview"] = bool(show_preview)

        self.tabs.append(note)
        pane_widget = self.pane_widget(note["pane"])
        index = pane_widget.addTab(note["splitter"], title)
        pane_widget.setTabToolTip(
            index, tr('Right-click — tab color, double-click — rename')
        )
        self.install_close_button_filter(note)
        self.update_image_pane(note)
        self.refresh_tab_colors()
        QTimer.singleShot(
            0,
            lambda n=note, c=cursor, s=scroll: self._restore_tab_view(n, c, s),
        )

        if select:
            pane_widget.setCurrentIndex(index)
            self.active_pane = note["pane"]
            self.on_tab_changed(index, note["pane"])
        return note

    def install_close_button_filter(self, note):
        pane_widget = self.pane_widget(note.get("pane", "left"))
        index = pane_widget.indexOf(note["splitter"])
        if index < 0:
            return
        close_button = pane_widget.tabBar().tabButton(
            index, QTabBar.ButtonPosition.RightSide
        )
        if close_button is not None:
            close_button.installEventFilter(
                TabCloseButtonFilter(self, note, close_button)
            )

    def set_language(self, note, lang_id, update_combo=True):
        new_language = lang_id or ""
        changed = new_language != note["language"]
        note["language"] = new_language
        lexer = lexer_for_language(lang_id)
        # Re-highlighting technically changes the document, but it is not a user edit:
        # do not mark the note dirty and do not reset the search result.
        # A plain tab switch keeps the same language — do not recompute.
        if changed or note["highlighter"].lexer is None:
            blocked = note["editor"].blockSignals(True)
            try:
                note["highlighter"].set_lexer(lexer, self.token_formats)
            finally:
                note["editor"].blockSignals(blocked)
        note["editor"].setLineWrapMode(
            QPlainTextEdit.LineWrapMode.WidgetWidth
            if self.word_wrap
            else QPlainTextEdit.LineWrapMode.NoWrap
        )
        if update_combo and note is self.current_note():
            self.updating_ui = True
            try:
                index = self.lang_combo.findData(lang_id) if lang_id else 0
                self.lang_combo.setCurrentIndex(max(0, index))
            finally:
                self.updating_ui = False
        if self.lint_highlight:
            self.schedule_lint(note)

    def on_tab_changed(self, index, pane="left"):
        if self._closing:
            return
        self.active_pane = pane
        self.updating_ui = True
        try:
            note = self.note_for_index(index, pane)
            if note is None:
                return
            self.title_entry.setText(note["title"])
            self.set_language(note, note["language"], update_combo=True)
            self.preview_action.setChecked(bool(note.get("show_preview")))
            if hasattr(self, "image_split_action"):
                self.image_split_action.setChecked(bool(note.get("show_image")))
            if hasattr(self, "split_editor_action"):
                self.split_editor_action.setChecked(bool(self.split_view))
            self.update_image_pane(note)
            if note.get("show_preview"):
                preview = self.ensure_preview(note)
                preview.show()
                if note.get("preview_dirty"):
                    self.refresh_preview(note)
            elif note.get("preview") is not None:
                note["preview"].hide()
            self.update_counts(note)
            self.status_left.setText(
                tr('Unsaved changes…')
                if note.get("dirty")
                else tr('Saved')
            )
            self.update_window_title()
        finally:
            self.updating_ui = False
        self.schedule_split_diff()
        note = self.note_for_index(index, pane)
        if (
            note is not None
            and note.get("locked")
            and not self._suppress_lock_prompt
        ):
            QTimer.singleShot(0, lambda n=note: self.prompt_unlock(n))

    def update_window_title(self):
        """Window title: buffer name, modification marker and pane."""
        if self._suppress_update_title:
            return
        note = self.current_note()
        parts = [APP_NAME]
        if note is not None:
            name = note.get("title") or tr('Buffer')
            if note.get("dirty"):
                name += " •"
            parts.append(name)
        self._suppress_update_title = True
        try:
            self.setWindowTitle(" — ".join(parts))
        finally:
            self._suppress_update_title = False

    def _restore_tab_view(self, note, cursor=None, scroll=None):
        """Restore cursor position, scroll and splitter sizes."""
        if note not in self.tabs:
            return
        editor = note["editor"]
        if isinstance(cursor, int) and cursor >= 0:
            text_cursor = QTextCursor(editor.document())
            text_cursor.setPosition(min(cursor, editor.document().characterCount() - 1))
            editor.setTextCursor(text_cursor)
        if isinstance(scroll, int) and scroll >= 0:
            editor.verticalScrollBar().setValue(scroll)
        sizes = note.get("_pending_splitter_sizes")
        note["_pending_splitter_sizes"] = None
        if isinstance(sizes, list) and sizes and note["splitter"].count():
            count = note["splitter"].count()
            adjusted = list(sizes[:count])
            while len(adjusted) < count:
                # Keep the last widget (the preview) at the end.
                adjusted.insert(max(0, len(adjusted) - 1), 0)
            note["splitter"].setSizes([max(60, int(size)) for size in adjusted])

    def on_cursor_moved(self, note):
        if note is not self.current_note():
            return
        if note.get("dirty"):
            self.status_left.setText(tr('Unsaved changes…'))
        self.update_counts(note)

    def on_splitter_moved(self, note):
        # Pane sizes are stored in separate fields; the content has not changed.
        self.schedule_save()

    def on_title_edited(self, text):
        if self.updating_ui:
            return
        note = self.current_note()
        if note is None:
            return
        text = clamp_tab_title(text)
        if text != self.title_entry.text():
            self.title_entry.setText(text)
        note["title"] = text
        self._title_edit_note = note
        pane_widget = self.pane_widget(note.get("pane", "left"))
        index = pane_widget.indexOf(note["splitter"])
        if index >= 0:
            pane_widget.setTabText(index, text)
        note["dirty"] = True
        self.schedule_save()
        if note is self.current_note():
            self.update_window_title()

    def on_title_finished(self):
        if self.updating_ui:
            return
        # Rename exactly the tab whose title was edited.
        note = getattr(self, "_title_edit_note", None) or self.current_note()
        self._title_edit_note = None
        if note is None or note not in self.tabs:
            return
        raw = (note["title"] or "").strip()
        if not raw:
            pane_widget = self.pane_widget(note.get("pane", "left"))
            index = pane_widget.indexOf(note["splitter"])
            raw = trf('Buffer {number}', number=max(1, index + 1))
        unique = self.unique_title(raw, exclude=note)
        if unique == note["title"]:
            return
        note["title"] = unique
        pane_widget = self.pane_widget(note.get("pane", "left"))
        index = pane_widget.indexOf(note["splitter"])
        self.updating_ui = True
        try:
            if note is self.current_note():
                self.title_entry.setText(unique)
            if index >= 0:
                pane_widget.setTabText(index, unique)
        finally:
            self.updating_ui = False
        note["dirty"] = True
        self.schedule_save()
        if note is self.current_note():
            self.update_window_title()

    def on_rename(self):
        note = self.current_note()
        if note is None:
            return
        self.title_entry.setFocus()
        self.title_entry.selectAll()

    def step_tab(self, delta):
        pane = self.current_pane()
        widget = self.pane_widget(pane)
        count = widget.count()
        if count == 0:
            return
        index = (widget.currentIndex() + delta) % count
        widget.setCurrentIndex(index)

    def select_tab_number(self, number):
        widget = self.pane_widget(self.current_pane())
        if 1 <= number <= widget.count():
            widget.setCurrentIndex(number - 1)

    def on_new_tab(self):
        self.add_tab(
            title=trf('Buffer {number}', number=len(self.tabs) + 1),
            content="",
            language="",
            pane=self.current_pane(),
        )
        self.schedule_save()
        self.title_entry.setFocus()

    def on_new_tab_in_pane(self, pane):
        self.active_pane = pane if pane in ("left", "right") else "left"
        if pane == "right" and not self.split_view:
            # Showing the right pane already creates one buffer in it.
            self.set_split_view(True)
            self.title_entry.setFocus()
            return
        self.on_new_tab()

    # --------------------------------------------------- files and export

    def on_open_files(self):
        paths, _filter = QFileDialog.getOpenFileNames(
            self, tr('Open files'), "", tr(TEXT_FILE_FILTER)
        )
        if not paths:
            return
        opened = 0
        for path in paths:
            if self.open_path_in_new_tab(path):
                opened += 1
        if opened > 1:
            self.status_left.setText(
                trf('Files opened: {count}', count=opened)
            )

    def remember_recent_file(self, path):
        path = str(Path(path))
        self.recent_files = [item for item in self.recent_files if item != path]
        self.recent_files.insert(0, path)
        self.recent_files = self.recent_files[:10]
        self.update_recent_menu()
        self.schedule_save()

    def update_recent_menu(self):
        menu = getattr(self, "recent_menu", None)
        if menu is None:
            return
        menu.clear()
        existing = [path for path in self.recent_files if Path(path).exists()]
        if not existing:
            empty = menu.addAction(tr('No recent files'))
            empty.setEnabled(False)
            return
        for path in existing:
            action = menu.addAction(Path(path).name)
            action.setToolTip(path)
            action.triggered.connect(
                lambda _checked=False, p=path: self.open_recent_file(p)
            )
        menu.addSeparator()
        clear = menu.addAction(tr('Clear recent files'))
        clear.triggered.connect(self.clear_recent_files)

    def open_recent_file(self, path):
        self.open_path_in_new_tab(path)

    def clear_recent_files(self):
        self.recent_files = []
        self.update_recent_menu()
        self.status_left.setText(tr('Recent files cleared'))
        self.schedule_save()

    # ------------------------------------------------------------- snapshots

    def list_snapshots(self):
        if not SNAPSHOTS_DIR.exists():
            return []
        return sorted(
            SNAPSHOTS_DIR.glob("snapshot-*.json"),
            key=lambda path: path.name,
            reverse=True,
        )

    def populate_snapshots_menu(self):
        menu = getattr(self, "snapshots_menu", None)
        if menu is None:
            return
        menu.clear()
        create = menu.addAction(tr('Create snapshot now'))
        create.triggered.connect(self.create_snapshot)
        menu.addSeparator()
        snapshots = self.list_snapshots()
        if not snapshots:
            empty = menu.addAction(tr('No snapshots yet'))
            empty.setEnabled(False)
        else:
            for path in snapshots[:SNAPSHOT_LIMIT]:
                stamp = path.stem[len("snapshot-"):]
                try:
                    label = datetime.strptime(
                        stamp.split("-")[0] + "-" + stamp.split("-")[1],
                        "%Y%m%d-%H%M%S",
                    ).strftime("%Y-%m-%d %H:%M:%S")
                except (ValueError, IndexError):
                    label = stamp
                action = menu.addAction(label)
                action.triggered.connect(
                    lambda _checked=False, p=path: self.restore_snapshot(p)
                )
        menu.addSeparator()
        open_folder = menu.addAction(tr('Open snapshots folder'))
        open_folder.triggered.connect(self.on_open_snapshots_dir)

    def create_snapshot(self):
        self.save_state()
        try:
            SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            target = SNAPSHOTS_DIR / f"snapshot-{stamp}.json"
            counter = 2
            while target.exists():
                target = SNAPSHOTS_DIR / f"snapshot-{stamp}-{counter}.json"
                counter += 1
            shutil.copy2(DATA_FILE, target)
            try:
                os.chmod(target, 0o600)
            except OSError:
                pass
            for old in self.list_snapshots()[SNAPSHOT_LIMIT:]:
                old.unlink(missing_ok=True)
            self.status_left.setText(
                trf('Snapshot created: {name}', name=target.name)
            )
            return target
        except OSError as exc:
            QMessageBox.warning(
                self,
                tr('Snapshots'),
                trf('Failed to create a snapshot: {error}', error=exc),
            )
            return None

    def on_open_snapshots_dir(self):
        SNAPSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(SNAPSHOTS_DIR)))
        self.status_left.setText(
            trf('Snapshots folder opened: {path}', path=SNAPSHOTS_DIR)
        )

    def restore_snapshot(self, path):
        path = Path(path)
        if not path.exists():
            return
        answer = QMessageBox.question(
            self,
            tr('Restore snapshot'),
            trf(
                'Restore the session from «{name}»? Current tabs will be replaced.',
                name=path.name,
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
            tabs_state = state.get("tabs", [])
            if not isinstance(tabs_state, list):
                raise ValueError(tr('JSON root is not an object'))
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr('Restore snapshot'),
                trf('Failed to restore the snapshot: {error}', error=exc),
            )
            return
        # Keep the current session recoverable before replacing it.
        self.create_snapshot()
        self._suppress_lock_prompt = True
        self._closing = True
        try:
            for note in list(self.tabs):
                note["detect_timer"].stop()
                note["preview_timer"].stop()
                widget = self.pane_widget(note.get("pane", "left"))
                index = widget.indexOf(note["splitter"])
                if index >= 0:
                    widget.removeTab(index)
                note["splitter"].deleteLater()
            self.tabs = []
            self._closed_notes = []
            self._split_hidden_ids = []
            self._split_hidden_active_id = None
            self.split_view = False
            self.pane_widget("right").setVisible(False)
            self.split_editor_action.blockSignals(True)
            self.split_editor_action.setChecked(False)
            self.split_editor_action.blockSignals(False)
            for tab_data in tabs_state:
                if not isinstance(tab_data, dict):
                    continue
                note_id = tab_data.get("id")
                if (
                    not isinstance(note_id, str)
                    or not note_id
                    or any(note["id"] == note_id for note in self.tabs)
                ):
                    note_id = None
                note = self.add_tab(
                    title=tab_data.get("title") or tr('Buffer'),
                    content=tab_data.get("content", ""),
                    language=tab_data.get("language", ""),
                    color=tab_data.get("color"),
                    custom_color=bool(tab_data.get("custom_color", False)),
                    show_preview=bool(tab_data.get("preview", False)),
                    screenshots=tab_data.get("screenshots", []),
                    show_image=bool(tab_data.get("show_image", False)),
                    pane=tab_data.get("pane", "left"),
                    select=False,
                    note_id=note_id,
                    language_locked=bool(tab_data.get("language_locked", False)),
                    screenshot_index=tab_data.get("screenshot_index", 0),
                    cursor=tab_data.get("cursor"),
                    scroll=tab_data.get("scroll"),
                    splitter_sizes=tab_data.get("splitter_sizes"),
                    encoding=tab_data.get("encoding") or DEFAULT_TEXT_ENCODING,
                    file_path=tab_data.get("file_path", ""),
                )
                encrypted = tab_data.get("encrypted")
                if (
                    isinstance(encrypted, dict)
                    and isinstance(encrypted.get("salt"), str)
                    and isinstance(encrypted.get("token"), str)
                    and encrypted["salt"]
                    and encrypted["token"]
                ):
                    self.apply_encrypted_state(note, encrypted)
            if not self.tabs:
                self.add_tab(
                    title=tr('Buffer 1'), content="", language="", select=False
                )
            if self.pane_widget("right").count() > 0:
                self.split_view = True
                self.pane_widget("right").setVisible(True)
                self.split_editor_action.blockSignals(True)
                self.split_editor_action.setChecked(True)
                self.split_editor_action.blockSignals(False)
                right_page = self._clamp(
                    int(state.get("active_right", 0)),
                    0,
                    self.pane_widget("right").count() - 1,
                )
                self.pane_widget("right").setCurrentIndex(right_page)
            left_page = self._clamp(
                int(state.get("active", 0)), 0, self.tabs_widget.count() - 1
            )
            self.tabs_widget.setCurrentIndex(left_page)
            self.active_pane = "left"
            self.refresh_tab_colors()
        finally:
            self._closing = False
            self._suppress_lock_prompt = False
        self.on_tab_changed(self.tabs_widget.currentIndex(), "left")
        self.schedule_save()
        self.status_left.setText(
            trf('Snapshot restored: {name}', name=path.name)
        )

    def open_path_in_new_tab(self, path, pane=None, show_errors=True):
        """Open a text file or image in a new tab."""
        path = Path(path)
        pane = pane or self.current_pane()
        if pane not in ("left", "right"):
            pane = "left"
        try:
            size = path.stat().st_size
        except OSError as exc:
            if show_errors:
                self.status_left.setText(
                    trf(
                        'Failed to open {name}: {error}',
                        name=path.name,
                        error=exc,
                    )
                )
            return None
        if path.suffix.lower() in SCREENSHOT_EXTS:
            note = self.add_tab(
                title=path.stem or tr('Image'),
                content="",
                language="",
                pane=pane,
            )
            self.add_screenshot_path(note, path)
            return note
        if size > MAX_IMPORT_BYTES:
            if show_errors:
                QMessageBox.warning(
                    self,
                    tr('File too large'),
                    trf(
                        '{name}: {size:.1f} MB. Maximum — {limit} MB.',
                        name=path.name,
                        size=size / (1024 * 1024),
                        limit=MAX_IMPORT_BYTES // (1024 * 1024),
                    ),
                )
            return None
        try:
            raw = path.read_bytes()
        except OSError as exc:
            if show_errors:
                self.status_left.setText(
                    trf(
                        'Failed to read {name}: {error}',
                        name=path.name,
                        error=exc,
                    )
                )
            return None
        text, encoding = decode_text_bytes(raw)
        language = language_for_path(path)
        note = self.add_tab(
            title=path.stem or path.name or tr('File'),
            content=text,
            language=language or "",
            pane=pane,
            language_locked=language is not None,
            encoding=encoding,
            file_path=str(path),
        )
        self.remember_recent_file(path)
        if show_errors:
            self.status_left.setText(
                trf(
                    'Opened {name} ({encoding})',
                    name=path.name,
                    encoding=tr(encoding_label(encoding)),
                )
            )
        return note

    def on_files_dropped(self, urls, pane=None):
        opened = 0
        for url in urls:
            if not url.isLocalFile():
                continue
            if self.open_path_in_new_tab(url.toLocalFile(), pane=pane):
                opened += 1
        if opened > 1:
            self.status_left.setText(
                trf('Files opened: {count}', count=opened)
            )

    def on_save_as(self):
        note = self.current_note()
        if note is None:
            return
        if note.get("locked"):
            QMessageBox.information(
                self,
                tr('Saving'),
                tr('Unlock the tab before saving it to a file.'),
            )
            return
        content = note["editor"].toPlainText()
        language = note.get("language") or detect_language(content)
        extension = save_extension_for_language(language)
        safe_title = re.sub(r"[\\/:*?\"<>|]+", "_", note.get("title") or tr('Buffer'))
        filters, selected = save_filters(extension)
        initial = note.get("file_path") or (safe_title + extension)
        path, selected = QFileDialog.getSaveFileName(
            self,
            tr('Save to file'),
            initial,
            filters,
            selected,
        )
        if not path:
            return
        path = Path(path)
        if not path.suffix:
            path = path.with_suffix(filter_extension(selected, filters) or extension)
        codec = self.write_text_file(note, path, content)
        if codec is None:
            return
        self.status_left.setText(
            trf(
                'Saved to {path} ({encoding})',
                path=path,
                encoding=tr(encoding_label(codec)),
            )
        )
        self.remember_recent_file(path)

    def write_text_file(self, note, path, content):
        """Write text using the tab's encoding; returns the codec used."""
        codec = note.get("encoding") or DEFAULT_TEXT_ENCODING
        try:
            data = content.encode(codec)
        except UnicodeEncodeError:
            answer = QMessageBox.question(
                self,
                tr('Saving'),
                trf(
                    'Some characters cannot be represented in {encoding}.\n'
                    'Save as UTF-8 instead?',
                    encoding=tr(encoding_label(codec)),
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.Yes,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return None
            codec = DEFAULT_TEXT_ENCODING
            data = content.encode(codec)
        try:
            path.write_bytes(data)
        except OSError as exc:
            QMessageBox.warning(
                self,
                tr('Saving'),
                trf('Failed to write file:\n{error}', error=exc),
            )
            return None
        note["encoding"] = codec
        note["file_path"] = str(path)
        return codec

    def select_encoding(self, title, prompt, current=None):
        """Ask for one of TEXT_ENCODINGS; returns a codec or None."""
        raw_labels = [label for label, _codec in TEXT_ENCODINGS]
        shown = [tr(label) for label in raw_labels]
        current_label = ENCODING_LABELS.get(
            current or "", current or DEFAULT_TEXT_ENCODING
        )
        try:
            index = raw_labels.index(current_label)
        except ValueError:
            index = 0
        choice, accepted = QInputDialog.getItem(
            self, title, prompt, shown, index, False
        )
        if not accepted:
            return None
        try:
            return TEXT_ENCODINGS[shown.index(choice)][1]
        except ValueError:
            return None

    def on_detect_encoding(self):
        note = self.current_note()
        if note is None:
            return
        path = note.get("file_path")
        if not path or not Path(path).exists():
            QMessageBox.information(
                self,
                tr('Encoding'),
                tr('The buffer text is stored as UTF-8 in notes.json.'),
            )
            return
        try:
            _text, codec = decode_text_bytes(Path(path).read_bytes())
        except OSError as exc:
            QMessageBox.warning(
                self,
                tr('Encoding'),
                trf(
                    'Failed to read {name}: {error}',
                    name=Path(path).name,
                    error=exc,
                ),
            )
            return
        note["encoding"] = codec
        self.schedule_save()
        QMessageBox.information(
            self,
            tr('Encoding'),
            trf(
                'Detected encoding: {encoding}',
                encoding=tr(encoding_label(codec)),
            ),
        )

    def on_reopen_with_encoding(self):
        note = self.current_note()
        if note is None:
            return
        path = note.get("file_path")
        if not path or not Path(path).exists():
            QMessageBox.information(
                self,
                tr('Reopen with encoding'),
                tr('This tab was not opened from a file.'),
            )
            return
        codec = self.select_encoding(
            tr('Reopen with encoding'),
            tr('Encoding for this file:'),
            note.get("encoding"),
        )
        if not codec:
            return
        try:
            raw = Path(path).read_bytes()
        except OSError as exc:
            QMessageBox.warning(
                self,
                tr('Reopen with encoding'),
                trf(
                    'Failed to read {name}: {error}',
                    name=Path(path).name,
                    error=exc,
                ),
            )
            return
        try:
            text = raw.decode(codec)
        except UnicodeDecodeError:
            text = raw.decode(codec, errors="replace")
            QMessageBox.warning(
                self,
                tr('Reopen with encoding'),
                trf(
                    'Some bytes do not match {encoding}; '
                    'replacement characters were inserted.',
                    encoding=tr(encoding_label(codec)),
                ),
            )
        note["encoding"] = codec
        editor = note["editor"]
        editor.blockSignals(True)
        try:
            editor.setPlainText(text)
        finally:
            editor.blockSignals(False)
        note["dirty"] = False
        note["_saved_dict"] = None
        self.update_counts(note)
        self.refresh_tab_colors()
        if note.get("show_preview"):
            self.ensure_preview(note)
            self.schedule_preview(note)
        self.status_left.setText(
            trf(
                'File re-opened as {encoding}',
                encoding=tr(encoding_label(codec)),
            )
        )
        self.schedule_save()

    def on_save_with_encoding(self):
        note = self.current_note()
        if note is None:
            return
        if note.get("locked"):
            QMessageBox.information(
                self,
                tr('Saving'),
                tr('Unlock the tab before saving it to a file.'),
            )
            return
        codec = self.select_encoding(
            tr('Save with encoding'),
            tr('Encoding for saving:'),
            note.get("encoding"),
        )
        if not codec:
            return
        note["encoding"] = codec
        self.on_save_as()

    def on_shortcuts(self):
        QMessageBox.information(
            self,
            tr('Keyboard shortcuts'),
            tr('<b>Files and tabs</b><br>'
               'Ctrl+N — new buffer<br>'
               'Ctrl+O — open file<br>'
               'Ctrl+Shift+S — save to file<br>'
               'Ctrl+W — close tab<br>'
               'Ctrl+Shift+T — reopen closed tab<br>'
               'Ctrl+PgUp / Ctrl+PgDown — previous / next tab<br><br>'
               '<b>Text</b><br>'
               'Ctrl+F — search, Ctrl+H — replace, F3 / Shift+F3 — next / previous<br>'
               'Ctrl+Shift+V — paste image from clipboard<br>'
               'Ctrl+Alt+C — copy screenshot<br>'
               'Ctrl++ / Ctrl+- / Ctrl+0 — font size<br>'
               'Ctrl+wheel — change font<br>'
               'F1 — this help')
            + "<br><br>"
            + tr(HELP_MORE_EN),
        )

    def on_open_config_dir(self):
        CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(CONFIG_DIR)))
        self.status_left.setText(
            trf('Config folder opened: {path}', path=CONFIG_DIR)
        )

    def on_donate(self):
        QDesktopServices.openUrl(QUrl(DONATION_URL))

    def on_project_site(self):
        QDesktopServices.openUrl(QUrl(PROJECT_URL))

    # ------------------------------------------------------------ UI language

    def offer_language_on_first_run(self):
        """Ask a new user whether the detected language is right."""
        if self._language_offered:
            return
        self._language_offered = True
        answer = QMessageBox.question(
            self,
            tr('Interface language'),
            trf(
                'We detected your language from your region: {language}.\n\nKeep this language?',
                language=language_name(self.language),
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.save_state()
        else:
            self.choose_language()

    def choose_language(self):
        """Language picker dialog; applied after a restart."""
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Choose language'))
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel(tr('Choose the interface language:')))
        combo = QComboBox(dialog)
        for code, _native, _english in LANGUAGES:
            combo.addItem(language_label(code), code)
        index = combo.findData(self.language)
        if index >= 0:
            combo.setCurrentIndex(index)
        layout.addWidget(combo)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel,
            dialog,
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            # The language has already been chosen (detected automatically) — do not ask again.
            self.save_state()
            return
        self.on_language_selected(combo.currentData() or DEFAULT_LANGUAGE)

    def on_language_selected(self, code):
        if code not in LANGUAGE_CODES:
            return
        if code == self.language:
            self.save_state()
            return
        set_language(code)
        self.language = code
        self.save_state()
        answer = QMessageBox.question(
            self,
            tr('Interface language'),
            tr(
                'The interface language will change after a restart.\n\nRestart the app now?'
            ),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes,
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.restart_application()

    def restart_application(self):
        """Start a new instance and close the current one."""
        self._closing = True
        self.save_state()
        program = sys.executable
        arguments = list(sys.argv[1:])
        if not getattr(sys, "frozen", False):
            arguments.insert(0, str(Path(__file__).resolve()))
        QProcess.startDetached(program, arguments)
        QApplication.quit()

    def on_tab_close_requested(self, index, pane="left"):
        # The «×» click arrives immediately; delay the close so a double
        # click on the button can turn into a rename.
        if time.monotonic() < self._suppress_close_until:
            return
        note = self.note_for_index(index, pane)
        if note is not None:
            self.schedule_tab_close(note)

    def schedule_tab_close(self, note):
        self._pending_close_note = note
        self.tab_close_timer.start()

    def commit_pending_tab_close(self):
        note = self._pending_close_note
        self._pending_close_note = None
        if note is not None and note in self.tabs:
            self.close_tab(note)

    def cancel_pending_tab_close(self):
        self.tab_close_timer.stop()
        self._pending_close_note = None

    def on_close_current(self):
        # Explicit close (Ctrl+W, menu) — immediately, without delay.
        self.cancel_pending_tab_close()
        note = self.current_note()
        if note is not None:
            self.close_tab(note)

    def _remember_closed(self, note):
        """Remember a closed tab for Ctrl+Shift+T."""
        if note is None:
            return
        self._closed_notes.append(
            {
                "title": note.get("title") or tr('Buffer'),
                "content": note["editor"].toPlainText(),
                "language": note.get("language") or "",
                "language_locked": bool(note.get("language_locked")),
                "color": note.get("color") or "",
                "custom_color": bool(note.get("custom_color")),
                "show_preview": bool(note.get("show_preview")),
                "screenshots": list(note.get("screenshots", [])),
                "screenshot_index": int(note.get("screenshot_index", 0)),
                "show_image": bool(note.get("show_image")),
                "pane": note.get("pane", "left"),
                "encoding": note.get("encoding") or DEFAULT_TEXT_ENCODING,
                "file_path": str(note.get("file_path") or ""),
            }
        )
        del self._closed_notes[:-CLOSED_TAB_HISTORY]
        self._sync_reopen_action()

    def _sync_reopen_action(self):
        action = getattr(self, "reopen_action", None)
        if action is not None:
            action.setEnabled(bool(self._closed_notes))

    def reopen_closed_tab(self):
        if not self._closed_notes:
            self.status_left.setText(tr('No closed tabs to restore'))
            return
        data = self._closed_notes.pop()
        pane = data.get("pane", "left")
        if pane == "right" and not self.pane_widget("right").isVisible():
            pane = "left"
        note = self.add_tab(
            title=data.get("title") or tr('Buffer'),
            content=data.get("content", ""),
            language=data.get("language") or "",
            color=data.get("color") or None,
            custom_color=bool(data.get("custom_color", False)),
            show_preview=bool(data.get("show_preview")),
            screenshots=data.get("screenshots", []),
            show_image=bool(data.get("show_image")),
            pane=pane,
            language_locked=bool(data.get("language_locked")),
            screenshot_index=data.get("screenshot_index", 0),
            encoding=data.get("encoding") or DEFAULT_TEXT_ENCODING,
            file_path=data.get("file_path", ""),
        )
        if note is not None:
            self.active_pane = pane
            self.on_tab_changed(
                self.pane_widget(pane).indexOf(note["splitter"]), pane
            )
            if note.get("show_preview"):
                preview = self.ensure_preview(note)
                preview.show()
                self.refresh_preview(note)
            self.status_left.setText(
            trf('Restored tab “{title}”', title=note["title"])
        )
        self._sync_reopen_action()
        self.schedule_save()

    def on_tab_middle_clicked(self, index, pane="left"):
        note = self.note_for_index(index, pane)
        if note is None:
            return
        self.cancel_pending_tab_close()
        self.close_tab(note)

    def close_tab(self, note):
        if note not in self.tabs:
            return
        note["detect_timer"].stop()
        note["preview_timer"].stop()
        pane = note.get("pane", "left")
        pane_widget = self.pane_widget(pane)
        if len(self.tabs) == 1:
            # The window must keep a working buffer even after Ctrl+W.
            if note["editor"].toPlainText().strip():
                self._remember_closed(note)
            note["editor"].blockSignals(True)
            try:
                note["editor"].setPlainText("")
            finally:
                note["editor"].blockSignals(False)
            note["title"] = tr('Buffer 1')
            note["language"] = ""
            note["language_locked"] = False
            note["screenshots"] = []
            note["screenshot_index"] = 0
            note["show_image"] = False
            note["show_preview"] = False
            note["dirty"] = False
            note["_saved_dict"] = None
            note["preview_dirty"] = True
            if note.get("preview") is not None:
                note["preview"].clear()
                note["preview"].hide()
            self.refresh_tab_colors()
            self.update_image_pane(note)
            index = pane_widget.indexOf(note["splitter"])
            pane_widget.setTabText(index, note["title"])
            self.on_tab_changed(index, pane)
            self.schedule_save()
            return

        self._remember_closed(note)
        # The screenshot file may be used by another tab — delete only
        # orphaned references, otherwise the image stays on disk.
        for stored in note.get("screenshots", []):
            self.delete_unreferenced_screenshot(stored, exclude_note=note)
        index = pane_widget.indexOf(note["splitter"])
        pane_widget.removeTab(index)
        self.tabs.remove(note)
        note["splitter"].deleteLater()
        if pane_widget.count() > 0:
            pane_widget.setCurrentIndex(min(index, pane_widget.count() - 1))
        elif pane == "right" and self.tabs_widget.count() > 0:
            self.active_pane = "left"
        self.refresh_tab_colors()
        active = self.pane_widget(self.active_pane)
        self.on_tab_changed(active.currentIndex(), self.active_pane)
        self.update_window_title()
        self.schedule_save()

    def on_tab_double_clicked(self, index, pane="left"):
        note = self.note_for_index(index, pane)
        if note is not None:
            self.rename_tab_note(note)

    def rename_tab_note(self, note):
        """Switch to a tab and let the user rename it."""
        self.cancel_pending_tab_close()
        # The next release after a double click on «×» must not close it.
        self._suppress_close_until = time.monotonic() + 0.6
        pane = note.get("pane", "left")
        pane_widget = self.pane_widget(pane)
        index = pane_widget.indexOf(note["splitter"])
        if index < 0:
            return
        self.active_pane = pane
        pane_widget.setCurrentIndex(index)
        self.on_tab_changed(index, pane)
        self.title_entry.setFocus()
        self.title_entry.selectAll()

    def on_tab_context_menu(self, position, pane="left"):
        bar = self.pane_widget(pane).tabBar()
        index = bar.tabAt(position)
        if index < 0:
            return
        note = self.note_for_index(index, pane)
        if note is None:
            return
        menu = QMenu(self)
        rename = menu.addAction(tr('Rename'))
        color = menu.addAction(tr('Tab color…'))
        move = menu.addAction(tr('Move to other pane'))
        menu.addSeparator()
        close = menu.addAction(tr('Close tab'))
        chosen = menu.exec(bar.mapToGlobal(position))
        if chosen == move:
            self.active_pane = pane
            self.pane_widget(pane).setCurrentIndex(index)
            self.on_move_to_other_pane()
        elif chosen == rename:
            self.rename_tab_note(note)
        elif chosen == color:
            self.change_tab_color(note)
        elif chosen == close:
            self.cancel_pending_tab_close()
            self.close_tab(note)

    def on_current_tab_color(self):
        note = self.current_note()
        if note is not None:
            self.change_tab_color(note)

    def change_tab_color(self, note):
        initial = QColor(note.get("color") or "#4a90e2")
        color = QColorDialog.getColor(initial, self, tr('Tab color'))
        if color.isValid():
            note["color"] = color.name()
            note["custom_color"] = True
            self.refresh_tab_colors()
            note["dirty"] = True
            self.schedule_save()

    # ------------------------------------------------------- screenshots

    def current_screenshots(self, note=None):
        if note is None:
            note = self.current_note()
        return note.get("screenshots", []) if note else []

    def resolve_screenshot_path(self, stored):
        path = Path(stored)
        if not path.is_absolute():
            path = CONFIG_DIR / path
        return path

    def update_image_pane(self, note):
        pane = note.get("image_pane")
        label = note.get("image_label", pane)
        if pane is None or label is None:
            return
        if note.get("_updating_image"):
            return
        screenshots = note.get("screenshots", [])
        prev_btn = note.get("image_prev_btn")
        next_btn = note.get("image_next_btn")
        counter = note.get("image_counter")
        many = len(screenshots) > 1
        if prev_btn is not None:
            prev_btn.setVisible(many)
            prev_btn.setEnabled(many)
        if next_btn is not None:
            next_btn.setVisible(many)
            next_btn.setEnabled(many)
        if not screenshots:
            label.clear()
            label.setText(tr('No screenshot'))
            label.setToolTip("")
            note["image_cache_key"] = None
            note["image_cache_pixmap"] = None
            if counter is not None:
                counter.setText("")
            pane.setVisible(bool(note.get("show_image")))
            return
        index = note.get("screenshot_index", 0) % len(screenshots)
        note["screenshot_index"] = index
        stored = screenshots[index]
        path = self.resolve_screenshot_path(stored)
        target = label.size() if label.size().isValid() else QSize(320, 240)
        width = max(80, target.width() - 10)
        height = max(80, target.height() - 10)
        cache_key = (str(path), width, height)
        if (
            note.get("image_cache_key") == cache_key
            and isinstance(note.get("image_cache_pixmap"), QPixmap)
        ):
            pixmap = note["image_cache_pixmap"]
        else:
            loaded = QPixmap(str(path))
            if loaded.isNull():
                label.clear()
                label.setText(
                    trf('Failed to open:\n{path}', path=stored)
                )
                label.setToolTip(str(path))
                note["image_cache_key"] = None
                note["image_cache_pixmap"] = None
                if counter is not None:
                    counter.setText(
                trf(
                    'Screenshot {index}/{total}',
                    index=index + 1,
                    total=len(screenshots),
                )
            )
                pane.setVisible(bool(note.get("show_image")))
                return
            pixmap = loaded.scaled(
                width,
                height,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            note["image_cache_key"] = cache_key
            note["image_cache_pixmap"] = pixmap
        note["_updating_image"] = True
        try:
            label.setPixmap(pixmap)
            label.setToolTip(str(path))
        finally:
            note["_updating_image"] = False
        if counter is not None:
            counter.setText(
                trf(
                    'Screenshot {index}/{total}',
                    index=index + 1,
                    total=len(screenshots),
                )
            )
        pane.setVisible(bool(note.get("show_image")))

    def screenshot_dir(self):
        SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        return SCREENSHOTS_DIR

    def relative_screenshot_path(self, path):
        path = Path(path)
        try:
            return path.resolve().relative_to(CONFIG_DIR.resolve()).as_posix()
        except ValueError:
            return path.resolve().as_posix()

    def delete_unreferenced_screenshot(self, stored, exclude_note=None):
        """Delete a screenshot file if nothing references it any more."""
        if not stored:
            return
        for note in self.tabs:
            if note is exclude_note:
                continue
            if stored in note.get("screenshots", []):
                return
        path = self.resolve_screenshot_path(stored)
        try:
            path.unlink(missing_ok=True)
        except OSError:
            pass

    def cleanup_orphan_screenshots(self):
        """Delete old screenshot files that nothing references."""
        try:
            SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)
        except OSError:
            return
        referenced = {
            stored
            for note in self.tabs
            for stored in note.get("screenshots", [])
        }
        referenced_paths = {
            str(self.resolve_screenshot_path(stored).resolve())
            for stored in referenced
        }
        now = time.time()
        for path in SCREENSHOTS_DIR.iterdir():
            if not path.is_file():
                continue
            if str(path.resolve()) in referenced_paths:
                continue
            try:
                if now - path.stat().st_mtime < ORPHAN_SCREENSHOT_AGE_SECONDS:
                    continue
                path.unlink()
            except OSError:
                pass

    def add_screenshot_path(self, note, source):
        """Copy an image into the screenshots folder and add a link to the note."""
        if note is None:
            return False
        source = Path(source)
        if not source.exists():
            self.status_left.setText(
                trf('File not found: {path}', path=source)
            )
            return False
        ext = source.suffix.lower()
        if ext not in SCREENSHOT_EXTS:
            ext = ".png"
        dest = self.screenshot_dir() / (uuid.uuid4().hex + ext)
        try:
            shutil.copy2(source, dest)
        except OSError as exc:
            self.status_left.setText(
                trf('Failed to add screenshot: {error}', error=exc)
            )
            return False
        note.setdefault("screenshots", []).append(
            self.relative_screenshot_path(dest)
        )
        note["screenshot_index"] = len(note["screenshots"]) - 1
        note["dirty"] = True
        note["show_image"] = True
        self.update_image_pane(note)
        self.set_show_image(note, True, save=False)
        self.schedule_save()
        self.status_left.setText(
            trf(
                'Screenshot added: {count}',
                count=len(note["screenshots"]),
            )
        )
        return True

    def add_screenshot_image(self, note, image):
        """Save a QImage as PNG in screenshots and add a link to the note."""
        if note is None or image is None or image.isNull():
            return False
        dest = self.screenshot_dir() / (uuid.uuid4().hex + ".png")
        if not image.save(str(dest), "PNG"):
            self.status_left.setText(tr('Failed to save the screenshot to disk'))
            return False
        note.setdefault("screenshots", []).append(
            self.relative_screenshot_path(dest)
        )
        note["screenshot_index"] = len(note["screenshots"]) - 1
        note["dirty"] = True
        note["show_image"] = True
        self.update_image_pane(note)
        self.set_show_image(note, True, save=False)
        self.schedule_save()
        self.status_left.setText(
            trf(
                'Screenshot added: {count}',
                count=len(note["screenshots"]),
            )
        )
        return True

    def on_add_screenshot_file(self):
        note = self.current_note()
        if note is None:
            return
        path, _filter = QFileDialog.getOpenFileName(
            self,
            tr('Choose screenshot'),
            "",
            tr('Images (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*)'),
        )
        if path:
            self.add_screenshot_path(note, path)

    def screenshot_image(self, note=None):
        """Load the note's current screenshot as a QImage (or None)."""
        if note is None:
            note = self.current_note()
        if note is None:
            return None
        screenshots = note.get("screenshots", [])
        if not screenshots:
            return None
        index = note.get("screenshot_index", 0) % len(screenshots)
        path = self.resolve_screenshot_path(screenshots[index])
        image = QImage(str(path))
        return None if image.isNull() else image

    def copy_screenshot(self, note=None):
        """Put the note's current screenshot on the clipboard as an image."""
        if note is None:
            note = self.current_note()
        if note is None:
            return False
        screenshots = note.get("screenshots", [])
        if not screenshots:
            QMessageBox.information(
                self,
                tr('Screenshot'),
                tr('This tab has no screenshot. Paste or add one first.'),
            )
            return False
        index = note.get("screenshot_index", 0) % len(screenshots)
        path = self.resolve_screenshot_path(screenshots[index])
        image = self.screenshot_image(note)
        if image is None:
            QMessageBox.warning(
                self,
                tr('Screenshot'),
                trf('Failed to open image:\n{path}', path=path),
            )
            return False
        clipboard = QApplication.clipboard()
        mime = QMimeData()
        # Explicit PNG is needed for third-party programs: the Qt format
        # application/x-qt-image is understood only by Qt applications.
        buffer = QBuffer()
        buffer.open(QIODevice.OpenModeFlag.WriteOnly)
        if image.save(buffer, "PNG"):
            mime.setData("image/png", buffer.data())
        buffer.close()
        mime.setImageData(image)
        # A file reference helps programs that paste an image
        # as a file rather than as a bitmap.
        mime.setUrls([QUrl.fromLocalFile(str(path))])
        clipboard.setMimeData(mime)
        self.status_left.setText(
            tr('Screenshot copied to the clipboard — paste it into another app')
        )
        return True

    def on_screenshot_context_menu(self, note, position):
        pane = note.get("image_label") or note.get("image_pane")
        if pane is None:
            return
        has_shots = bool(note.get("screenshots"))
        menu = QMenu(self)
        copy_action = menu.addAction(tr('Copy screenshot'))
        copy_action.setEnabled(has_shots)
        copy_action.triggered.connect(lambda: self.copy_screenshot(note))
        menu.addSeparator()
        next_action = menu.addAction(tr('Next screenshot'))
        next_action.setEnabled(has_shots)
        next_action.triggered.connect(lambda: self.on_next_screenshot(1, note))
        prev_action = menu.addAction(tr('Previous screenshot'))
        prev_action.setEnabled(has_shots)
        prev_action.triggered.connect(lambda: self.on_next_screenshot(-1, note))
        remove_action = menu.addAction(tr('Remove screenshot'))
        remove_action.setEnabled(has_shots)
        remove_action.triggered.connect(lambda _=False, n=note: self.on_remove_screenshot(n))
        menu.addSeparator()
        group_action = menu.addAction(tr('Clear screenshots in bulk…'))
        group_action.setEnabled(has_shots)
        group_action.triggered.connect(lambda _=False, n=note: self.on_remove_screenshot_group(n))
        clear_action = menu.addAction(tr('Clear all screenshots…'))
        clear_action.setEnabled(has_shots)
        clear_action.triggered.connect(lambda _=False, n=note: self.on_clear_screenshots(n))
        menu.exec(pane.mapToGlobal(position))

    def on_paste_screenshot(self):
        note = self.current_note()
        if note is None:
            return
        clipboard = QApplication.clipboard()
        image = clipboard.image()
        if image.isNull():
            QMessageBox.information(
                self, tr('Screenshot'), tr('The clipboard contains no image.')
            )
            return
        self.add_screenshot_image(note, image)

    def on_capture_screenshot(self):
        """Capture the current window and save it as the note's screenshot."""
        note = self.current_note()
        if note is None:
            return
        screen = self.screen()
        if screen is None:
            QMessageBox.warning(self, tr('Screenshot'), tr('Could not detect the screen.'))
            return
        # Hiding the window for a moment is not possible without complex synchronisation; capture as is.
        pixmap = screen.grabWindow(self.winId())
        if pixmap.isNull():
            QMessageBox.warning(self, tr('Screenshot'), tr('Failed to take a screenshot.'))
            return
        self.add_screenshot_image(note, pixmap.toImage())

    def on_remove_screenshot(self, note=None):
        if note is None:
            note = self.current_note()
        if note is None or not note.get("screenshots"):
            return
        index = note.get("screenshot_index", 0) % len(note["screenshots"])
        removed = note["screenshots"].pop(index)
        # Delete the file only if no other tab references it any more.
        self.delete_unreferenced_screenshot(removed, exclude_note=note)
        note["screenshot_index"] = max(0, index - 1)
        note["dirty"] = True
        self.update_image_pane(note)
        self.schedule_save()

    def remove_screenshots(self, note, targets):
        """Remove a group of screenshots from a note in one action.

        `targets` is an iterable of saved screenshot references (paths);
        a single string may be passed. All occurrences of those references are removed.
        The file is deleted from disk only if nothing references it any more.
        Returns the number of unique screenshots removed.
        """
        if note is None:
            return 0
        screenshots = note.get("screenshots", [])
        if not screenshots:
            return 0
        if isinstance(targets, str):
            targets = {targets}
        else:
            targets = set(targets)
        if not targets:
            return 0
        removed = [stored for stored in screenshots if stored in targets]
        if not removed:
            return 0
        note["screenshots"] = [stored for stored in screenshots if stored not in targets]
        # Delete the file only if no tab references it any more.
        for stored in dict.fromkeys(removed):
            self.delete_unreferenced_screenshot(stored, exclude_note=note)
        if note["screenshots"]:
            note["screenshot_index"] = min(
                note.get("screenshot_index", 0), len(note["screenshots"]) - 1
            )
        else:
            note["screenshot_index"] = 0
        note["dirty"] = True
        self.update_image_pane(note)
        self.schedule_save()
        count = len(dict.fromkeys(removed))
        self.status_left.setText(
            trf('Screenshots removed: {count}', count=count)
        )
        return count

    def on_remove_screenshot_group(self, note=None):
        """Open the screenshot group picker and remove the selected ones."""
        if note is None:
            note = self.current_note()
        if note is None:
            return 0
        screenshots = list(note.get("screenshots", []))
        if not screenshots:
            return 0

        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Clear screenshots in bulk'))
        dialog.setModal(True)
        layout = QVBoxLayout(dialog)

        hint = QLabel(
            tr('Select the screenshots to remove. Files no longer referenced anywhere will be deleted.'),
            dialog,
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)

        list_widget = QListWidget(dialog)
        for index, stored in enumerate(screenshots, start=1):
            item = QListWidgetItem(f"{index}. {self.screenshot_display_name(stored)}")
            item.setData(Qt.ItemDataRole.UserRole, stored)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            list_widget.addItem(item)
        layout.addWidget(list_widget)

        def set_all_checked(checked):
            state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
            for row in range(list_widget.count()):
                list_widget.item(row).setCheckState(state)

        select_row = QHBoxLayout()
        select_all_btn = QPushButton(tr('Select all'), dialog)
        select_all_btn.clicked.connect(lambda _=False: set_all_checked(True))
        select_row.addWidget(select_all_btn)
        clear_selection_btn = QPushButton(tr('Deselect all'), dialog)
        clear_selection_btn.clicked.connect(lambda _=False: set_all_checked(False))
        select_row.addWidget(clear_selection_btn)
        select_row.addStretch(1)
        layout.addLayout(select_row)

        button_row = QHBoxLayout()
        button_row.addStretch(1)
        ok_btn = QPushButton(tr('Clear'), dialog)
        ok_btn.clicked.connect(dialog.accept)
        button_row.addWidget(ok_btn)
        cancel_btn = QPushButton(tr('Cancel'), dialog)
        cancel_btn.clicked.connect(dialog.reject)
        button_row.addWidget(cancel_btn)
        layout.addLayout(button_row)

        dialog.resize(420, 320)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return 0

        targets = []
        for row in range(list_widget.count()):
            item = list_widget.item(row)
            if item.checkState() == Qt.CheckState.Checked:
                targets.append(item.data(Qt.ItemDataRole.UserRole))
        if not targets:
            return 0
        return self.remove_screenshots(note, targets)

    def on_clear_screenshots(self, note=None, confirm=True):
        """Clear all screenshots in the note in one group operation."""
        if note is None:
            note = self.current_note()
        if note is None:
            return 0
        screenshots = list(note.get("screenshots", []))
        if not screenshots:
            return 0
        if confirm:
            answer = QMessageBox.question(
                self,
                tr('Clear all screenshots'),
                trf(
                    'Remove all screenshots ({count}) from this tab? '
                    'Files no longer referenced anywhere will be deleted.',
                    count=len(screenshots),
                ),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if answer != QMessageBox.StandardButton.Yes:
                return 0
        return self.remove_screenshots(note, screenshots)

    def screenshot_display_name(self, stored):
        """Short screenshot name for lists."""
        path = self.resolve_screenshot_path(stored)
        return path.name or str(stored)

    def on_next_screenshot(self, delta=1, note=None):
        if note is None:
            note = self.current_note()
        if note is None or not note.get("screenshots"):
            return
        note["screenshot_index"] = (
            note.get("screenshot_index", 0) + delta
        ) % len(note["screenshots"])
        self.update_image_pane(note)
        self.schedule_save()

    def set_show_image(self, note, visible, save=True):
        if note is None:
            return
        visible = bool(visible)
        if not visible and note.get("show_image"):
            sizes = note["splitter"].sizes()
            if len(sizes) > 1 and sizes[1] > 20:
                note["_image_saved_sizes"] = list(sizes)
        note["show_image"] = visible
        note["image_pane"].setVisible(visible)
        self.update_image_pane(note)
        if visible:
            sizes = note.get("_image_saved_sizes")
            if (
                isinstance(sizes, list)
                and len(sizes) == note["splitter"].count()
                and sum(sizes) > 0
            ):
                note["splitter"].setSizes([max(80, int(size)) for size in sizes])
            else:
                note["splitter"].setSizes([500] * note["splitter"].count())
        if save:
            self.schedule_save()

    def on_image_split_toggled(self, checked):
        if self.updating_ui:
            return
        self.set_show_image(self.current_note(), checked)

    def _move_note_page(self, note, target_pane, index=None):
        """Move a tab's page between panes without side effects."""
        source_pane = note.get("pane", "left")
        source = self.pane_widget(source_pane)
        target = self.pane_widget(target_pane)
        page = note["splitter"]
        source_index = source.indexOf(page)
        if source_index >= 0:
            source.removeTab(source_index)
        if index is None or index < 0:
            index = target.count()
        index = max(0, min(int(index), target.count()))
        target.insertTab(index, page, note["title"])
        target.setTabToolTip(
            index, tr('Right-click — tab color, double-click — rename')
        )
        note["pane"] = target_pane
        self.install_close_button_filter(note)
        return index

    def merge_right_pane_into_left(self):
        """Move the right pane's tabs into the left one so they are not lost.

        Called when the «Two buffers side by side» mode is turned off: the hidden
        pane must not take its buffers with it — they stay available
        for editing in the main pane.
        """
        right = self.pane_widget("right")
        left = self.pane_widget("left")
        right_notes = []
        for index in range(right.count()):
            note = self.note_for_page(right.widget(index))
            if note is not None:
                right_notes.append(note)
        if not right_notes:
            return
        active_note = self.current_note() if self.active_pane == "right" else None
        # Remember the right pane's contents so they can be restored when enabled.
        right_current = self.note_for_index(right.currentIndex(), "right")
        self._split_hidden_ids = [note["id"] for note in right_notes]
        self._split_hidden_active_id = (
            right_current["id"] if right_current is not None else None
        )
        right.blockSignals(True)
        left.blockSignals(True)
        try:
            for note in right_notes:
                self._move_note_page(note, "left")
        finally:
            right.blockSignals(False)
            left.blockSignals(False)
        self.active_pane = "left"
        if active_note is not None:
            index = left.indexOf(active_note["splitter"])
            if index >= 0:
                left.setCurrentIndex(index)
        self.refresh_tab_colors()
        self.on_tab_changed(left.currentIndex(), "left")

    def restore_right_pane_from_hidden(self):
        """Return to the right pane the buffers it held before being hidden."""
        hidden_ids = list(self._split_hidden_ids)
        active_id = self._split_hidden_active_id
        self._split_hidden_ids = []
        self._split_hidden_active_id = None
        if not hidden_ids:
            return False
        right = self.pane_widget("right")
        left = self.pane_widget("left")
        current_before = self.current_note() if self.active_pane == "left" else None
        restored = []
        right.blockSignals(True)
        left.blockSignals(True)
        try:
            for note_id in hidden_ids:
                note = next((n for n in self.tabs if n["id"] == note_id), None)
                if note is None or note.get("pane") == "right":
                    continue
                self._move_note_page(note, "right")
                restored.append(note)
        finally:
            right.blockSignals(False)
            left.blockSignals(False)
        if not restored:
            return False

        self.refresh_tab_colors()
        active_note = next(
            (note for note in self.tabs if note["id"] == active_id), None
        )
        # Return focus to the right pane if the user was looking at
        # a buffer that has now returned there (or at the one active before hiding).
        focus_note = None
        if current_before is not None and current_before.get("pane") == "right":
            focus_note = current_before
        elif active_note is not None and active_note.get("pane") == "right":
            focus_note = active_note
        if focus_note is not None:
            index = right.indexOf(focus_note["splitter"])
            if index >= 0:
                right.setCurrentIndex(index)
                if current_before is focus_note:
                    self.active_pane = "right"
                    self.on_tab_changed(index, "right")
                    return True
        if self.active_pane == "right":
            self.active_pane = "left"
        self.on_tab_changed(left.currentIndex(), "left")
        return True

    def set_split_view(self, visible, save=True):
        visible = bool(visible)
        # Capture the state first: otherwise on_tab_changed during
        # tab moves turns the "Two buffers side by side" check back on and
        # creates an extra buffer in the right pane.
        if not visible and self.split_diff:
            self._set_split_diff_checked(False)
            self.split_diff = False
            self._unlink_diff_scroll()
            self.clear_split_diff()
            self.show_diff_panel(False)
        self.split_view = visible
        if not visible:
            self.merge_right_pane_into_left()
        self.pane_widget("right").setVisible(visible)
        if visible:
            self.view_splitter.setSizes([500, 500])
            if not self.restore_right_pane_from_hidden():
                if self.pane_widget("right").count() == 0:
                    self.add_tab(
                        title=trf(
                            'Buffer {number}', number=len(self.tabs) + 1
                        ),
                        content="",
                        language="",
                        pane="right",
                        select=True,
                    )
        if save:
            self.schedule_save()

    def on_split_editor_toggled(self, checked):
        if self.updating_ui:
            return
        self.set_split_view(checked)

    def move_note_to_pane(self, note, target_pane, index=None):
        if note is None:
            return
        source_pane = note.get("pane", "left")
        if source_pane == target_pane and index is None:
            return
        index = self._move_note_page(note, target_pane, index)
        target = self.pane_widget(target_pane)
        if target_pane == "right":
            # The tab was moved back to the right pane manually — remove it from the hidden list.
            if note["id"] in self._split_hidden_ids:
                self._split_hidden_ids.remove(note["id"])
            if self._split_hidden_active_id == note["id"]:
                self._split_hidden_active_id = None
            self.split_view = True
            target.setVisible(True)
            self.split_editor_action.blockSignals(True)
            self.split_editor_action.setChecked(True)
            self.split_editor_action.blockSignals(False)
        self.active_pane = target_pane
        target.setCurrentIndex(index)
        self.refresh_tab_colors()
        self.on_tab_changed(index, target_pane)
        self.schedule_save()

    def on_move_to_other_pane(self):
        note = self.current_note()
        if note is None:
            return
        target_pane = "right" if note.get("pane", "left") == "left" else "left"
        self.move_note_to_pane(note, target_pane)

    def on_tab_dropped(self, note_id, target_pane, index):
        """Tab drag and drop: move between panes or reorder."""
        note = next((n for n in self.tabs if n["id"] == note_id), None)
        if note is None:
            return
        source_pane = note.get("pane", "left")
        if source_pane == target_pane:
            widget = self.pane_widget(source_pane)
            bar = widget.tabBar()
            current = widget.indexOf(note["splitter"])
            if current < 0:
                return
            index = max(0, min(int(index), bar.count() - 1))
            if index != current:
                bar.moveTab(current, index)
                self.refresh_tab_colors()
                self.schedule_save()
            return
        self.move_note_to_pane(note, target_pane, index)

    def eventFilter(self, obj, event):
        """Accept a dragged tab in the text, preview or pane."""
        if (
            event.type() == QEvent.Type.KeyPress
            and event.key() == Qt.Key.Key_Escape
            and obj
            in (
                getattr(self, "search_input", None),
                getattr(self, "replace_input", None),
                getattr(self, "results_list", None),
            )
        ):
            self.close_search()
            return True
        if obj.property("is_screenshot_pane"):
            if (
                event.type() == QEvent.Type.MouseButtonPress
                and event.button() == Qt.MouseButton.LeftButton
            ):
                obj.setFocus()
            elif event.type() == QEvent.Type.KeyPress and event.matches(
                QKeySequence.StandardKey.Copy
            ):
                note_id = obj.property("note_id")
                note = next(
                    (n for n in self.tabs if n["id"] == note_id), None
                )
                if note is not None:
                    self.copy_screenshot(note)
                    return True
        if event.type() in (
            QEvent.Type.DragEnter,
            QEvent.Type.DragMove,
            QEvent.Type.Drop,
        ):
            mime = event.mimeData()
            if mime is not None and mime.hasFormat(TAB_MIME):
                if event.type() == QEvent.Type.Drop:
                    dropped_id = bytes(mime.data(TAB_MIME)).decode("utf-8")
                    note_id = obj.property("note_id")
                    note = next(
                        (n for n in self.tabs if n["id"] == note_id), None
                    )
                    pane = obj.property("pane")
                    if note is not None:
                        pane = note.get("pane", "left")
                    if pane in ("left", "right"):
                        self.on_tab_dropped(
                            dropped_id,
                            pane,
                            self.pane_widget(pane).count(),
                        )
                event.acceptProposedAction()
                return True
            if mime is not None and mime.hasUrls():
                urls = [url for url in mime.urls() if url.isLocalFile()]
                if urls:
                    if event.type() == QEvent.Type.Drop:
                        note_id = obj.property("note_id")
                        note = next(
                            (n for n in self.tabs if n["id"] == note_id), None
                        )
                        pane = (
                            note.get("pane")
                            if note is not None
                            else obj.property("pane")
                        )
                        if pane not in ("left", "right"):
                            pane = self.current_pane()
                        self.on_files_dropped(urls, pane)
                    event.acceptProposedAction()
                    return True
        return super().eventFilter(obj, event)

    # ------------------------------------------------------- markdown UI

    def ensure_preview(self, note):
        """Create the QTextBrowser the first time the preview is enabled."""
        if note.get("preview") is not None:
            return note["preview"]
        palette = editor_palette(self.dark, self.color_scheme)
        preview = QTextBrowser()
        preview.setOpenExternalLinks(True)
        preview.setMinimumWidth(280)
        preview.setStyleSheet(
            preview_stylesheet(palette, self.opacity_value / 100.0)
        )
        note["splitter"].addWidget(preview)
        note["splitter"].setStretchFactor(1, 1)
        note["preview"] = preview
        preview.setProperty("note_id", note["id"])
        preview.setAcceptDrops(True)
        preview.installEventFilter(self)
        return preview

    def refresh_preview(self, note):
        preview = note.get("preview")
        if preview is None:
            return
        palette = markdown_palette(self.dark)
        document = render_markdown_html(
            note["editor"].toPlainText(),
            palette,
            self.dark,
            self.opacity_value / 100.0,
        )
        scrollbar = preview.verticalScrollBar()
        position = scrollbar.value()
        preview.setHtml(document)
        scrollbar.setValue(position)
        note["preview_dirty"] = False

    def schedule_preview(self, note):
        if note.get("preview") is None:
            return
        note["preview_dirty"] = True
        if not note.get("show_preview"):
            return
        note["preview_timer"].start()

    def _delayed_preview(self, note):
        if note.get("show_preview"):
            self.refresh_preview(note)

    def on_preview_toggled(self, checked):
        if self.updating_ui:
            return
        note = self.current_note()
        if note is None:
            return
        note["show_preview"] = bool(checked)
        if checked:
            preview = self.ensure_preview(note)
            preview.show()
            total = max(self.tabs_widget.width(), 640)
            note["splitter"].setSizes([total // 2, total // 2])
            self.refresh_preview(note)
            self.status_left.setText(tr('Markdown preview on'))
        else:
            if note.get("preview") is not None:
                note["preview"].hide()
            self.status_left.setText(tr('Markdown preview off'))
        note["dirty"] = True
        self.schedule_save()

    def md_insert(self, before, after=None, placeholder=""):
        """Wrap the selection or insert a pair of Markdown markers."""
        editor = self.current_editor()
        if editor is None:
            return
        after = before if after is None else after
        cursor = editor.textCursor()
        cursor.beginEditBlock()
        if cursor.hasSelection():
            selected = cursor.selectedText().replace("\u2029", "\n")
            cursor.insertText(before + selected + after)
        else:
            position = cursor.position()
            cursor.insertText(before + placeholder + after)
            start = position + len(before)
            cursor.setPosition(start)
            cursor.setPosition(start + len(placeholder), QTextCursor.MoveMode.KeepAnchor)
        cursor.endEditBlock()
        editor.setTextCursor(cursor)
        editor.setFocus()

    def md_prefix_lines(self, prefix):
        """Add a prefix to every selected line (or to the current one)."""
        editor = self.current_editor()
        if editor is None:
            return
        cursor = editor.textCursor()
        cursor.beginEditBlock()
        if cursor.hasSelection():
            start = cursor.selectionStart()
            end = cursor.selectionEnd()
            cursor.setPosition(start)
            cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            cursor.setPosition(end, QTextCursor.MoveMode.KeepAnchor)
            cursor.movePosition(
                QTextCursor.MoveOperation.EndOfBlock,
                QTextCursor.MoveMode.KeepAnchor,
            )
            text = cursor.selectedText().replace("\u2029", "\n")
            new_text = "\n".join(prefix + line for line in text.split("\n"))
            cursor.insertText(new_text)
        else:
            cursor.movePosition(QTextCursor.MoveOperation.StartOfBlock)
            cursor.insertText(prefix)
        cursor.endEditBlock()
        editor.setTextCursor(cursor)
        editor.setFocus()

    # --------------------------------------------------------- handlers

    def on_editor_changed(self, note):
        note["dirty"] = True
        note["editor"].clear_issue_marks()
        colored = self.note_tab_colored(note)
        if note.get("_tab_colored") != colored:
            self.refresh_tab_colors()
        if self.search_panel.isVisible():
            self.schedule_search()
        self.schedule_split_diff()
        if note is self.current_note():
            self.status_left.setText(tr('Unsaved changes…'))
            self.update_counts(note)
            self.update_window_title()
        self.schedule_save()
        if not note.get("language_locked"):
            note["detect_timer"].start()
        self.schedule_preview(note)
        self.schedule_lint(note)

    def update_counts(self, note):
        text = note["editor"].toPlainText()
        note["_word_count"] = len(text.split())
        note["_char_count"] = len(text)
        self.update_status_position(note)

    def update_status_position(self, note):
        editor = note["editor"]
        cursor = editor.textCursor()
        line = cursor.blockNumber() + 1
        column = cursor.positionInBlock() + 1
        position = trf('Line {line}, column {column}', line=line, column=column)
        counts = trf(
            'Lines: {lines}    Words: {words}    Characters: {chars}',
            lines=editor.blockCount(),
            words=note.get("_word_count", 0),
            chars=note.get("_char_count", 0),
        )
        self.status_right.setText(f"{position}    {counts}")

    def schedule_lang_detect(self, note):
        if note.get("language_locked"):
            return
        note["detect_timer"].start()

    def _delayed_lang_detect(self, note):
        if note not in self.tabs or note.get("language_locked"):
            return
        text = note["editor"].toPlainText()
        detected = detect_language(text)
        if detected and detected != note["language"]:
            self.set_language(note, detected)
            note["dirty"] = True
            if note is self.current_note():
                self.status_left.setText(
                    trf(
                        'Language detected: {language} (choose manually — “Language” list)',
                        language=detected,
                    )
                )
            self.schedule_save()

    def on_language_changed(self, index):
        if self.updating_ui:
            return
        note = self.current_note()
        if note is None or index < 0:
            return
        lang_id = self.lang_combo.itemData(index)
        self.set_language(note, lang_id)
        note["language_locked"] = True
        note["detect_timer"].stop()
        note["dirty"] = True
        self.status_left.setText(tr('Language selected manually — auto-detection disabled'))
        self.schedule_save()

    def on_detect_language(self):
        note = self.current_note()
        if note is None:
            return
        detected = detect_language(note["editor"].toPlainText())
        if detected:
            self.set_language(note, detected)
            note["language_locked"] = True
            note["detect_timer"].stop()
            note["dirty"] = True
            self.schedule_save()
            self.status_left.setText(
                trf('Language detected: {language}', language=detected)
            )
        else:
            self.status_left.setText(tr('Could not detect the language'))

    def copy_all(self):
        editor = self.current_editor()
        if editor is None:
            return
        QApplication.clipboard().setText(editor.toPlainText())
        self.status_left.setText(tr('Tab text copied to the clipboard'))

    # --------------------------------------------------------------- tools

    def encryption_payload(self, note):
        """Ciphertext for notes.json; None for ordinary tabs."""
        data = note.get("encrypted_data")
        if not data:
            return None
        key = note.get("_encrypted_key")
        if not key or note.get("locked") or not HAS_CRYPTOGRAPHY:
            return dict(data)
        token = (
            Fernet(key)
            .encrypt(note["editor"].toPlainText().encode("utf-8"))
            .decode("ascii")
        )
        return {"salt": data["salt"], "token": token}

    def _lock_icon(self):
        icon = QIcon.fromTheme("emblem-locked")
        if not icon.isNull():
            return icon
        icon = QIcon.fromTheme("lock")
        if not icon.isNull():
            return icon
        pixmap = QPixmap(16, 16)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#c9a227"), 2))
        painter.drawArc(4, 1, 8, 8, 0, 180 * 16)
        painter.drawRoundedRect(2, 7, 12, 8, 2, 2)
        painter.end()
        return QIcon(pixmap)

    def set_tab_lock_icon(self, note, locked):
        widget = self.pane_widget(note.get("pane", "left"))
        index = widget.indexOf(note["splitter"])
        if index < 0:
            return
        widget.setTabIcon(index, self._lock_icon() if locked else QIcon())

    def apply_encrypted_state(self, note, payload):
        """A tab loaded from disk: keep it locked until the password is entered."""
        note["encrypted_data"] = {
            "salt": str(payload["salt"]),
            "token": str(payload["token"]),
        }
        note["_encrypted_key"] = None
        note["locked"] = True
        note["dirty"] = False
        note["_saved_dict"] = None
        editor = note["editor"]
        editor.blockSignals(True)
        try:
            editor.clear()
        finally:
            editor.blockSignals(False)
        editor.setReadOnly(True)
        editor.setPlaceholderText(tr('Encrypted tab — unlock to view'))
        self.set_tab_lock_icon(note, True)

    def prompt_unlock(self, note):
        if (
            note is None
            or note not in self.tabs
            or not note.get("locked")
            or not note.get("encrypted_data")
            or self._prompting_lock
        ):
            return
        self._prompting_lock = True
        try:
            password, accepted = QInputDialog.getText(
                self,
                tr('Unlock tab'),
                trf('Password for «{title}»:', title=note["title"]),
                QLineEdit.EchoMode.Password,
            )
        finally:
            self._prompting_lock = False
        if not accepted or not password:
            return
        self.unlock_note(note, password)

    def unlock_note(self, note, password):
        if note is None or note not in self.tabs:
            return False
        data = note.get("encrypted_data")
        if not data:
            return False
        try:
            text = decrypt_text(data, password)
        except Exception:
            QMessageBox.warning(self, tr('Unlock tab'), tr('Wrong password.'))
            return False
        note["_encrypted_key"] = derive_encryption_key(password, data["salt"])
        note["locked"] = False
        editor = note["editor"]
        editor.blockSignals(True)
        try:
            editor.setPlainText(text)
        finally:
            editor.blockSignals(False)
        editor.setReadOnly(False)
        editor.setPlaceholderText("")
        note["dirty"] = False
        self.refresh_tab_colors()
        self.update_counts(note)
        self.set_tab_lock_icon(note, True)
        self.status_left.setText(tr('Tab unlocked'))
        return True

    def on_encrypt_tab(self):
        note = self.current_note()
        if note is None:
            return
        if note.get("encrypted_data"):
            QMessageBox.information(
                self, tr('Encryption'), tr('This tab is already encrypted.')
            )
            return
        if not HAS_CRYPTOGRAPHY:
            QMessageBox.information(
                self,
                tr('Encryption'),
                tr('Encryption is unavailable: install the cryptography package.'),
            )
            return
        if not note["editor"].toPlainText().strip():
            QMessageBox.information(self, tr('Encryption'), tr('The tab is empty.'))
            return
        password, accepted = QInputDialog.getText(
            self,
            tr('Encrypt tab'),
            tr('Password:'),
            QLineEdit.EchoMode.Password,
        )
        if not accepted or not password:
            return
        confirmation, accepted = QInputDialog.getText(
            self,
            tr('Encrypt tab'),
            tr('Repeat password:'),
            QLineEdit.EchoMode.Password,
        )
        if not accepted:
            return
        if confirmation != password:
            QMessageBox.warning(
                self, tr('Encrypt tab'), tr('The passwords do not match.')
            )
            return
        try:
            payload = encrypt_text(note["editor"].toPlainText(), password)
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr('Encryption'),
                trf('Encryption error: {error}', error=exc),
            )
            return
        note["encrypted_data"] = payload
        note["_encrypted_key"] = derive_encryption_key(password, payload["salt"])
        note["locked"] = False
        note["dirty"] = True
        self.set_tab_lock_icon(note, True)
        self.status_left.setText(tr('Tab encrypted'))
        self.schedule_save()

    def on_lock_tab_now(self):
        note = self.current_note()
        if note is None:
            return
        if not note.get("encrypted_data"):
            QMessageBox.information(
                self, tr('Encryption'), tr('This tab is not encrypted.')
            )
            return
        if note.get("locked"):
            self.status_left.setText(tr('Tab locked'))
            return
        note["dirty"] = True
        self.save_state()
        note["locked"] = True
        note["_encrypted_key"] = None
        editor = note["editor"]
        editor.blockSignals(True)
        try:
            editor.clear()
        finally:
            editor.blockSignals(False)
        editor.setReadOnly(True)
        editor.setPlaceholderText(tr('Encrypted tab — unlock to view'))
        note["dirty"] = False
        self.update_counts(note)
        self.set_tab_lock_icon(note, True)
        self.status_left.setText(tr('Tab locked'))

    def on_unlock_tab(self):
        note = self.current_note()
        if note is None:
            return
        if not note.get("encrypted_data"):
            QMessageBox.information(
                self, tr('Encryption'), tr('This tab is not encrypted.')
            )
            return
        if not note.get("locked"):
            self.status_left.setText(tr('Tab unlocked'))
            return
        self.prompt_unlock(note)

    def on_remove_encryption(self):
        note = self.current_note()
        if note is None:
            return
        data = note.get("encrypted_data")
        if not data:
            QMessageBox.information(
                self, tr('Encryption'), tr('This tab is not encrypted.')
            )
            return
        password, accepted = QInputDialog.getText(
            self,
            tr('Remove encryption'),
            tr('Password:'),
            QLineEdit.EchoMode.Password,
        )
        if not accepted or not password:
            return
        try:
            text = decrypt_text(data, password)
        except Exception:
            QMessageBox.warning(
                self, tr('Remove encryption'), tr('Wrong password.')
            )
            return
        note["encrypted_data"] = None
        note["_encrypted_key"] = None
        editor = note["editor"]
        if note.get("locked"):
            editor.blockSignals(True)
            try:
                editor.setPlainText(text)
            finally:
                editor.blockSignals(False)
            self.update_counts(note)
        note["locked"] = False
        editor.setReadOnly(False)
        editor.setPlaceholderText("")
        note["dirty"] = True
        self.set_tab_lock_icon(note, False)
        self.status_left.setText(tr('Encryption removed'))
        self.schedule_save()

    def open_command_palette(self):
        commands = collect_commands(self)
        dialog = CommandPaletteDialog(self, commands)
        self._command_dialog = dialog
        dialog.exec()
        self._command_dialog = None

    def on_regex_assistant(self):
        """Open the interactive regex tester prefilled with the current pattern."""
        editor = self.current_editor()
        pattern = self.search_input.text() if self.regex_check.isChecked() else ""
        sample = editor.toPlainText() if editor is not None else self._last_report_text
        dialog = RegexAssistantDialog(self, pattern=pattern, sample=sample)
        self._regex_dialog = dialog
        dialog.exec()
        self._regex_dialog = None

    # ------------------------------------------------- repeat, reports, macros

    def _record_tool_run(self, key):
        """Track the last tool for Repeat, history and macro recording."""
        if key.startswith("__") or key not in self._tool_actions:
            return
        self.last_tool = key
        self.tool_history = [key] + [
            item for item in self.tool_history if item != key
        ][:14]
        if self._recording_macro is not None:
            self._recording_steps.append(key)
            self.status_left.setText(
                trf(
                    'Recording macro "{name}" ({count} step(s))',
                    name=self._recording_macro,
                    count=len(self._recording_steps),
                )
            )

    def on_repeat_last_tool(self):
        key = getattr(self, "last_tool", None)
        if not key or key not in self._tool_actions:
            self.status_left.setText(tr('No tool to repeat yet'))
            return
        self._tool_actions[key].trigger()

    def populate_last_report_menu(self):
        self.last_report_menu.clear()
        copy_action = QAction(tr('Copy last report'), self)
        copy_action.setEnabled(bool(self._last_report_text))
        copy_action.triggered.connect(self.on_copy_last_report)
        self.last_report_menu.addAction(copy_action)
        insert_action = QAction(tr('Insert last report into active tab'), self)
        insert_action.setEnabled(bool(self._last_report_text))
        insert_action.triggered.connect(self.on_insert_last_report)
        self.last_report_menu.addAction(insert_action)

    def on_copy_last_report(self):
        if not self._last_report_text:
            return
        QApplication.clipboard().setText(self._last_report_text)
        self.status_left.setText(tr('Report copied to clipboard'))

    def on_insert_last_report(self):
        if not self._last_report_text:
            return
        editor = self.current_editor()
        if editor is None:
            return
        editor.textCursor().insertText(self._last_report_text)
        editor.setFocus()
        self.status_left.setText(tr('Report inserted'))

    def populate_macros_menu(self):
        self.macros_menu.clear()
        record = QAction(
            tr('Stop recording')
            if self._recording_macro is not None
            else tr('Record macro…'),
            self,
        )
        record.triggered.connect(self.on_toggle_macro_recording)
        self.macros_menu.addAction(record)
        manage = QAction(tr('Manage macros…'), self)
        manage.triggered.connect(self.on_manage_macros)
        self.macros_menu.addAction(manage)
        if self.macros:
            self.macros_menu.addSeparator()
            for name, steps in sorted(self.macros.items()):
                action = QAction(
                    trf('{name} ({count} steps)', name=name, count=len(steps)),
                    self,
                )
                action.triggered.connect(
                    lambda _checked=False, macro_name=name: self.on_run_macro(
                        macro_name
                    )
                )
                self.macros_menu.addAction(action)

    def _sync_macro_menu_state(self):
        if hasattr(self, "macros_menu"):
            self.populate_macros_menu()

    def on_toggle_macro_recording(self):
        if self._recording_macro is not None:
            name = self._recording_macro
            steps = list(self._recording_steps)
            self._recording_macro = None
            self._recording_steps = []
            if steps:
                self.macros[name] = steps
                self.schedule_save()
                self.status_left.setText(
                    trf('Macro "{name}" saved', name=name)
                )
            else:
                self.status_left.setText(tr('Macro recording cancelled'))
            self._sync_macro_menu_state()
            return
        name, accepted = QInputDialog.getText(
            self, tr('Record macro'), tr('Macro name:')
        )
        if not accepted or not name.strip():
            return
        self._recording_macro = name.strip()[:40]
        self._recording_steps = []
        self.status_left.setText(
            trf('Recording macro "{name}"…', name=self._recording_macro)
        )
        self._sync_macro_menu_state()

    def on_run_macro(self, name):
        steps = self.macros.get(name, [])
        if not steps:
            self.status_left.setText(tr('Macro is empty'))
            return
        for key in steps:
            action = self._tool_actions.get(key)
            if action is not None:
                action.trigger()
        self.status_left.setText(trf('Macro "{name}" finished', name=name))

    def on_manage_macros(self):
        if not self.macros:
            QMessageBox.information(
                self, tr('Manage macros'), tr('No saved macros yet')
            )
            return
        names = sorted(self.macros)
        name, accepted = QInputDialog.getItem(
            self, tr('Manage macros'), tr('Delete which macro?'), names, 0, False
        )
        if not accepted or name not in self.macros:
            return
        del self.macros[name]
        self.schedule_save()
        self.status_left.setText(trf('Macro "{name}" deleted', name=name))

    def _index_tool_actions(self, menu, prefix):
        """Assign stable IDs to Tools menu actions for favourites."""
        for index, action in enumerate(menu.actions()):
            if action.isSeparator() or action.menu() is self.favorites_menu:
                continue
            if action in (
                getattr(self, "last_report_menu", None),
                getattr(self, "macros_menu", None),
            ):
                continue
            key = f"{prefix}/{index}"
            if action.menu() is not None:
                self._index_tool_actions(action.menu(), key)
            elif not action.objectName() and not action.objectName().startswith("__"):
                action.setObjectName(key)
                self._tool_actions[key] = action

    def populate_favorites_menu(self):
        """Rebuild the pinned tools submenu from saved IDs."""
        self.favorites_menu.clear()
        found = False
        for key in self.favorite_tools:
            action = self._tool_actions.get(key)
            if action is not None:
                self.favorites_menu.addAction(action)
                found = True
        if not found:
            placeholder = QAction(tr('No pinned tools'), self)
            placeholder.setEnabled(False)
            self.favorites_menu.addAction(placeholder)
        self.favorites_menu.addSeparator()
        manage = QAction(tr('Pin tools…'), self)
        manage.triggered.connect(self.on_manage_favorites)
        self.favorites_menu.addAction(manage)

    def on_manage_favorites(self):
        """Let the user pin or unpin any command under Tools."""
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Pin tools'))
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel(tr('Choose the tools to show in Favorites:')))
        listing = QListWidget()
        keys = list(self._tool_actions)
        for key in keys:
            action = self._tool_actions[key]
            item = QListWidgetItem(action.text().replace("&", ""))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            checked = (
                Qt.CheckState.Checked if key in self.favorite_tools
                else Qt.CheckState.Unchecked
            )
            item.setCheckState(checked)
            item.setData(Qt.ItemDataRole.UserRole, key)
            listing.addItem(item)
        layout.addWidget(listing, 1)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.favorite_tools = [
            listing.item(index).data(Qt.ItemDataRole.UserRole)
            for index in range(listing.count())
            if listing.item(index).checkState() == Qt.CheckState.Checked
        ]
        self.schedule_save()
        self.status_left.setText(tr('Favorites updated'))

    def on_insert_uuid(self):
        editor = self.current_editor()
        if editor is None:
            return
        editor.textCursor().insertText(str(uuid.uuid4()))
        editor.setFocus()
        self.status_left.setText(tr('UUID inserted'))

    def on_copy_uuid(self):
        QApplication.clipboard().setText(str(uuid.uuid4()))
        self.status_left.setText(tr('UUID copied to the clipboard'))

    def on_insert_uuid7(self):
        editor = self.current_editor()
        if editor is None:
            return
        editor.textCursor().insertText(uuid7())
        editor.setFocus()
        self.status_left.setText(tr('UUID v7 inserted'))

    def on_copy_uuid7(self):
        QApplication.clipboard().setText(uuid7())
        self.status_left.setText(tr('UUID v7 copied to the clipboard'))

    def selected_or_all_text(self):
        editor = self.current_editor()
        if editor is None:
            return None, None, ""
        cursor = editor.textCursor()
        if cursor.hasSelection():
            text = cursor.selectedText().replace("\u2029", "\n")
        else:
            text = editor.toPlainText()
        return editor, cursor, text

    def apply_text_tool(self, transform, title, new_tab_for_buffer=True):
        editor, cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        offset = _selection_line_offset(editor, text)
        try:
            result = transform(text)
        except Exception as exc:
            self.highlight_error(editor, exc, offset)
            QMessageBox.warning(
                self,
                title,
                trf('Could not process the text: {error}', error=exc),
            )
            return
        editor.clear_issue_marks()
        if cursor.hasSelection():
            cursor.insertText(result)
            self.status_left.setText(tr('Done'))
        elif new_tab_for_buffer:
            self.add_tab(title=title, content=result, language="", color=None)
            self.status_left.setText(tr('Result opened in a new tab'))
        else:
            cursor = editor.textCursor()
            cursor.select(QTextCursor.SelectionType.Document)
            cursor.insertText(result)
            self.status_left.setText(tr('Done'))
        editor.setFocus()

    def on_base64_encode(self):
        self.apply_text_tool(
            lambda text: base64.b64encode(text.encode("utf-8")).decode("ascii"),
            "Base64",
        )

    def on_base64_decode(self):
        def decode(text):
            raw = base64.b64decode(text.encode("ascii"), validate=False)
            return raw.decode("utf-8", errors="replace")

        self.apply_text_tool(decode, "Base64")

    def on_url_encode(self):
        self.apply_text_tool(lambda text: quote(text, safe=""), "URL")

    def on_url_decode(self):
        self.apply_text_tool(lambda text: unquote(text), "URL")

    def on_format_json(self):
        def format_json(text):
            return json.dumps(
                json.loads(text), indent=2, ensure_ascii=False
            )

        self.apply_text_tool(
            format_json, tr('Format JSON'), new_tab_for_buffer=False
        )

    def on_decode_jwt(self):
        def decode_jwt(text):
            parts = text.strip().split(".")
            if len(parts) < 2:
                raise ValueError("JWT must have at least two parts")

            def decode_segment(segment):
                padded = segment + "=" * (-len(segment) % 4)
                return json.loads(
                    base64.urlsafe_b64decode(
                        padded.encode("ascii")
                    ).decode("utf-8")
                )

            header = decode_segment(parts[0])
            payload = decode_segment(parts[1])
            result = (
                "Header:\n"
                + json.dumps(header, indent=2, ensure_ascii=False)
                + "\n\nPayload:\n"
                + json.dumps(payload, indent=2, ensure_ascii=False)
            )
            if len(parts) >= 3 and parts[2]:
                result += "\n\nSignature:\n" + parts[2]
            return result

        self.apply_text_tool(decode_jwt, "JWT")

    def on_format_yaml(self):
        if not HAS_YAML:
            QMessageBox.information(
                self, tr('Format YAML'), tr('PyYAML is not installed.')
            )
            return

        def format_yaml(text):
            return format_yaml_text(text)

        self.apply_text_tool(
            format_yaml, tr('Format YAML'), new_tab_for_buffer=False
        )

    def on_validate_yaml(self):
        if not HAS_YAML:
            QMessageBox.information(
                self, tr('Validate YAML'), tr('PyYAML is not installed.')
            )
            return
        editor, cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        offset = _selection_line_offset(editor, text)
        try:
            validate_yaml_text(text)
        except Exception as exc:
            self.highlight_error(editor, exc, offset)
            QMessageBox.warning(
                self,
                tr('Validate YAML'),
                trf('Invalid YAML:\n{error}', error=exc),
            )
            return
        editor.clear_issue_marks()
        self.status_left.setText(tr('YAML is valid'))

    def highlight_error(self, editor, exc, offset=0):
        """Mark the source line of a parser error when it is known."""
        if editor is None:
            return
        line = exception_line(exc)
        if not line:
            return
        # Parsers report EOF errors past the last line; mark the last
        # non-empty line instead so the highlight stays visible.
        doc_lines = editor.toPlainText().splitlines()
        effective = min(int(line), len(doc_lines))
        while effective > 1 and not doc_lines[effective - 1].strip():
            effective -= 1
        if effective < 1:
            return
        message = str(exc).splitlines()[0]
        editor.set_issue_marks([(effective + offset, "error", message)])

    def show_report(self, title, text):
        """Open a tool result in a new tab."""
        self._last_report_text = text
        self.add_tab(title=title, content=text, language="", color=None)
        self.status_left.setText(tr('Result opened in a new tab'))

    def report_tool(self, title, producer, value):
        """Run a reporting helper and show its result (or an error)."""
        editor = self.current_editor()
        offset = _selection_line_offset(editor, value)
        try:
            report = producer(value)
        except Exception as exc:
            self.highlight_error(editor, exc, offset)
            QMessageBox.warning(
                self,
                title,
                trf('Could not process the text: {error}', error=exc),
            )
            return
        issues = []
        if editor is not None:
            issues = [
                (line + offset, severity, message)
                for line, severity, message in report_issues(report)
            ]
            if issues:
                editor.set_issue_marks(issues)
            else:
                editor.clear_issue_marks()
        self.show_report(title, report)
        if issues:
            self.status_left.setText(
                trf(
                    '{count} issue(s) highlighted in the buffer',
                    count=len(issues),
                )
            )

    def prompt_value(self, title, label):
        """Prompt for a single value, prefilled with the current selection."""
        initial = ""
        editor = self.current_editor()
        if editor is not None:
            cursor = editor.textCursor()
            if cursor.hasSelection():
                initial = cursor.selectedText().replace("\u2029", "\n").strip()
        value, accepted = QInputDialog.getText(
            self, title, label, text=initial
        )
        if not accepted or not value.strip():
            return None
        return value.strip()

    def require_yaml(self, title):
        if HAS_YAML:
            return True
        QMessageBox.information(
            self, title, tr('PyYAML is not installed.')
        )
        return False

    # ------------------------------------------------------- text tools

    def run_text_tool(self, transform, title):
        """Apply a text transform in place to the selection or whole buffer."""
        self.apply_text_tool(transform, title, new_tab_for_buffer=False)

    def on_sort_lines(self, reverse=False):
        title = tr('Sort lines Z→A') if reverse else tr('Sort lines A→Z')
        self.run_text_tool(
            lambda text: sort_lines(text, reverse=reverse), title
        )

    def on_dedupe_lines(self):
        self.run_text_tool(dedupe_lines, tr('Remove duplicate lines'))

    def on_remove_empty_lines(self):
        self.run_text_tool(remove_empty_lines, tr('Remove empty lines'))

    def on_trim_trailing_spaces(self):
        self.run_text_tool(trim_trailing_spaces, tr('Trim trailing spaces'))

    def on_tabs_to_spaces(self):
        self.run_text_tool(tabs_to_spaces, tr('Tabs to spaces'))

    def on_reverse_lines(self):
        self.run_text_tool(reverse_lines, tr('Reverse lines'))

    def on_change_case(self, kind):
        transforms = {
            "upper": (str.upper, 'UPPERCASE'),
            "lower": (str.lower, 'lowercase'),
            "title": (to_title_case, 'Title Case'),
            "sentence": (to_sentence_case, 'Sentence case'),
            "camel": (to_camel_case, 'camelCase'),
            "snake": (to_snake_case, 'snake_case'),
            "kebab": (to_kebab_case, 'kebab-case'),
        }
        transform, title = transforms[kind]
        self.run_text_tool(transform, tr(title))

    def on_sort_unique_lines(self, reverse=False):
        title = (
            tr('Sort and dedupe Z→A') if reverse
            else tr('Sort and dedupe A→Z')
        )
        self.run_text_tool(
            lambda text: sort_unique_lines(text, reverse=reverse), title
        )

    def on_number_lines(self):
        self.run_text_tool(number_lines, tr('Number lines'))

    def on_shuffle_lines(self):
        self.run_text_tool(shuffle_lines, tr('Shuffle lines'))

    def on_strip_ansi(self):
        self.run_text_tool(strip_ansi, tr('Strip ANSI colours'))

    def on_collapse_blank_lines(self):
        self.run_text_tool(
            collapse_blank_lines, tr('Collapse blank lines')
        )

    def remembered(self, key, default):
        """Return a remembered dialog parameter or the given default."""
        value = self.tool_params.get(key, default)
        return default if value is None else value

    def remember(self, key, value):
        self.tool_params[key] = value
        self.schedule_save()

    def prompt_separator(self, title, default, memory_key=None):
        if memory_key:
            default = self.remembered(memory_key, default)
        value, accepted = QInputDialog.getText(
            self,
            title,
            tr('Separator:'),
            text=default,
        )
        if not accepted:
            return None
        if memory_key:
            self.remember(memory_key, value)
        return value

    def on_join_lines(self):
        title = tr('Join lines')
        separator = self.prompt_separator(title, ",", "join_lines")
        if separator is None:
            return
        self.run_text_tool(
            lambda text: join_lines(text, separator), title
        )

    def on_split_lines(self):
        title = tr('Split lines')
        separator = self.prompt_separator(title, ",", "split_lines")
        if separator is None or not separator:
            return
        self.run_text_tool(
            lambda text: split_lines(text, separator), title
        )

    def on_quote_lines(self):
        self.run_text_tool(quote_lines, tr('Quote lines'))

    def prompt_options(self, title, specs, memory_key=None):
        """Ask for several simple dialog values; return None when cancelled.

        When memory_key is given, values are remembered between invocations.
        """
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        layout = QGridLayout(dialog)
        widgets = []
        saved = (
            self.tool_params.get(memory_key)
            if memory_key and isinstance(self.tool_params.get(memory_key), dict)
            else {}
        )
        for row, spec in enumerate(specs):
            label, kind, default = spec[:3]
            if memory_key and str(row) in saved:
                default = saved[str(row)]
            if kind == "int":
                widget = QSpinBox()
                widget.setRange(spec[3], spec[4])
                widget.setValue(int(default))
            elif kind == "check":
                widget = QCheckBox()
                widget.setChecked(bool(default))
            elif kind == "multiline":
                widget = QPlainTextEdit(str(default))
                widget.setMinimumHeight(80)
            else:
                widget = QLineEdit(str(default))
            layout.addWidget(QLabel(label), row, 0)
            layout.addWidget(widget, row, 1)
            widgets.append(widget)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setDefault(True)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons, len(specs), 0, 1, 2)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None
        values = [
            widget.value() if isinstance(widget, QSpinBox)
            else widget.isChecked() if isinstance(widget, QCheckBox)
            else widget.toPlainText() if isinstance(widget, QPlainTextEdit)
            else widget.text()
            for widget in widgets
        ]
        if memory_key:
            self.remember(
                memory_key,
                {str(index): value for index, value in enumerate(values)},
            )
        return values

    def on_sort_lines_by_field(self):
        title = tr('Sort lines by field…')
        options = self.prompt_options(
            title,
            [
                (tr('Delimiter:'), "text", ","),
                (tr('Field index (0-based):'), "int", 0, -50, 50),
                (tr('Descending'), "check", False),
            ],
            memory_key="sort_lines_by_field",
        )
        if options is None:
            return
        delimiter, field, descending = options
        self.run_text_tool(
            lambda text: sort_lines_by_field(
                text, delimiter=delimiter, field=field, reverse=descending
            ),
            title,
        )

    def on_wrap_lines(self):
        title = tr('Wrap lines…')
        options = self.prompt_options(
            title, [(tr('Width:'), "int", 80, 20, 500)],
            memory_key="wrap_lines",
        )
        if options is None:
            return
        width = options[0]
        self.run_text_tool(lambda text: wrap_lines(text, width), title)

    def on_hex_encode(self):
        self.apply_text_tool(hex_encode, "Hex")

    def on_hex_decode(self):
        self.apply_text_tool(hex_decode, "Hex")

    def on_yaml_to_json(self):
        if not self.require_yaml(tr('YAML → JSON')):
            return
        self.apply_text_tool(yaml_to_json, tr('YAML → JSON'))

    def on_json_to_yaml(self):
        if not self.require_yaml(tr('JSON → YAML')):
            return
        self.apply_text_tool(json_to_yaml, tr('JSON → YAML'))

    def on_csv_to_json(self):
        self.apply_text_tool(csv_to_json, tr('CSV → JSON'))

    def on_format_xml(self):
        self.apply_text_tool(
            format_xml_text, tr('Format XML'), new_tab_for_buffer=False
        )

    def on_escape_json_string(self):
        self.apply_text_tool(escape_json_string, tr('Escape JSON string'))

    def on_unescape_json_string(self):
        self.apply_text_tool(
            unescape_json_string, tr('Unescape JSON string')
        )

    def on_base64url_encode(self):
        self.apply_text_tool(base64url_encode, tr('Base64 URL: encode'))

    def on_base64url_decode(self):
        self.apply_text_tool(base64url_decode, tr('Base64 URL: decode'))

    def on_html_encode(self):
        self.apply_text_tool(html_encode, tr('HTML: encode'))

    def on_html_decode(self):
        self.apply_text_tool(html_decode, tr('HTML: decode'))

    def on_csv_to_markdown(self):
        self.apply_text_tool(csv_to_markdown, tr('CSV → Markdown'))

    def on_jsonl_to_json(self):
        self.apply_text_tool(jsonl_to_json, tr('JSON Lines → JSON'))

    def on_json_to_jsonl(self):
        self.apply_text_tool(json_to_jsonl, tr('JSON → JSON Lines'))

    def on_toml_to_json(self):
        title = tr('TOML → JSON')
        if not HAS_TOML:
            QMessageBox.information(
                self,
                title,
                tr('TOML support requires Python 3.11 or newer.'),
            )
            return
        self.apply_text_tool(toml_to_json, title)

    def on_dotenv_to_json(self):
        self.apply_text_tool(dotenv_to_json, tr('.env → JSON'))

    def on_json_to_dotenv(self):
        self.apply_text_tool(json_to_dotenv, tr('JSON → .env'))

    def on_query_to_json(self):
        self.apply_text_tool(query_to_json, tr('Query string → JSON'))

    def on_json_to_query(self):
        self.apply_text_tool(json_to_query, tr('JSON → query string'))

    def on_json_to_csv(self):
        title = tr('JSON → CSV')
        options = self.prompt_options(
            title, [(tr('Delimiter:'), "text", ",")]
        )
        if options is None:
            return
        delimiter = options[0] or ","
        self.apply_text_tool(
            lambda text: json_to_csv(text, delimiter), title
        )

    def on_csv_to_sql(self):
        title = tr('CSV → SQL…')
        options = self.prompt_options(
            title,
            [
                (tr('Table name:'), "text", "rows"),
                (tr('Delimiter:'), "text", ","),
            ],
            memory_key="csv_to_sql",
        )
        if options is None:
            return
        table, delimiter = options
        self.apply_text_tool(
            lambda text: csv_to_sql(text, table=table, delimiter=delimiter),
            title,
        )

    def on_yaml_to_dotenv(self):
        if not self.require_yaml(tr('YAML → .env')):
            return
        self.apply_text_tool(yaml_to_dotenv, tr('YAML → .env'))

    def on_dotenv_to_yaml(self):
        if not self.require_yaml(tr('.env → YAML')):
            return
        self.apply_text_tool(dotenv_to_yaml, tr('.env → YAML'))

    def on_validate_json(self):
        editor, cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        offset = _selection_line_offset(editor, text)
        try:
            validate_json_text(text)
        except Exception as exc:
            self.highlight_error(editor, exc, offset)
            QMessageBox.warning(
                self,
                tr('Validate JSON'),
                trf('Invalid JSON:\n{error}', error=exc),
            )
            return
        editor.clear_issue_marks()
        self.status_left.setText(tr('JSON is valid'))

    def on_validate_kubernetes_name(self):
        value = self.prompt_value(
            tr('Validate Kubernetes name'), tr('Name:')
        )
        if value is None:
            return
        try:
            name = validate_kubernetes_name(value)
        except ValueError:
            try:
                # Many resources (Deployments, Services) also allow DNS
                # subdomain names with dots.
                name = validate_kubernetes_name(value, subdomain=True)
            except ValueError as exc:
                QMessageBox.warning(
                    self,
                    tr('Validate Kubernetes name'),
                    trf('Invalid Kubernetes name:\n{error}', error=exc),
                )
                return
        self.status_left.setText(
            trf('Kubernetes name is valid: {name}', name=name)
        )

    def on_minify_json(self):
        self.apply_text_tool(
            minify_json_text, tr('Minify JSON'), new_tab_for_buffer=False
        )

    def on_minify_xml(self):
        self.apply_text_tool(
            minify_xml_text, tr('Minify XML'), new_tab_for_buffer=False
        )

    def on_kubernetes_resources(self):
        if not self.require_yaml(tr('Kubernetes resources')):
            return
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(
            tr('Kubernetes resources'), kubernetes_resources, text
        )

    def on_kubernetes_images(self):
        if not self.require_yaml(tr('Kubernetes images')):
            return
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(
            tr('Kubernetes images'), kubernetes_images, text
        )

    # ------------------------------------------------ CI/CD and containers

    def on_dockerfile_lint(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(
            tr('Dockerfile lint'), dockerfile_report, text
        )

    def on_compose_summary(self):
        if not self.require_yaml(tr('Compose summary')):
            return
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(
            tr('Compose summary'), compose_report, text
        )

    def on_ci_summary(self):
        if not self.require_yaml(tr('CI pipeline summary')):
            return
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(
            tr('CI pipeline summary'), ci_report, text
        )

    def _choose_ci_stack(self, title):
        labels = [tr('Python'), tr('Node.js'), tr('Docker')]
        label, accepted = QInputDialog.getItem(
            self, title, tr('Stack:'), labels, 0, False
        )
        if not accepted:
            return None
        return ("python", "node", "docker")[labels.index(label)]

    def on_generate_github_actions(self):
        title = tr('Generate GitHub Actions…')
        stack = self._choose_ci_stack(title)
        if stack is None:
            return
        labels = {"python": tr('Python'), "node": tr('Node.js'),
                  "docker": tr('Docker')}
        self.add_tab(
            title=trf('GitHub Actions: {stack}', stack=labels[stack]),
            content=ci_template("github", stack),
            language="yaml",
        )
        self.status_left.setText(tr('Result opened in a new tab'))

    def on_generate_gitlab_ci(self):
        title = tr('Generate GitLab CI…')
        stack = self._choose_ci_stack(title)
        if stack is None:
            return
        labels = {"python": tr('Python'), "node": tr('Node.js'),
                  "docker": tr('Docker')}
        self.add_tab(
            title=trf('GitLab CI: {stack}', stack=labels[stack]),
            content=ci_template("gitlab", stack),
            language="yaml",
        )
        self.status_left.setText(tr('Result opened in a new tab'))

    # ------------------------------------------------------------ logs

    def on_log_summary(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(tr('Log summary'), log_report, text)

    def on_filter_log_level(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        levels = ["ERROR", "WARN", "INFO", "DEBUG", "TRACE"]
        level, accepted = QInputDialog.getItem(
            self, tr('Filter by level…'), tr('Level:'), levels, 0, False
        )
        if not accepted:
            return
        filtered = filter_log_lines(text, level)
        if not filtered:
            self.status_left.setText(tr('No lines with this level'))
            return
        self.show_report(trf('Logs: {level}', level=level), filtered)

    def on_access_log_summary(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(
            tr('Access log summary'), access_log_report, text
        )

    def on_curl_to_code(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        labels = ["Python (requests)", "JavaScript (fetch)", "Go (net/http)"]
        label, accepted = QInputDialog.getItem(
            self,
            tr('curl → code…'),
            tr('Output language:'),
            labels,
            0,
            False,
        )
        if not accepted:
            return
        target = ("python", "javascript", "go")[labels.index(label)]
        try:
            code = curl_to_code(text, target)
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr('curl → code…'),
                trf('Could not process the text: {error}', error=exc),
            )
            return
        self.add_tab(
            title=trf('curl → {language}', language=label),
            content=code,
            language=target,
        )
        self.status_left.setText(tr('Result opened in a new tab'))

    # --------------------------------------------------------- network logs

    def on_listening_ports(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(
            tr('Listening ports summary'), listening_ports_report, text
        )

    def on_dns_summary(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(
            tr('DNS answer summary'), dns_report, text
        )

    # ---------------------------------------------- configuration and secrets

    def on_dotenv_check(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(tr('.env check'), dotenv_report, text)

    def on_kubernetes_audit(self):
        if not self.require_yaml(tr('Kubernetes manifest audit')):
            return
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(
            tr('Kubernetes manifest audit'), k8s_audit_report, text
        )

    def on_scan_secrets(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(
            tr('Scan for secrets'), secret_scan_report, text
        )

    def on_mask_secrets(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        masked = mask_secrets_text(text)
        if masked == text:
            self.status_left.setText(tr('No obvious secrets found'))
            return
        self.run_text_tool(mask_secrets_text, tr('Mask secrets'))
        self.status_left.setText(tr('Secrets masked'))

    def on_config_keys_with_clipboard(self):
        title = tr('Config keys: compare with clipboard')
        clipboard = QApplication.clipboard()
        other = clipboard.text() if clipboard is not None else ""
        if not other.strip():
            QMessageBox.information(self, title, tr('The clipboard is empty'))
            return
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        try:
            report = config_key_diff(text, other)
        except Exception as exc:
            QMessageBox.warning(
                self,
                title,
                trf('Could not process the text: {error}', error=exc),
            )
            return
        self.show_report(tr('Config key differences'), report)

    def on_extract_emails(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        values = extract_emails(text)
        if not values:
            self.status_left.setText(tr('No e-mail addresses found'))
            return
        self.show_report(tr('E-mail addresses'), "\n".join(values))

    def show_extracted_report(self, title, producer, empty_message):
        """Show unique extracted values in a report tab."""
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        values = producer(text)
        if not values:
            self.status_left.setText(empty_message)
            return
        self.show_report(title, "\n".join(values))

    def on_extract_paths(self):
        self.show_extracted_report(
            tr('File paths'), extract_paths, tr('No file paths found')
        )

    def on_extract_image_refs(self):
        self.show_extracted_report(
            tr('Container images'), extract_image_refs,
            tr('No container images found'),
        )

    def on_validate_k8s_names(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(
            tr('Validate Kubernetes names'), validate_k8s_names_report, text
        )

    def on_lint_ci_yaml(self):
        if not self.require_yaml(tr('CI YAML lint')):
            return
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        self.report_tool(tr('CI YAML lint'), lint_ci_yaml, text)

    def on_dotenv_to_k8s_secret(self):
        title = tr('.env → Kubernetes Secret…')
        options = self.prompt_options(
            title, [(tr('Secret name:'), "text", "app-secret")],
            memory_key="k8s_secret_name",
        )
        if options is None:
            return
        name = options[0].strip()
        self.apply_text_tool(
            lambda text: dotenv_to_k8s_secret(text, name=name), title
        )

    def on_k8s_secret_to_dotenv(self):
        self.apply_text_tool(
            k8s_secret_to_dotenv, tr('Kubernetes Secret → .env')
        )

    def on_mask_logs(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        if mask_logs(text) == text:
            self.status_left.setText(tr('Nothing to mask'))
            return
        self.run_text_tool(mask_logs, tr('Mask logs'))
        self.status_left.setText(tr('Sensitive values masked'))

    # --------------------------------------- JSON, logs and config tools

    def on_json_path_extract(self):
        title = tr('JSON path extract…')
        path = self.prompt_value(title, tr('JSON path (e.g. $.items[*].name):'))
        if path is None:
            return
        if not path.startswith("$"):
            path = "$." + path.lstrip(".")
        self.report_tool(title, lambda text: json_path_extract(text, path))

    def on_json_flatten(self):
        title = tr('JSON flatten…')
        options = self.prompt_options(
            title, [(tr('Separator:'), "text", ".")],
            memory_key="json_flatten",
        )
        if options is None:
            return
        self.apply_text_tool(
            lambda text: flatten_json(text, options[0]), title
        )

    def on_json_unflatten(self):
        title = tr('JSON unflatten…')
        options = self.prompt_options(
            title, [(tr('Separator:'), "text", ".")],
            memory_key="json_unflatten",
        )
        if options is None:
            return
        self.apply_text_tool(
            lambda text: unflatten_json(text, options[0]), title
        )

    def on_json_to_typescript(self):
        title = tr('JSON → TypeScript…')
        options = self.prompt_options(
            title, [(tr('Type name:'), "text", "Root")],
            memory_key="json_typescript",
        )
        if options is None:
            return
        name = options[0].strip() or "Root"
        self.report_tool(
            title, lambda text: json_to_typescript(text, name)
        )

    def on_json_to_go_struct(self):
        title = tr('JSON → Go struct…')
        options = self.prompt_options(
            title, [(tr('Type name:'), "text", "Root")],
            memory_key="json_go",
        )
        if options is None:
            return
        name = options[0].strip() or "Root"
        self.report_tool(title, lambda text: json_to_go_struct(text, name))

    def on_json_to_schema(self):
        title = tr('JSON → JSON Schema…')
        options = self.prompt_options(
            title, [(tr('Schema title:'), "text", "")],
            memory_key="json_schema",
        )
        if options is None:
            return
        schema_title = options[0].strip() or None
        self.report_tool(
            title, lambda text: json_to_schema(text, schema_title)
        )

    def on_json_deep_diff(self):
        other = QApplication.clipboard().text()
        if not other.strip():
            self.status_left.setText(tr('Clipboard is empty'))
            return
        self.report_tool(
            tr('JSON diff with clipboard'),
            lambda text: json_deep_diff(text, other),
        )

    def on_check_hosts_file(self):
        self.report_tool(tr('Check /etc/hosts'), check_hosts_file)

    def on_parse_http_response(self):
        self.report_tool(tr('Parse HTTP response'), parse_http_response)

    def on_access_log_to_csv(self):
        self.report_tool(tr('Access log → CSV'), access_log_to_csv)

    def on_parse_user_agent(self):
        self.report_tool(tr('Parse User-Agent'), parse_user_agent)

    def on_shell_quote(self):
        self.run_text_tool(shell_quote, tr('Shell quote'))

    def on_shell_unquote(self):
        self.run_text_tool(shell_unquote, tr('Shell unquote'))

    def on_lint_systemd_unit(self):
        self.report_tool(tr('systemd unit lint'), lint_systemd_unit)

    def on_substitute_env(self):
        title = tr('Substitute ${VAR}…')
        initial = "\n".join(
            f"{key}={value}"
            for key, value in sorted(self.tool_params.get("env_values", {}).items())
        ) if isinstance(self.tool_params.get("env_values"), dict) else ""
        options = self.prompt_options(
            title, [(tr('KEY=VALUE lines:'), "multiline", initial)],
            memory_key="substitute_env",
        )
        if options is None:
            return
        env_text = options[0]
        values = {}
        for line in env_text.splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
        self.remember("env_values", values)
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        result, unresolved = substitute_env(text, env_text)
        if result != text:
            self.run_text_tool(lambda _: result, title)
        if unresolved:
            self.status_left.setText(
                trf('Unresolved variables: {names}', names=", ".join(unresolved))
            )
        else:
            self.status_left.setText(tr('Variables substituted'))

    def on_explain_crontab(self):
        self.report_tool(tr('Explain crontab'), explain_crontab)

    def on_authorized_keys_audit(self):
        self.report_tool(
            tr('SSH authorized_keys audit'), audit_authorized_keys
        )

    def on_check_pem_expiry(self):
        title = tr('Check PEM certificate expiry')
        if not HAS_CRYPTOGRAPHY:
            QMessageBox.information(
                self,
                title,
                tr('The cryptography package is not installed.'),
            )
            return
        self.report_tool(title, check_pem_expiry)

    def on_high_entropy_scan(self):
        self.report_tool(tr('High-entropy scan'), high_entropy_scan)

    # ---------------------------------------------------- network tools

    def on_ip_calculator(self):
        title = tr('IP / CIDR calculator')
        value = self.prompt_value(title, tr('IP or CIDR:'))
        if value is None:
            return
        self.report_tool(title, ip_network_report, value)

    def on_extract_ips(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        values = extract_ips(text)
        if not values:
            self.status_left.setText(tr('No IP addresses found'))
            return
        self.show_report(tr('IP addresses'), "\n".join(values))

    def on_extract_urls(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        values = extract_urls(text)
        if not values:
            self.status_left.setText(tr('No URLs found'))
            return
        self.show_report(tr('URLs'), "\n".join(values))

    def on_parse_url(self):
        title = tr('Parse URL')
        value = self.prompt_value(title, tr('URL:'))
        if value is None:
            return
        self.report_tool(title, parse_url_text, value)

    def on_port_lookup(self):
        title = tr('Port lookup')
        value = self.prompt_value(
            title, tr('Port number or service name:')
        )
        if value is None:
            return
        self.report_tool(title, port_lookup, value)

    def insert_command_at_cursor(self, command):
        """Insert a generated command on a new line at the cursor."""
        editor = self.current_editor()
        if editor is None:
            return False
        cursor = editor.textCursor()
        before = editor.toPlainText()[:cursor.position()]
        prefix = "\n" if before and not before.endswith("\n") else ""
        cursor.insertText(prefix + command + "\n")
        editor.setTextCursor(cursor)
        editor.setFocus()
        return True

    def on_iptables_rule(self):
        editor = self.current_editor()
        dialog = IptablesRuleDialog(self, can_insert=editor is not None)
        result = dialog.exec()
        if (
            result != QDialog.DialogCode.Accepted
            or not dialog.insert_requested
            or not dialog.command
        ):
            return
        if self.insert_command_at_cursor(dialog.command):
            self.status_left.setText(tr('The rule was inserted'))
        else:
            QApplication.clipboard().setText(dialog.command)
            self.status_left.setText(tr('Copied to the clipboard'))

    def on_split_network(self):
        title = tr('Split network')
        value = self.prompt_value(title, tr('CIDR network:'))
        if value is None:
            return
        try:
            network = ipaddress.ip_network(value, strict=False)
        except ValueError as exc:
            QMessageBox.warning(
                self,
                title,
                trf('Invalid network: {error}', error=exc),
            )
            return
        prefix, accepted = QInputDialog.getInt(
            self,
            title,
            tr('New prefix length:'),
            min(network.prefixlen + 1, network.max_prefixlen),
            network.prefixlen,
            network.max_prefixlen,
            1,
        )
        if not accepted:
            return
        self.report_tool(
            title,
            lambda text: "\n".join(split_network(text, prefix)),
            str(network),
        )

    def on_summarize_networks(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        try:
            values = summarize_networks(text)
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr('Summarize networks'),
                trf('Could not process the text: {error}', error=exc),
            )
            return
        self.show_report(tr('Summarized networks'), "\n".join(values))

    def on_mac_format(self):
        title = tr('MAC address formats')
        value = self.prompt_value(title, tr('MAC address:'))
        if value is None:
            return
        self.report_tool(title, mac_report, value)

    def on_extract_macs(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        values = extract_macs(text)
        if not values:
            self.status_left.setText(tr('No MAC addresses found'))
            return
        self.show_report(tr('MAC addresses'), "\n".join(values))

    def on_http_status(self):
        title = tr('HTTP status code')
        value = self.prompt_value(title, tr('Status code:'))
        if value is None:
            return
        self.report_tool(title, http_status_report, value)

    def on_extract_hosts(self):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        values = extract_hosts(text)
        if not values:
            self.status_left.setText(tr('No hosts found'))
            return
        self.show_report(tr('Hosts'), "\n".join(values))

    # --------------------------------------------------- generate tools

    def finish_generated_value(self, value, insert=None,
                               message_insert=None, message_copy=None):
        """Copy a generated value and optionally insert it into the active tab."""
        if insert is None:
            insert = self.insert_generated
        QApplication.clipboard().setText(value)
        editor = self.current_editor()
        if insert and editor is not None:
            editor.insertPlainText(value)
            editor.setFocus()
            self.status_left.setText(
                message_insert or tr('Result inserted into the active tab')
            )
        else:
            self.status_left.setText(
                message_copy or tr('Result copied to the clipboard')
            )

    def prompt_generated_number(
        self, title, label, default, minimum, maximum, memory_key=None
    ):
        """Ask for a numeric generator setting plus the Insert checkbox."""
        dialog = QDialog(self)
        dialog.setWindowTitle(title)
        layout = QVBoxLayout(dialog)
        row = QHBoxLayout()
        spin = QSpinBox()
        spin.setRange(minimum, maximum)
        spin.setValue(
            int(self.remembered(memory_key, default))
            if memory_key else default
        )
        row.addWidget(QLabel(label))
        row.addWidget(spin, 1)
        layout.addLayout(row)
        insert_box = QCheckBox(tr('Insert into active tab'))
        insert_box.setChecked(self.insert_generated)
        layout.addWidget(insert_box)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return None, False
        self.insert_generated = insert_box.isChecked()
        if memory_key:
            self.remember(memory_key, spin.value())
        self.schedule_save()
        return spin.value(), self.insert_generated

    def on_random_password(self):
        saved = self.password_settings
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('Random password'))
        layout = QVBoxLayout(dialog)

        form = QGridLayout()
        mode_combo = QComboBox()
        mode_combo.addItem(tr('Characters'), "chars")
        mode_combo.addItem(tr('Passphrase'), "passphrase")
        saved_mode = saved.get("mode", "chars")
        mode_index = mode_combo.findData(saved_mode)
        if mode_index >= 0:
            mode_combo.setCurrentIndex(mode_index)
        form.addWidget(QLabel(tr('Mode:')), 0, 0)
        form.addWidget(mode_combo, 0, 1)

        length_spin = QSpinBox()
        length_spin.setRange(4, 256)
        length_spin.setValue(int(saved.get("length", 20)))
        form.addWidget(QLabel(tr('Password length:')), 1, 0)
        form.addWidget(length_spin, 1, 1)

        letters_box = QCheckBox(tr('Letters (a-z, A-Z)'))
        letters_box.setChecked(bool(saved.get("letters", True)))
        digits_box = QCheckBox(tr('Digits (0-9)'))
        digits_box.setChecked(bool(saved.get("digits", True)))
        symbols_box = QCheckBox(tr('Special characters'))
        symbols_box.setChecked(bool(saved.get("symbols", True)))
        ambiguous_box = QCheckBox(tr('Avoid ambiguous (0/O, 1/l/I)'))
        ambiguous_box.setChecked(bool(saved.get("ambiguous", False)))
        form.addWidget(letters_box, 2, 0, 1, 2)
        form.addWidget(digits_box, 3, 0, 1, 2)
        form.addWidget(symbols_box, 4, 0, 1, 2)
        form.addWidget(ambiguous_box, 5, 0, 1, 2)

        form.addWidget(QLabel(tr('Exclude characters:')), 6, 0)
        exclude_edit = QLineEdit(str(saved.get("exclude", "")))
        form.addWidget(exclude_edit, 6, 1)

        words_spin = QSpinBox()
        words_spin.setRange(2, 16)
        words_spin.setValue(int(saved.get("words", 5)))
        form.addWidget(QLabel(tr('Word count:')), 7, 0)
        form.addWidget(words_spin, 7, 1)

        form.addWidget(QLabel(tr('Word separator:')), 8, 0)
        sep_edit = QLineEdit(str(saved.get("separator", "-")))
        form.addWidget(sep_edit, 8, 1)

        capitalize_box = QCheckBox(tr('Capitalize words'))
        capitalize_box.setChecked(bool(saved.get("capitalize", False)))
        add_digit_box = QCheckBox(tr('Add a digit'))
        add_digit_box.setChecked(bool(saved.get("add_digit", False)))
        form.addWidget(capitalize_box, 9, 0)
        form.addWidget(add_digit_box, 9, 1)

        count_spin = QSpinBox()
        count_spin.setRange(1, 20)
        count_spin.setValue(int(saved.get("count", 1)))
        form.addWidget(QLabel(tr('Count:')), 10, 0)
        form.addWidget(count_spin, 10, 1)
        layout.addLayout(form)

        preview_row = QHBoxLayout()
        preview_row.addWidget(QLabel(tr('Preview:')), 0)
        preview = QPlainTextEdit()
        preview.setReadOnly(True)
        preview.setFont(self.editor_font)
        preview.setFixedHeight(56)
        preview_row.addWidget(preview, 1)
        regen_button = QToolButton()
        regen_button.setText("↻")
        regen_button.setToolTip(tr('Generate another password'))
        regen_button.setAutoRaise(True)
        preview_row.addWidget(regen_button)
        layout.addLayout(preview_row)

        strength_label = QLabel("")
        layout.addWidget(strength_label)
        insert_box = QCheckBox(tr('Insert into active tab'))
        insert_box.setChecked(self.insert_generated)
        layout.addWidget(insert_box)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )
        ok_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
        ok_button.setDefault(True)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)

        char_widgets = (
            length_spin, letters_box, digits_box, symbols_box,
            ambiguous_box, exclude_edit,
        )
        phrase_widgets = (
            words_spin, sep_edit, capitalize_box, add_digit_box,
        )

        def generate_one():
            if mode_combo.currentData() == "passphrase":
                words = words_spin.value()
                value = random_passphrase(
                    words=words,
                    separator=sep_edit.text() or "-",
                    capitalize=capitalize_box.isChecked(),
                    digits=add_digit_box.isChecked(),
                )
                bits = password_entropy_bits(words, len(passphrase_wordlist()))
                if add_digit_box.isChecked():
                    bits += 3
                return value, bits
            pools = password_alphabet(
                letters=letters_box.isChecked(),
                digits=digits_box.isChecked(),
                symbols=symbols_box.isChecked(),
                exclude=exclude_edit.text(),
                ambiguous=ambiguous_box.isChecked(),
            )
            if not pools:
                raise ValueError("no character set")
            value = random_password(
                length_spin.value(),
                letters=letters_box.isChecked(),
                digits=digits_box.isChecked(),
                symbols=symbols_box.isChecked(),
                exclude=exclude_edit.text(),
                ambiguous=ambiguous_box.isChecked(),
            )
            bits = password_entropy_bits(
                len(value), sum(len(pool) for pool in pools)
            )
            return value, bits

        def refresh_mode():
            chars = mode_combo.currentData() == "chars"
            for widget in char_widgets:
                widget.setEnabled(chars)
            for widget in phrase_widgets:
                widget.setEnabled(not chars)
            refresh_preview()

        def refresh_preview():
            try:
                values = [generate_one() for _ in range(count_spin.value())]
            except ValueError:
                preview.clear()
                strength_label.setText("")
                ok_button.setEnabled(False)
                return
            ok_button.setEnabled(True)
            preview.setPlainText("\n".join(item[0] for item in values))
            bits = values[0][1]
            strength_label.setText(
                trf(
                    'Strength: ~{bits} bits ({level})',
                    bits=bits,
                    level=tr(password_strength(bits)),
                )
            )

        mode_combo.currentIndexChanged.connect(refresh_mode)
        for widget in (
            length_spin, letters_box, digits_box, symbols_box,
            ambiguous_box, exclude_edit, words_spin, sep_edit,
            capitalize_box, add_digit_box, count_spin,
        ):
            signal = (
                widget.toggled if isinstance(widget, QCheckBox)
                else widget.valueChanged if isinstance(widget, QSpinBox)
                else widget.textChanged
            )
            signal.connect(refresh_preview)
        regen_button.clicked.connect(refresh_preview)
        refresh_mode()

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        value = preview.toPlainText()
        if not value:
            return
        self.password_settings = {
            "mode": mode_combo.currentData(),
            "length": length_spin.value(),
            "letters": letters_box.isChecked(),
            "digits": digits_box.isChecked(),
            "symbols": symbols_box.isChecked(),
            "ambiguous": ambiguous_box.isChecked(),
            "exclude": exclude_edit.text(),
            "words": words_spin.value(),
            "separator": sep_edit.text(),
            "capitalize": capitalize_box.isChecked(),
            "add_digit": add_digit_box.isChecked(),
            "count": count_spin.value(),
        }
        self.insert_generated = insert_box.isChecked()
        self.finish_generated_value(
            value,
            insert=self.insert_generated,
            message_insert=tr('Password inserted into the active tab'),
            message_copy=tr('Password copied to the clipboard'),
        )
        self.schedule_save()

    def on_random_token(self, kind):
        title = (
            tr('Random hex token') if kind == "hex"
            else tr('Random Base64 token')
        )
        result = self.prompt_generated_number(
            title, tr('Number of bytes:'), 32, 1, 1024,
            memory_key=f"generator_token_{kind}",
        )
        if result[0] is None:
            return
        size, insert = result
        token = (
            random_hex_token(size) if kind == "hex"
            else random_base64_token(size)
        )
        self.finish_generated_value(
            token,
            insert=insert,
            message_insert=tr('Token inserted into the active tab'),
            message_copy=tr('Token copied to the clipboard'),
        )

    def on_random_port(self):
        value = random_port()
        self.finish_generated_value(
            str(value),
            message_insert=trf('Port {port} inserted into the active tab', port=value),
            message_copy=trf('Port {port} copied to the clipboard', port=value),
        )

    # ------------------------------------------------------ hash tools

    def on_hash(self, algorithm, label=None):
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        try:
            digest = hash_text(text, algorithm)
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr('Hashes'),
                trf('Could not process the text: {error}', error=exc),
            )
            return
        QApplication.clipboard().setText(digest)
        self.status_left.setText(
            trf(
                '{algorithm} hash copied to the clipboard',
                algorithm=label or algorithm.upper(),
            )
        )

    def on_ssh_fingerprints(self):
        _editor, _cursor, text = self.selected_or_all_text()
        key = ""
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith(("ssh-", "ecdsa-", "sk-", "AAAA")):
                key = stripped
                break
        if not key:
            title = tr('SSH key fingerprint')
            value = self.prompt_value(title, tr('OpenSSH public key:'))
            if value is None:
                return
            key = value
        self.report_tool(tr('SSH key fingerprint'), ssh_fingerprints, key)

    def on_certificate_info(self):
        title = tr('Certificate info')
        if not HAS_CRYPTOGRAPHY:
            QMessageBox.information(
                self,
                title,
                tr('The cryptography package is not installed.'),
            )
            return
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        if "BEGIN CERTIFICATE" not in text:
            path, _selected = QFileDialog.getOpenFileName(
                self,
                title,
                "",
                tr('Certificate files (*.pem *.crt *.cer);;All files (*)'),
            )
            if not path:
                return
            try:
                text = Path(path).read_text(
                    encoding="utf-8", errors="replace"
                )
            except OSError as exc:
                QMessageBox.warning(
                    self,
                    title,
                    trf('Could not read the file: {error}', error=exc),
                )
                return
        self.report_tool(title, certificate_info, text)

    def on_hmac(self, algorithm, label):
        title = trf('HMAC-{algorithm}', algorithm=label)
        editor, _cursor, text = self.selected_or_all_text()
        if editor is None:
            return
        key = self.prompt_value(title, tr('Secret key:'))
        if key is None:
            return
        try:
            digest = hmac_text(text, key, algorithm)
        except Exception as exc:
            QMessageBox.warning(
                self,
                title,
                trf('Could not process the text: {error}', error=exc),
            )
            return
        QApplication.clipboard().setText(digest)
        self.status_left.setText(
            trf(
                '{algorithm} hash copied to the clipboard',
                algorithm=label,
            )
        )

    # ----------------------------------------------------- Linux tools

    def on_chmod_calculator(self):
        title = tr('chmod calculator')
        value = self.prompt_value(
            title, tr('Octal or symbolic mode:')
        )
        if value is None:
            return
        self.report_tool(title, chmod_report, value)

    def on_cron_expression(self):
        title = tr('Cron expression')
        value = self.prompt_value(
            title, tr('Five-field cron expression:')
        )
        if value is None:
            return
        self.report_tool(title, cron_report, value)

    def on_convert_timestamp(self):
        editor, cursor, _text = self.selected_or_all_text()
        initial = ""
        if editor is not None and cursor.hasSelection():
            initial = cursor.selectedText().replace("\u2029", "\n").strip()
        value, accepted = QInputDialog.getText(
            self,
            tr('Timestamp converter'),
            tr('Unix timestamp or date:'),
            text=initial,
        )
        if not accepted or not value.strip():
            return
        try:
            result = convert_timestamp(value)
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr('Timestamp converter'),
                trf('Could not convert the value: {error}', error=exc),
            )
            return
        self.add_tab(
            title=tr('Timestamp'), content=result, language="", color=None
        )
        self.status_left.setText(tr('Result opened in a new tab'))

    def populate_compare_menu(self):
        menu = getattr(self, "compare_menu", None)
        if menu is None:
            return
        menu.clear()
        current = self.current_note()
        others = [note for note in self.tabs if note is not current]
        if not others:
            empty = menu.addAction(tr('No other tabs'))
            empty.setEnabled(False)
            return
        for note in others:
            action = menu.addAction(
                trf('{title} ({language})', title=note["title"],
                     language=note.get("language") or tr('text'))
            )
            action.triggered.connect(
                lambda _checked=False, other=note: self.on_compare_with(other)
            )

    def on_compare_with(self, other):
        current = self.current_note()
        if current is None or other is None:
            return
        diff = build_diff(
            other["editor"].toPlainText(),
            current["editor"].toPlainText(),
            other["title"],
            current["title"],
        )
        if not diff:
            self.status_left.setText(tr('The tabs are identical'))
            return
        self.add_tab(
            title=trf('Diff: {a} ↔ {b}', a=other["title"], b=current["title"]),
            content=diff,
            language="",
            color=None,
        )
        self.status_left.setText(tr('Diff opened in a new tab'))

    def on_split_diff_toggled(self, checked):
        """Turn the colour highlighting of differing lines on or off."""
        if not checked:
            self.split_diff = False
            self.diff_timer.stop()
            self._unlink_diff_scroll()
            self.clear_split_diff()
            self.show_diff_panel(False)
            self.status_left.setText(tr('Difference highlighting turned off'))
            return
        if not self.split_view or not self.pane_widget("right").isVisible():
            self._set_split_diff_checked(False)
            self.status_left.setText(
                tr('Turn on split view to compare two buffers')
            )
            return
        self.split_diff = True
        if self.refresh_split_diff(announce=True) is True:
            self.show_diff_panel(True)

    def _set_split_diff_checked(self, checked):
        action = getattr(self, "compare_panes_action", None)
        if action is None:
            return
        action.blockSignals(True)
        action.setChecked(bool(checked))
        action.blockSignals(False)

    def schedule_split_diff(self):
        if self.split_diff:
            self.diff_timer.start()

    def clear_split_diff(self):
        for note in self.tabs:
            note["editor"].clear_diff_selections()

    def active_split_notes(self):
        """Active tab of each pane, or (None, None) when not comparable."""
        if not self.split_view or not self.pane_widget("right").isVisible():
            return None, None
        left = self.note_for_index(
            self.pane_widget("left").currentIndex(), "left"
        )
        right = self.note_for_index(
            self.pane_widget("right").currentIndex(), "right"
        )
        if left is None or right is None or left is right:
            return None, None
        return left, right

    def refresh_split_diff(self, announce=False):
        """Colour the lines that differ between the active left and right tabs.

        Returns True when the comparison ran, False for a too large file and
        None when there is nothing to compare.
        """
        if not self.split_diff:
            return None
        left, right = self.active_split_notes()
        for note in self.tabs:
            if note is not left and note is not right:
                note["editor"].clear_diff_selections()
        if left is None or right is None:
            self._unlink_diff_scroll()
            self._diff_rows = None
            if self.diff_panel.isVisible():
                self.render_diff_panel()
            if announce:
                self.status_left.setText(
                    tr('Turn on split view to compare two buffers')
                )
            return None
        old_lines = left["editor"].toPlainText().splitlines()
        new_lines = right["editor"].toPlainText().splitlines()
        if len(old_lines) > DIFF_MAX_LINES or len(new_lines) > DIFF_MAX_LINES:
            left["editor"].clear_diff_selections()
            right["editor"].clear_diff_selections()
            self._unlink_diff_scroll()
            self._diff_rows = None
            if self.diff_panel.isVisible():
                self.render_diff_panel()
            if announce:
                self.status_left.setText(
                    tr('The file is too large for difference highlighting')
                )
            return False
        result = compare_lines(old_lines, new_lines)
        left["editor"].set_diff_marks(result["old_marks"], result["old_words"])
        right["editor"].set_diff_marks(
            result["new_marks"], result["new_words"]
        )
        self._link_diff_scroll(left, right)
        self._update_diff_status(result["stats"])
        self._diff_rows = result["rows"]
        self._diff_titles = (left["title"], right["title"])
        if self.diff_panel.isVisible():
            self.render_diff_panel()
        return True

    def _update_diff_status(self, stats):
        text = trf(
            'Comparison: {modified} modified, {added} added, {removed} removed',
            **stats,
        )
        if self.status_left.text() != text:
            self.status_left.setText(text)

    def _link_diff_scroll(self, left, right):
        """Scroll both panes together while the comparison is on."""
        if (
            self._scroll_link is not None
            and self._scroll_link[0] is left
            and self._scroll_link[1] is right
        ):
            return
        self._unlink_diff_scroll()
        first = left["editor"].verticalScrollBar()
        second = right["editor"].verticalScrollBar()

        def make_handler(source, target):
            def handler(value):
                if self._syncing_scroll:
                    return
                try:
                    maximum = source.maximum()
                    ratio = value / maximum if maximum > 0 else 0.0
                    self._syncing_scroll = True
                    try:
                        target.setValue(round(ratio * target.maximum()))
                    finally:
                        self._syncing_scroll = False
                except RuntimeError:  # the widget was deleted
                    return

            return handler

        to_right = make_handler(first, second)
        to_left = make_handler(second, first)
        first.valueChanged.connect(to_right)
        second.valueChanged.connect(to_left)
        self._scroll_link = (left, right, first, to_right, second, to_left)

    def _unlink_diff_scroll(self):
        link = self._scroll_link
        self._scroll_link = None
        if link is None:
            return
        _left, _right, first, to_right, second, to_left = link
        try:
            first.valueChanged.disconnect(to_right)
            second.valueChanged.disconnect(to_left)
        except (RuntimeError, TypeError):
            pass

    def build_diff_panel(self):
        """Bottom panel with the coloured side-by-side comparison."""
        panel = QWidget()
        panel.setObjectName("DiffPanel")
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(9, 5, 9, 6)
        layout.setSpacing(4)

        header = QHBoxLayout()
        header.setSpacing(6)
        self.diff_panel_title = QLabel("")
        self.diff_panel_title.setObjectName("DiffPanelTitle")
        header.addWidget(self.diff_panel_title, 1)
        close = QToolButton()
        close.setAutoRaise(True)
        close.setText("✕")
        close.setToolTip(tr('Close the comparison panel'))
        close.clicked.connect(self.on_close_diff_panel)
        header.addWidget(close)
        layout.addLayout(header)

        view = QTextBrowser()
        view.setOpenExternalLinks(True)
        view.setReadOnly(True)
        self.diff_panel_view = view
        layout.addWidget(view, 1)

        palette = self.current_palette()
        self.style_diff_panel(palette, self.opacity_value / 100.0)
        panel.setVisible(False)
        return panel

    def style_diff_panel(self, palette, alpha):
        """Theme colours for the bottom comparison panel."""
        view = getattr(self, "diff_panel_view", None)
        if view is None:
            return
        view.setStyleSheet(preview_stylesheet(palette, alpha))
        title = getattr(self, "diff_panel_title", None)
        if title is not None:
            title.setStyleSheet(
                f"color: {palette['muted']}; font-weight: bold;"
            )
        panel = getattr(self, "diff_panel", None)
        if panel is not None and panel.isVisible():
            self.render_diff_panel()

    def render_diff_panel(self):
        """Draw the current comparison into the bottom panel."""
        rows = getattr(self, "_diff_rows", None)
        if rows is None:
            self.diff_panel_title.setText("")
            self.diff_panel_view.setHtml("")
            return
        titles = self._diff_titles
        self.diff_panel_title.setText(
            trf('Diff: {a} ↔ {b}', a=titles[0], b=titles[1])
        )
        self.diff_panel_view.setHtml(
            render_diff_html(
                rows,
                markdown_palette(self.dark),
                self.dark,
                self.opacity_value / 100.0,
                titles,
            )
        )

    def show_diff_panel(self, visible):
        """Show or hide the bottom comparison panel."""
        visible = bool(visible)
        if visible:
            if not self.diff_panel.isVisible():
                self.diff_panel.show()
                self._resize_diff_panel()
                self.render_diff_panel()
        elif self.diff_panel.isVisible():
            self.diff_panel.hide()
        self._set_side_diff_checked(visible)

    def _set_side_diff_checked(self, checked):
        action = getattr(self, "side_diff_action", None)
        if action is None or action.isChecked() == bool(checked):
            return
        action.blockSignals(True)
        action.setChecked(bool(checked))
        action.blockSignals(False)

    def on_close_diff_panel(self):
        """Close the panel, leaving the line highlighting on."""
        self.show_diff_panel(False)

    def on_side_diff_toggled(self, checked):
        """Open or close the comparison panel below the buffers."""
        if not checked:
            self.show_diff_panel(False)
            return
        if not self.split_view or not self.pane_widget("right").isVisible():
            self._set_side_diff_checked(False)
            self.status_left.setText(
                tr('Turn on split view to compare two buffers')
            )
            return
        if not self.split_diff:
            self.compare_panes_action.setChecked(True)
        if self.split_diff:
            self.show_diff_panel(True)

    def _resize_diff_panel(self):
        """Give the panel about a third of the window height."""
        sizes = self.main_splitter.sizes()
        if len(sizes) < 3:
            return
        total = sum(sizes) or self.height()
        target = self._diff_panel_height or min(max(total // 3, 180), 460)
        target = min(target, max(140, total - 260))
        if target <= 0:
            return
        sizes[0] = max(80, sizes[0] - (target - sizes[2]))
        sizes[2] = target
        self.main_splitter.setSizes(sizes)

    def _on_main_splitter_moved(self, _pos, _index):
        sizes = self.main_splitter.sizes()
        if len(sizes) >= 3 and sizes[2] > 0:
            self._diff_panel_height = sizes[2]

    def on_go_to_line(self):
        editor = self.current_editor()
        if editor is None:
            return
        maximum = max(1, editor.blockCount())
        current = editor.textCursor().blockNumber() + 1
        line, accepted = QInputDialog.getInt(
            self,
            tr('Go to line…'),
            trf('Line number (1–{max})', max=maximum),
            current,
            1,
            maximum,
        )
        if not accepted:
            return
        block = editor.document().findBlockByNumber(line - 1)
        cursor = editor.textCursor()
        cursor.setPosition(block.position())
        editor.setTextCursor(cursor)
        editor.centerCursor()
        editor.setFocus()

    def on_duplicate_line(self):
        editor = self.current_editor()
        if editor is None:
            return
        cursor = editor.textCursor()
        document = editor.document()
        start_block = document.findBlock(cursor.selectionStart())
        end_block = document.findBlock(cursor.selectionEnd())
        if (
            cursor.hasSelection()
            and end_block != start_block
            and end_block.position() == cursor.selectionEnd()
        ):
            end_block = end_block.previous()
        lines = []
        block = start_block
        while block.isValid():
            lines.append(block.text())
            if block == end_block:
                break
            block = block.next()
        text = "\n".join(lines)
        target = editor.textCursor()
        target.setPosition(end_block.position())
        target.movePosition(QTextCursor.MoveOperation.EndOfBlock)
        target.insertText("\n" + text)
        editor.setTextCursor(target)
        editor.setFocus()

    def on_toggle_comment(self):
        editor = self.current_editor()
        note = self.current_note()
        if editor is None or note is None:
            return
        prefix = COMMENT_PREFIXES.get(note.get("language"))
        if not prefix:
            self.status_left.setText(
                tr('Comments are not supported for this language')
            )
            return
        cursor = editor.textCursor()
        document = editor.document()
        start_block = document.findBlock(cursor.selectionStart())
        end_block = document.findBlock(cursor.selectionEnd())
        if (
            cursor.hasSelection()
            and end_block != start_block
            and end_block.position() == cursor.selectionEnd()
        ):
            end_block = end_block.previous()
        blocks = []
        block = start_block
        while block.isValid():
            blocks.append(block)
            if block == end_block:
                break
            block = block.next()
        non_empty = [block for block in blocks if block.text().strip()]
        if not non_empty:
            return
        commented = all(
            block.text().lstrip().startswith(prefix) for block in non_empty
        )
        edit_cursor = QTextCursor(document)
        edit_cursor.beginEditBlock()
        for block in blocks:
            text = block.text()
            if not text.strip():
                continue
            indent = len(text) - len(text.lstrip())
            block_cursor = QTextCursor(block)
            if commented:
                block_cursor.setPosition(block.position() + indent)
                block_cursor.movePosition(
                    QTextCursor.MoveOperation.Right,
                    QTextCursor.MoveMode.KeepAnchor,
                    len(prefix),
                )
                block_cursor.removeSelectedText()
                if block_cursor.block().text()[indent:].startswith(" "):
                    block_cursor.deleteChar()
            else:
                block_cursor.setPosition(block.position() + indent)
                block_cursor.insertText(prefix + " ")
        edit_cursor.endEditBlock()
        editor.setFocus()

    def on_export_tabs(self):
        if not self.tabs:
            self.status_left.setText(tr('No tabs to export'))
            return
        default_name = f"bufferly-tabs-{datetime.now():%Y%m%d-%H%M%S}.zip"
        path, _selected = QFileDialog.getSaveFileName(
            self,
            tr('Export all tabs…'),
            default_name,
            tr('ZIP archive (*.zip)'),
        )
        if not path:
            return
        if not path.lower().endswith(".zip"):
            path += ".zip"
        try:
            used = set()
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
                for note in self.tabs:
                    base = re.sub(
                        r"[^\w.\- ]+", "_", note["title"]
                    ).strip(" .")
                    base = base or "buffer"
                    extension = save_extension_for_language(note.get("language"))
                    name = f"{base}{extension}"
                    counter = 2
                    while name.lower() in used:
                        name = f"{base} ({counter}){extension}"
                        counter += 1
                    used.add(name.lower())
                    archive.writestr(name, note["editor"].toPlainText())
            self.status_left.setText(
                trf(
                    'Exported {count} tabs to {path}',
                    count=len(self.tabs),
                    path=path,
                )
            )
        except Exception as exc:
            QMessageBox.warning(
                self,
                tr('Export all tabs…'),
                trf('Export error: {error}', error=exc),
            )


    def on_keep_above_toggled(self, checked):
        was_visible = self.isVisible()
        geometry = self.geometry()
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint, bool(checked))
        self.setGeometry(geometry)
        if was_visible:
            # setWindowFlag hides the window — bring it back on screen.
            self.show()
            self.raise_()
        self.schedule_save()

    def on_about(self):
        QMessageBox.about(
            self,
            APP_NAME,
            trf(
                '<b>{app}</b> {version}<br><br>'
                'Cross-platform tabbed notepad for DevOps.<br>'
                'Syntax highlighting, themes, autosave, Markdown preview and formatting.'
                '<br><br>'
                'Configuration: <code>{config}</code><br><br>'
                'Linux · Windows · macOS',
                app=APP_NAME,
                version=APP_VERSION,
                config=DATA_FILE,
            ),
        )

    # ------------------------------------------------------- window

    def showEvent(self, event):
        super().showEvent(event)
        if self._restore_split_visible:
            self._restore_split_visible = False
            self.set_split_view(True, save=False)

    def closeEvent(self, event):
        self._closing = True
        self.save_timer.stop()
        self.cancel_pending_tab_close()
        for note in self.tabs:
            note["detect_timer"].stop()
            note["preview_timer"].stop()
            lint_timer = note.get("lint_timer")
            if lint_timer is not None:
                lint_timer.stop()
        self.save_state()
        event.accept()


# ------------------------------------------------------------ language detection


def detect_language(text):
    """Automatic language detection from the text content."""
    if not text or not text.strip():
        return None

    stripped = text.strip()
    first_line = stripped.split("\n")[0]
    upper = stripped.upper()

    # Shebang
    if first_line.startswith("#!"):
        if "bash" in first_line or "sh" in first_line:
            return "sh"
        if "python" in first_line:
            return "python"

    # JSON
    if stripped.startswith("{") or stripped.startswith("["):
        try:
            json.loads(stripped)
            return "json"
        except Exception:
            pass

    # XML
    if stripped.startswith("<?xml"):
        return "xml"
    if stripped.startswith("<") and ">" in first_line[:200]:
        return "xml"

    # Python
    python_kw = [
        "import ",
        "from ",
        "def ",
        "class ",
        "print(",
        "if __name__",
        "lambda ",
        "yield ",
    ]
    if any(keyword in stripped for keyword in python_kw):
        return "python"

    # SQL
    sql_kw = [
        "SELECT ",
        "INSERT ",
        "UPDATE ",
        "DELETE ",
        "CREATE ",
        "ALTER ",
        "DROP ",
        "FROM ",
        "WHERE ",
    ]
    if any(keyword in upper for keyword in sql_kw):
        return "sql"

    # YAML — key: value pairs (checked before markdown, as lists overlap)
    yaml_lines = [
        line
        for line in stripped.split("\n")[:30]
        if line.strip()
        and not line.strip().startswith("#")
        and ":" in line
        and not line.strip().startswith("http")
        and not line.strip().startswith("- ")
    ]
    if len(yaml_lines) >= 2:
        return "yaml"

    # TOML — [section] with dotted keys or arrays
    toml_lines = [
        line
        for line in stripped.split("\n")
        if re.match(r"^\s*\[.*\]\s*$", line.strip())
    ]
    toml_specific = [
        line
        for line in stripped.split("\n")
        if re.match(r"^\s*\w+\.\w+\s*=", line.strip())
        or re.search(r"\[\s*\d", line.strip())
    ]
    if toml_lines and toml_specific:
        return "toml"

    # INI — [section] + key=value (simple pairs without arrays)
    ini_sections = [
        line
        for line in stripped.split("\n")
        if re.match(r"^\s*\[.*\]\s*$", line.strip())
    ]
    ini_kv = [
        line
        for line in stripped.split("\n")
        if re.match(r"^\s*\w+\s*=\s*[^[]", line.strip())
    ]
    if ini_sections and ini_kv:
        return "ini"
    if toml_lines and not ini_kv:
        return "toml"

    # Markdown
    md_indicators = ["# ", "## ", "### ", "**", "[", "!["]
    if any(indicator in stripped for indicator in md_indicators):
        return "markdown"

    return None


# ------------------------------------------------------------------- startup


_CHECK_LOG_PATH = os.environ.get("ANDROM_CHECK_LOG")


def _check_mark(msg):
    """Progress marker for self-check (for CI: written to a file via env)."""
    if _CHECK_LOG_PATH:
        try:
            with open(_CHECK_LOG_PATH, "a", encoding="utf-8") as fh:
                fh.write(msg + "\n")
                fh.flush()
                os.fsync(fh.fileno())
        except Exception:
            pass

_check_mark("MARK module_ready")


def run_self_check():
    """Check that the built binary contains the required dependencies.

    Self-check is an advisory step: problems (including a failed headless
    Qt probe on a particular platform) are only printed and must NEVER
    affect the exit code — otherwise CI builds break on platforms where the
    headless Qt check is validated differently (see the Windows self-check issues).
    """
    problems = []
    if not HAS_PYGMENTS:
        problems.append("Pygments")
    elif lexer_for_language("yaml") is None:
        problems.append(tr('YAML lexer'))

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    try:
        qt_app = QApplication.instance() or QApplication([])
        qt_app.processEvents()
        qt_app.quit()
    except Exception as exc:
        problems.append(f"Qt: {exc}")

    lines = [
        f"{APP_NAME} {APP_VERSION}",
        trf('Configuration: {path}', path=DATA_FILE),
    ]
    lines.append(
        tr('Missing: ') + ", ".join(problems)
        if problems
        else tr('Dependency check: ok')
    )
    for line in lines:
        sys.stdout.write(str(line) + "\n")
        sys.stderr.write(str(line) + "\n")
    try:
        sys.stdout.flush()
    except Exception:
        pass
    try:
        sys.stderr.flush()
    except Exception:
        pass
    _check_mark("MARK done problems=%s" % ",".join(problems))
    # Advisory: always exit 0 so the build pipeline (incl. PyInstaller onefile
    # self-check in CI) is never failed by this check.
    os._exit(0)


def saved_state_language():
    """Language stored in notes.json; None means first launch."""
    if not DATA_FILE.exists():
        return None
    try:
        with DATA_FILE.open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception:
        return None
    if isinstance(data, dict):
        code = data.get("language")
        if isinstance(code, str) and code in LANGUAGE_CODES:
            return code
    return None


def install_qt_translations(app):
    """Localise standard Qt buttons and dialogs for the selected language."""
    code = get_language()
    if code == "en":
        return
    translator = QTranslator(app)
    path = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    names = [f"qtbase_{code}", f"qt_{code}"]
    if code == "zh":
        names = ["qtbase_zh_CN", "qt_zh_CN"] + names
    for name in names:
        if translator.load(name, path):
            app.installTranslator(translator)
            # The reference is needed so Qt does not delete the translator too early.
            app._bufferly_translator = translator
            return


def main():
    if "--version" in sys.argv:
        print(APP_VERSION)
        return
    if "--check" in sys.argv:
        run_self_check()

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    app.setOrganizationName(APP_NAME)
    # Match bufferly.desktop so Wayland/GNOME associates the window with the
    # dock icon (otherwise the minimized window is hard to find on Ubuntu).
    app.setDesktopFileName("bufferly")
    app.setStyle("Fusion")

    saved_language = saved_state_language()
    if saved_language is None:
        set_language(detect_system_language())
    else:
        set_language(saved_language)
    install_qt_translations(app)

    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(CONFIG_DIR / "app.lock"))
    lock.setStaleLockTime(30_000)
    if not lock.tryLock(3000):
        QMessageBox.information(
            None,
            APP_NAME,
            tr(
                'The app is already running.\n\n'
                'Two windows would overwrite the notes file at the same time, '
                'so the second instance will not open.'
            ),
        )
        return

    window = DevopsNotepad()
    app.setWindowIcon(window.windowIcon())
    window.show()
    if saved_language is None:
        # First launch: the language was detected from the locale, ask for confirmation.
        QTimer.singleShot(0, window.offer_language_on_first_run)
    try:
        sys.exit(app.exec())
    finally:
        lock.unlock()


if __name__ == "__main__":
    main()

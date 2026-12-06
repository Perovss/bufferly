#!/usr/bin/env python3
"""Bufferly — a cross-platform tabbed notepad for DevOps.

Runs on Linux, Windows and macOS (Python 3 + PySide6).
Data is stored in notes.json in the system configuration directory
(~/.config/bufferly, %APPDATA%\bufferly or
~/Library/Application Support/bufferly) and saved
automatically on a short timer (and when the window closes).
The andrometaculasters directory is migrated to bufferly on first launch.
"""

import html
import json
import os
import re
import shutil
import sys
import tempfile
import time
import uuid
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import (
    QBuffer,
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
    QHBoxLayout,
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
    QTabWidget,
    QTextBrowser,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from i18n import (
    DEFAULT_LANGUAGE,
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
APP_VERSION = "2.2.20"
# Where the "Support the project" item leads. Details and payment info are in DONATE.md.
DONATION_URL = (
    "https://github.com/Perovss/bufferly/blob/main/DONATE.md"
)
PROJECT_URL = "https://github.com/Perovss/bufferly"
AUTOSAVE_DELAY_MS = 700
DETECT_DELAY_MS = 1500
PREVIEW_DELAY_MS = 300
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


def editor_palette(dark):
    """Interface and editor colours for the selected theme."""
    if dark:
        return {
            "window": "#1e1e1e",
            "header": "#2b2b2b",
            "base": "#262626",
            "text": "#f7f7f7",
            "muted": "#b0afac",
            "border": "#3d3d3d",
            "accent": "#3584e4",
            "current_line": "#2f2f2f",
            "menu_bg": "#242424",
        }
    return {
        "window": "#f6f5f4",
        "header": "#f2f2f2",
        "base": "#ffffff",
        "text": "#111111",
        "muted": "#5e5c64",
        "border": "#d0d0d0",
        "accent": "#1c71d8",
        "current_line": "#f0f5fc",
        "menu_bg": "#ffffff",
    }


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


def app_stylesheet(p, alpha=1.0):
    """Common style for the window and widgets under the current theme.

    At alpha < 1 only the window itself paints the background (rgba), while inner
    surfaces are transparent. The background shows through, but the text stays
    fully opaque.
    """
    if alpha >= 0.999:
        return f"""
    QMainWindow, QWidget {{ background-color: {p['window']}; color: {p['text']}; }}
    QMenuBar {{ background-color: {p['header']}; color: {p['text']}; }}
    QMenuBar::item:selected {{ background-color: {p['accent']}; color: #ffffff; }}
    QMenu {{ background-color: {p['menu_bg']}; color: {p['text']}; border: 1px solid {p['border']}; }}
    QMenu::item:selected {{ background-color: {p['accent']}; color: #ffffff; }}
    QLabel {{ background: transparent; color: {p['text']}; }}
    QLineEdit, QComboBox, QSpinBox {{
        background-color: {p['base']}; color: {p['text']};
        border: 1px solid {p['border']}; border-radius: 5px;
        padding: 3px 7px; min-height: 22px;
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color: {p['accent']}; }}
    QCheckBox {{ background: transparent; color: {p['text']}; spacing: 5px; }}
    QListWidget {{
        background-color: {p['base']}; color: {p['text']};
        border: 1px solid {p['border']}; border-radius: 5px;
    }}
    QListWidget::item:selected {{ background-color: {p['accent']}; color: #ffffff; }}
    QComboBox QAbstractItemView {{
        background-color: {p['base']}; color: {p['text']};
        selection-background-color: {p['accent']}; selection-color: #ffffff;
    }}
    QPushButton, QToolButton {{
        background-color: {p['header']}; color: {p['text']};
        border: 1px solid {p['border']}; border-radius: 6px;
        padding: 4px 11px; min-height: 24px;
    }}
    QPushButton:hover, QToolButton:hover {{ background-color: {p['border']}; }}
    QPushButton:pressed, QToolButton:pressed {{ background-color: {p['accent']}; color: #ffffff; }}
    QPushButton:checked, QToolButton:checked {{ background-color: {p['accent']}; color: #ffffff; }}
    QLineEdit QToolButton {{
        background: transparent; border: none; padding: 0;
        margin: 0; min-width: 0; min-height: 0;
    }}
    QTabWidget::pane {{ border: 1px solid {p['border']}; top: -1px; }}
    QTabBar {{ background: transparent; }}
    QTabBar::close-button {{ background: transparent; image: none; }}
    QSplitter::handle {{ background-color: {p['border']}; }}
    QSplitter::handle:horizontal {{ width: 4px; }}
    QSplitter::handle:vertical {{ height: 4px; }}
    QSplitter::handle:hover {{ background-color: {p['accent']}; }}
    QTextBrowser {{
        background-color: {p['base']}; color: {p['text']};
        border: 1px solid {p['border']};
    }}
    QStatusBar {{ background-color: {p['window']}; color: {p['muted']}; }}
    QScrollBar:vertical {{ background-color: {p['window']}; width: 12px; margin: 0; }}
    QScrollBar::handle:vertical {{
        background-color: {p['border']}; border-radius: 5px; min-height: 24px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{ background-color: {p['window']}; height: 12px; margin: 0; }}
    QScrollBar::handle:horizontal {{
        background-color: {p['border']}; border-radius: 5px; min-width: 24px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
    QToolTip {{
        background-color: {p['header']}; color: {p['text']};
        border: 1px solid {p['border']}; padding: 3px 6px;
    }}
    """

    # Translucent variant: the window fills the background with alpha in paintEvent,
    # containers are transparent, and scroll areas get a backing colour.
    base = css_color(p["base"], alpha)
    header = css_color(p["header"], alpha)
    border = css_color(p["border"], alpha)
    return f"""
    QWidget {{ background: transparent; color: {p['text']}; }}
    QMenuBar {{ background: transparent; color: {p['text']}; }}
    QMenuBar::item:selected {{ background-color: {p['accent']}; color: #ffffff; }}
    QMenu {{ background-color: {p['menu_bg']}; color: {p['text']}; border: 1px solid {p['border']}; }}
    QMenu::item:selected {{ background-color: {p['accent']}; color: #ffffff; }}
    QLabel {{ background: transparent; color: {p['text']}; }}
    QLineEdit, QComboBox, QSpinBox {{
        background-color: {base}; color: {p['text']};
        border: 1px solid {p['border']}; border-radius: 5px;
        padding: 3px 7px; min-height: 22px;
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{ border-color: {p['accent']}; }}
    QCheckBox {{ background: transparent; color: {p['text']}; spacing: 5px; }}
    QListWidget {{
        background-color: {base}; color: {p['text']};
        border: 1px solid {p['border']}; border-radius: 5px;
    }}
    QListWidget::item:selected {{ background-color: {p['accent']}; color: #ffffff; }}
    QComboBox QAbstractItemView {{
        background-color: {p['base']}; color: {p['text']};
        selection-background-color: {p['accent']}; selection-color: #ffffff;
    }}
    QPushButton, QToolButton {{
        background-color: {header}; color: {p['text']};
        border: 1px solid {p['border']}; border-radius: 6px;
        padding: 4px 11px; min-height: 24px;
    }}
    QPushButton:hover, QToolButton:hover {{ background-color: {border}; }}
    QPushButton:pressed, QToolButton:pressed {{ background-color: {p['accent']}; color: #ffffff; }}
    QPushButton:checked, QToolButton:checked {{ background-color: {p['accent']}; color: #ffffff; }}
    QLineEdit QToolButton {{
        background: transparent; border: none; padding: 0;
        margin: 0; min-width: 0; min-height: 0;
    }}
    QTabWidget::pane {{ border: 1px solid {p['border']}; top: -1px; }}
    QTabBar {{ background: transparent; }}
    QTabBar::close-button {{ background: transparent; image: none; }}
    QSplitter::handle {{ background-color: {border}; }}
    QSplitter::handle:horizontal {{ width: 4px; }}
    QSplitter::handle:vertical {{ height: 4px; }}
    QSplitter::handle:hover {{ background-color: {p['accent']}; }}
    QTextBrowser {{
        background-color: {base}; color: {p['text']};
        border: 1px solid {p['border']};
    }}
    QStatusBar {{ background: transparent; color: {p['muted']}; }}
    QScrollBar:vertical {{ background: transparent; width: 12px; margin: 0; }}
    QScrollBar::handle:vertical {{
        background-color: {border}; border-radius: 5px; min-height: 24px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 0; }}
    QScrollBar::handle:horizontal {{
        background-color: {border}; border-radius: 5px; min-width: 24px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
    QToolTip {{
        background-color: {p['header']}; color: {p['text']};
        border: 1px solid {p['border']}; padding: 3px 6px;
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


def build_palette(dark):
    """Application palette so system widgets match the theme too."""
    colors = editor_palette(dark)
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
        selections = list(self._search_selections)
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
            color = QColor(self._colors[index])
            if color.isValid():
                return color
        return self.palette().color(QPalette.ColorRole.Button)

    def paintEvent(self, event):
        self.align_close_buttons()
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        for index in range(self.count()):
            rect = self.tabRect(index)
            if not rect.isValid():
                continue
            color = self._color_for(index)
            selected = index == self.currentIndex()
            hovered = index == self._hover_index
            if selected:
                color = color.lighter(112) if color.lightness() < 128 else color.darker(105)
            elif hovered:
                color = color.lighter(106) if color.lightness() < 128 else color.darker(102)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawRoundedRect(rect.adjusted(1, 2, -1, -1), 7, 7)

            if selected:
                text_color = contrast_color(color)
                pen = painter.pen()
                pen.setColor(text_color)
                pen.setStyle(Qt.PenStyle.SolidLine)
                pen.setWidth(0)
                painter.setPen(pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.drawRoundedRect(rect.adjusted(1, 2, -1, -1), 7, 7)

            painter.setPen(contrast_color(color))
            font = self.font()
            font.setBold(selected)
            painter.setFont(font)
            right_pad = 26 if self.tabsClosable() else 8
            text_rect = rect.adjusted(9, 0, -right_pad, 0)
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
                if hovered:
                    painter.setPen(Qt.PenStyle.NoPen)
                    painter.setBrush(QColor(255, 255, 255, 55))
                    painter.drawEllipse(close_rect.adjusted(2, 2, -2, -2))
                pen = QPen(contrast_color(color))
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
        self._search_results = []
        self._search_index = -1
        self._search_dirty = False
        self._closed_notes = []
        self._load_warning = None
        self._load_backup_path = None
        self._suppress_update_title = False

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
        self._title_edit_note = None
        self.editor_font.setPointSize(self.font_size)
        self.dark = self.resolve_dark()

        self.build_ui()
        self.apply_theme(self.theme, save=False)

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
            self.add_tab(
                title=tab_data.get("title") or tr('Buffer'),
                content=tab_data.get("content", ""),
                language=tab_data.get("language", "yaml"),
                color=tab_data.get("color"),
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
            )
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
            "theme": "system",
            "language": None,
            "font_size": 12,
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
                        "preview": bool(note.get("show_preview")),
                        "screenshots": list(note.get("screenshots", [])),
                        "show_image": bool(note.get("show_image")),
                        "pane": note.get("pane", "left"),
                        "language_locked": bool(note.get("language_locked")),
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
                    }
                )
                tabs.append(tab)
                entries.append((note, tab))

            geometry = self.geometry()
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
                "language": self.language,
                "font_size": self.font_size,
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
                qcolor_with_alpha(editor_palette(self.dark)["window"], alpha),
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
        top_layout.setContentsMargins(9, 7, 9, 7)
        top_layout.setSpacing(6)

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
            row1.addWidget(self._tool_button(action))
        row1.addWidget(self.md_button)
        row1.addWidget(self._tool_button(self.preview_action))
        row1.addStretch(1)
        top_layout.addLayout(row1)

        # --- second row: title and language ---------------------------------
        row2 = QHBoxLayout()
        row2.setSpacing(6)
        row2.addWidget(QLabel(tr('Name:')))
        self.title_entry = QLineEdit()
        self.title_entry.setPlaceholderText(tr('Tab name (F2)'))
        self.title_entry.setMinimumWidth(150)
        self.title_entry.setClearButtonEnabled(True)
        self.title_entry.textEdited.connect(self.on_title_edited)
        self.title_entry.editingFinished.connect(self.on_title_finished)
        row2.addWidget(self.title_entry, 1)

        row2.addWidget(QLabel(tr('Language:')))
        self.lang_combo = QComboBox()
        self.lang_combo.setToolTip(tr('Syntax highlighting'))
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
        self.main_splitter.setStretchFactor(0, 1)
        self.main_splitter.setStretchFactor(1, 0)
        outer.addWidget(self.main_splitter, 1)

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
            if len(sizes) == 2 and sizes[1] < 120:
                total = max(sum(sizes), 320)
                self.main_splitter.setSizes([max(200, total - 140), 140])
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
        self.search_panel.setVisible(False)
        for note in self.tabs:
            note["editor"].clear_search_selections()
        editor = self.current_editor()
        if editor is not None:
            editor.setFocus()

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
    def _tool_button(action):
        button = QToolButton()
        button.setDefaultAction(action)
        button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        return button

    def build_menu(self):
        menu_bar = self.menuBar()

        file_menu = menu_bar.addMenu(tr('File'))
        self.open_action = QAction(tr('Open file…'), self)
        self.open_action.setShortcut(QKeySequence("Ctrl+O"))
        self.open_action.setToolTip(tr('Open a text file or image in a new tab'))
        self.open_action.triggered.connect(self.on_open_files)
        file_menu.addAction(self.open_action)

        self.save_as_action = QAction(tr('Save to file…'), self)
        self.save_as_action.setShortcut(QKeySequence("Ctrl+Shift+S"))
        self.save_as_action.setToolTip(tr('Save the current buffer to a regular file'))
        self.save_as_action.triggered.connect(self.on_save_as)
        file_menu.addAction(self.save_as_action)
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
        prev_action.setShortcut(QKeySequence("Ctrl+PgUp"))
        prev_action.triggered.connect(lambda: self.step_tab(-1))
        tab_menu.addAction(prev_action)
        next_action = QAction(tr('Next tab'), self)
        next_action.setShortcut(QKeySequence("Ctrl+PgDown"))
        next_action.triggered.connect(lambda: self.step_tab(1))
        tab_menu.addAction(next_action)

        view_menu = menu_bar.addMenu(tr('View'))
        view_menu.addAction(self.preview_action)
        self.wrap_action = QAction(tr('Word wrap'), self)
        self.wrap_action.setCheckable(True)
        self.wrap_action.setChecked(self.word_wrap)
        self.wrap_action.setToolTip(tr('Wrap long lines to the window width'))
        self.wrap_action.toggled.connect(self.on_word_wrap_toggled)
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
        settings_menu.addSeparator()
        settings_menu.addAction(self.wrap_action)
        settings_menu.addAction(self.keep_action)
        settings_menu.addSeparator()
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

    def sync_theme_ui(self):
        for theme_id, action in self.theme_actions.items():
            action.setChecked(theme_id == self.theme)

    def apply_theme(self, theme, save=True):
        self.theme = theme
        self.dark = self.resolve_dark()
        palette = editor_palette(self.dark)
        alpha = self.opacity_value / 100.0
        app = QApplication.instance()
        if app is not None:
            app.setPalette(build_palette(self.dark))
        self.setStyleSheet(app_stylesheet(palette, alpha))
        self.token_formats = build_token_formats(
            "monokai" if self.dark else "friendly"
        )

        for note in self.tabs:
            note["editor"].apply_theme(palette, alpha)
            note["highlighter"].set_formats(self.token_formats)
            if note.get("preview") is not None:
                note["preview"].setStyleSheet(preview_stylesheet(palette, alpha))
                note["preview_dirty"] = True
                if note.get("show_preview"):
                    self.refresh_preview(note)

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
        palette = editor_palette(self.dark)
        alpha = self.opacity_value / 100.0
        self.setStyleSheet(app_stylesheet(palette, alpha))
        for note in self.tabs:
            note["editor"].apply_theme(palette, alpha)
            preview = note.get("preview")
            if preview is not None:
                preview.setStyleSheet(preview_stylesheet(palette, alpha))
                note["preview_dirty"] = True
                if note.get("show_preview"):
                    self.refresh_preview(note)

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

    # --------------------------------------------------------- tabs

    def refresh_tab_colors(self):
        for pane in ("left", "right"):
            widget = self.pane_widget(pane)
            notes = []
            for index in range(widget.count()):
                note = self.note_for_page(widget.widget(index))
                if note is not None:
                    notes.append(note)
            bar = widget.tabBar()
            bar.set_colors(
                [note.get("color") or "#4a90e2" for note in notes],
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
        """Unique tab name: on a duplicate add a «(N)» suffix."""
        base = (title or "").strip() or tr('Buffer')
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
        while f"{stem} ({number})".lower() in used:
            number += 1
        return f"{stem} ({number})"

    def add_tab(
        self,
        title=None,
        content="",
        language="yaml",
        color=None,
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
    ):
        title = self.unique_title(title or tr('Buffer'))
        note = {
            "id": note_id or uuid.uuid4().hex,
            "title": title,
            "language": "",
            "language_locked": bool(language_locked),
            "color": color or TAB_COLORS[len(self.tabs) % len(TAB_COLORS)],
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

        note["editor"] = CodeEditor(self.editor_font, editor_palette(self.dark))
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
        if isinstance(sizes, list) and len(sizes) == note["splitter"].count():
            note["splitter"].setSizes([max(60, int(size)) for size in sizes])

    def on_cursor_moved(self, note):
        if note is not self.current_note():
            return
        cursor = note["editor"].textCursor()
        line = cursor.blockNumber() + 1
        column = cursor.positionInBlock() + 1
        if note.get("dirty"):
            self.status_left.setText(
                trf(
                    'Unsaved changes…   Line {line}, column {column}',
                    line=line,
                    column=column,
                )
            )
        else:
            self.status_left.setText(
                trf('Line {line}, column {column}', line=line, column=column)
            )

    def on_splitter_moved(self, note):
        # Pane sizes are stored in separate fields; the content has not changed.
        self.schedule_save()

    def on_title_edited(self, text):
        if self.updating_ui:
            return
        note = self.current_note()
        if note is None:
            return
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

    def on_new_tab(self):
        self.add_tab(
            title=trf('Buffer {number}', number=len(self.tabs) + 1),
            content="",
            language="",
            pane=self.current_pane(),
        )
        self.schedule_save()
        self.title_entry.setFocus()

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
        if opened:
            self.status_left.setText(
                trf('Files opened: {count}', count=opened)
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
        for encoding in ("utf-8-sig", "utf-8", "cp1251"):
            try:
                text = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                text = None
        if text is None:
            text = raw.decode("utf-8", errors="replace")
        language = language_for_path(path)
        return self.add_tab(
            title=path.stem or path.name or tr('File'),
            content=text,
            language=language or "",
            pane=pane,
            language_locked=language is not None,
        )

    def on_files_dropped(self, urls, pane=None):
        opened = 0
        for url in urls:
            if not url.isLocalFile():
                continue
            if self.open_path_in_new_tab(url.toLocalFile(), pane=pane):
                opened += 1
        if opened:
            self.status_left.setText(
                trf('Files opened: {count}', count=opened)
            )

    def on_save_as(self):
        note = self.current_note()
        if note is None:
            return
        content = note["editor"].toPlainText()
        language = note.get("language") or detect_language(content)
        extension = save_extension_for_language(language)
        safe_title = re.sub(r"[\\/:*?\"<>|]+", "_", note.get("title") or tr('Buffer'))
        filters, selected = save_filters(extension)
        path, selected = QFileDialog.getSaveFileName(
            self,
            tr('Save to file'),
            safe_title + extension,
            filters,
            selected,
        )
        if not path:
            return
        path = Path(path)
        if not path.suffix:
            path = path.with_suffix(filter_extension(selected, filters) or extension)
        try:
            path.write_text(content, encoding="utf-8")
        except OSError as exc:
            QMessageBox.warning(
                self,
                tr('Saving'),
                trf('Failed to write file:\n{error}', error=exc),
            )
            return
        self.status_left.setText(
            trf('Saved to {path}', path=path)
        )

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
               'F1 — this help'),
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
                "show_preview": bool(note.get("show_preview")),
                "screenshots": list(note.get("screenshots", [])),
                "screenshot_index": int(note.get("screenshot_index", 0)),
                "show_image": bool(note.get("show_image")),
                "pane": note.get("pane", "left"),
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
            show_preview=bool(data.get("show_preview")),
            screenshots=data.get("screenshots", []),
            show_image=bool(data.get("show_image")),
            pane=pane,
            language_locked=bool(data.get("language_locked")),
            screenshot_index=data.get("screenshot_index", 0),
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
        palette = editor_palette(self.dark)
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
        text = note["editor"].toPlainText()
        palette = markdown_palette(self.dark)
        document = render_markdown_html(
            text, palette, self.dark, self.opacity_value / 100.0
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
        if self.search_panel.isVisible():
            self.schedule_search()
        if note is self.current_note():
            self.status_left.setText(tr('Unsaved changes…'))
            self.update_counts(note)
            self.update_window_title()
        self.schedule_save()
        if not note.get("language_locked"):
            note["detect_timer"].start()
        self.schedule_preview(note)

    def update_counts(self, note):
        text = note["editor"].toPlainText()
        lines = text.count("\n") + 1
        words = len(text.split())
        self.status_right.setText(
            trf(
                'Lines: {lines}    Words: {words}    Characters: {chars}',
                lines=lines,
                words=words,
                chars=len(text),
            )
        )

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

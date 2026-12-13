#!/usr/bin/env bash
# Install Bufferly into the user's home directory.
# Supports Linux and macOS. On Windows use install.ps1.
#
# Options:
#   --autostart   start with the session (Linux: autostart, macOS: LaunchAgent)
#   --hotkey      bind Ctrl+Alt+N to launch (Linux/GNOME only)
#   --no-deps     do not install Python dependencies (venv must already exist)
#   --help        show this help
set -euo pipefail

SOURCE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OS="$(uname -s)"

usage() {
    sed -n '2,9p' "$0" | sed 's/^# \{0,1\}//'
}

AUTOSTART=0
HOTKEY=0
NO_DEPS=0
for arg in "$@"; do
    case "$arg" in
        --autostart) AUTOSTART=1 ;;
        --hotkey) HOTKEY=1 ;;
        --no-deps) NO_DEPS=1 ;;
        --help|-h) usage; exit 0 ;;
        *) echo "Unknown option: $arg" >&2; usage; exit 2 ;;
    esac
done

PYTHON="${PYTHON:-python3}"
if ! command -v "$PYTHON" >/dev/null 2>&1; then
    echo "Python 3 not found. Install Python 3.9+ and try again." >&2
    exit 1
fi

if [[ "$OS" == "Darwin" ]]; then
    DATA_DIR="$HOME/Library/Application Support/bufferly"
    BIN_DIR="$HOME/.local/bin"
else
    DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/bufferly"
    BIN_DIR="$HOME/.local/bin"
fi
VENV_DIR="$DATA_DIR/venv"
APPS_DIR="$HOME/.local/share/applications"
AUTOSTART_DIR="$HOME/.config/autostart"

mkdir -p "$DATA_DIR" "$BIN_DIR"

# --- virtual environment and dependencies ----------------------------------
if [[ "$NO_DEPS" -eq 0 ]]; then
    if [[ -d "$VENV_DIR" && ! -x "$VENV_DIR/bin/python" ]]; then
        echo "Recreating broken virtual environment: $VENV_DIR"
        rm -rf "$VENV_DIR"
    fi
    if [[ ! -x "$VENV_DIR/bin/python" ]]; then
        echo "Creating virtual environment: $VENV_DIR"
        if ! "$PYTHON" -m venv "$VENV_DIR"; then
            echo "Could not create venv. On Ubuntu install: sudo apt install python3-venv" >&2
            exit 1
        fi
    fi
    "$VENV_DIR/bin/python" -m pip install --upgrade pip >/dev/null
    echo "Installing dependencies (PySide6, Pygments, markdown, cryptography, PyYAML)…"
    "$VENV_DIR/bin/pip" install -r "$SOURCE_DIR/requirements.txt"
fi

if [[ ! -x "$VENV_DIR/bin/python" ]]; then
    echo "Virtual environment not found: $VENV_DIR" >&2
    echo "Run the installation without --no-deps." >&2
    exit 1
fi

if [[ "$NO_DEPS" -eq 1 ]] && \
    ! "$VENV_DIR/bin/python" -c "import yaml" >/dev/null 2>&1; then
    echo "Note: PyYAML is missing from the virtual environment."
    echo "Install the dependencies with:"
    echo "  \"$VENV_DIR/bin/pip\" install -r \"$SOURCE_DIR/requirements.txt\""
fi

install -m 644 "$SOURCE_DIR/devops-notepad.py" "$DATA_DIR/devops-notepad.py"
install -m 644 "$SOURCE_DIR/i18n.py" "$DATA_DIR/i18n.py"
mkdir -p "$DATA_DIR/assets"
install -m 644 "$SOURCE_DIR/assets/icon.png" "$DATA_DIR/assets/icon.png"

# --- launcher ---------------------------------------------------------------
LAUNCHER="$BIN_DIR/bufferly"
cat > "$LAUNCHER" <<EOF
#!/usr/bin/env bash
if [[ ! -x "$VENV_DIR/bin/python" ]]; then
    echo "Bufferly's Python environment is missing or outdated." >&2
    echo "This usually happens after a system Python upgrade." >&2
    echo "Run the Bufferly installer again to recreate it." >&2
    exit 1
fi
exec "$VENV_DIR/bin/python" "$DATA_DIR/devops-notepad.py" "\$@"
EOF
chmod +x "$LAUNCHER"
echo "Launcher: $LAUNCHER"

# --- Linux: menu, desktop, autostart, hotkey --------------------------------
if [[ "$OS" == "Linux" ]]; then
    ICON_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/icons/hicolor/256x256/apps"
    mkdir -p "$APPS_DIR" "$ICON_DIR"
    install -m 644 "$SOURCE_DIR/assets/icon.png" \
        "$ICON_DIR/bufferly.png"
    sed "s|^Exec=.*|Exec=$LAUNCHER|" \
        "$SOURCE_DIR/devops-notepad.desktop" > "$APPS_DIR/bufferly.desktop"
    echo "Menu shortcut: $APPS_DIR/bufferly.desktop"

    DESKTOP_DIR="$HOME/Desktop"
    if [[ -d "$DESKTOP_DIR" ]]; then
        cp "$APPS_DIR/bufferly.desktop" "$DESKTOP_DIR/bufferly.desktop"
        chmod +x "$DESKTOP_DIR/bufferly.desktop"
        echo "Desktop shortcut: $DESKTOP_DIR/bufferly.desktop"
    fi

    if [[ "$AUTOSTART" -eq 1 ]]; then
        mkdir -p "$AUTOSTART_DIR"
        sed "s|^Exec=.*|Exec=$LAUNCHER|" \
            "$SOURCE_DIR/devops-notepad.desktop" > "$AUTOSTART_DIR/bufferly.desktop"
        echo "Autostart: $AUTOSTART_DIR/bufferly.desktop"
    fi

    if [[ "$HOTKEY" -eq 1 ]]; then
        if command -v gsettings >/dev/null 2>&1; then
            KEY_PATH="/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/bufferly/"
            CURRENT="$(gsettings get org.gnome.settings-daemon.plugins.media-keys custom-keybindings 2>/dev/null || echo '@as []')"
            if [[ "$CURRENT" != *"$KEY_PATH"* ]]; then
                if [[ "$CURRENT" == "@as []" || "$CURRENT" == "[]" ]]; then
                    NEW="['$KEY_PATH']"
                else
                    NEW="${CURRENT%]}, '$KEY_PATH']"
                fi
                gsettings set org.gnome.settings-daemon.plugins.media-keys \
                    custom-keybindings "$NEW"
            fi
            SCHEMA="org.gnome.settings-daemon.plugins.media-keys.custom-keybinding:$KEY_PATH"
            gsettings set "$SCHEMA" name 'Bufferly'
            gsettings set "$SCHEMA" command "$LAUNCHER"
            gsettings set "$SCHEMA" binding '<Control><Alt>n'
            echo "Hotkey set: Ctrl+Alt+N → launches Bufferly"
        else
            echo "gsettings not found — assign the hotkey manually." >&2
        fi
    fi

    echo
    echo "Done. Launch: $LAUNCHER"
    echo "If ~/.local/bin is not in PATH, add it to ~/.profile."
    exit 0
fi

# --- macOS: .app wrapper and autostart --------------------------------------
if [[ "$OS" == "Darwin" ]]; then
    APP_BUNDLE="$HOME/Applications/Bufferly.app"
    APP_RESOURCES="$APP_BUNDLE/Contents/Resources"
    mkdir -p "$APP_BUNDLE/Contents/MacOS" "$APP_RESOURCES"
    if [[ -f "$SOURCE_DIR/assets/icon.icns" ]]; then
        cp "$SOURCE_DIR/assets/icon.icns" \
            "$APP_RESOURCES/Bufferly.icns"
    elif command -v sips >/dev/null 2>&1 && command -v iconutil >/dev/null 2>&1; then
        ICONSET="$(mktemp -d)/Bufferly.iconset"
        mkdir -p "$ICONSET"
        for size in 16 32 128 256 512; do
            sips -z "$size" "$size" "$SOURCE_DIR/assets/icon.png" \
                --out "$ICONSET/icon_${size}x${size}.png" >/dev/null
            sips -z "$((size * 2))" "$((size * 2))" "$SOURCE_DIR/assets/icon.png" \
                --out "$ICONSET/icon_${size}x${size}@2x.png" >/dev/null
        done
        iconutil -c icns "$ICONSET" \
            -o "$APP_RESOURCES/Bufferly.icns"
        rm -rf "$(dirname "$ICONSET")"
    fi
    cat > "$APP_BUNDLE/Contents/MacOS/Bufferly" <<EOF
#!/usr/bin/env bash
exec "$VENV_DIR/bin/python" "$DATA_DIR/devops-notepad.py" "\$@"
EOF
    chmod +x "$APP_BUNDLE/Contents/MacOS/Bufferly"
    cat > "$APP_BUNDLE/Contents/Info.plist" <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
 "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>Bufferly</string>
    <key>CFBundleDisplayName</key><string>Bufferly</string>
    <key>CFBundleIdentifier</key><string>com.bufferly.app</string>
    <key>CFBundleVersion</key><string>2.0.0</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleExecutable</key><string>Bufferly</string>
    <key>CFBundleIconFile</key><string>Bufferly</string>
</dict>
</plist>
EOF
    echo "Application: $APP_BUNDLE"

    if [[ "$AUTOSTART" -eq 1 ]]; then
        AGENT_DIR="$HOME/Library/LaunchAgents"
        mkdir -p "$AGENT_DIR"
        cat > "$AGENT_DIR/com.bufferly.app.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
 "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key><string>com.bufferly.app</string>
    <key>ProgramArguments</key>
    <array>
        <string>$VENV_DIR/bin/python</string>
        <string>$DATA_DIR/devops-notepad.py</string>
    </array>
    <key>RunAtLoad</key><true/>
</dict>
</plist>
EOF
        echo "Autostart: $AGENT_DIR/com.bufferly.app.plist"
    fi

    if [[ "$HOTKEY" -eq 1 ]]; then
        echo "On macOS assign the hotkey manually:" >&2
        echo "System Settings → Keyboard → Keyboard Shortcuts." >&2
    fi

    echo
    echo "Done. Launch: open \"$APP_BUNDLE\""
    exit 0
fi

echo "Unknown OS: $OS" >&2
exit 1

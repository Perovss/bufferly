#!/usr/bin/env bash
# Build Bufferly binaries for Linux and macOS with PyInstaller.
#
# Creates dist/:
#   * <Name>-<version>-<os>-<arch>-onedir.tar.gz|zip  — application folder;
#   * <Name>-<version>-<os>-<arch>-onefile.tar.gz|zip — single file.
#   On macOS both variants are packaged as .app.
#
# Options/variables:
#   PYTHON=python3.12   interpreter for the build (python3 by default)
#   SKIP_VENV=1         do not create .build-venv, use the current Python
#   --help              show this help
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"
ROOT="$(pwd)"

NAME="Bufferly"
VERSION="$(sed -n 's/^APP_VERSION = "\(.*\)"$/\1/p' bufferly.py | head -n 1)"
if [[ -z "$VERSION" ]]; then
    echo "Could not determine the version from bufferly.py" >&2
    exit 1
fi

OS="$(uname -s)"
PYTHON="${PYTHON:-python3}"
ARCH="$(uname -m)"
case "$ARCH" in
    x86_64|amd64) ARCH="x86_64" ;;
    arm64|aarch64) ARCH="arm64" ;;
esac

usage() {
    sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'
}

for arg in "$@"; do
    case "$arg" in
        --help|-h) usage; exit 0 ;;
        *) echo "Unknown option: $arg" >&2; usage; exit 2 ;;
    esac
done

if ! command -v "$PYTHON" >/dev/null 2>&1; then
    echo "$PYTHON not found. Install Python 3.9+." >&2
    exit 1
fi

# --- Qt system libraries ----------------------------------------------------
# Without them PyInstaller cannot resolve Qt dependencies and silently builds
# a binary that fails `--check` with ImportError (for example,
# libglib-2.0.so.0). Check in advance and suggest what to install.
if [[ "$OS" == "Linux" ]] && command -v ldconfig >/dev/null 2>&1; then
    LDCONFIG_CACHE="$(ldconfig -p 2>/dev/null || true)"
    MISSING_LIBS=()
    for lib in libglib-2.0.so.0 libgthread-2.0.so.0; do
        if ! grep -q "$lib" <<<"$LDCONFIG_CACHE"; then
            MISSING_LIBS+=("$lib")
        fi
    done
    if (( ${#MISSING_LIBS[@]} > 0 )); then
        echo "Missing system libraries: ${MISSING_LIBS[*]}" >&2
        echo "Install them, for example: sudo apt-get install -y libglib2.0-0" >&2
        exit 1
    fi
fi

# --- dependencies -----------------------------------------------------------
VENV_DIR=".build-venv"
if [[ "${SKIP_VENV:-0}" == "1" ]]; then
    PYBIN="$PYTHON"
else
    if [[ ! -x "$VENV_DIR/bin/python" ]]; then
        echo "Creating build environment: $VENV_DIR"
        "$PYTHON" -m venv "$VENV_DIR"
    fi
    PYBIN="$VENV_DIR/bin/python"
    "$PYBIN" -m pip install --quiet --upgrade pip
    echo "Installing build dependencies…"
    "$PYBIN" -m pip install --quiet -r requirements.txt "pyinstaller>=6.10"
fi

# --- icon -------------------------------------------------------------------
ICON="$ROOT/assets/icon.png"
if [[ "$OS" == "Darwin" ]]; then
    if [[ ! -f "$ROOT/assets/icon.icns" ]]; then
        echo "Generating assets/icon.icns…"
        ICONSET="$ROOT/build/icon.iconset"
        rm -rf "$ICONSET"
        mkdir -p "$ICONSET"
        for size in 16 32 128 256 512; do
            sips -z "$size" "$size" "$ROOT/assets/icon.png" \
                --out "$ICONSET/icon_${size}x${size}.png" >/dev/null
            sips -z "$((size * 2))" "$((size * 2))" "$ROOT/assets/icon.png" \
                --out "$ICONSET/icon_${size}x${size}@2x.png" >/dev/null
        done
        iconutil -c icns "$ICONSET" -o "$ROOT/assets/icon.icns"
    fi
    ICON="$ROOT/assets/icon.icns"
fi

rm -rf build dist

COMMON=(
    --noconfirm
    --clean
    --name "$NAME"
    --collect-all pygments
    --collect-all markdown
    --exclude-module tkinter
    --icon "$ICON"
)
if [[ -f "$ROOT/assets/icon.png" ]]; then
    COMMON+=(--add-data "$ROOT/assets/icon.png:assets")
fi

# On some systems the PyInstaller hook does not find the Qt plugins by itself.
QT_PLUGINS="$("$PYBIN" -c 'from PySide6.QtCore import QLibraryInfo; print(QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath))' 2>/dev/null || true)"
if [[ -n "$QT_PLUGINS" && -d "$QT_PLUGINS" ]]; then
    COMMON+=(--add-data "$QT_PLUGINS:PySide6/Qt/plugins")
fi

build_variant() {
    local variant="$1"
    local args=(
        "${COMMON[@]}"
        --distpath "dist/$variant"
        --workpath "build/$variant"
        --specpath "build/spec-$variant"
    )
    if [[ "$OS" == "Darwin" ]]; then
        args+=(--windowed --osx-bundle-identifier "com.bufferly.app")
    fi
    if [[ "$variant" == "onefile" ]]; then
        args+=(--onefile)
    fi
    args+=("$ROOT/bufferly.py")
    echo "Building ($variant)…"
    "$PYBIN" -m PyInstaller "${args[@]}"
}

check_variant() {
    local variant="$1"
    local binary=""
    if [[ -x "dist/$variant/$NAME.app/Contents/MacOS/$NAME" ]]; then
        binary="dist/$variant/$NAME.app/Contents/MacOS/$NAME"
    elif [[ -f "dist/$variant/$NAME" && -x "dist/$variant/$NAME" ]]; then
        binary="dist/$variant/$NAME"
    elif [[ -x "dist/$variant/$NAME/$NAME" ]]; then
        binary="dist/$variant/$NAME/$NAME"
    fi
    if [[ -z "$binary" ]]; then
        echo "Binary not found for checking ($variant)" >&2
        return 1
    fi
    echo "Checking ($variant): $binary --check"
    "$binary" --check
}

build_variant onedir
build_variant onefile

check_variant onedir
check_variant onefile

# --- packaging --------------------------------------------------------------
if [[ "$OS" == "Darwin" ]]; then
    for variant in onedir onefile; do
        if [[ -d "dist/$variant/$NAME.app" ]]; then
            ditto -c -k --sequesterRsrc --keepParent \
                "dist/$variant/$NAME.app" \
                "dist/${NAME}-${VERSION}-macos-${ARCH}-${variant}.zip"
        elif [[ -x "dist/$variant/$NAME" ]]; then
            ditto -c -k --sequesterRsrc --keepParent \
                "dist/$variant/$NAME" \
                "dist/${NAME}-${VERSION}-macos-${ARCH}-${variant}.zip"
        fi
    done
else
    tar -czf "dist/${NAME}-${VERSION}-linux-${ARCH}-onedir.tar.gz" \
        -C dist/onedir "$NAME"
    tar -czf "dist/${NAME}-${VERSION}-linux-${ARCH}-onefile.tar.gz" \
        -C dist/onefile "$NAME"
fi

echo
echo "Done. Files in dist/:"
ls -lh dist

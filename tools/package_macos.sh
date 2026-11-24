#!/bin/sh
# Package a self-contained macOS Astal.app bundle (with bundled libSDL3.0.dylib, docs, and licenses)
# into work/release/astal-macos-<arch>.zip and scan it for zero game data.
set -eu
cd "$(dirname "$0")/.."
root=$(pwd)

BUILD_DIR="${1:-build/astal-macos}"
OUT_DIR="${2:-work/release}"
ARCH="$(uname -m)"
APP_NAME="Astal.app"
STAGE_DIR="$OUT_DIR/macos-stage"
APP="$STAGE_DIR/$APP_NAME"
ARCHIVE="$OUT_DIR/astal-macos-$ARCH.zip"

if [ ! -f "$BUILD_DIR/astal" ]; then
    echo "Missing macOS binary: $BUILD_DIR/astal (run tools/build_macos.sh first)" >&2
    exit 1
fi

rm -rf "$STAGE_DIR"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Frameworks" "$APP/Contents/Resources/docs" "$APP/Contents/Resources/licenses" "$OUT_DIR"

cp "$BUILD_DIR/astal" "$APP/Contents/MacOS/astal"
strip -x "$APP/Contents/MacOS/astal" 2>/dev/null || true
chmod 755 "$APP/Contents/MacOS/astal"

# Bundle SDL3 dylib inside Astal.app/Contents/Frameworks and rewrite install names
otool -L "$APP/Contents/MacOS/astal" | awk '/libSDL3/ {print $1}' | while read -r lib; do
    resolved="$lib"
    case "$lib" in
        @rpath/*)
            base=$(basename "$lib")
            for dir in "$root/work/deps/SDL-macos/lib" "/opt/homebrew/lib" "/usr/local/lib"; do
                if [ -f "$dir/$base" ]; then
                    resolved="$dir/$base"
                    break
                fi
            done
            ;;
    esac
    base=$(basename "$resolved")
    if [ -f "$resolved" ] && [ ! -f "$APP/Contents/Frameworks/$base" ]; then
        cp -L "$resolved" "$APP/Contents/Frameworks/$base"
        chmod u+w "$APP/Contents/Frameworks/$base"
        install_name_tool -id "@executable_path/../Frameworks/$base" "$APP/Contents/Frameworks/$base"
    fi
    install_name_tool -change "$lib" "@executable_path/../Frameworks/$base" "$APP/Contents/MacOS/astal"
done

cp README.md LICENSE THIRD_PARTY_NOTICES.md "$APP/Contents/Resources/"
cp docs/CONTROLS.md "$APP/Contents/Resources/docs/"
cp licenses/SDL3-zlib.txt licenses/zlib.txt licenses/libchdr-BSD-3-Clause.txt "$APP/Contents/Resources/licenses/"

cat > "$APP/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleName</key><string>Astal</string>
    <key>CFBundleDisplayName</key><string>Astal</string>
    <key>CFBundleIdentifier</key><string>com.astal.port</string>
    <key>CFBundleExecutable</key><string>astal</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleShortVersionString</key><string>1.0</string>
    <key>CFBundleVersion</key><string>1</string>
    <key>LSMinimumSystemVersion</key><string>13.0</string>
    <key>NSHighResolutionCapable</key><true/>
    <key>LSApplicationCategoryType</key><string>public.app-category.games</string>
</dict>
</plist>
PLIST

codesign --force --deep -s - "$APP" 2>/dev/null || true

rm -f "$ARCHIVE"
(cd "$STAGE_DIR" && ditto -c -k --sequesterRsrc --keepParent "$APP_NAME" "$root/$ARCHIVE")
rm -rf "$STAGE_DIR"

python3 tools/package_check.py "$ARCHIVE"
shasum -a 256 "$ARCHIVE" > "$OUT_DIR/SHA256SUMS-macos-$ARCH.txt"
echo "PACKAGED $ARCHIVE"

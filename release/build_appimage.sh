#!/bin/sh
# Turns the PyInstaller folder build/dist/YT-MP3-DL into an AppImage.
set -eu
cd "$(dirname "$0")/.."

TOOL_VERSION=1.9.1
TOOL=build/appimagetool-$TOOL_VERSION
APPDIR=build/AppDir
OUTPUT=build/dist/YT-MP3-DL-linux-x86_64.AppImage

if [ ! -x "$TOOL" ]; then
    curl -fsSL -o "$TOOL" \
        "https://github.com/AppImage/appimagetool/releases/download/$TOOL_VERSION/appimagetool-x86_64.AppImage"
    chmod +x "$TOOL"
fi

rm -rf "$APPDIR"
mkdir -p "$APPDIR"
cp -a build/dist/YT-MP3-DL "$APPDIR/app"
ln -s app/YT-MP3-DL "$APPDIR/AppRun"
cp release/yt-mp3-dl.desktop "$APPDIR/"
cp release/yt-mp3-dl.png "$APPDIR/"

# Extracting instead of mounting itself means the build doesn't need FUSE
ARCH=x86_64 "$TOOL" --appimage-extract-and-run "$APPDIR" "$OUTPUT"

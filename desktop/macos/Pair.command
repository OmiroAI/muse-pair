#!/bin/bash
# Portable source preview. Compile CoreBluetooth for this Mac on first launch.
set -eu
cd "$(dirname "$0")/../.."
python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 11) else "Install Python 3.11 or later first.")'
command -v adb >/dev/null || { echo "Install Android Platform Tools and add adb to PATH."; exit 1; }
app=dist/radio/GadgetRadio.app
src=desktop/macos/BluetoothBridge.swift
plist=desktop/macos/Info.plist
if [[ ! -x "$app/Contents/MacOS/GadgetRadio" || "$src" -nt "$app/Contents/MacOS/GadgetRadio" || "$plist" -nt "$app/Contents/Info.plist" ]]; then
    mkdir -p "$app/Contents/MacOS"
    cp "$plist" "$app/Contents/Info.plist"
    xcrun swiftc "$src" -framework CoreBluetooth -framework AppKit -o "$app/Contents/MacOS/GadgetRadio"
    codesign --force --sign - "$app"
fi
exec python3 desktop/launch.py --cli "$@"

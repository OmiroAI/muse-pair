# Building the desktop helper

Use Python 3.11 or later with Tk in a virtual environment. Windows builds require .NET SDK 8. Mac builds require Xcode Command Line Tools. On Linux use a distribution Python with Bluetooth socket support.

```sh
python -m pip install . "pyinstaller>=6.17,<7"
python .kodi/qa.py
python scripts/package_desktop.py
```

The archive in `dist/` includes the launcher, the Bluetooth implementation for the build OS and the setup guide. Extract the entire archive before running MusePair. Only the USB relay requires Android Platform Tools on PATH. Desktop pairing uses the pinned Muse Gadget SDK controller with the platform radio.

On a Mac with the tools above, you can also run `desktop/macos/Pair.command` from a checkout. It builds the Bluetooth publisher for your Mac and starts the helper in a terminal.

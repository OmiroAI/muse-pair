"""Build on the target OS. Includes the matching native radio and third-party notices."""
import pathlib
import platform
import shutil
import subprocess
import sys

root = pathlib.Path(__file__).resolve().parents[1]
stage = root / "build" / "radio-staging"
radio = stage / "radio"
radio.mkdir(parents=True, exist_ok=True)
extra = []
if sys.platform == "win32":
    rid = "win-arm64" if platform.machine().lower() in {"arm64", "aarch64"} else "win-x64"
    subprocess.run(["dotnet", "publish", str(root / "desktop/windows/GadgetRadio.csproj"), "-c", "Release",
                    "-r", rid, "--self-contained", "true", "-p:PublishSingleFile=true",
                    "-p:IncludeNativeLibrariesForSelfExtract=true", "-o", str(stage / "dotnet")], check=True)
    shutil.copy2(stage / "dotnet/GadgetRadio.exe", radio)
elif sys.platform == "darwin":
    contents = radio / "GadgetRadio.app/Contents"
    (contents / "MacOS").mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / "desktop/macos/Info.plist", contents)
    subprocess.run(["xcrun", "swiftc", str(root / "desktop/macos/BluetoothBridge.swift"),
                    "-framework", "CoreBluetooth", "-framework", "AppKit", "-o", str(contents / "MacOS/GadgetRadio")], check=True)
    subprocess.run(["codesign", "--force", "--sign", "-", str(contents.parent)], check=True)
elif sys.platform.startswith("linux"):
    extra += ["--hidden-import", "bumble.transport.hci_socket"]
else:
    raise SystemExit("Unsupported host")
subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--onedir", "--name", "MusePair",
                "--paths", str(root / "desktop"), "--distpath", str(root / "dist"),
                "--workpath", str(root / "build/pyinstaller"), "--specpath", str(root / "build"),
                *extra, str(root / "desktop/launch.py")], cwd=root, check=True)
output = root / "dist/MusePair"
if not sys.platform.startswith("linux"):
    shutil.copytree(radio, output / "radio", dirs_exist_ok=True)
for name in ("README.md", "LICENSE", "NOTICE"):
    shutil.copy2(root / name, output)
for name in ("docs", "licenses"):
    shutil.copytree(root / name, output / name, dirs_exist_ok=True)

archive = "zip" if sys.platform == "win32" else "gztar"
shutil.make_archive(str(root / "dist" / f"MusePair-{sys.platform}-{platform.machine()}"),
                    archive, root_dir=output.parent, base_dir=output.name)

# Muse Pair

Muse Pair lets an Android app connect to your personal Muse using a nearby computer **once**, during setup. After you approve the connection in Muse, you can unplug the phone, close the helper and turn off the computer.

## Why use a computer?

Imagine you want a recording app to send a transcript to the Muse you already talk to. Muse adds gadgets by looking for a nearby Bluetooth device. When both apps are on the same phone, the computer can provide that nearby Bluetooth signal. You still choose what to approve in the official Muse app. The recording app receives and keeps its own credentials on the phone.

## Can I use it today?

A development build of Open Pocket paired from a Pixel using the Linux CLI. After the helper exited, Open Pocket sent a test message and verified Muse’s reply. The **Connect Muse** screen is available in that development build. Automatic delivery of recordings is a separate feature. Linux, Windows and macOS all have downloadable builds. Physical Bluetooth pairing on Windows and macOS still needs testing.

## How to pair a compatible app

You’ll need the official Muse app signed in on your Android phone, an Android app that supports Muse Pair, a USB data cable, and a trusted computer with Bluetooth.

1. **On your computer**, download the artifact for your OS from a successful **Build Muse Pair** run, extract it, and open **MusePair** (`MusePair.exe` on Windows). Install Android Platform Tools and put its `adb` command on your PATH. [Desktop builds](https://github.com/OmiroAI/muse-pair/actions/workflows/build.yml) · [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools)
2. **On your phone**, enable USB debugging, plug it in, and approve the computer when Android asks. In the app you want to connect, start Muse pairing. In the Open Pocket development build, go to **Settings → Connect Muse**, copy your personal Gadget SDK token from the Muse Gadgets portal, then choose **Paste SDK token → Start pairing**. [Muse Gadgets portal](https://gadgets.muse.ai/settings/sdk-tokens)
3. **In Muse Pair on the computer**, choose **Connect phone**. It shows the gadget name to look for.
4. **In the official Muse app**, open **Settings → Devices → Add a device**. Enable community gadgets if asked. Choose the matching gadget, review the access prompt and approve it. If Muse asks about Wi-Fi, choose **Use current connection**.
5. **Back in the Android app**, wait for it to confirm pairing. Close Muse Pair and unplug. You can turn USB debugging off. In Open Pocket, tap **Send test message**. **Your Muse replied to the test** confirms that Open Pocket reached your personal Muse without the computer.

## Run from a terminal or an agent

```sh
./MusePair --cli --json
```

On Windows use `MusePair.exe --cli --json`. Each line is a JSON event. The helper exits with **0** after the phone confirms pairing, **3** when the connection closed without confirmation, or **1** on a connection error. Use `--serial TARGET` if several phones are attached. The user still approves the gadget in Muse. A successful pairing is separate from a successful test message in the Android app.

You can remove the gadget later in Muse’s device settings. This is an independent project for use with the Muse Gadget SDK. Review the terms for your personal token when generating it. [SDK terms](https://gadgets.muse.ai/sdk-terms)

[Troubleshooting by platform](docs/setup.md) · [Add support to an Android app](docs/phone-apps.md) · [Build from source](docs/build.md)

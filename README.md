# Muse Pair

Muse Pair lets an Android app connect to your personal Muse using a nearby computer **once**, during setup. After you approve the connection in Muse, you can close the helper and turn off the computer.

## Why use a computer?

Meta’s current Gadget SDK connects a new gadget by asking you to approve a nearby Bluetooth device in the official Muse app. When both apps are on the same phone, the computer can provide that nearby Bluetooth signal. You still choose what to approve in the official Muse app. Import the approved gadget into your recording app so it can reach Muse after the computer closes.

### Does pairing require USB debugging?

Desktop pairing works without a USB cable or Android debugging. Muse Pair creates a gadget identity and gives you a pairing token to import on the phone. The USB relay is available for apps that handle pairing themselves.

## Can I use it today?

A development build of Open Pocket paired from a Pixel using the Linux CLI. After the helper exited, Open Pocket sent a test message and verified Muse’s reply. The **Connect Muse** screen is available in that development build. Automatic delivery of recordings is a separate feature. Linux, Windows and macOS all have downloadable builds. Physical Bluetooth pairing on Windows and macOS still needs testing.

## How to pair a compatible app

You’ll need the official Muse app signed in on your Android phone, an Android app that supports Muse Pair, and a trusted computer with Bluetooth.

> [!WARNING]
> **Linux requires exclusive access to the Bluetooth adapter used for pairing.** If you free your computer’s usual adapter for Muse Pair, devices using it will disconnect, including Bluetooth keyboards, mice and headphones. Use a spare USB Bluetooth adapter to keep those devices connected, or switch to wired input first. Muse Pair requires an idle adapter and leaves a busy adapter alone. To select a spare adapter, run `./MusePair --cli --hci-index N` with its controller index.

1. Download the [desktop build for your computer](https://github.com/OmiroAI/muse-pair/actions/workflows/build.yml), extract it, open MusePair, leave **Pair on this computer without USB** selected, and enter your [personal Gadget SDK token](https://gadgets.muse.ai/settings/sdk-tokens).
   This token authorizes the helper to set up a gadget. Enter it on the computer. The separate pairing token you export after approval carries the approved gadget credentials to your phone.
2. Choose **Start pairing**. In the official Muse app, open **Settings → Devices → Add a device** and enable community gadgets if prompted. Select the name shown in Muse Pair, review the requested access and approve it. If asked about Wi-Fi, choose **Use current connection**.
3. Choose **Copy pairing token** or **Save to file**. Anyone with the pairing token can connect to your Muse. Keep it private and hand it to a single app installation.
4. In a version of Open Pocket that supports imports, open **Settings → Agent → Muse**. Paste the pairing token and choose **Connect to Muse**, or choose **Import pairing file**. Open Pocket verifies it with Muse and sets up its side chat.

For a terminal-only handoff, use `./MusePair --cli --save-token open-pocket.musepair`. Enter your personal SDK token at the hidden prompt. Choose a new filename.

### USB relay for apps without import

1. **On your computer**, download the artifact for your OS from a successful **Build Muse Pair** run, extract it, and open **MusePair** (`MusePair.exe` on Windows). Install Android Platform Tools and put its `adb` command on your PATH. [Desktop builds](https://github.com/OmiroAI/muse-pair/actions/workflows/build.yml) · [Android Platform Tools](https://developer.android.com/tools/releases/platform-tools)
2. **On your phone**, enable USB debugging, plug it in, and approve the computer when Android asks. In the app you want to connect, start Muse pairing. In the Open Pocket development build, go to **Settings → Agent → Muse → Use USB relay instead**, copy your personal Gadget SDK token from the Muse Gadgets portal, then choose **Paste SDK token → Start USB pairing**. [Muse Gadgets portal](https://gadgets.muse.ai/settings/sdk-tokens)
3. **In Muse Pair on the computer**, clear **Pair on this computer without USB** and choose **Start pairing**. It shows the gadget name to look for.
4. **In the official Muse app**, open **Settings → Devices → Add a device**. Enable community gadgets if asked. Choose the matching gadget, review the access prompt and approve it. If Muse asks about Wi-Fi, choose **Use current connection**.
5. **Back in the Android app**, wait for it to confirm pairing. Close Muse Pair and unplug. You can turn USB debugging off. In Open Pocket, tap **Check connection**. A connection check in your recording chat confirms that Open Pocket reached your personal Muse without the computer.

## Run from a terminal or an agent

```sh
./MusePair --cli --json
```

On Windows use `MusePair.exe --cli --json`. Each line is a JSON event. The helper exits with **0** after the phone confirms pairing, **3** when the connection closed without confirmation, or **1** on a connection error. Use `--serial TARGET` if several phones are attached. The user still approves the gadget in Muse. A successful pairing is separate from a successful test message in the Android app.

You can remove the gadget later in Muse’s device settings. This is an independent project for use with the Muse Gadget SDK. Review the terms for your personal token when generating it. [SDK terms](https://gadgets.muse.ai/sdk-terms)

[Troubleshooting by platform](docs/setup.md) · [Add support to an Android app](docs/phone-apps.md) · [Build from source](docs/build.md)

# If pairing stalls

| What you see | What to check |
| --- | --- |
| Several gadgets appear during desktop pairing | Match the name displayed in the desktop window to the entry in Muse before approving. Cancel if you cannot identify the matching gadget. |
| The helper cannot reach the phone | Unlock the phone, use a USB data cable, enable USB debugging and accept the authorization prompt. Run `adb devices` in a terminal. If it reports multiple devices, start MusePair with `--cli --serial TARGET`. |
| The helper connects, then asks you to start pairing | Open the Android app you want to connect and start its Muse pairing flow. An app must implement the [phone-side protocol](phone-apps.md) before the helper can connect to it. |
| The gadget never appears in Muse | Open the official Muse app’s **Settings → Devices → Add a device**. Allow nearby devices and location if requested. Keep the computer nearby and the helper open. |
| Linux cannot start Bluetooth advertising | Linux requires an idle Bluetooth controller and permission to use its HCI user channel. A controller in use by the system Bluetooth service cannot be shared in this mode. Use an available controller and select it with `--hci-index N`. On a dedicated test computer, start ADB as your ordinary user first, then run the trusted helper with the required radio privileges. |
| Windows shows another name | Windows controls the Bluetooth adapter’s advertised name. The adapter and driver must support the LE peripheral role. If you cannot identify your gadget with confidence, cancel pairing. |
| macOS does not advertise | Allow Bluetooth when prompted. If Muse cannot discover the default advertisement, try starting MusePair with `MUSE_BLE_NAME_ONLY=1` in your terminal environment. These preview builds use ad-hoc signing. |
| You want to disconnect a paired app | Remove the gadget in Muse’s device settings. Your personal SDK token is managed separately in the Gadgets portal. |

The signed-in Muse app warns that community gadgets can access your personal Muse. Approve only the app you intended to pair. You can turn USB debugging off after setup.

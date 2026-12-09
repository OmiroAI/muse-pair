# Supporting Muse Pair in an Android app

An Android app that wants to talk to Muse owns its gadget identity, its maker token and the grant Muse issues. Muse Pair supplies a nearby Bluetooth radio for the official Muse app to discover. It exits after setup. In USB relay mode the phone owns the credentials throughout setup.

## Desktop pairing token

The desktop helper can also run the SDK controller itself. It exports `musepair1.` followed by unpadded Base64URL of UTF-8 JSON. The file contains the same token with a trailing newline. The payload contains `identity.mac`, `sdk_token_reported`, and `credentials` with `access_token`, `refresh_token`, `username`, `token_type` and `access_token_saved_at` (Unix seconds). The phone derives the original homelink node ID from the MAC, verifies access against the official Muse API and stores the accepted state. The maker token stays on the desktop. Use one recipient because refresh can rotate the grant.

## Local relay protocol

1. When the user starts pairing, open an Android abstract local socket named `ai.omiro.musepair.relay`. If your app already uses another name, launch the desktop helper with `--socket NAME`. Keep the listener available when Android switches to Muse. Reject connections from other Android apps by checking the peer UID for the ADB shell.
2. The helper opens an ADB forward on a temporary loopback port. Send the UTF-8 gadget name (ASCII `MuseGadget` followed by six uppercase hex digits), prefixed by its two-byte big-endian length. Display that name on the phone so the user can compare it during consent.
3. The helper advertises the Muse setup service. For each incoming Bluetooth write it sends the length, negotiated MTU (both unsigned two-byte big-endian integers), then the bytes. In the opposite direction, send a two-byte length followed by each notification. The maximum payload is 512 bytes. A zero length in either direction signals disconnection and has no payload or MTU. It ends the current Bluetooth exchange. The desktop helper keeps the relay open for a retry or the phone’s final confirmation.
4. The Android app runs the Muse Gadget SDK pairing protocol over these frames, verifies the grant with Muse, and stores credentials in private storage protected by Android Keystore. Only show pairing success after verification and durable storage. After the final Bluetooth acknowledgement and verified storage, write the special two-byte value 0xFFFF to confirm success to the helper. A plain EOF is inconclusive. The helper removes the ADB forward when the session ends.
5. After the computer disconnects, send a uniquely marked test message to Muse from Android and check the reply. Revocation, renewal and subsequent delivery belong to the Android app.

Open Pocket’s development build uses the default socket. During the Linux acceptance test, the CLI exited successfully after the phone verified and saved the grant. With the ADB forward removed, Open Pocket sent a synthetic message and checked the reply.

[Official Muse Gadget SDK](https://github.com/facebookincubator/muse-gadget-sdk)

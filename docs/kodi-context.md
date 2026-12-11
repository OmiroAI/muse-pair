# Verification

Run `python3 .kodi/qa.py` in an exported source tree for offline relay tests. The desktop build workflow packages each platform and checks that the launcher starts.

A Linux helper was exercised against the official Muse app on Android with Open Pocket and an earlier test client. After approval and removal of the desktop connection, Open Pocket sent a synthetic message and verified its unique reply. Repeat this check with real Windows and Mac radios before describing either platform as hardware verified. Use synthetic messages and keep account details, device identifiers and captures out of Git.

The Windows helper must keep its relay alive across a zero-length disconnect frame. An earlier implementation exited before the phone could confirm storage of its grant. Verify disconnect, retry and explicit confirmation separately from process shutdown, and exercise peripheral unsubscribe during notification on Windows hardware. [Muse Pair PR #1](https://github.com/OmiroAI/muse-pair/pull/1)

Keep the gadget name visible while Bluetooth status changes so the user can match the approval prompt. Check the desktop guide against the prompts for the selected pairing method. [Muse Pair PR #3](https://github.com/OmiroAI/muse-pair/pull/3)

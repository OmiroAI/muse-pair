# Verification

Run `python3 .kodi/qa.py` in an exported source tree for offline relay tests. The desktop build workflow packages each platform and checks that the launcher starts.

A Linux helper was exercised against the official Muse app on Android with a separate test client. After approval and removal of the desktop connection, the client sent a synthetic message and received the expected reply. Repeat this check with real Windows and Mac radios before describing either platform as hardware verified. Use synthetic messages and keep account details, device identifiers and captures out of Git.

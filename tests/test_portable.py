import base64
import json
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
from muse_pair.portable import encode, save_token


class PortableToken(unittest.TestCase):
    def test_file_and_clipboard_share_a_versioned_identity(self):
        creds = SimpleNamespace(access_token="test-access", refresh_token="test-refresh", username="test")
        token = encode("02:00:00:00:00:01", creds)
        version, raw = token.split(".")
        self.assertEqual(version, "musepair1")
        state = json.loads(base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4)))
        self.assertEqual(state["identity"]["mac"], "02:00:00:00:00:01")
        self.assertEqual(state["credentials"]["refresh_token"], "test-refresh")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "example.musepair"
            save_token(path, token)
            self.assertEqual(path.read_text().strip(), token)
            with self.assertRaises(FileExistsError):
                save_token(path, "replacement")

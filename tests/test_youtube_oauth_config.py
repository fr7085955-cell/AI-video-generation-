import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.youtube_upload import _client_config, youtube_status


CLIENT = {"client_id": "example.apps.googleusercontent.com", "client_secret": "not-a-real-secret", "auth_uri": "https://accounts.google.com/o/oauth2/auth", "token_uri": "https://oauth2.googleapis.com/token", "redirect_uris": ["https://studio.example/callback"]}


class OAuthClientJsonTests(unittest.TestCase):
    @patch.dict(os.environ, {"YOUTUBE_OAUTH_CLIENT_JSON": json.dumps(CLIENT)}, clear=True)
    def test_accepts_raw_google_web_client_json(self):
        self.assertEqual(_client_config(), CLIENT)
        self.assertTrue(youtube_status()["configured"])

    @patch.dict(os.environ, {"YOUTUBE_OAUTH_CLIENT_JSON": json.dumps({"web": CLIENT})}, clear=True)
    def test_accepts_wrapped_web_client_json(self):
        self.assertEqual(_client_config(), CLIENT)

    @patch.dict(os.environ, {"YOUTUBE_OAUTH_CLIENT_JSON": json.dumps({"installed": CLIENT})}, clear=True)
    def test_accepts_wrapped_installed_client_json(self):
        self.assertEqual(_client_config(), CLIENT)

    @patch.dict(os.environ, {"YOUTUBE_OAUTH_CLIENT_JSON": "{}"}, clear=True)
    def test_rejects_empty_or_incomplete_json(self):
        with self.assertRaisesRegex(RuntimeError, "client_id"):
            _client_config()
        self.assertFalse(youtube_status()["configured"])

    @patch.dict(os.environ, {}, clear=True)
    def test_reads_raw_client_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "oauth.json"
            path.write_text(json.dumps(CLIENT), encoding="utf-8")
            with patch.dict(os.environ, {"YOUTUBE_CLIENT_SECRETS_FILE": str(path)}, clear=True):
                self.assertEqual(_client_config(), CLIENT)


if __name__ == "__main__":
    unittest.main()

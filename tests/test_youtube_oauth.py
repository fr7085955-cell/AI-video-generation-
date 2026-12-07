import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from src.youtube_upload import upload_video, youtube_status, exchange_youtube_code

class YouTubeOAuthTests(unittest.TestCase):
    def test_explicit_upload_gate_precedes_credentials_and_file(self):
        with self.assertRaisesRegex(ValueError, "confirmation"):
            upload_video("missing.mp4", title="Test", user_confirmed=False)

    @patch.dict(os.environ, {}, clear=True)
    def test_unconfigured_status_is_safe(self):
        self.assertFalse(youtube_status()["configured"])

    @patch.dict(os.environ, {"YOUTUBE_OAUTH_CLIENT_JSON":"{}", "YOUTUBE_OAUTH_REDIRECT_URI":"https://example.test/"}, clear=True)
    def test_oauth_state_mismatch_rejected_before_provider(self):
        with self.assertRaisesRegex(ValueError, "state"):
            exchange_youtube_code("code", "wrong", "expected")

if __name__ == "__main__": unittest.main()

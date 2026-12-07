"""Media integration tests use mocked network/process boundaries; no paid API calls."""
import base64
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.ai_provider import ProviderError
from src.media_pipeline import make_thumbnail, render_video, to_srt, write_srt
from src.media_providers import generate_image, generate_speech, get_video_job, media_status, start_video, transcribe
from src.youtube_upload import upload_video


class MediaProviderTests(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_media_status_shows_unconfigured_without_keys(self):
        self.assertFalse(media_status()["image"]["configured"])
        self.assertFalse(media_status()["video"]["configured"])
        with self.assertRaises(ProviderError): generate_image("a scene", "ignored.png")
        with self.assertRaises(ProviderError): generate_speech("hello", "ignored.mp3")
        with self.assertRaises(ProviderError): start_video("a scene")

    @patch.dict(os.environ, {"OPENAI_API_KEY": "server-secret"}, clear=True)
    def test_image_api_persists_actual_returned_bytes(self):
        png = b"\x89PNG\r\n\x1a\nactual-test-image"
        payload = {"data": [{"b64_json": base64.b64encode(png).decode()}]}
        with tempfile.TemporaryDirectory() as tmp, patch("src.media_providers._post_json", return_value=payload):
            path = generate_image("3D cartoon fox", Path(tmp) / "scene.png")
            self.assertEqual(path.read_bytes(), png)

    @patch.dict(os.environ, {"OPENAI_API_KEY": "server-secret"}, clear=True)
    def test_tts_and_transcription_validate_local_assets(self):
        with self.assertRaises(ValueError): generate_speech("", "audio.mp3")
        with self.assertRaises(ValueError): transcribe("missing-audio.wav")

    @patch.dict(os.environ, {"REPLICATE_API_TOKEN": "token", "REPLICATE_VIDEO_MODEL": "owner/model"}, clear=True)
    def test_video_job_submission_and_limits(self):
        with patch("src.media_providers._post_json", return_value={"id": "job1", "status": "starting"}) as post:
            result = start_video("gentle pan across a moonlit garden", duration_seconds=5)
        self.assertEqual(result["id"], "job1")
        self.assertIn("cost_note", result)
        with self.assertRaises(ValueError): start_video("prompt", duration_seconds=100)
        self.assertIn("owner/model", post.call_args.args[0])


class PipelineTests(unittest.TestCase):
    def test_srt_timestamps_and_invalid_segment(self):
        srt = to_srt([{"start": 1.25, "end": 2.5, "text": "Hello"}])
        self.assertIn("00:00:01,250 --> 00:00:02,500", srt)
        with self.assertRaises(ValueError): to_srt([{"start": 3, "end": 2, "text": "bad"}])

    def test_ffmpeg_render_rejects_missing_asset_and_format(self):
        with self.assertRaises(ValueError): render_video([], "out.mp4", duration_seconds=10)
        with self.assertRaises(ValueError): render_video(["missing.png"], "out.mp4", duration_seconds=10, aspect_ratio="4:3")

    def test_thumbnail_requires_real_source_image(self):
        with self.assertRaises(ValueError): make_thumbnail("not-an-image.png", "out.jpg", "Story")


class UploadTests(unittest.TestCase):
    def test_upload_requires_explicit_confirmation_before_credentials(self):
        with self.assertRaisesRegex(ValueError, "confirmation"):
            upload_video("missing.mp4", title="Test", user_confirmed=False)


if __name__ == "__main__": unittest.main()

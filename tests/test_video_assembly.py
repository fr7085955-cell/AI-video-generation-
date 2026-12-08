import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.media_pipeline import render_video
from src.video_download import download_video_output


class _Headers(dict):
    def get_content_type(self):
        return self.get("Content-Type", "").split(";", 1)[0]


class _Response:
    def __init__(self, data, content_type="video/mp4"):
        self.data = data
        self.headers = _Headers({"Content-Type": content_type, "Content-Length": str(len(data))})
        self.offset = 0
    def __enter__(self): return self
    def __exit__(self, *args): return False
    def geturl(self): return "https://replicate.delivery/abc/result.mp4"
    def read(self, size=-1):
        chunk = self.data[self.offset:self.offset + size]
        self.offset += len(chunk)
        return chunk


class ReplicateVideoDownloadTests(unittest.TestCase):
    def test_downloads_and_validates_actual_mp4_bytes(self):
        payload = b"\x00\x00\x00\x18ftypisomactual-video-data"
        response = _Response(payload)
        with tempfile.TemporaryDirectory() as tmp, patch("src.video_download.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value = response
            path = download_video_output("https://replicate.delivery/abc/result.mp4", Path(tmp) / "scene.mp4")
            self.assertEqual(path.read_bytes(), payload)

    def test_rejects_non_replicate_urls_before_network_access(self):
        with patch("src.video_download.urllib.request.build_opener") as make_opener:
            with self.assertRaises(ValueError):
                download_video_output("https://example.com/video.mp4", "unused.mp4")
            make_opener.assert_not_called()

    def test_rejects_invalid_mp4_and_does_not_leave_partial_file(self):
        with tempfile.TemporaryDirectory() as tmp, patch("src.video_download.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value = _Response(b"not-an-mp4-file")
            destination = Path(tmp) / "scene.mp4"
            with self.assertRaisesRegex(ValueError, "valid MP4"):
                download_video_output("https://replicate.delivery/abc/result.mp4", destination)
            self.assertFalse(destination.exists())
            self.assertEqual(list(Path(tmp).glob(".video-*.tmp")), [])

    def test_rejects_oversize_response(self):
        payload = b"\x00\x00\x00\x18ftypisom" + b"x" * 20
        response = _Response(payload)
        with tempfile.TemporaryDirectory() as tmp, patch("src.video_download.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value = response
            with self.assertRaisesRegex(ValueError, "size limit"):
                download_video_output("https://replicate.delivery/abc/result.mp4", Path(tmp) / "scene.mp4", max_bytes=16)


class MixedTimelineTests(unittest.TestCase):
    def test_video_and_image_inputs_build_one_ordered_render_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            clip, still, audio = (Path(tmp) / name for name in ("clip.mp4", "still.png", "voice.mp3"))
            for path in (clip, still, audio): path.write_bytes(b"asset")
            with patch("src.media_pipeline._ffmpeg", return_value="ffmpeg"), patch("src.media_pipeline._run") as run:
                output = render_video([clip, still], Path(tmp) / "out.mp4", duration_seconds=7, media_types=["video", "image"], scene_durations=[4, 3], audio_path=audio)
            command = run.call_args.args[0]
            self.assertEqual(output.name, "out.mp4")
            self.assertIn("tpad=stop_mode=clone", command[command.index("-filter_complex") + 1])
            self.assertIn("apad,atrim=duration=7.000", command[command.index("-filter_complex") + 1])
            self.assertIn("-map", command)

    def test_requires_timeline_duration_to_match_scene_durations(self):
        with tempfile.TemporaryDirectory() as tmp:
            still = Path(tmp) / "still.png"
            still.write_bytes(b"asset")
            with self.assertRaisesRegex(ValueError, "sum of scene durations"):
                render_video([still], Path(tmp) / "out.mp4", duration_seconds=10, scene_durations=[5])


if __name__ == "__main__":
    unittest.main()

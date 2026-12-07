import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.media_workspace import assets_for, project_media_dir, register_asset, resolve_asset, save_upload


class MediaWorkspaceTests(unittest.TestCase):
    def test_asset_save_and_retrieve_is_project_scoped(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"CREATOR_STUDIO_MEDIA_DIR": tmp}):
            project = {"id": None, "media_assets": []}
            folder = project_media_dir(project)
            image = folder / "real.png"
            image.write_bytes(b"not-fake-test-bytes")
            record = register_asset(project, image, kind="image", scene_number=2)
            self.assertEqual(resolve_asset(project, record).read_bytes(), b"not-fake-test-bytes")
            self.assertEqual(len(assets_for(project, "image", 2)), 1)

    def test_upload_rejects_bad_extensions_and_oversize(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"CREATOR_STUDIO_MEDIA_DIR": tmp}):
            project = {}
            with self.assertRaises(ValueError): save_upload(project, b"x", "payload.exe")
            with self.assertRaises(ValueError): save_upload(project, b"12345", "audio.mp3", max_bytes=4)

    def test_path_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, {"CREATOR_STUDIO_MEDIA_DIR": tmp}):
            with self.assertRaises(ValueError): resolve_asset({"id": "00000000-0000-0000-0000-000000000001"}, {"path": "../secret"})


if __name__ == "__main__": unittest.main()

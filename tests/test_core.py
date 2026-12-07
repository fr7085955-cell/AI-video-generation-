import json
import os
import unittest
from unittest.mock import patch

from src.ai_provider import ProviderError, complete_chat, provider_status
from src.exporter import project_to_json, project_to_text
from src.research import research_keywords, research_topics
from src.story_engine import build_story, generate_story, write_script, split_into_scenes, build_production_plan


class ProviderTests(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_provider_is_explicitly_offline_without_credentials(self):
        self.assertEqual(provider_status()["mode"], "offline_templates")

    @patch.dict(os.environ, {"AI_PROVIDER": "openai_compatible"}, clear=True)
    def test_missing_key_rejected_without_fallback_claim(self):
        self.assertFalse(provider_status()["configured"])
        with self.assertRaises(ProviderError):
            complete_chat("system", "user")

    @patch.dict(os.environ, {"AI_PROVIDER": "openai_compatible", "OPENAI_API_KEY": "secret-test", "OPENAI_MODEL": "test-model"}, clear=True)
    def test_configured_provider_sends_server_side_request(self):
        class Response:
            def __enter__(self): return self
            def __exit__(self, *args): return False
            def read(self): return json.dumps({"choices": [{"message": {"content": "## A New Tale\nA complete story."}}]}).encode()
        with patch("urllib.request.urlopen", return_value=Response()) as urlopen:
            text, model = complete_chat("system", "prompt")
        self.assertEqual(text, "## A New Tale\nA complete story.")
        self.assertEqual(model, "test-model")
        self.assertIn("Bearer secret-test", urlopen.call_args.args[0].headers["Authorization"])

    @patch.dict(os.environ, {"AI_PROVIDER": "openai_compatible", "OPENAI_API_KEY": "secret-test", "OPENAI_BASE_URL": "http://remote.invalid/v1"}, clear=True)
    def test_remote_plain_http_rejected(self):
        with self.assertRaises(ProviderError):
            complete_chat("system", "prompt")

    @patch.dict(os.environ, {"AI_PROVIDER": "offline"}, clear=True)
    def test_offline_fallback_is_labeled(self):
        result = generate_story("A lantern guides a lost rabbit home")
        self.assertIn("Offline", result["generation_note"])


class ResearchTests(unittest.TestCase):
    def test_keywords_are_ideas_not_fake_metrics(self):
        result = research_keywords("home gardening", "apartment beginners")
        self.assertIn("primary", result)
        self.assertIn("metrics_note", result)
        self.assertNotIn("search_volume", result)

    def test_topic_fallback_labels_unavailability(self):
        result = research_topics("gardening")
        self.assertIn("ideas", result)
        if result["source"] == "unavailable": self.assertIn("message", result)


class StoryTests(unittest.TestCase):
    def test_story_contains_complete_beats(self):
        story = generate_story("A lost kite leads to a hidden garden", "Adventure", "English", "Family", "Hopeful", "Sam", "Be kind", 3)
        self.assertEqual(len(story["beats"]), 8)
        self.assertIn("Opening hook", story["story_text"])
        self.assertIn("Unexpected twist", story["story_text"])
        self.assertIn("Moral lesson", story["story_text"])
        self.assertEqual(story["lead_character"], "Sam")

    def test_urdu_story_script_and_dialogue(self):
        story = generate_story("ایک گمشدہ پتنگ", "کہانی", "Urdu", "بچے", "پُرامید", "علی", "مہربانی", 4)
        script = write_script(story, "Urdu", 4)
        self.assertIn("ابتدائی", script)
        self.assertIn("کردار", script)
        self.assertIn("علی", script)

    def test_legacy_story_script_and_plan(self):
        story = build_story("A lost kite leads to a hidden garden", "Adventure", "English", "Family", "Hopeful", "Sam", "Be kind", 3)
        self.assertIn("Opening hook", story)
        self.assertIn("SCENE", write_script(story, "English", 3))
        plan = build_production_plan("A lost kite leads to a hidden garden", "English", "Family", 3, 4, "3D", "16:9")
        self.assertEqual(len(plan["scenes"]), 4)

    def test_scenes_include_prompts_and_continuity(self):
        scenes = split_into_scenes("One.\n\nTwo.\n\nThree.\n\nFour.", 3, "3D cartoon", "16:9", character_name="Sam", character_appearance="Blue jacket")
        self.assertEqual(len(scenes), 3)
        self.assertIn("video_prompt", scenes[0])
        self.assertIn("image_prompt", scenes[0])
        self.assertIn("continuity", scenes[0])
        self.assertIn("Blue jacket", scenes[0]["image_prompt"])
        self.assertGreater(scenes[0]["duration_seconds"], 0)

    def test_validation(self):
        with self.assertRaises(ValueError): generate_story(" ", language="English")
        with self.assertRaises(ValueError): generate_story("A premise long enough", language="French")
        with self.assertRaises(ValueError): generate_story("A premise long enough", duration_minutes=31)
        with self.assertRaises(ValueError): split_into_scenes("text", 2, "2D", "16:9")


class ExportTests(unittest.TestCase):
    def test_complete_txt_and_json_exports(self):
        project = {"name": "Test", "idea": "A small adventure", "story": "Story", "script": "Script", "settings": {"language": "Urdu"}, "characters": [{"name": "Ali", "appearance": "red coat"}], "scenes": [{"number": 1, "title": "Opening", "image_prompt": "3D", "video_prompt": "pan"}]}
        self.assertIn("CHARACTERS", project_to_text(project))
        self.assertIn('"name": "Test"', project_to_json(project))


if __name__ == "__main__": unittest.main()

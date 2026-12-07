import unittest
from src.exporter import project_to_json, project_to_text
from src.research import research_keywords, research_topics
from src.story_engine import build_story, generate_story, write_script, split_into_scenes, build_production_plan


class ResearchTests(unittest.TestCase):
    def test_keywords_are_ideas_not_fake_metrics(self):
        result = research_keywords("home gardening", "apartment beginners")
        self.assertIn("primary", result)
        self.assertIn("metrics_note", result)
        self.assertNotIn("search_volume", result)

    def test_topic_fallback_labels_unavailability(self):
        result = research_topics("gardening")
        self.assertIn("ideas", result)
        if result["source"] == "unavailable":
            self.assertIn("message", result)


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
        self.assertIn("Premise", story)
        self.assertIn("CALL TO ACTION", write_script(story, "English", 3))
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
        with self.assertRaises(ValueError):
            generate_story(" ", language="English")
        with self.assertRaises(ValueError):
            generate_story("A premise long enough", language="French")
        with self.assertRaises(ValueError):
            generate_story("A premise long enough", duration_minutes=31)
        with self.assertRaises(ValueError):
            split_into_scenes("text", 2, "2D", "16:9")


class ExportTests(unittest.TestCase):
    def test_complete_txt_and_json_exports(self):
        project = {"name": "Test", "idea": "A small adventure", "story": "Story", "script": "Script",
                   "settings": {"language": "Urdu"}, "characters": [{"name": "Ali", "appearance": "red coat"}],
                   "scenes": [{"number": 1, "title": "Opening", "image_prompt": "3D", "video_prompt": "pan"}]}
        text = project_to_text(project)
        self.assertIn("CHARACTERS", text)
        self.assertIn("image_prompt", text)
        self.assertIn('"name": "Test"', project_to_json(project))


if __name__ == "__main__":
    unittest.main()

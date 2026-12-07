import unittest
from src.research import research_keywords, research_topics
from src.story_engine import build_story, write_script, split_into_scenes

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
    def test_story_and_script(self):
        story = build_story("A lost kite leads to a hidden garden", "Adventure", "English", "Family", "Hopeful", "Sam", "Be kind", 3)
        self.assertIn("Premise", story)
        script = write_script(story, "English", 3)
        self.assertIn("CALL TO ACTION", script)

    def test_scene_count_and_fields(self):
        scenes = split_into_scenes("One. Two. Three. Four.", 3, "2D", "16:9")
        self.assertEqual(len(scenes), 3)
        self.assertIn("video_prompt", scenes[0])
        self.assertIn("continuity", scenes[0])

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            research_keywords(" ")
        with self.assertRaises(ValueError):
            split_into_scenes("text", 2, "2D", "16:9")

if __name__ == "__main__":
    unittest.main()

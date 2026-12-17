import unittest

from qa.lecture import Lecture


class RetrievalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.lecture = Lecture()

    def test_transcript_finds_nondeterminism(self):
        result = self.lecture.ask("What is nondeterminism in this lecture?", "B1")
        self.assertFalse(result["refused"])
        self.assertIn(result["citation"]["slide"], (4, 5))
        self.assertIsNotNone(result["citation"]["time"])

    def test_slide_only_fact_needs_slide_text(self):
        question = "What percent of the grade are problem sets, and what is the late penalty?"
        b1 = self.lecture.ask(question, "B1")
        b2 = self.lecture.ask(question, "B2")
        self.assertTrue(b1["refused"] or (b1["citation"] or {}).get("slide") != 2)
        self.assertFalse(b2["refused"])
        self.assertEqual(b2["citation"]["slide"], 2)
        self.assertIn("35%", b2["answer"])

    def test_checkin_choices_are_on_the_slide(self):
        question = "What are options a, b, and c in check-in 2.2 about the number of states?"
        b2 = self.lecture.ask(question, "B2")
        self.assertEqual(b2["citation"]["slide"], 6)
        self.assertIn("n^2", b2["answer"])

    def test_off_topic_is_refused(self):
        for system in ("B1", "B2"):
            result = self.lecture.ask("What is the capital of France?", system)
            self.assertTrue(result["refused"], system)
            self.assertIsNone(result["citation"])

    def test_recitation_times_cite_the_review_slide(self):
        result = self.lecture.ask("Which recitation times does check-in 2.4 list?", "B2")
        self.assertEqual(result["citation"]["slide"], 11)
        self.assertIn("10:00", result["answer"])
        self.assertIsNotNone(result["citation"]["time"])


if __name__ == "__main__":
    unittest.main()

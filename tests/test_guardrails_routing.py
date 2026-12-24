"""Tests for the guardrails and routing rules. Need no LangChain and no API key."""
import types
import unittest

from src.guardrails import ContentValidator
from src.routing import count_messages, latest_draft, safe_route

GOOD = "## Introduction\n" + "word " * 120 + "\n## Conclusion\nThe end."


def msg(name, content=""):
    return types.SimpleNamespace(name=name, content=content)


class GuardrailTests(unittest.TestCase):
    def test_good_draft_passes(self):
        # Before the fix the header pattern became '#(1, 6)...' and never matched,
        # so every draft failed and the agents looped until LangGraph gave up.
        self.assertTrue(ContentValidator.validate(GOOD)["valid"])

    def test_bold_headers_accepted(self):
        text = "**Introduction**\n" + "word " * 120 + "\n**Conclusion**\nBye"
        self.assertTrue(ContentValidator.validate(text)["valid"])

    def test_problems_reported(self):
        result = ContentValidator.validate("This is secret. Too short.")
        self.assertFalse(result["valid"])
        self.assertIn("forbidden word: 'secret'", result["feedback"])
        self.assertIn("too short", result["feedback"])
        self.assertIn("'Introduction'", result["feedback"])

    def test_forbidden_word_whole_word_only(self):
        self.assertNotIn("secret", " ".join(ContentValidator.issues(GOOD.replace("word", "secretary"))))

    def test_empty(self):
        self.assertFalse(ContentValidator.validate("")["valid"])


class RoutingTests(unittest.TestCase):
    def test_latest_draft_prefers_newest(self):
        msgs = [msg("Content_Strategist", "v1"), msg("SEO_Optimizer", "v2"), msg("Visual_Designer", "img")]
        self.assertEqual(latest_draft(msgs), "v2")
        self.assertEqual(latest_draft([msg(None, "hi")]), "")
        self.assertEqual(count_messages(msgs, "SEO_Optimizer"), 1)

    def test_unknown_answer_finishes(self):
        self.assertEqual(safe_route("Banana", [msg("Content_Strategist", "x")]), "FINISH")

    def test_passed_check_finishes(self):
        msgs = [msg("Content_Strategist", GOOD), msg("Compliance_Officer", "Validation PASSED. ok")]
        self.assertEqual(safe_route("Content_Strategist", msgs), "FINISH")

    def test_failed_check_goes_back_for_revision(self):
        msgs = [msg("Content_Strategist", "x"), msg("Compliance_Officer", "Validation FAILED.")]
        self.assertEqual(safe_route("FINISH", msgs), "Content_Strategist")

    def test_revision_limit_stops_loop(self):
        msgs = []
        for _ in range(3):
            msgs += [msg("Content_Strategist", "x"), msg("Compliance_Officer", "Validation FAILED.")]
        self.assertEqual(safe_route("Content_Strategist", msgs, max_revisions=3), "FINISH")

    def test_no_draft_yet(self):
        self.assertEqual(safe_route("Compliance_Officer", [msg(None, "write a post")]), "Content_Strategist")
        self.assertEqual(safe_route("Senior_Researcher", [msg(None, "write a post")]), "Senior_Researcher")


if __name__ == "__main__":
    unittest.main()

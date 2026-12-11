"""Contract checks for the two-reviewer skill. Run: python3 -B skills/two-reviewer-agent-check/tests/test_contract.py"""
import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
SKILL = (SKILLS / "two-reviewer-agent-check" / "SKILL.md").read_text(encoding="utf-8")
RESEARCH_PLAN = (SKILLS / "research-plan" / "SKILL.md").read_text(encoding="utf-8")


class TwoReviewerContract(unittest.TestCase):
    def test_description_says_when_to_use_it_and_what_the_reviewers_are(self):
        front = SKILL.split("---", 2)[1]
        description = [ln for ln in front.splitlines() if ln.startswith("description:")][0]
        self.assertLessEqual(len(description), 1100)
        self.assertIn("AI reviewer agents", description)
        self.assertIn("review my draft", description)
        self.assertIn("check this before I send it", description)
        self.assertNotIn("researcher reviewers", description)

    def test_result_heading_and_three_verdicts(self):
        self.assertIn("TWO-REVIEWER CHECK", SKILL)
        self.assertNotIn("MULTI-AGENT CHECK", SKILL)
        for verdict in ("**READY ✅**", "**READY WITH LIMITS", "**FIX FIRST"):
            self.assertIn(verdict, SKILL)

    def test_the_status_labels_are_the_ones_research_plan_already_records(self):
        labels = re.findall(r"`((?:self-review only|critique-only review)[^`]+)`", SKILL)
        self.assertEqual(len(set(labels)), 4, labels)
        for label in set(labels):
            self.assertIn(label, RESEARCH_PLAN, f"research-plan does not record: {label}")

    def test_failure_is_retried_once_and_never_reported_as_run(self):
        self.assertIn("rerun only the failed reviewer, once", SKILL)
        self.assertIn("Never report the check as run if it didn't", SKILL)

    def test_standalone_runs_send_only_deidentified_extracts(self):
        self.assertIn("de-identified extracts", SKILL)
        self.assertIn("never full transcripts or raw data", SKILL)
        self.assertIn("Couldn't check", SKILL)

    def test_stub_drafts_always_get_a_dependency_note(self):
        self.assertIn("Dependency note", SKILL)
        self.assertIn("a stub", SKILL)


if __name__ == "__main__":
    unittest.main()

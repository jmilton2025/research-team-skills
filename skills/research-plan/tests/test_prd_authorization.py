#!/usr/bin/env python3
"""Finding 7: the PRD-first rule and the privacy gate must define one authorization basis and agree."""
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SKILL = (SKILL_DIR / "SKILL.md").read_text()
SAFETY = (SKILL_DIR / "references" / "source-and-delivery-safety.md").read_text()
README = (SKILL_DIR.parents[1] / "README.md").read_text()
BASIS = "researcher-shared PRD"


class PrdAuthorizationTest(unittest.TestCase):
    def test_one_basis_defined_in_both_files(self):
        self.assertIn(BASIS, SKILL)
        self.assertIn(BASIS, SAFETY)
        self.assertNotIn("is authorized by sharing it", SKILL)

    def test_reading_is_separate_from_quoting_and_reviewer_handoff(self):
        for text in (SKILL, SAFETY):
            self.assertIn("permission to read is not permission to quote, redistribute, or send to reviewers", text)

    def test_readme_does_not_grant_blanket_authorization(self):
        for requirement in (BASIS, "in this run for this study", "own signed-in account", "internal product document",
                            "stop and ask before reading", "permission to read is not permission to quote, redistribute, or send to reviewers"):
            self.assertIn(requirement, README)
        self.assertNotIn("a shared PRD counts as authorized", README)

    def test_stop_when_the_basis_does_not_hold(self):
        self.assertIn("If any of these doesn't hold, stop before reading the PRD", SKILL)


if __name__ == "__main__":
    unittest.main()

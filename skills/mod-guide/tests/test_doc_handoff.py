"""Cross-skill contract for the unmoderated demo's native Doc hand-off."""

from pathlib import Path
import unittest

SKILLS = Path(__file__).resolve().parents[2]


class DocHandoff(unittest.TestCase):
    def test_handoff_cannot_reopen_or_substitute_folder_for_doc(self):
        for skill in ("mod-guide", "usertesting-script"):
            with self.subTest(skill=skill):
                txt = (SKILLS / skill / "SKILL.md").read_text()
                self.assertNotRegex(
                    txt.lower(), r"auto-open (?:created docs|if uploaded)"
                )
                self.assertIn(
                    "https://docs.google.com/document/d/<verified-id>/edit", txt
                )
                self.assertIn("Here is your Google Doc:", txt)
        mod = (SKILLS / "mod-guide/SKILL.md").read_text()
        self.assertNotIn(
            "End with one line offering the independent reviewer panel", mod
        )

    def test_reader_and_programming_copy_are_distinct(self):
        txt = (SKILLS / "usertesting-script/SKILL.md").read_text()
        for check in (
            "read the actual Doc before building",
            "references/script-doc-design.md",
            "one type label per group",
            "scripts/script_doc_layout.py",
            "programming copy",
        ):
            with self.subTest(check=check):
                self.assertTrue(check in txt, check)


if __name__ == "__main__":
    unittest.main()

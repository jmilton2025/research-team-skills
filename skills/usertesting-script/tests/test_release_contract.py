"""Release contract for /usertesting-script: wording the team relies on stays put.

Covers US-01 (no unreleased example in a public repo), US-04 (Maze branching is team policy),
US-05 (no personal names or chat history), US-06/07 (empty destination Doc first, Docs connector
as the main build route), US-08 (rating scales are single choice), US-09 (randomization scope)
and US-11 (--help prints usage).
"""
import subprocess
import sys
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
TEXT_SUFFIXES = {".md", ".json", ".py", ".cjs", ".txt", ".html"}


def skill_text_files():
    for p in SKILL.rglob("*"):
        if p.is_file() and p.suffix in TEXT_SUFFIXES and "__pycache__" not in p.parts:
            yield p


def read(rel):
    return (SKILL / rel).read_text(encoding="utf-8")


class ReleaseContract(unittest.TestCase):
    def test_no_unreleased_product_example(self):
        for p in skill_text_files():
            if p.name == Path(__file__).name:
                continue  # this file names the banned words
            body = p.read_text(encoding="utf-8")
            for banned in ("Remix", "Pill Design"):
                self.assertNotIn(banned, body, f"{banned!r} found in {p.relative_to(SKILL)}")

    def test_no_personal_names_or_chat_history(self):
        for rel in ("SKILL.md", "references/script-doc-design.md"):
            body = read(rel)
            for banned in ("Jedi", "Option 4", "pasted 4", "She asked", "the research lead"):
                self.assertNotIn(banned, body, f"{banned!r} found in {rel}")

    def test_maze_branching_is_team_policy(self):
        body = read("SKILL.md")
        self.assertIn("Team policy for Maze studies: no branching or skip logic", body)
        self.assertNotIn("Maze has no automatic branching", body)

    def test_rating_scale_is_single_choice(self):
        body = read("SKILL.md")
        self.assertIn("A **rating scale** is not a fifth type", body)
        self.assertIn("SINGLE CHOICE question whose options are the scale points", body)

    def test_randomization_scoped_to_two_option_comparisons(self):
        body = read("SKILL.md")
        self.assertIn("Two-option A/B side-by-side comparison", body)
        self.assertIn("In a two-option A/B comparison, the physical stimulus", body)
        self.assertIn("asked-vs-delivered", body)

    def test_build_starts_with_empty_doc_and_connector_route(self):
        body = read("references/script-doc-design.md")
        first = body.index("First, create the empty destination Doc")
        main = body.index("Main route: any Docs connector")
        gws = body.index("only if `gws` is already installed")
        self.assertLess(first, main)
        self.assertLess(main, gws)
        self.assertIn("between `/d/` and `/edit`", body)

    def test_check_one_question_help_prints_usage(self):
        res = subprocess.run(
            [sys.executable, "-B", str(SKILL / "scripts" / "check_one_question.py"), "--help"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stderr[-400:])
        self.assertIn("usage:", res.stdout)
        self.assertNotIn("Traceback", res.stderr)


if __name__ == "__main__":
    unittest.main()

"""Regression tests for scripts/check_one_question.py (2026-12-04 Remix multi-agent check)."""
import pathlib
import subprocess
import sys
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "check_one_question.py"


def run(text):
    with tempfile.TemporaryDirectory() as d:
        f = pathlib.Path(d) / "script.md"
        f.write_text(text, encoding="utf-8")
        r = subprocess.run([sys.executable, str(SCRIPT), str(f)], capture_output=True, text=True)
        return r.returncode, r.stdout


class CheckOneQuestionTest(unittest.TestCase):
    def test_tagged_card_counts_as_one_card(self):
        code, out = run("### Question Q1 — VERBAL RESPONSE\n\n**Verbal response:**\nWhat did you try?\n\n"
                        "Please give a verbal response.\n\n> **USERTESTING QUESTION TYPE: VERBAL RESPONSE**\n")
        self.assertEqual(code, 0, out)
        self.assertIn("0 of 1 Q cards", out)

    def test_two_questions_on_separate_lines_of_one_card_fail(self):
        code, out = run("### Q1\nWhat did you try?\nWhat did you do next?\n")
        self.assertEqual(code, 1, out)

    def test_two_imperative_asks_fail(self):
        code, _ = run("### Q1\nName the version you chose. Describe the last item you added.\n")
        self.assertEqual(code, 1)

    def test_and_why_join_fails(self):
        code, _ = run("### Q1\nTell me what you tried and why.\n")
        self.assertEqual(code, 1)

    def test_single_relational_question_passes(self):
        code, out = run("### Q1\nWhat is the difference between what you wanted and what you got?\n")
        self.assertEqual(code, 0, out)

    def test_unconfirmed_cta_placeholder_blocks(self):
        code, out = run("### Q1\nTap [PLACEHOLDER — unconfirmed button text: \"Add all\"] to continue.\n")
        self.assertEqual(code, 1)
        self.assertIn("BUILDER NOTE", out)

    def test_unfilled_tbd_blocks_participant_copy(self):
        code, out = run("### Q1\nThis will take about [TBD \u2014 confirm session length] minutes. What do you notice first?\n")
        self.assertEqual(code, 1)
        self.assertIn("BUILDER NOTE", out)

    def test_raci_header_is_not_participant_copy(self):
        code, out = run("# Script\n\n- **Informed:** [TBD \u2014 fill in]\n\n### Q1\nWhat do you notice?\n")
        self.assertEqual(code, 0, out)

    def test_closing_templates_pass(self):
        text = pathlib.Path(SCRIPT.parents[1] / "references" / "closing-card-templates.md").read_text(encoding="utf-8")
        prompts = [l for l in text.splitlines() if "(~60 sec)" in l]
        self.assertGreaterEqual(len(prompts), 3)
        code, out = run("".join(f"### Q{i}\n{p}\n" for i, p in enumerate(prompts, 1)))
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()

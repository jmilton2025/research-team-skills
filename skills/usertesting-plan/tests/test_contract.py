"""Contract checks for /usertesting-plan. Run: python3 -B skills/usertesting-plan/tests/test_contract.py"""
import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
PLAN = (SKILLS / "usertesting-plan" / "SKILL.md").read_text(encoding="utf-8")
CHECKLIST = (SKILLS / "usertesting-plan" / "references" / "intake-checklist.md").read_text(encoding="utf-8")
SCRIPT = (SKILLS / "usertesting-script" / "SKILL.md").read_text(encoding="utf-8")


def caveat(text):
    lines = [ln for ln in text.splitlines() if "**Intro caveat (one rule, identical in the plan and the script).**" in ln]
    assert len(lines) == 1, lines
    return re.sub(r"^- ", "", lines[0][lines[0].index("**Intro caveat"):])


class PlanContract(unittest.TestCase):
    def test_the_two_intake_lists_are_identical(self):
        section = PLAN.split("## Intake", 1)[1].split("## Core rules", 1)[0]
        in_skill = re.findall(r"^(\d)\. \*\*(.+?)\*\*", section, re.M)
        in_checklist = re.findall(r"^## (\d)\. (.+)$", CHECKLIST, re.M)
        self.assertEqual(len(in_skill), 8)
        self.assertEqual(in_skill, in_checklist)

    def test_plan_tasks_are_t_numbers_and_q_is_left_to_the_script(self):
        self.assertIn("T1–TN", PLAN)
        self.assertNotIn("Q1–QN", PLAN)
        self.assertEqual(re.findall(r"\bQ[0-9]", PLAN + CHECKLIST), [])

    def test_the_intro_caveat_rule_is_word_for_word_the_same_in_plan_and_script(self):
        self.assertEqual(caveat(PLAN), caveat(SCRIPT))
        self.assertIn("only when the study is a proxy or caregiver scenario", caveat(PLAN))

    def test_the_closing_prompt_is_a_single_question(self):
        line = [ln for ln in PLAN.splitlines() if ln.startswith("5. **Directive closing prompt")][0]
        self.assertEqual(line.count("?"), 1, line)
        self.assertIn("never a list of questions", line)

    def test_triggers_do_not_claim_general_research_plans(self):
        description = [ln for ln in PLAN.splitlines() if ln.startswith("description:")][0]
        self.assertLessEqual(len(description), 1024)
        self.assertIn("/research-plan", description)
        self.assertNotIn('"design a research plan,"', description)
        self.assertIn("**Not this skill:**", PLAN)

    def test_baseline_first_and_wrong_item_last_are_defaults_with_an_opt_out(self):
        self.assertIn("Baseline first (default for failure-mode studies)", PLAN)
        self.assertIn("Opt out only on purpose", PLAN)
        self.assertIn("opt out only with the requester's waiver", PLAN)

    def test_the_plan_hands_back_a_link_instead_of_opening_it(self):
        self.assertIn("do not launch the researcher", PLAN)


if __name__ == "__main__":
    unittest.main()

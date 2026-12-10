"""Release contract for /usertesting-orchestrator (UO-03 to UO-07): wording the pipeline relies on."""
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent


def read(rel):
    return (SKILL / rel).read_text(encoding="utf-8")


class OrchestratorContract(unittest.TestCase):
    def test_triggers_need_two_or_more_artifacts(self):
        lines = read("SKILL.md").split("\n")
        desc = lines[2]
        self.assertTrue(desc.startswith("description: "))
        self.assertLessEqual(len(desc), 1024)
        self.assertIn("two or more of plan, script and HTML", desc)
        self.assertNotIn('"set up a new UT study,"', desc)
        body = "\n".join(lines)
        self.assertIn("two or more of the three", body)
        self.assertIn("One artifact on its own goes to that artifact's skill", body)

    def test_step_two_passes_budget_and_session_length_status(self):
        body = read("SKILL.md")
        step2 = body[body.index("### Step 2"): body.index("### Step 3")]
        self.assertIn("approved it or it was assumed", step2)
        self.assertIn("approved question budget", step2)

    def test_accepted_divergences_have_a_real_home(self):
        for rel in ("SKILL.md", "references/triangulation-checklist.md"):
            body = read(rel)
            self.assertNotIn("script header", body, rel)
            self.assertIn("Notes for the Programmer", body, rel)
        self.assertIn("triangulation report", read("SKILL.md"))

    def test_task_count_check_uses_t_numbers(self):
        for rel in ("SKILL.md", "references/triangulation-checklist.md"):
            body = read(rel)
            self.assertIn("plan tasks (T1–TN) = number of task parts in the script" if rel == "SKILL.md"
                          else "plan tasks (T1–TN) = number of task parts in the script", body, rel)
            self.assertNotIn("Task count in plan = number of task blocks in script", body, rel)

    def test_sizing_guidance_claim_is_corrected(self):
        body = read("SKILL.md")
        self.assertNotIn("no skill in this pipeline gives sizing guidance", body)
        self.assertIn("intake question 7 asks for the sample size", body)


if __name__ == "__main__":
    unittest.main()

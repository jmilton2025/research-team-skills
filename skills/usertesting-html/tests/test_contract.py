"""Release contract for /usertesting-html (UH-01 to UH-07): wording and template rules that must not drift."""
import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent


def read(rel):
    return (SKILL / rel).read_text(encoding="utf-8")


class HtmlContract(unittest.TestCase):
    def test_triggers_require_a_study_and_stay_short(self):
        desc = read("SKILL.md").split("\n")[2]
        self.assertTrue(desc.startswith("description: "))
        self.assertLessEqual(len(desc), 1024)
        self.assertIn("UserTesting or Maze", desc)
        self.assertIn("Not for general prototyping", desc)
        self.assertNotIn("get quick user feedback mockups", desc)

    def test_script_skill_owns_button_text_in_the_pipeline(self):
        body = read("SKILL.md")
        self.assertIn("Inside the UserTesting pipeline, the script skill", body)
        self.assertIn("writes the exact button copy", body)
        self.assertNotIn("usually means HTML sets it", body)

    def test_instacart_defaults_are_labelled_with_a_swap(self):
        body = read("SKILL.md")
        self.assertIn("Instacart defaults and how to swap them", body)
        self.assertIn("an Instacart recipe default", body)
        self.assertIn("`Recipe asked:` (an Instacart default", body)

    def test_branching_is_team_practice_not_platform_fact(self):
        body = read("SKILL.md")
        self.assertIn("team practice, not a platform guarantee", body)
        self.assertNotIn("UserTesting programmers wire branching by reading the HTML", body)

    def test_phone_stacking_and_open_instructions(self):
        body = read("SKILL.md")
        self.assertIn("On a phone the two images stack", body)
        self.assertIn("download the file from the link, then open the downloaded file in a browser", body)

    def test_templates_use_tokens_not_loose_hex(self):
        token_names = re.findall(r"^\| `(--[a-z-]+)` \|", read("SKILL.md"), flags=re.M)
        self.assertGreaterEqual(len(token_names), 17)
        for tpl in sorted((SKILL / "assets").glob("*-template.html")):
            body = tpl.read_text(encoding="utf-8")
            for name in token_names:
                self.assertIn(name + ":", body, f"{tpl.name} is missing token {name}")
            loose = [
                line.strip()
                for line in body.splitlines()
                if re.search(r"#[0-9A-Fa-f]{3,6}\b", line) and not re.match(r"\s*--[a-z-]+:", line)
            ]
            # Inline comments that explain an old value are fine; real declarations are not.
            loose = [l for l in loose if not l.startswith(("/*", "*", "//", "<!--"))]
            self.assertEqual(loose, [], f"{tpl.name} still has loose hex colors")


if __name__ == "__main__":
    unittest.main()

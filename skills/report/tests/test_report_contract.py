"""Offline contract checks for the /report skill.

They keep SKILL.md, its reference files and the bundled deck template saying the same
thing, and guard rules the December 2026 pre-launch QA added. No network calls.
"""
from pathlib import Path
import json
import re
import unittest

SKILL_DIR = Path(__file__).resolve().parents[1]
REPO = SKILL_DIR.parents[1]
SKILL = SKILL_DIR / "SKILL.md"
REFS = SKILL_DIR / "references"
DECK = SKILL_DIR / "assets" / "instacart-deck" / "project"
LABELS = REPO / "references" / "output-status-and-labeling-conventions.md"
EM = "\u2014"


def read(path):
    return path.read_text(encoding="utf-8")


class SkillShape(unittest.TestCase):
    def setUp(self):
        self.skill = read(SKILL)

    def test_frontmatter(self):
        self.assertTrue(self.skill.startswith("---\nname: report\ndescription: "))

    def test_under_500_lines(self):
        self.assertLess(self.skill.count("\n"), 500)

    def test_every_linked_file_exists(self):
        for target in re.findall(r"\]\(([^)#]+?\.md)\)", self.skill):
            self.assertTrue((SKILL_DIR / target).resolve().exists(), target)
        for target in ("scripts/review_gate.py", "assets/instacart-deck/project/deck.json"):
            self.assertTrue((SKILL_DIR / target).exists(), target)

    def test_each_reference_has_a_load_rule(self):
        table = self.skill.split("## Reference files (load when needed)", 1)[1].split("\n## ", 1)[0]
        for name in ("output-templates.md", "report-critic.md", "methodology.md", "instacart-slides-deck.md"):
            self.assertIn(name, table)
            self.assertTrue((REFS / name).exists(), name)


class PopUps(unittest.TestCase):
    def setUp(self):
        self.skill = read(SKILL)

    def test_four_option_cap(self):
        self.assertIn("at most 4 options per pop-up", self.skill)
        self.assertNotIn("no fixed cap", self.skill)
        self.assertIn("Don't write your own \"Other\" option", self.skill)

    def test_numbered_option_lists_fit_and_end_with_brainstorm(self):
        for label in ("Approve structure?", "Options:"):
            block = self.skill.split(label, 1)[1].split("\n\n**", 1)[0]
            options = re.findall(r"^\d+\. ", block, flags=re.M)
            self.assertLessEqual(len(options), 4, label)
            last = [l for l in block.splitlines() if re.match(r"^\d+\. ", l)][-1]
            self.assertIn("Brainstorm with me", last, label)

    def test_audience_question_has_four_options(self):
        block = self.skill.split("**Q2 " + EM + " Primary audience**", 1)[1].split("*Mixed audience", 1)[0]
        self.assertEqual(len(re.findall(r"^- \*\*", block, flags=re.M)), 4)


class ReviewAndDelivery(unittest.TestCase):
    def setUp(self):
        self.skill = read(SKILL)

    def test_review_copy_label_keeps_its_dash(self):
        self.assertIn("Independent review pending " + EM + " not final", self.skill)

    def test_gate_command_and_deidentified_reviewers(self):
        self.assertIn("python3 scripts/review_gate.py report.md", self.skill)
        self.assertIn("minimum, de-identified material", self.skill)
        self.assertNotIn("proceed on the critique-only pass", self.skill)

    def test_private_by_default_and_close_the_loop(self):
        self.assertIn("Anything created in Drive starts private", self.skill)
        self.assertIn("### 8.5 Close the loop", self.skill)

    def test_source_authorization_and_connection_check(self):
        self.assertIn("**Source authorization, before opening any non-public material.**", self.skill)
        self.assertIn("**Connection check, first message.**", self.skill)

    def test_end_to_end_fixes(self):
        for phrase in ("Stop after that one re-run", "Review found open issues " + EM + " not final",
                       "Section 3 > Plan answers", "one call with three questions", "rough effort and impact",
                       "re-approving changes to locked items", "the two-reviewer check's own brief doesn't ask for these"):
            self.assertIn(phrase, self.skill)
        for phrase in ("the gate always use the unlabeled `report.md`", "three rounds at most",
                       "goes to the Evidence checker in the same round", "the researcher's own call",
                       "never a red P0", "\"check first\" step"):
            self.assertIn(phrase, self.skill)
        for path in SKILL_DIR.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".html"}:
                self.assertNotIn("TBD, pairs with DS", read(path), path.name)
        self.assertNotIn("[Owner not provided", self.skill)
        self.assertNotIn("Reopen both reviews", self.skill)

    def test_section_labels_keep_their_dashes(self):
        for label in ("Section 1 " + EM + " Setup & Framing", "Section 2 " + EM + " Findings & Evidence",
                      "Section 3 " + EM + " Insights", "Section 4 " + EM + " Recommendations & Business Case"):
            self.assertIn(label, self.skill)


class ContentRules(unittest.TestCase):
    def test_rules_numbered_and_present(self):
        skill = read(SKILL)
        rules = skill.split("## CONTENT GENERATION RULES", 1)[1].split("\n---", 1)[0]
        numbers = [int(n) for n in re.findall(r"^(\d+)\. \*\*", rules, flags=re.M)]
        self.assertEqual(numbers, list(range(1, 28)))
        for phrase in ("Headings are claims", "Order by decision impact", "Surface dissent",
                       "\"Don't act\" is a valid recommendation", "Severity isn't priority",
                       "Evaluative studies may stop at findings", "ceiling, not a target",
                       "Confidence sets the wording", "Answer the plan in its own words"):
            self.assertIn(phrase, rules)
        self.assertNotIn("NNG rule", skill)

    def test_critic_rows(self):
        critic = read(REFS / "report-critic.md")
        for row in ("Measured vs claimed", "People vs events", "Self-report vs observed", "Fix fits the evidence",
                    "Claim headings", "Plan answered", "Confidence-to-wording", "Dissent visible", "Decision test"):
            self.assertIn("| **" + row + "** |", critic)

    def test_templates(self):
        templates = read(REFS / "output-templates.md")
        self.assertIn("## What We Set Out to Answer", templates)
        self.assertIn("| **Who disagreed** |", templates)
        self.assertIn("*Example, replace:*", templates)
        for variant in ("#### Executive variant", "#### Product / PM variant", "#### Engineering variant", "#### Research team variant"):
            self.assertIn(variant, templates)


class PublicRepoHygiene(unittest.TestCase):
    """The repo is public: no private paths, addresses, Drive IDs or personal setup in /report."""

    PATTERNS = {
        "home path": re.compile(r"/Users/|~/Documents|C:\\\\Users"),
        "email": re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+"),
        "Drive or Docs ID": re.compile(r"(docs|drive)\.google\.com/[^\s)]*?/(d|folders)/[A-Za-z0-9_-]{20,}"),
        "session-specific tool": re.compile(r"mcp__|fetch-google-doc|\bgws\b"),
    }

    def test_no_private_strings(self):
        for path in SKILL_DIR.rglob("*"):
            if path.is_file() and path.suffix in {".md", ".html", ".css", ".json", ".py"} and "tests" not in path.parts:
                text = read(path)
                for name, rx in self.PATTERNS.items():
                    self.assertIsNone(rx.search(text), f"{name} in {path.relative_to(SKILL_DIR)}")


class DeckTemplate(unittest.TestCase):
    def test_deck_index_and_slides(self):
        index = json.loads(read(DECK / "deck.json"))
        order = index.get("order") or []
        self.assertTrue(order)
        for slide in order:
            self.assertTrue((DECK / "slides" / f"{slide}.html").exists(), slide)
        ref = read(REFS / "instacart-slides-deck.md")
        for slide in re.findall(r"`([a-z0-9-]+)`", ref.split("## Slides per variant", 1)[1].split("## What goes where", 1)[0]):
            if slide in {"method-learnings", "exec-summary-2"} or slide.endswith("-N"):
                continue
            if (DECK / "slides" / f"{slide}.html").exists() or slide.startswith("finding-"):
                continue
            self.fail(f"variant order names a missing slide: {slide}")

    def test_questions_slide_and_two_card_grid(self):
        self.assertIn('id="questions"', read(DECK / "slides" / "questions.html"))
        self.assertIn(".cards.two", read(DECK / "deck.css"))

    def test_test_label_source_keeps_its_dash(self):
        self.assertIn("TEST ARTIFACT", read(LABELS))
        self.assertIn(EM, read(LABELS))


if __name__ == "__main__":
    unittest.main()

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
            if slide == "method-learnings" or slide.endswith("-N"):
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


class DeckPriorityAndFit(unittest.TestCase):
    """Fixes from the 2026-12-10 mock run: no default timeline, a what-worked pill, a summary that fits."""

    def setUp(self):
        self.slides = {p.stem: read(p) for p in (DECK / "slides").glob("*.html")}
        self.css = read(DECK / "deck.css")
        self.ref = read(REFS / "instacart-slides-deck.md")
        self.skill = read(SKILL)

    def test_slides_add_no_priority_timeline(self):
        for name, html in self.slides.items():
            for word in ("quarter", "backlog"):
                self.assertNotIn(word, html.lower(), f"{name}.html says '{word}'")
        self.assertIn('<p class="prio p0">P0</p>', self.slides["finding-1"])
        self.assertIn('<p class="prio p1">P1</p>', self.slides["finding-2"])
        self.assertIn('<p class="key">[Optional: P0 / P1 / P2 timing in the researcher’s own words', self.slides["recommendations"])

    def test_rules_take_timing_from_the_researcher_only(self):
        self.assertNotIn("SHIP THIS QUARTER", self.ref)
        self.assertIn("Priority labels say P0 / P1 / P2 and nothing more by default", self.ref)
        self.assertIn("A timeline nobody set is an added claim", self.ref)
        self.assertIn("unless the researcher defined their priorities that way", self.skill)
        self.assertNotIn("P0 ship this quarter", read(REFS / "output-templates.md"))
        self.assertNotIn("P0 (ship this quarter)", read(REFS / "methodology.md"))

    def test_what_worked_pill_is_sanctioned_and_distinct(self):
        backgrounds = {}
        for cls in ("p0", "p1", "p2", "keep"):
            match = re.search(r"^\." + cls + r" \{ background: (#[0-9A-Fa-f]{6});", self.css, flags=re.M)
            self.assertIsNotNone(match, cls)
            backgrounds[cls] = match.group(1).upper()
        self.assertEqual(len(set(backgrounds.values())), 4, backgrounds)
        self.assertIn("WHAT WORKED · KEEP", self.slides["finding-1"])
        self.assertIn("WHAT WORKED · KEEP", self.slides["finding-2"])
        self.assertIn("class `prio keep`", self.ref)
        self.assertIn("“KEEP” in an executive-summary row", self.ref)
        self.assertIn('label it "What worked · keep"', self.skill)
        self.assertIn("never a red P0", self.skill)

    def test_exec_summary_budget_and_split_slide(self):
        summary, split = self.slides["exec-summary"], self.slides["exec-summary-2"]
        self.assertIn('class="cashew exec"', summary)
        bottom_line = summary.split('<div class="bottom-line">', 1)[1].split('<div class="top-findings">', 1)[0]
        self.assertIn('class="lead"', bottom_line)
        self.assertIn('class="sample-line"', bottom_line)
        self.assertIn('id="exec-summary-2"', split)
        self.assertIn('class="top-findings"', split)
        self.assertIn('class="decision"', split)
        self.assertNotIn('class="lead"', split)
        self.assertIn(".exec-grid > .bottom-line:only-child { grid-column: 1 / -1; }", self.css)
        for phrase in ("title 90 characters, lead (sentences 2–3) 220, three top findings of 80",
                       "Decision ask 150, sample line 150", "The fit check (step 9) is the backstop, not the trigger"):
            self.assertIn(phrase, self.ref)
        self.assertIn("about 90 characters; sentences 2 and 3 together about 220 characters", self.skill)
        self.assertIn("Split the executive summary onto `exec-summary-2`", self.skill)


class RemixTestRunFixes(unittest.TestCase):
    """Fixes from the 2026-12-11 live test on the simulated Meals Remix analysis."""

    def setUp(self):
        self.slides = {p.stem: read(p) for p in (DECK / "slides").glob("*.html")}
        self.css = read(DECK / "deck.css")
        self.ref = read(REFS / "instacart-slides-deck.md")
        self.skill = read(SKILL)

    def test_cover_is_clean_and_raci_moves_to_the_appendix(self):
        cover = self.slides["cover"]
        for cls in ("cover-raci", "conf-pill", "cover-sub"):
            self.assertNotIn(cls, cover)
            self.assertNotIn("." + cls, self.css)
        self.assertIn('<p class="conf">Proprietary &amp; Confidential</p>', cover)
        self.assertIn("RACI on the appendix's People row", cover)
        self.assertIn(".cover-title { font-size: 80px;", self.css)
        people = self.slides["appendix"].split('<td class="label-cell">People</td>', 1)[1].split("</tr>", 1)[0]
        for role in ("Responsible", "Accountable", "Consulted", "Informed"):
            self.assertIn(role, people)
        self.assertNotIn("RACI stays on the cover", self.ref)

    def test_finding_slides_have_a_dissent_line(self):
        for name in ("finding-1", "finding-2"):
            self.assertIn('class="finding-dissent"', self.slides[name])
        self.assertIn(".finding-dissent {", self.css)
        self.assertIn("“Disagreed: …” line", self.ref)

    def test_questions_slide_holds_three_questions_and_a_hypothesis_line(self):
        q = self.slides["questions"]
        self.assertEqual(q.count('<div class="card"><h3>[RQ'), 3)
        self.assertIn('class="small hypotheses"', q)
        self.assertIn(".hypotheses {", self.css)
        self.assertIn("`.hypotheses` line under the cards", self.ref)

    def test_links_cells_and_split_slides(self):
        self.assertIn("section a { color: inherit;", self.css)
        self.assertIn("th, td { padding: 12px 16px;", self.css)
        r2 = self.slides["recommendations-2"]
        self.assertIn('id="recommendations-2"', r2)
        self.assertIn("<tr><td>5</td>", r2)
        for phrase in ("at most four recommendation rows per slide", "**Links are copied, never retyped:**",
                       "**Evidence IDs and question numbers stay off the slides:**"):
            self.assertIn(phrase, self.ref)

    def test_business_case_says_tbd_once(self):
        self.assertNotIn("“estimated impact TBD”]", self.slides["business-case"])
        self.assertIn('say "estimated impact TBD" once, under the table', read(REFS / "output-templates.md"))

    def test_rules_from_the_review_rounds(self):
        self.assertIn("always two digits (never P1, which reads as a priority)", self.skill)
        self.assertIn("Simulated or mock input rated Low only because it is simulated", self.skill)
        self.assertIn("no title or note may promise other timing", self.skill)
        self.assertNotIn("it never keeps its original priority", self.skill)
        self.assertIn("follow the link when the skill is installed as a symlink", self.skill)

    def test_review_page_flow_is_wired_up(self):
        self.assertIn("**Review-page flow**", self.skill)
        self.assertIn("scripts/build_review_page.py", self.skill)
        self.assertIn("Say **review page**", self.skill)
        self.assertTrue((SKILL_DIR / "scripts" / "build_review_page.py").exists())
        page_ref = read(REFS / "review-page.md")
        for phrase in ("Nothing is published to the deck before the researcher approves",
                       "Check fit before showing anything", "Copy my review"):
            self.assertIn(phrase, page_ref)

    def test_review_page_builds_from_the_template_deck(self):
        import importlib.util
        import tempfile
        spec = importlib.util.spec_from_file_location("build_review_page", SKILL_DIR / "scripts" / "build_review_page.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        order = json.loads(read(DECK / "deck.json"))["order"]
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "review.html"
            n = mod.build(DECK.parent, out, title="Test deck", test_label="TEST ARTIFACT line", notes=["A call to check"])
            page = read(out)
        self.assertEqual(n, len(order))
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        for phrase in ("Copy my review", "Approve all", "TEST ARTIFACT line", "A call to check", '"id": "cover"'):
            self.assertIn(phrase, page)
        data = page.split('<script type="application/json" id="deck">', 1)[1].split("</script>", 1)[0]
        self.assertNotIn("</", data)
        hosts = set(re.findall(r"https?://([^/\s\"'<>]+)", page))
        self.assertEqual(hosts, {"fonts.googleapis.com"}, hosts)


if __name__ == "__main__":
    unittest.main()

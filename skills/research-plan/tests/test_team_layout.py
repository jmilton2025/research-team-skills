#!/usr/bin/env python3
"""Tests for scripts/team_layout.py: lint, HTML build, chip requests, and verify. No network."""
from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import team_layout as tl  # noqa: E402

FIXTURE = (SKILL_DIR / "tests" / "fixtures" / "team-plan.md").read_text()


def run(text, url=None, person=None, rich=None):
    tr = {"content": text, "textStyle": {}}
    if url:
        tr["textStyle"]["link"] = {"url": url}
    el = {"startIndex": 1, "endIndex": 1 + len(text), "textRun": tr}
    if person:
        el = {"startIndex": 1, "endIndex": 2, "person": {"personProperties": {"email": person}}}
    if rich:
        el = {"startIndex": 1, "endIndex": 2, "richLink": {"richLinkProperties": {"uri": rich}}}
    return {"paragraph": {"elements": [el]}}


def table(rows):
    return {"table": {"columns": len(rows[0]), "rows": len(rows), "tableRows": [{"tableCells": [{"content": c} for c in r]} for r in rows]}}


class TeamLayoutTest(unittest.TestCase):
    def test_fixture_passes_lint(self):
        failures, flags, _ = tl.lint(FIXTURE)
        self.assertEqual(failures, [])
        self.assertEqual(flags, [])

    def test_lint_flags_missing_why_now_and_bold_insights(self):
        text = FIXTURE.replace("<u>Why now:</u>", "<u>Timing:</u>").replace("- Participants missed", "- **Participants missed**")
        _, flags, _ = tl.lint(text)
        self.assertTrue(any("Why now" in f for f in flags))
        self.assertTrue(any("Existing insights: no bold" in f for f in flags))

    # Plan-writing rules from content-rules.md: flagged as FIX OR ACCEPT, never as layout failures
    def test_lint_flags_new_plan_writing_rules(self):
        def run_lint(old, new):
            text = FIXTURE.replace(old, new)
            self.assertNotEqual(text, FIXTURE, old)
            return tl.lint(text)
        objectives = "- Establish whether customers notice the shortcut. This decides its label."
        many = "<br>".join(f"- Identify synthetic need {k}. This decides item {k}." for k in range(1, 6))   # the cap counts bullets
        failures, flags, _ = run_lint(objectives + "<br>- Identify which design gets customers through the task fastest. This decides the design to ship.", many)
        self.assertEqual(failures, [])
        self.assertTrue(any("Objectives has 5 items; at most four" in f for f in flags), flags)
        for verb in ("Understand", "Explore", "*Explore*", "To understand", "To explore"):
            failures, flags, _ = run_lint(objectives, f"- {verb} whether customers notice the shortcut. This decides its label.")
            self.assertEqual(failures, [])
            self.assertTrue(any("Objective starts with" in f and "output verb" in f for f in flags), flags)
        question = "- How do customers find the shortcut, and what makes them miss it?"
        for word in ("Do", "Does", "Did", "Will", "Would", "Can", "Could", "Should", "Is", "Are"):
            failures, flags, _ = run_lint(question, f"- {word} customers find the shortcut quickly?")
            self.assertEqual(failures, [])
            self.assertTrue(any("closed wording" in f and repr(word) in f for f in flags), (word, flags))
        self.assertEqual(tl.lint(FIXTURE.replace(question, "- Where do customers look for the shortcut?"))[1], [])
        self.assertEqual(tl.lint(FIXTURE.replace(objectives, "- Identify what to understand first. This decides the label."))[1], [])
        _, flags, _ = run_lint(objectives, "1. Establish whether customers notice the shortcut. This decides its label.")
        self.assertTrue(any("Objectives: use bullets" in f for f in flags), flags)
        _, flags, _ = run_lint("- How do customers find", "- **Q1:** How do customers find")
        self.assertTrue(any("Key research questions: no bold" in f for f in flags), flags)
        wont = "<br>- <u>Won't tell us:</u> whether customers use the shortcut in their own shopping; the test shows only whether they can find and use it in a prototype."
        failures, flags, _ = run_lint(wont, "")
        self.assertEqual(failures, [])
        self.assertTrue(any("Won't tell us:" in f and "closing bullet" in f for f in flags), flags)
        moved = FIXTURE.replace(wont, "").replace("- Unmoderated prototype test.", wont.removeprefix("<br>") + "<br>- Unmoderated prototype test.")
        failures, flags, _ = tl.lint(moved)
        self.assertEqual(failures, [])
        self.assertTrue(any("must be the closing bullet" in f for f in flags), flags)
        self.assertEqual(tl.lint(FIXTURE.replace("<u>Won't tell us:</u>", "<u>Won’t tell us:</u>"))[1], [])  # curly apostrophe too
        with tempfile.TemporaryDirectory() as tmp:     # the CLI prints a flag but still exits 0
            plan = Path(tmp) / "plan.md"
            plan.write_text(FIXTURE.replace(wont, "").replace(question, "- Do customers find the shortcut?"))
            p = subprocess.run([sys.executable, str(SKILL_DIR / "scripts" / "team_layout.py"), "lint", str(plan), "--run-type", "mock"],
                               capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(p.stdout.count("FIX OR ACCEPT:"), 2, p.stdout)
        self.assertNotIn("FAIL:", p.stdout)

    def test_lint_flags_raci_grouping_rule(self):
        consulted = "- **Consulted:** Example Engineer (Engineering), Example Designer, Example Writer (Design)"
        self.assertEqual(tl.lint(FIXTURE)[1], [])                         # the fixture follows the rule
        for new, needle in (("- **Consulted:** Example Engineer (Engineering), Example Designer (Design), Example Writer (Design)",
                             "'(Design)' is repeated after Example Designer and Example Writer"),
                            ("- **Consulted:** Example Engineer (Engineering), Example Designer, Example Writer (Design, Checkout Team)",
                             "more than a function name"),
                            ("- **Consulted:** Example Engineer (Engineering), Example Designer, Example Writer (Design for Example Feature)",
                             "more than a function name")):
            with self.subTest(new=new):
                failures, flags, _ = tl.lint(FIXTURE.replace(consulted, new))
                self.assertEqual(failures, [])                            # FIX OR ACCEPT, never a layout failure
                self.assertTrue(any(needle in f for f in flags), flags)
        for function in ("R&D", "Ops & Strategy"):                       # real function names with "&" are fine
            self.assertEqual(tl.lint(FIXTURE.replace(consulted, f"- **Consulted:** Example Engineer ({function})"))[1], [])
        html = tl.to_html(FIXTURE)
        self.assertIn('<span class="chip">Example Designer</span>, <span class="chip">Example Writer</span> (Design)', html)
        self.assertNotIn('<ol>', html)                                    # Objectives are bullets in the Doc too

    def test_lint_requires_clickable_appendix(self):
        failures, _, _ = tl.lint(FIXTURE.replace("- *TBD - test script*", "- test script"))
        self.assertTrue(any("every item must be a link" in f for f in failures))

    def test_lint_requires_four_phases(self):
        failures, _, _ = tl.lint(FIXTURE.replace("| Week 3: Decision readout | Recommend go, revise, or rethink for each design. |\n", ""))
        self.assertTrue(any("4 phases" in f for f in failures))

    def test_html_has_team_template_parts(self):
        out = tl.to_html(FIXTURE)
        for part in ("Key Information", "Project Details", ">Appendix<", "Research Timeline", "Phase 1: Setup &amp; launch",
                     "Week 3", "Green = target dates", '<span class="chip">Example Owner</span>', "<u>Why now:</u>",
                     'class="scope">In scope for now:', '<a class="ext" href="https://example.atlassian.net/browse/EX-1">'):
            self.assertIn(part, out)
        self.assertLess(out.index("Research Timeline"), out.index(">Appendix<"))
        self.assertNotIn("<b>Participants", out)

    def test_span_fills_each_week(self):
        _, cols, phases = tl.weeks(tl.parse(FIXTURE)["milestones"])
        self.assertEqual(cols, [1, 2, 3])
        self.assertEqual(phases[2][1], {2, 3})

    def test_chip_requests_replace_names_and_google_links_only(self):
        name = run("Consulted: Example Owner, Someone Else, [TBD — fill in]\n")
        url = "https://docs.google.com/document/d/x"
        part = {"startIndex": 200, "endIndex": 204, "textRun": {"content": "File", "textStyle": {"link": {"url": url}}}}
        end = {"startIndex": 204, "endIndex": 206, "textRun": {"content": "!\n", "textStyle": {"link": {"url": url}}}}
        file = {"paragraph": {"elements": [part, end]}}
        appendix = table([[[run("Appendix")]], [[run("Additional UXR docs")], [file]]])
        other = table([[[run("Unrelated")], [run("Cited source", url=url)]]])
        reqs, missing = tl.chip_requests({"body": {"content": [name, other, other, appendix]}}, {"Example Owner": "owner@example.com"})
        self.assertEqual(reqs[0]["deleteContentRange"]["range"], {"startIndex": 200, "endIndex": 205})
        kinds = [next(iter(r)) for r in reqs]
        self.assertEqual(kinds.count("insertPerson"), 1)
        self.assertEqual(kinds.count("insertRichLink"), 1)
        self.assertEqual(missing, ["Someone Else"])

    def test_verify_flags_unclickable_appendix_item(self):
        plan = tl.parse(FIXTURE)
        overview = table([[[run("Key Information Project Details Appendix " + " ".join(tl.REQUIRED))], [run("x")]]])
        timeline = table([[[run("Phase")]]] + [[[run("p")]] for _ in plan["milestones"]])
        appendix = table([[[run("Appendix")], [run("")]], [[run("Additional UXR docs")], [run("Plain words")]]])
        doc = {"documentStyle": {"pageSize": {"width": {"magnitude": 792}}},
               "body": {"content": [run("x", person="a@b.c"), overview, timeline, appendix]}}
        problems = tl.verify_content(doc, FIXTURE)
        self.assertTrue(any("not clickable" in p for p in problems))
        # A full passing Doc, and the Codex counterexample, live in test_layout_regressions.py.


if __name__ == "__main__":
    unittest.main()

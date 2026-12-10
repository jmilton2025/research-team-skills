#!/usr/bin/env python3
"""Tests for scripts/team_layout.py: lint, HTML build, chip requests, and verify. No network."""
from __future__ import annotations

import sys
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

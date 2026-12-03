#!/usr/bin/env python3
"""Regression tests for the Codex review of PR #4 (review page findings 1-4). Synthetic data only."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_DIR / "scripts" / "review_page.py"
FIXTURE = (SKILL_DIR / "tests" / "fixtures" / "team-plan.md").read_text()
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import review_page as rp  # noqa: E402
import team_layout as tl  # noqa: E402

CHOICES = [{"id": "method", "question": "Method", "row": "Method & approach", "affects": ["Method & approach"],
            "options": [{"label": "Unmoderated test", "detail": "fast", "recommended": True}, {"label": "Moderated", "detail": "deep"}]}]


def review_text(text, choices, tweak=None, visited=None):
    data, index = rp.screens(text, choices)
    review = {}
    for bid, info in index.items():
        e = {"checks": {}, "picks": {}, "fields": {}, "comment": ""}
        if info["kind"] in ("row", "timeline"):
            e["checks"] = {str(i): True for i in range(len(info["lines"]))}
        if info["kind"] == "raci":
            e["fields"] = dict(info["initial"])
        review[bid] = e
    if tweak:
        tweak(review)
    screens = [i for i, s in enumerate(data["steps"]) if not s.get("finish")]
    body = {"version": 3, "digest": rp.digest(text, choices), "visited": screens if visited is None else visited, "review": review}
    return f"PLAN REVIEW\n{rp.BEGIN}\n{json.dumps(body)}\n{rp.END}\n"


class ReviewRegressionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        (self.tmp / "choices.json").write_text(json.dumps(CHOICES))

    def apply(self, text, review, choices_path=None):
        (self.tmp / "draft.md").write_text(text)
        (self.tmp / "review.txt").write_text(review)
        args = [sys.executable, str(SCRIPT), "apply", self.tmp / "draft.md", self.tmp / "review.txt", self.tmp / "APPROVED.md",
                "--choices", choices_path or self.tmp / "choices.json"]
        return subprocess.run(list(map(str, args)), capture_output=True, text=True)

    # Finding 1 — page data and rendering can't carry executable markup
    def test_page_data_has_no_raw_angle_brackets(self):
        evil = FIXTURE.replace("a one-tap shortcut for the example task.", "a one-tap <img src=x onerror=alert(1)> shortcut.")
        bad = [dict(CHOICES[0], options=[{"label": "<script>alert(1)</script>", "recommended": True}, {"label": "B"}])]
        (self.tmp / "d.md").write_text(evil); (self.tmp / "c.json").write_text(json.dumps(bad))
        r = subprocess.run([sys.executable, str(SCRIPT), "build", str(self.tmp / "d.md"), str(self.tmp / "p.html"), "--choices", str(self.tmp / "c.json")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        page = (self.tmp / "p.html").read_text()
        data = page.split("const DATA=", 1)[1].split(";\n", 1)[0]
        self.assertNotIn("<", data)
        self.assertNotIn("<img", page)
        self.assertNotIn("<script>alert", page)

    def test_template_sets_text_fields_without_innerhtml(self):
        tpl = (SKILL_DIR / "assets" / "section-review.html").read_text()
        uses = re.findall(r"\.innerHTML\s*=", tpl)
        self.assertLessEqual(len(uses), 1, "only the server-sanitized item markup may use innerHTML")

    def test_only_web_links_become_anchors(self):
        self.assertNotIn("href", tl.inline("[click](javascript:alert(1))"))
        self.assertIn('href="https://example.com/a"', tl.inline("[ok](https://example.com/a)"))

    # Finding 2 — nothing unseen becomes approved
    def test_every_substantive_row_is_on_the_page_or_reported(self):
        data, _ = rp.screens(FIXTURE, CHOICES)
        shown = json.dumps(data)
        for label in ("What does success look like?", "Next steps", "Additional UXR docs", "Resources from XFN"):
            self.assertIn(label, shown)
        r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("NOT ON PAGE: Topic", r.stdout)
        self.assertIn("NOT ON PAGE: What decisions will be made with this research?", r.stdout)

    def test_timeline_choice_keeps_milestones_visible(self):
        ch = CHOICES + [{"id": "timeline", "question": "Timeline", "row": "Timeline", "options": [{"label": "3 weeks", "recommended": True}, {"label": "2 weeks"}]}]
        data, _ = rp.screens(FIXTURE, rp.read_choices_list(ch))
        self.assertIn("Setup &amp; launch", json.dumps(data))

    def test_unvisited_screen_is_rejected(self):
        r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, visited=[0]))
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("not reviewed", r.stderr)

    # Finding 3 — selections by position; required rows keep the label, not rejected text
    def test_all_objectives_unchecked_drops_text_and_flags(self):
        def tweak(rv): rv["row:Objectives:0"]["checks"] = {}
        r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, tweak))
        out = (self.tmp / "APPROVED.md").read_text()
        self.assertNotIn("Establish whether customers notice", out)
        self.assertRegex(out, r"\| \*\*Objectives\*\* \| \[TBD — fill in\]")
        self.assertIn("RULE: Objectives", r.stdout)

    def test_all_hypotheses_unchecked_uses_fallback(self):
        def tweak(rv): rv["row:Hypotheses:0"]["checks"] = {}
        self.apply(FIXTURE, review_text(FIXTURE, CHOICES, tweak))
        out = (self.tmp / "APPROVED.md").read_text()
        self.assertIn("| **Hypotheses** | *No hypotheses confirmed at planning time.* |", out)

    def test_identical_bullets_follow_checkbox_position(self):
        text = FIXTURE.replace("- Do customers find the shortcut?<br>", "- Do customers find the shortcut?<br>- Do customers find the shortcut?<br>")
        def tweak(rv): rv["row:Key research questions:0"]["checks"] = {"0": True}
        self.apply(text, review_text(text, CHOICES, tweak))
        row = next(l for l in (self.tmp / "APPROVED.md").read_text().splitlines() if l.startswith("| **Key research questions**"))
        self.assertEqual(row.count("Do customers find the shortcut?"), 1)

    # Finding 4 — an untouched team field keeps confirmed people
    def test_mixed_team_field_is_preserved_when_untouched(self):
        text = FIXTURE.replace("- **Consulted:** Example Engineer (Engineering), Example Designer (Design)",
                               "- **Consulted:** Example Engineer (Engineering), [TBD — fill in]")
        data, _ = rp.screens(text, CHOICES)
        raci = next(b for s in data["steps"] for b in s.get("blocks", []) if b["id"] == "raci")
        self.assertIn("Example Engineer", dict(raci["fields"])["Consulted"])
        self.apply(text, review_text(text, CHOICES))
        self.assertIn("- **Consulted:** Example Engineer (Engineering), [TBD — fill in]", (self.tmp / "APPROVED.md").read_text())


if __name__ == "__main__":
    unittest.main()

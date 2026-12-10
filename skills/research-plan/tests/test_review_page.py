#!/usr/bin/env python3
"""Tests for scripts/review_page.py (step-by-step review page, v3 review format). No browser needed."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_DIR / "scripts" / "review_page.py"
FIXTURE = SKILL_DIR / "tests" / "fixtures" / "team-plan.md"
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import review_page as rp  # noqa: E402

CHOICES = [{"id": "method", "question": "Method", "row": "Method & approach", "affects": ["Method & approach"],
            "options": [{"label": "Unmoderated test", "detail": "fast", "recommended": True}, {"label": "Moderated sessions", "detail": "deep"}]}]


def full_review(text, choices, tweak=None):
    _, index = rp.screens(text, choices)
    review = {}
    for bid, info in index.items():
        entry = {"checks": {}, "picks": {}, "fields": {}, "comment": ""}
        if info["kind"] == "row":
            entry["checks"] = {str(i): True for i in range(len(info["lines"]))}
        if info["kind"] == "timeline":
            entry["checks"] = {str(i): True for i in range(len(info["lines"]))}
        if info["kind"] == "raci":
            entry["fields"] = dict(info["initial"])
        review[bid] = entry
    if tweak:
        tweak(review)
    data, _ = rp.screens(text, choices)
    visited = [i for i, s in enumerate(data["steps"]) if not s.get("finish")]
    return f"PLAN REVIEW\n{rp.BEGIN}\n" + json.dumps({"version": 3, "digest": rp.digest(text, choices), "visited": visited, "review": review}) + f"\n{rp.END}\n"


class ReviewPageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.text = FIXTURE.read_text()
        (self.tmp / "choices.json").write_text(json.dumps(CHOICES))

    def cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True)

    def test_build_is_self_contained_and_starts_with_business_context(self):
        r = self.cli("build", FIXTURE, self.tmp / "r.html", "--choices", self.tmp / "choices.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        page = (self.tmp / "r.html").read_text()
        self.assertNotIn("__DATA__", page)
        self.assertNotIn("<script src", page)
        data = json.loads(page.split("const DATA=", 1)[1].split(";\n", 1)[0])
        first = data["steps"][0]["blocks"][0]
        self.assertEqual(first["h"], "Topic")          # Topic is approved on the page, right before Business context
        self.assertIn("required", first["hint"])
        self.assertEqual([b["h"] for b in data["steps"][0]["blocks"]][1:], ["Business context", "Motivation for research", "Prior insights", "Hypotheses"])
        decision = data["steps"][1]["blocks"][-1]
        self.assertEqual(decision["h"], "What decisions will be made with this research?")
        self.assertIn("decision rule under the Doc title", decision["hint"])
        self.assertNotIn("off_page", data)
        self.assertEqual(len([s for s in data["steps"] if not s.get("finish")]), 6)

    def test_recommended_only_on_choices(self):
        data, _ = rp.screens(self.text, rp.read_choices(str(self.tmp / "choices.json")))
        checks = [b for s in data["steps"] for b in s.get("blocks", []) if b["type"] == "check"]
        self.assertTrue(checks)
        self.assertFalse(any("Recommended" in json.dumps(b) for b in checks))

    def test_apply_keeps_only_checked_and_reports(self):
        choices = rp.read_choices(str(self.tmp / "choices.json"))
        def tweak(rv):
            rv["row:Background:1"]["checks"]["2"] = False          # drop Evidence gap
            rv["choice:method"]["picks"] = {"0": 1}                # non-recommended pick
            rv["row:Objectives:0"]["comment"] = "Shorten objective 2"
            rv["raci"]["fields"] = {"Responsible": "Example Researcher (UX Research)", "Accountable": "Example Owner (Product)",
                                    "Consulted": "Example Engineer (Engineering)", "Informed": "Example Lead (Research)"}
        (self.tmp / "review.txt").write_text(full_review(self.text, choices, tweak))
        r = self.cli("apply", FIXTURE, self.tmp / "review.txt", self.tmp / "APPROVED.md", "--choices", self.tmp / "choices.json")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = (self.tmp / "APPROVED.md").read_text()
        self.assertNotIn("Evidence gap", out)
        self.assertIn("**Informed:** Example Lead (Research)", out)
        self.assertIn("REDRAFT: method = Moderated sessions", r.stdout)
        self.assertIn("COMMENT: Objectives: Shorten objective 2", r.stdout)
        self.assertIn("LEFT OUT: Background", r.stdout)

    def test_required_row_with_nothing_checked_keeps_label_not_text(self):
        choices = rp.read_choices(str(self.tmp / "choices.json"))
        def tweak(rv):
            rv["row:Objectives:0"]["checks"] = {}
        (self.tmp / "review.txt").write_text(full_review(self.text, choices, tweak))
        r = self.cli("apply", FIXTURE, self.tmp / "review.txt", self.tmp / "APPROVED.md", "--choices", self.tmp / "choices.json")
        self.assertIn("RULE: Objectives is required", r.stdout)
        self.assertNotIn("Establish whether customers notice", (self.tmp / "APPROVED.md").read_text())

    def test_rejects_review_from_another_draft(self):
        choices = rp.read_choices(str(self.tmp / "choices.json"))
        (self.tmp / "review.txt").write_text(full_review(self.text + "\n", choices))
        r = self.cli("apply", FIXTURE, self.tmp / "review.txt", self.tmp / "APPROVED.md", "--choices", self.tmp / "choices.json")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("different draft", r.stderr)
        self.assertFalse((self.tmp / "APPROVED.md").exists())

    def test_truncated_paste_is_reported(self):
        (self.tmp / "review.txt").write_text(f"{rp.BEGIN}\n{{}}")
        r = self.cli("apply", FIXTURE, self.tmp / "review.txt", self.tmp / "APPROVED.md", "--choices", self.tmp / "choices.json")
        self.assertIn("Missing review boundary", r.stderr)

    def test_choice_needs_exactly_one_recommended(self):
        bad = [dict(CHOICES[0], options=[{"label": "A"}, {"label": "B"}])]
        (self.tmp / "bad.json").write_text(json.dumps(bad))
        r = self.cli("build", FIXTURE, self.tmp / "r.html", "--choices", self.tmp / "bad.json")
        self.assertIn("exactly one recommended", r.stderr)


if __name__ == "__main__":
    unittest.main()

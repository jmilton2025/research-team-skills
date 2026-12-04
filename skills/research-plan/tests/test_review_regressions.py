#!/usr/bin/env python3
"""Regression tests for the Codex review of PR #4 (review page findings 1-4). Synthetic data only."""
from __future__ import annotations

import hashlib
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
    def test_every_overview_row_except_standard_findings_is_reviewed_or_flagged(self):
        data, index = rp.screens(FIXTURE, CHOICES)
        shown = {item["label"] for item in index.values() if item["kind"] == "row"}
        expected = {row["label"] for row in tl.parse(FIXTURE)["rows"]} - {"TL;DR Summary of findings"}
        self.assertEqual(shown | set(data["off_page"]), expected)
        self.assertEqual(set(data["off_page"]), {"Topic", "What decisions will be made with this research?"})
        self.assertNotIn("To be filled out at the end of the study.", json.dumps(data))
        result = self.apply(FIXTURE, review_text(FIXTURE, CHOICES))
        self.assertEqual(result.returncode, 0, result.stderr)
        for row in data["off_page"]:
            self.assertIn(f"NOT ON PAGE: {row}", result.stdout)
        self.assertIn("*To be filled out at the end of the study.*", (self.tmp / "APPROVED.md").read_text())

    def test_nonstandard_findings_require_positive_selection(self):
        standard = "*To be filled out at the end of the study.*"
        for value in ("**Example conclusion**", standard + "<br>**Example conclusion**",
                      "To be filled out at the end of the study.", standard + "<br>"):
            with self.subTest(value=value):
                draft = FIXTURE.replace(standard, value)
                data, index = rp.screens(draft, CHOICES)
                bid = "row:TL;DR Summary of findings:0"
                self.assertIn(bid, index)
                if "Example conclusion" in value:
                    self.assertIn("Example conclusion", json.dumps(data["steps"]))
                r = self.apply(draft, review_text(draft, CHOICES))
                self.assertEqual(r.returncode, 0, r.stderr)
                rows = tl.parse((self.tmp / "APPROVED.md").read_text())["rows"]
                self.assertEqual(next(x["lines"] for x in rows if x["label"] == "TL;DR Summary of findings"), tl.cell_lines(value))
                r = self.apply(draft, review_text(draft, CHOICES, lambda rv: rv[bid].update(checks={})))
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("| **TL;DR Summary of findings** | [TBD — fill in] |", (self.tmp / "APPROVED.md").read_text())

    def test_duplicate_findings_rejected_before_build_and_apply(self):
        std = next(line for line in FIXTURE.splitlines() if "**TL;DR Summary of findings**" in line)
        changed = "| **TL;DR Summary of findings** | Example conclusion |"
        for pair in ((std, std), (std, changed), (changed, std)):
            draft = FIXTURE.replace(std, "\n".join(pair))
            with self.subTest(pair=pair):
                with self.assertRaisesRegex(rp.ReviewError, "Duplicate overview row"):
                    rp.screens(draft, CHOICES)
                pasted = review_text(FIXTURE, CHOICES).replace(rp.digest(FIXTURE, CHOICES), rp.digest(draft, CHOICES))
                result = self.apply(draft, pasted)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((self.tmp / "APPROVED.md").exists())

    def test_old_review_or_missing_row_answer_cannot_approve(self):
        choices_bytes = json.dumps(CHOICES, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
        old_digest = hashlib.sha256((FIXTURE + "\0" + choices_bytes).encode()).hexdigest()[:16]
        current = review_text(FIXTURE, CHOICES)
        old = current.replace(rp.digest(FIXTURE, CHOICES), old_digest)
        incomplete = review_text(FIXTURE, CHOICES, lambda answers: answers.pop("row:Objectives:0"))
        for pasted in (old, incomplete):
            r = self.apply(FIXTURE, pasted)
            self.assertNotEqual(r.returncode, 0)
            self.assertFalse((self.tmp / "APPROVED.md").exists())

    def test_custom_overview_row_keeps_only_checked_content(self):
        draft = FIXTURE.replace("| **APPENDIX**", "| **Other details** | **Sample note**<br>Second note |\n| **APPENDIX**")
        r = self.apply(draft, review_text(draft, CHOICES, lambda rv: rv["row:Other details:0"].update(checks={"1": True})))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| **Other details** | Second note |", (self.tmp / "APPROVED.md").read_text())

    def test_empty_appendix_rows_keep_standard_required_placeholder_through_verify(self):
        def drop(rv):
            for label in tl.APPENDIX_ROWS:
                rv[f"row:{label}:0"]["checks"] = {}
        r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, drop))
        self.assertEqual(r.returncode, 0, r.stderr)
        approved = (self.tmp / "APPROVED.md").read_text()
        for label in tl.APPENDIX_ROWS:
            self.assertIn(f"| **{label}** | [TBD — fill in] |", approved)
        self.assertEqual(tl.lint(approved)[0], [])
        from test_layout_regressions import PEOPLE, good_doc, para, text
        doc = good_doc()
        for row in doc["body"]["content"][-1]["table"]["tableRows"][1:]:
            row["tableCells"][1]["content"] = [para(text("[TBD — fill in]\n"))]
        self.assertEqual(tl.verify(doc, approved, PEOPLE), [])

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

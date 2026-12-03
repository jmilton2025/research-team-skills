#!/usr/bin/env python3
"""Regression tests for scripts/review_page.py (the one-page plan review)."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
SCRIPT = SKILL_DIR / "scripts" / "review_page.py"
LAYOUT = SKILL_DIR / "scripts" / "option4_layout.py"
FIXTURE = SKILL_DIR / "tests" / "fixtures" / "leadership-plan.md"
BEGIN, END = "-----BEGIN REVIEW-----", "-----END REVIEW-----"


def run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, check=False)


def review_text(payload: dict) -> str:
    return f"PLAN REVIEW — test\n{BEGIN}\n{json.dumps(payload)}\n{END}\n"


class ReviewPageTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.digest = hashlib.sha256(FIXTURE.read_text(encoding="utf-8").encode()).hexdigest()[:16]
        self.complete = {"version": 2, "approvedSections": ["s1", "s2", "s3"],
                         "digest": self.digest, "choices": {}, "rows": {}, "unreviewed": []}

    def test_build_is_self_contained(self) -> None:
        out = self.tmp / "review.html"
        choices = self.tmp / "choices.json"
        choices.write_text(json.dumps([{"id": "method", "question": "Method direction", "options": [
            {"label": "A", "detail": "lean", "recommended": True}, {"label": "B"}]}]), encoding="utf-8")
        result = run(str(SCRIPT), "build", str(FIXTURE), str(out), "--choices", str(choices))
        self.assertEqual(result.returncode, 0, result.stderr)
        page = out.read_text(encoding="utf-8")
        for needle in ("Copy my review", "Section 1 — Context & Foundation", "Section 2 — Research Design",
                       "Section 3 — Outputs", "Leadership timeline", "Method direction"):
            self.assertIn(needle, page)
        for forbidden in ("<script src=", "<link ", "https://fonts", "fetch("):
            self.assertNotIn(forbidden, page)

    def test_more_than_four_options_rejected(self) -> None:
        choices = self.tmp / "choices.json"
        choices.write_text(json.dumps([{"id": "x", "question": "q", "options": [{"label": str(i)} for i in range(5)]}]))
        result = run(str(SCRIPT), "build", str(FIXTURE), str(self.tmp / "r.html"), "--choices", str(choices))
        self.assertNotEqual(result.returncode, 0)

    def test_apply_round_trip_passes_layout_checks(self) -> None:
        review = self.tmp / "review.txt"
        review.write_text(review_text({
            **self.complete,
            "rows": {
                "row:Objectives": {"status": "edit", "text": "- **Objective one.** Edited.\n- **Objective two.** Kept."},
                "row:Measures & analysis": {"status": "remove"},
                "row:Hypotheses": {"comment": "check H2"},
                "timeline": {"status": "edit", "text": "Week 1: Setup & rubric | Confirm the rubric.\n"
                             "Weeks 2–3: Calibration | Score the set.\nWeek 4: Blind validation | Validate.\n"
                             "Week 4: Decision readout | Decide."},
            },
            "unreviewed": [],
        }), encoding="utf-8")
        approved = self.tmp / "APPROVED.md"
        result = run(str(SCRIPT), "apply", str(FIXTURE), str(review), str(approved))
        self.assertEqual(result.returncode, 0, result.stderr)
        for line in ("EDITED: Objectives", "REMOVED: Measures & analysis", "EDITED: Leadership milestones",
                     "COMMENT: Hypotheses: check H2"):
            self.assertIn(line, result.stdout)
        text = approved.read_text(encoding="utf-8")
        self.assertIn("| **Objectives** | - **Objective one.** Edited.<br>- **Objective two.** Kept. |", text)
        self.assertNotIn("Measures & analysis", text)
        self.assertIn("TEST ARTIFACT", text)
        manifest = run(str(LAYOUT), "manifest", str(approved), str(self.tmp / "manifest.json"))
        self.assertEqual(manifest.returncode, 0, manifest.stderr + manifest.stdout)

    def test_rejects_review_from_another_draft(self) -> None:
        review = self.tmp / "review.txt"
        review.write_text(review_text({"digest": "0" * 16, "rows": {}}), encoding="utf-8")
        result = run(str(SCRIPT), "apply", str(FIXTURE), str(review), str(self.tmp / "A.md"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("different draft", result.stderr)

    def test_required_row_cannot_be_removed(self) -> None:
        review = self.tmp / "review.txt"
        review.write_text(review_text({**self.complete, "rows": {"row:Background": {"status": "remove"}}}))
        result = run(str(SCRIPT), "apply", str(FIXTURE), str(review), str(self.tmp / "A.md"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("required row", result.stderr)

    def test_incomplete_or_old_review_never_writes_approved_file(self) -> None:
        for delta in ({"approvedSections": ["s1"]}, {"unreviewed": ["Objectives"]}, {"version": 1},
                      {"rows": {"row:Objectives": {"status": "edit", "text": "- "}}}):
            with self.subTest(delta=delta):
                review = self.tmp / "review.txt"
                out = self.tmp / "not-approved.md"
                review.write_text(review_text({**self.complete, **delta}))
                result = run(str(SCRIPT), "apply", str(FIXTURE), str(review), str(out))
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse(out.exists())

    def test_choices_bound_to_draft_and_validated_before_apply(self) -> None:
        import re
        choices = self.tmp / 'choices.json'
        opts = [{'id':'method', 'question':'Which method?', 'affects':['Method & approach'],
                 'options':[{'label':'Interviews'},{'label':'Diary'}]}]
        choices.write_text(json.dumps(opts))
        out = self.tmp / 'review.html'
        self.assertEqual(run(str(SCRIPT), 'build', str(FIXTURE), str(out), '--choices', str(choices)).returncode, 0)
        page_data = json.loads(re.search(r'<script\b[^>]*id="data"[^>]*>(.*?)</script>', out.read_text(), re.S).group(1))
        review = self.tmp / 'review.txt'; approved = self.tmp / 'approved.md'
        def apply(option):
            review.write_text(review_text({**self.complete, 'digest':page_data['digest'], 'choices':{'method':option}}))
            return run(str(SCRIPT), 'apply', str(FIXTURE), str(review), str(approved), '--choices', str(choices))
        self.assertIn('CHOICE: method = Diary', apply('Diary').stdout)
        self.assertNotEqual(apply('Unknown').returncode, 0)
        opts[0]['question'] = 'Revised question'; choices.write_text(json.dumps(opts))
        self.assertIn('different draft', apply('Diary').stderr)

    def test_truncated_paste_is_reported(self) -> None:
        review = self.tmp / "review.txt"
        review.write_text(f"{BEGIN}\n{{\"digest\": \"{self.digest}\", \"rows\": {{\n", encoding="utf-8")
        result = run(str(SCRIPT), "apply", str(FIXTURE), str(review), str(self.tmp / "A.md"))
        self.assertNotEqual(result.returncode, 0)


if __name__ == "__main__":
    unittest.main(verbosity=1)

#!/usr/bin/env python3
"""Regression tests for the Codex review of PR #4 (review page findings 1-4). Synthetic data only."""
from __future__ import annotations

import hashlib
import json
import os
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

    # Finding 2 — nothing unseen becomes approved; since 2026-12-10 Topic and the decision row are on the page too
    def test_every_overview_row_except_standard_findings_is_reviewed_on_the_page(self):
        data, index = rp.screens(FIXTURE, CHOICES)
        shown = {item["label"] for item in index.values() if item["kind"] == "row"}
        expected = {row["label"] for row in tl.parse(FIXTURE)["rows"]} - {"TL;DR Summary of findings"}
        self.assertEqual(shown, expected)
        self.assertIn("Topic", shown); self.assertIn(rp.DECISION_ROW, shown)
        self.assertNotIn("off_page", data)
        self.assertNotIn("To be filled out at the end of the study.", json.dumps(data))
        result = self.apply(FIXTURE, review_text(FIXTURE, CHOICES))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("NOT ON PAGE", result.stdout)
        self.assertIn("DECISION RULE (under the Doc title): Decision rule: Proposed definitions, to confirm with the decision owner",
                      result.stdout)
        self.assertIn("*To be filled out at the end of the study.*", (self.tmp / "APPROVED.md").read_text())

    def test_topic_and_decision_left_out_on_the_page_keep_their_protection(self):
        def tweak(rv):
            rv["row:Topic:0"]["checks"] = {}
            rv[f"row:{rp.DECISION_ROW}:0"]["checks"] = {}
        result = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, tweak))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.overview_row("Topic"), f"| **Topic** | {rp.PLACEHOLDER} |")
        self.assertIn("RULE: Topic is required but nothing was kept", result.stdout)
        self.assertIn(f"RULE: {rp.DECISION_ROW} is required but nothing was kept", result.stdout)
        self.assertNotIn("Proposed definitions", (self.tmp / "APPROVED.md").read_text())
        self.assertIn("stays as a rule line; list it in the final message", result.stdout)
        self.assertNotIn("corrections step", result.stdout)
        self.assertIn("RULE: the decision row has no approved item, so the Doc has no decision rule under its title", result.stdout)
        def keep_first(rv):                          # the definitions bullet left out: the title falls back, and says so
            rv[f"row:{rp.DECISION_ROW}:0"]["checks"] = {"0": True}
        result = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, keep_first))
        self.assertIn("DECISION RULE (under the Doc title): Proposed decision rule: Decide go, revise, or rethink for each design.", result.stdout)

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
        self.assertEqual(tl.verify_content(doc, approved, PEOPLE), [])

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
        q = "- How do customers find the shortcut, and what makes them miss it?<br>"
        text = FIXTURE.replace(q, q + q)
        self.assertNotEqual(text, FIXTURE)
        def tweak(rv): rv["row:Key research questions:0"]["checks"] = {"0": True}
        self.apply(text, review_text(text, CHOICES, tweak))
        row = next(l for l in (self.tmp / "APPROVED.md").read_text().splitlines() if l.startswith("| **Key research questions**"))
        self.assertEqual(row.count("How do customers find the shortcut"), 1)

    # Finding 4 — an untouched team field keeps confirmed people
    def test_mixed_team_field_is_preserved_when_untouched(self):
        text = FIXTURE.replace("- **Consulted:** Example Engineer (Engineering), Example Designer, Example Writer (Design)",
                               "- **Consulted:** Example Engineer (Engineering), [TBD — fill in]")
        data, _ = rp.screens(text, CHOICES)
        raci = next(b for s in data["steps"] for b in s.get("blocks", []) if b["id"] == "raci")
        self.assertIn("Example Engineer", dict(raci["fields"])["Consulted"])
        self.apply(text, review_text(text, CHOICES))
        self.assertIn("- **Consulted:** Example Engineer (Engineering), [TBD — fill in]", (self.tmp / "APPROVED.md").read_text())


    # 2026-12-10 flow change: bullets everywhere, no bold in questions, Select all / Clear all
    def test_numbered_items_become_bullets_and_question_bold_is_dropped(self):
        text = FIXTURE.replace("| **Objectives** | - Establish", "| **Objectives** | 1. Establish").replace(
            "<br>- Identify which design", "<br>2. Identify which design").replace(
            "- How do customers find the shortcut", "- **Q1:** How do customers find the shortcut")
        self.assertNotEqual(text, FIXTURE)
        data, _ = rp.screens(text, CHOICES)
        blocks = {b["id"]: b for s in data["steps"] for b in s.get("blocks", [])}
        krq = blocks["row:Key research questions:0"]
        self.assertEqual(krq["h"], "Key research questions")              # only the heading is bold (an h2 on the page)
        self.assertNotIn("<b>", json.dumps(krq["items"]))
        self.assertEqual(krq["items"][0][1], "Q1: How do customers find the shortcut, and what makes them miss it?")
        self.assertNotIn("<b>", json.dumps(blocks["row:Objectives:0"]["items"]))
        self.assertEqual(blocks["row:Objectives:0"]["items"][0][1], "Establish whether customers notice the shortcut. This decides its label.")
        r = self.apply(text, review_text(text, CHOICES))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.overview_row("Objectives"), "| **Objectives** | - Establish whether customers notice the shortcut. "
                         "This decides its label.<br>- Identify which design gets customers through the task fastest. This decides the design to ship. |")
        self.assertTrue(self.overview_row("Key research questions").startswith("| **Key research questions** | - Q1: How do customers"))
        self.assertNotIn("use bullets", r.stdout); self.assertNotIn("no bold", r.stdout)

    def test_every_checkable_group_has_select_all_and_clear_all(self):
        tpl = (SKILL_DIR / "assets" / "section-review.html").read_text()
        self.assertIn('["Select all",true],["Clear all",false]', tpl)
        self.assertIn('if(b.type==="check")sec.append(bulk(b,s,boxes));', tpl)
        self.assertIn("s.checks[k]=v});save()", tpl)                      # bulk picks are saved like single picks
        self.assertNotIn("${k+1}. ${n}", tpl)                               # no numbered section labels either
        self.assertNotIn("off_page", tpl)

    # 2026-12-09 teammate run, fix 1: inline wording edits on the review page
    def overview_row(self, label):
        return next(l for l in (self.tmp / "APPROVED.md").read_text().splitlines() if l.startswith(f"| **{label}** |"))

    def test_page_offers_source_wording_for_every_checkable_item(self):
        data, _ = rp.screens(FIXTURE, CHOICES)
        blocks = {b["id"]: b for s in data["steps"] for b in s.get("blocks", [])}
        self.assertEqual([it[1] for it in blocks["row:Objectives:0"]["items"]],
                         ["Establish whether customers notice the shortcut. This decides its label.",
                          "Identify which design gets customers through the task fastest. This decides the design to ship."])
        self.assertEqual(blocks["timeline"]["items"][0][1], "Finalize the prototypes and launch the test.")
        for b in blocks.values():
            if b["type"] == "check":
                size = 3 if b["id"] == "timeline" else 2   # a Timeline phase also carries its editable label
                self.assertTrue(all(len(it) == size and isinstance(it[1], str) for it in b["items"]), b["id"])
        self.assertEqual(blocks["timeline"]["items"][1][2], "Week 2: Review results")
        tpl = (SKILL_DIR / "assets" / "section-review.html").read_text()
        self.assertIn("Edit wording", tpl)
        self.assertIn("edits:{}", tpl)

    def test_edited_wording_replaces_the_kept_item_and_is_reported(self):
        def tweak(rv):
            rv["row:Objectives:0"]["edits"] = {"1": "2. Identify the fastest design.\nThis decides <br> the design | to ship."}
        r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, tweak))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.overview_row("Objectives"),
                         "| **Objectives** | - Establish whether customers notice the shortcut. This decides its label.<br>"
                         "- Identify the fastest design. This decides the design \\| to ship. |")
        self.assertIn("REWORDED: Objectives: Identify the fastest design. This decides the design | to ship. "
                      "(was: Identify which design gets customers through the task fastest.", r.stdout)
        objectives = next(x for x in tl.parse((self.tmp / "APPROVED.md").read_text())["rows"] if x["label"] == "Objectives")
        self.assertEqual(objectives["lines"][1], "- Identify the fastest design. This decides the design | to ship.")

    def test_edit_on_an_unchecked_item_does_not_bring_it_back(self):
        def tweak(rv):
            rv["row:Objectives:0"]["checks"] = {"0": True}
            rv["row:Objectives:0"]["edits"] = {"1": "Synthetic rewording that must stay out."}
        r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, tweak))
        self.assertEqual(r.returncode, 0, r.stderr)
        approved = (self.tmp / "APPROVED.md").read_text()
        self.assertNotIn("Synthetic rewording", approved)
        self.assertNotIn("Identify which design gets customers", approved)
        self.assertNotIn("REWORDED", r.stdout)
        self.assertIn("LEFT OUT: Objectives: - Identify which design gets customers", r.stdout)
        self.assertIn("edited but not checked", r.stdout)

    def test_unchanged_or_blank_edit_keeps_the_original_exactly(self):
        plain_run = self.apply(FIXTURE, review_text(FIXTURE, CHOICES))
        baseline = (self.tmp / "APPROVED.md").read_text()
        def tweak(rv):
            rv["row:Objectives:0"]["edits"] = {"0": "  Establish whether customers notice the shortcut.\nThis decides its label. ", "1": "   "}
            rv["row:Background:1"]["edits"] = {"1": "<u>The problem:</u> the task takes several manual steps today. Source: [Example PRD](https://docs.google.com/document/d/example-prd)."}
        r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, tweak))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.tmp / "APPROVED.md").read_text(), baseline)
        self.assertNotIn("REWORDED", r.stdout)
        self.assertEqual(r.stdout, plain_run.stdout)

    def test_timeline_edit_rewrites_only_a_kept_milestone_text(self):
        def tweak(rv):
            rv["timeline"]["checks"] = {"0": True, "1": True, "3": True}
            rv["timeline"]["edits"] = {"1": "Watch every session and log task success.", "2": "Synthetic phase text that must stay out."}
        r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, tweak))
        self.assertEqual(r.returncode, 0, r.stderr)
        approved = (self.tmp / "APPROVED.md").read_text()
        self.assertIn("| Week 2: Review results | Watch every session and log task success. |", approved)
        self.assertIn("| Weeks 2–3: Synthesis | Rank issues by severity and draft the fix list. |", approved)
        self.assertNotIn("Synthetic phase text", approved)
        self.assertIn("REWORDED: Timeline: Week 2: Review results: Watch every session and log task success.", r.stdout)
        self.assertIn("RULE: Timeline needs all 4 phases", r.stdout)

    # Reviewers can reword a Timeline "Week N" label; apply still enforces the timing format
    def test_timeline_label_edit_rewrites_only_a_kept_phase(self):
        def tweak(rv):
            rv["timeline"]["checks"] = {str(i): True for i in range(4)}
            rv["timeline"]["labels"] = {"1": "Week 2: Watch sessions", "3": "Week 3: Decision readout"}  # 3 is unchanged
            rv["timeline"]["edits"] = {"1": "Watch every session and log task success."}
        r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, tweak))
        self.assertEqual(r.returncode, 0, r.stderr)
        approved = (self.tmp / "APPROVED.md").read_text()
        self.assertIn("| Week 2: Watch sessions | Watch every session and log task success. |", approved)
        self.assertIn("| Week 3: Decision readout | Recommend go, revise, or rethink for each design. |", approved)
        self.assertNotIn("Week 2: Review results", approved)
        self.assertIn("REWORDED: Timeline label: Week 2: Watch sessions (was: Week 2: Review results)", r.stdout)
        self.assertEqual(r.stdout.count("REWORDED: Timeline label"), 1)
        self.assertEqual(tl.lint(approved)[0], [])

    def test_bad_or_unchecked_timeline_label_edits(self):
        for bad in ("Wk 2 review", "Review results", "Weeks 3–2: Synthesis", "Week two: Review"):
            with self.subTest(bad=bad):
                tweak = lambda rv: rv["timeline"].update(checks={str(i): True for i in range(4)}, labels={"1": bad})
                r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, tweak))
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("must start with its timing", r.stderr)
                self.assertIn("Week 2: Review results", r.stderr)
                self.assertFalse((self.tmp / "APPROVED.md").exists())
        tweak = lambda rv: rv["timeline"].update(checks={"0": True, "2": True, "3": True}, labels={"1": "Not a label"})
        r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, tweak))
        self.assertEqual(r.returncode, 0, r.stderr)   # an edit on an unchecked phase is ignored, as for wording
        self.assertIn("| Week 2: Review results |", (self.tmp / "APPROVED.md").read_text())
        for bad in (["x"], {"9": "Week 9: Extra"}, {"1": 3}):
            with self.subTest(bad=bad):
                r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, lambda rv: rv["timeline"].update(labels=bad)))
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("label edit", r.stderr)

    # The approved Markdown keeps the draft's "do not cite" footer as its last line
    def test_apply_keeps_the_demo_footer_last(self):
        r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES))
        self.assertEqual(r.returncode, 0, r.stderr)
        approved = (self.tmp / "APPROVED.md").read_text()
        self.assertEqual(approved.rstrip().splitlines()[-1], "> " + tl.RUN_FOOTERS["mock"])
        self.assertEqual(tl.check_banner(approved, "mock"), [])

    # Picks and edits survive a full reload, keyed by this draft, and can be cleared
    def test_page_saves_picks_per_draft_and_can_clear_them(self):
        tpl = (SKILL_DIR / "assets" / "section-review.html").read_text()
        for needle in ('SAVE_KEY=SAVE_PREFIX+DATA.digest', "localStorage", "restore();", 'id="reset"', "Clear saved picks",
                       "clearSaved()", 'document.addEventListener("input",save)', "labels:{}", "out.textContent=text;clearSaved();"):
            self.assertIn(needle, tpl)
        self.assertLess(tpl.index("restore();"), tpl.index("render();\n</script>"))
        # Expiry applies to every saved review, this draft's own included (no exception for SAVE_KEY).
        restore = tpl[tpl.index("function restore()"):tpl.index("function clearSaved()")]
        self.assertNotIn("name===SAVE_KEY", restore)
        self.assertIn("SAVE_DAYS*864e5", restore)
        # A different draft gets a different key, so stale state from another draft is never restored.
        self.assertNotEqual(rp.digest(FIXTURE, CHOICES), rp.digest(FIXTURE.replace("Example Feature", "Other Feature"), CHOICES))

    def test_malformed_edits_are_rejected(self):
        for bad in ({"9": "x"}, {"0": 5}, ["x"], {"a": "x"}):
            with self.subTest(bad=bad):
                r = self.apply(FIXTURE, review_text(FIXTURE, CHOICES, lambda rv: rv["row:Objectives:0"].update(edits=bad)))
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("edit", r.stderr.lower())
                self.assertFalse((self.tmp / "APPROVED.md").exists())

    # 2026-12-09 teammate run, fix 3: working files come out owner-only (0600), even over an existing file
    def test_working_files_are_owner_only(self):
        old = os.umask(0o022)
        try:
            (self.tmp / "draft.md").write_text(FIXTURE)
            for name in ("review.html", "APPROVED.md", "plan.html"):
                (self.tmp / name).write_text("stale")
                os.chmod(self.tmp / name, 0o644)
            fresh = self.tmp / "fresh.html"
            runs = [
                [SCRIPT, "build", self.tmp / "draft.md", self.tmp / "review.html"],
                [SCRIPT, "build", self.tmp / "draft.md", fresh],
                [SKILL_DIR / "scripts" / "team_layout.py", "html", self.tmp / "draft.md", self.tmp / "plan.html", "--run-type", "mock"],
            ]
            for args in runs:
                r = subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
            (self.tmp / "review.txt").write_text(review_text(FIXTURE, []))
            r = subprocess.run([sys.executable, str(SCRIPT), "apply", str(self.tmp / "draft.md"), str(self.tmp / "review.txt"),
                                str(self.tmp / "APPROVED.md")], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            for path in (self.tmp / "review.html", fresh, self.tmp / "APPROVED.md", self.tmp / "plan.html"):
                self.assertEqual(os.stat(path).st_mode & 0o777, 0o600, path.name)
                self.assertNotEqual(path.read_text(), "stale")
        finally:
            os.umask(old)


if __name__ == "__main__":
    unittest.main()

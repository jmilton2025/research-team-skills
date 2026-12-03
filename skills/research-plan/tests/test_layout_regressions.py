#!/usr/bin/env python3
"""Regression tests for the Codex review of PR #4 (Doc builder findings 5-6). Synthetic data, mocked gws."""
from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import team_layout as tl  # noqa: E402

FIXTURE = (SKILL_DIR / "tests" / "fixtures" / "team-plan.md").read_text()
GREEN = {"color": {"rgbColor": {"red": 0.851, "green": 0.918, "blue": 0.827}}}


def para(*els):
    return {"paragraph": {"elements": list(els)}}


def text(t, url=None):
    style = {"link": {"url": url}} if url else {}
    return {"textRun": {"content": t, "textStyle": style}}


def person(name, email):
    return {"person": {"personProperties": {"name": name, "email": email}}}


def rich(uri):
    return {"richLink": {"richLinkProperties": {"uri": uri}}}


def cell(*paras, green=False):
    c = {"content": list(paras)}
    if green:
        c["tableCellStyle"] = {"backgroundColor": GREEN}
    return c


def table(rows):
    return {"table": {"columns": max(len(r) for r in rows), "rows": len(rows), "tableRows": [{"tableCells": r} for r in rows]}}


PEOPLE = {"Example Researcher": "researcher@example.com", "Example Owner": "owner@example.com",
          "Example Engineer": "engineer@example.com", "Example Designer": "designer@example.com"}


def good_doc():
    plan = tl.parse(FIXTURE)
    raci = [para(text("Responsible: "), person("Example Researcher", "researcher@example.com"), text(" (UX Research)")),
            para(text("Accountable: "), person("Example Owner", "owner@example.com")),
            para(text("Consulted: "), person("Example Engineer", "engineer@example.com"), text(", "), person("Example Designer", "designer@example.com")),
            para(text("Informed: [TBD — fill in]"))]
    rows, band = [], ""
    for r in plan["rows"]:
        if r["band"] == "APPENDIX":
            continue
        if r["band"] and r["band"] != band:
            band = r["band"]; rows.append([cell(para(text(tl.BANDS[band])))])
        rows.append([cell(para(text(r["label"]))), cell(para(text("…")))])
    unit, cols, phases = tl.weeks(plan["milestones"])
    trows = [[cell(para(text("Phase")))] + [cell(para(text(f"{unit} {c}"))) for c in cols]]
    for name, span, _ in phases:
        trows.append([cell(para(text(name)))] + [cell(para(text("x" if c in span else "")), green=c in span) for c in cols])
    arows = [[cell(para(text("Appendix")))],
             [cell(para(text("Additional UXR docs"))), cell(para(rich("https://docs.google.com/document/d/example-study/edit")), para(text("TBD - test script")))],
             [cell(para(text("Resources from XFN"))), cell(para(rich("https://docs.google.com/document/d/example-prd")), para(text("Example ticket", url="https://example.atlassian.net/browse/EX-1")))]]
    return {"documentStyle": {"pageSize": {"width": {"magnitude": 792}}},
            "body": {"content": raci + [table(rows), table(trows), table(arows)]}}


class LayoutRegressionTest(unittest.TestCase):
    def test_correct_doc_passes(self):
        self.assertEqual(tl.verify(good_doc(), FIXTURE, PEOPLE), [])

    # Finding 5 — verify compares against the approved plan, not just keywords anywhere
    def test_codex_counterexample_fails(self):
        plan = tl.parse(FIXTURE)
        everything = " ".join(list(tl.BANDS.values()) + tl.REQUIRED)
        bad = {"documentStyle": {"pageSize": {"width": {"magnitude": 792}}}, "body": {"content": [
            para(person("Someone Else", "else@example.com")),
            table([[cell(para(text(everything))), cell(para(text("x")))]]),
            table([[cell(para(text("Phase")))]] + [[cell(para(text("dummy")))] for _ in plan["milestones"]]),
            table([[cell(para(text("Appendix")))], [cell(para(text("Additional UXR docs"))), cell(para(rich("https://docs.google.com/document/d/unrelated")))]])]}}
        problems = tl.verify(bad, FIXTURE, PEOPLE)
        joined = " | ".join(problems)
        for expected in ("Overview rows", "Timeline row 1", "RACI", "Appendix"):
            self.assertIn(expected, joined)

    def test_wrong_period_and_misplaced_chip_fail(self):
        doc = good_doc()
        timeline = doc["body"]["content"][5]["table"]["tableRows"]
        timeline[1]["tableCells"][1].pop("tableCellStyle")          # Phase 1 loses its Week 1 bar
        doc["body"]["content"][4]["table"]["tableRows"][1]["tableCells"][1]["content"].append(para(person("Example Owner", "owner@example.com")))
        problems = " | ".join(tl.verify(doc, FIXTURE, PEOPLE))
        self.assertIn("Timeline row 1", problems)
        self.assertIn("outside the RACI", problems)

    # Finding 6 — publish uploads the file it was given
    def test_publish_uploads_from_the_files_own_folder(self):
        tmp = Path(tempfile.mkdtemp())
        study, other = tmp / "study", tmp / "other"
        study.mkdir(); other.mkdir()
        (study / "plan.html").write_text("<p>study A</p>"); (other / "plan.html").write_text("<p>study B</p>")
        log = tmp / "gws.log"
        fake = tmp / "gws"
        fake.write_text(f"""#!/bin/sh
echo "$PWD|$*" >> {log}
case "$*" in
  *"files create"*) echo '{{"id":"DOC1","webViewLink":"https://docs.google.com/document/d/DOC1"}}' ;;
  *"documents get"*) echo '{{"revisionId":"r1","body":{{"content":[]}}}}' ;;
  *) echo '{{}}' ;;
esac
""")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        cwd = os.getcwd(); os.chdir(other)
        try:
            tl.publish(str(study / "plan.html"), "Plan", "FOLDER", None, str(fake))
        finally:
            os.chdir(cwd)
        first = log.read_text().splitlines()[0]
        self.assertTrue(first.startswith(str(study.resolve()) + "|") or first.startswith(str(study) + "|"), first)

    def test_publish_refuses_missing_file_before_creating(self):
        tmp = Path(tempfile.mkdtemp())
        log = tmp / "gws.log"; fake = tmp / "gws"
        fake.write_text(f"#!/bin/sh\necho called >> {log}\necho '{{}}'\n"); fake.chmod(0o755)
        with self.assertRaises(tl.LayoutError):
            tl.publish(str(tmp / "nope.html"), "Plan", "FOLDER", None, str(fake))
        self.assertFalse(log.exists())


if __name__ == "__main__":
    unittest.main()

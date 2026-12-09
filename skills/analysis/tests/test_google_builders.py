#!/usr/bin/env python3
"""Offline tests for the gws Sheet builder and Doc renderer (no network calls)."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

TEST_DIR = Path(__file__).resolve().parent
SCRIPT_DIR = TEST_DIR.parent / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import build_coded_sheet as builder  # noqa: E402
import render_findings_doc as renderer  # noqa: E402
import sheet_contract as sc  # noqa: E402

FIXTURE = json.loads((TEST_DIR / "fixtures" / "coded_sheet_mock.json").read_text(encoding="utf-8"))
EM = "—"


class SheetBuilderTests(unittest.TestCase):
    def test_batch_adds_one_tab_per_packet_tab_in_order(self) -> None:
        requests = builder.build_requests(FIXTURE)
        titles = [r["addSheet"]["properties"]["title"] for r in requests if "addSheet" in r]
        self.assertEqual(titles, [t["name"] for t in FIXTURE["tabs"]])
        self.assertEqual(requests[-1]["updateSpreadsheetProperties"]["properties"]["title"], FIXTURE["title"])

    def test_every_cell_is_plain_text(self) -> None:
        for r in builder.build_requests(FIXTURE):
            for row in r.get("updateCells", {}).get("rows", []):
                for cell in row["values"]:
                    self.assertEqual(list(cell["userEnteredValue"]), ["stringValue"])

    def test_resume_replaces_old_tabs_in_one_batch(self) -> None:
        requests = builder.build_requests(FIXTURE, [{"sheetId": 0, "title": "Sheet1"}, {"sheetId": 7, "title": "Sessions"}])
        kinds = [next(iter(r)) for r in requests]
        self.assertEqual(kinds[:2], ["updateSheetProperties", "updateSheetProperties"])
        self.assertLess(kinds.index("addSheet"), kinds.index("deleteSheet"))
        added = [r["addSheet"]["properties"]["sheetId"] for r in requests if "addSheet" in r]
        self.assertTrue(all(sid > 7 for sid in added))

    def test_freeze_and_widths(self) -> None:
        props = {r["addSheet"]["properties"]["title"]: r["addSheet"]["properties"] for r in builder.build_requests(FIXTURE) if "addSheet" in r}
        group = props["Sessions"]["gridProperties"]
        self.assertEqual((group["frozenRowCount"], group["frozenColumnCount"]), (1, 2))

    def test_qa_rows_get_review_and_exclude_colors(self) -> None:
        requests = builder.qa_color_requests(FIXTURE)
        formulas = [r["addConditionalFormatRule"]["rule"]["booleanRule"]["condition"]["values"][0]["userEnteredValue"]
                    for r in requests]
        self.assertIn('=$J2="EXCLUDE"', formulas)
        self.assertIn('=$M2="REVIEW"', formulas)
        self.assertEqual(len(requests), 4)

    def test_roles_are_inferred_from_headers(self) -> None:
        for tab in FIXTURE["tabs"]:
            self.assertEqual(builder.infer_role(tab["header"]), tab["role"])


class FakeDrive:
    """Stands in for gws: one folder, a create counter, and a switchable batch failure."""
    LONG_ID = "1AbCdEfGhIjKlMnOpQrStUvWxYz0123456"

    def __init__(self) -> None:
        self.files: list[str] = []
        self.creates = 0
        self.fail_batch = False
        self.incomplete = False

    def __call__(self, *args, params=None, body=None):
        if args[:3] == ("drive", "files", "list"):
            return {"files": [{"id": f} for f in self.files], "incompleteSearch": self.incomplete}
        if args[:3] == ("drive", "files", "create"):
            self.creates += 1
            new_id = f"{self.LONG_ID}{self.creates}"
            self.files.append(new_id)
            return {"id": new_id}
        if args[:3] == ("sheets", "spreadsheets", "get"):
            return {"sheets": [{"properties": {"sheetId": 0, "title": "Sheet1"}}]}
        if args[:3] == ("sheets", "spreadsheets", "batchUpdate"):
            if self.fail_batch:
                raise builder.GwsError(f"formatting failed for https://docs.google.com/spreadsheets/d/{self.LONG_ID}/edit id {self.LONG_ID}")
            return {}
        raise AssertionError(f"unexpected gws call {args}")


class WriterSafetyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.fake = FakeDrive()
        self._gws, self._verify = builder.gws, builder.verify
        builder.gws = self.fake
        builder.verify = lambda sid, packet: {"ok": True, "title": packet["title"], "spreadsheet_id": sid,
                                              "url": f"https://docs.google.com/spreadsheets/d/{sid}/edit"}

    def tearDown(self) -> None:
        builder.gws, builder.verify = self._gws, self._verify

    def test_failed_batch_then_retry_makes_one_sheet(self) -> None:
        self.fake.fail_batch = True
        with self.assertRaises(builder.GwsError) as caught:
            builder.create(FIXTURE, "folder")
        self.assertNotIn(FakeDrive.LONG_ID, str(caught.exception))
        self.assertNotIn("https://", str(caught.exception))
        self.fake.fail_batch = False
        outcome = builder.create(FIXTURE, "folder")
        self.assertTrue(outcome["ok"] and outcome["resumed"])
        self.assertEqual((self.fake.creates, len(self.fake.files)), (1, 1))

    def test_duplicates_refused_without_printing_ids(self) -> None:
        self.fake.files = ["A" * 30, "B" * 30]
        outcome = builder.create(FIXTURE, "folder")
        self.assertEqual(outcome["stage"], "duplicates")
        printed = json.dumps(builder.public_view(outcome))
        self.assertNotIn("A" * 30, printed)
        self.assertEqual(self.fake.creates, 0)

    def test_incomplete_search_stops_before_creating(self) -> None:
        self.fake.incomplete = True
        with self.assertRaises(builder.GwsError):
            builder.create(FIXTURE, "folder")
        self.assertEqual(self.fake.creates, 0)

    def test_links_go_to_file_and_unverified_to_recovery(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            links = Path(tmp) / "links.json"
            self.assertEqual(builder.save_links(str(links), {"ok": True, "title": "t", "spreadsheet_id": "X", "url": "u"}), "links.json")
            self.assertEqual(builder.save_links(str(links), {"ok": False, "title": "t", "spreadsheet_id": "Y", "url": "u"}), "links.recovery.json")
            self.assertEqual(len(json.loads(links.read_text())), 1)


class DocRendererTests(unittest.TestCase):
    MARKDOWN = "\n".join([
        "TEST RUN \u00b7 SIMULATED DATA",
        "",
        "Research  |  Smart Swaps \u00b7 Pilot signals  |  Q1 2027",
        "",
        "Smart Swaps (2 participants \u00b7 usability)",
        "",
        "Can shoppers find and trust swaps?",
        "",
        "Researcher Name  \u00b7  December 2026",
        "",
        "## Executive Summary",
        "",
        "| Signal | Support |",
        "| --- | --- |",
        "| Swap found unaided | 1 of 2 participants |",
        "",
        "## Signals",
        "",
        "### 1 \u00b7 Swap was found without help",
        "",
        f"**Support** {EM} 1 of 2 participants",
        "",
        f"**Quote** {EM} \"Way easier.\" {EM} Participant S-P01 (E06)",
        "",
        "## Appendix",
        "",
        f"**Links** {EM} [Coded Sheet] \u00b7 [Project folder]",
        "",
        "*TEST RUN on simulated data.*",
    ])
    SHEET = "https://docs.google.com/spreadsheets/d/example/edit"

    def _doc(self, drop: str | None = None, shaded: int | None = None, link: bool = True) -> dict:
        want = renderer.expected_parts(self.MARKDOWN, self.SHEET)
        content = []
        for i in range(want["bands"]):
            style_ = {"namedStyleType": "HEADING_2"}
            if shaded is None or i < shaded:
                style_["shading"] = {"backgroundColor": {"color": {}}}
            content.append({"paragraph": {"paragraphStyle": style_, "elements": []}})
        for fragment in want["fragments"]:
            if fragment != drop:
                content.append({"paragraph": {"paragraphStyle": {}, "elements": [{"textRun": {"content": fragment + "\n"}}]}})
        content += [{"table": {"tableRows": []}} for _ in range(want["tables"])]
        if link:
            content.append({"paragraph": {"elements": [{"textRun": {"content": "Coded Sheet", "textStyle": {"link": {"url": self.SHEET}}}}]}})
        return {"title": "[TEST] Smart Swaps findings", "body": {"content": content}}

    def test_masthead_bands_runins_and_table(self) -> None:
        page = renderer.markdown_to_html(self.MARKDOWN, self.SHEET)
        self.assertEqual(page.count("<h2"), 3)
        self.assertIn("font-size:18pt", page)
        self.assertIn(f">Support</b> {EM}", page)
        self.assertIn(f'href="{self.SHEET}"', page)

    def test_complete_doc_verifies(self) -> None:
        self.assertTrue(renderer.verify(self._doc(), "[TEST] Smart Swaps findings", self.MARKDOWN, self.SHEET)["ok"])

    def test_missing_finding_fails_readback(self) -> None:
        checks = renderer.verify(self._doc(drop="1 \u00b7 Swap was found without help"), "[TEST] Smart Swaps findings", self.MARKDOWN, self.SHEET)
        self.assertFalse(checks["ok"])
        self.assertEqual(checks["fragments_missing"], 1)

    def test_one_shaded_band_or_lost_link_fails(self) -> None:
        self.assertFalse(renderer.verify(self._doc(shaded=1), "[TEST] Smart Swaps findings", self.MARKDOWN, self.SHEET)["ok"])
        self.assertFalse(renderer.verify(self._doc(link=False), "[TEST] Smart Swaps findings", self.MARKDOWN, self.SHEET)["ok"])

    def test_band_requests_shade_every_heading_2(self) -> None:
        document = {"body": {"content": [
            {"startIndex": 1, "endIndex": 20, "paragraph": {"paragraphStyle": {"namedStyleType": "HEADING_2"}, "elements": []}},
            {"startIndex": 20, "endIndex": 40, "paragraph": {"paragraphStyle": {"namedStyleType": "NORMAL_TEXT"}, "elements": []}},
        ]}}
        requests = renderer.band_requests(document)
        shading = [r for r in requests if "updateParagraphStyle" in r and "shading" in r["updateParagraphStyle"]["fields"]]
        self.assertEqual(len(shading), 1)

    def test_html_command_prints_no_link(self) -> None:
        import subprocess, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            md = Path(tmp) / "f.md"
            md.write_text(self.MARKDOWN, encoding="utf-8")
            out = subprocess.run([sys.executable, str(SCRIPT_DIR / "render_findings_doc.py"), "html", str(md), "--out", str(Path(tmp) / "p.html"),
                                  "--sheet-url", self.SHEET], capture_output=True, text=True, check=False)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertNotIn("docs.google.com", out.stdout)


import check_quotes  # noqa: E402


class QuoteCheckTests(unittest.TestCase):
    def _sources(self, tmp: Path) -> Path:
        src = tmp / "sources"
        src.mkdir()
        (src / "session-P01.txt").write_text("[00:19:58] P01: I didn't have to search for anything.\n", encoding="utf-8")
        (src / "session-P02.txt").write_text("[00:16:40] P02: Is this one actually safe if you have a nut allergy?\n", encoding="utf-8")
        return src

    def test_evidence_quotes_resolve_to_their_own_source(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = self._sources(Path(tmp))
            sheet = Path(tmp) / "sheet.json"
            sheet.write_text(json.dumps(FIXTURE), encoding="utf-8")
            self.assertTrue(check_quotes.run(str(sheet), None, [str(src)])["ok"])
            moved = json.loads(json.dumps(FIXTURE))
            ev = next(x for x in moved["tabs"] if x["role"] == "evidence")
            next(r for r in ev["rows"] if r[0] == "E04")[2] = "session-P01.txt"
            sheet.write_text(json.dumps(moved), encoding="utf-8")
            result = check_quotes.run(str(sheet), None, [str(src)])
        self.assertFalse(result["ok"])
        self.assertEqual([m["where"] for m in result["missing"]], ["Evidence E04"])

    def test_draft_in_the_source_folder_cannot_verify_itself(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = self._sources(Path(tmp))
            doc = src / "findings.md"
            doc.write_text('**Quote** \u2014 "Swaps made dinner twice as fast for me." \u2014 Participant S-P01 (E03)\n', encoding="utf-8")
            result = check_quotes.run(None, str(doc), [str(src)])
        self.assertFalse(result["ok"])

    def test_every_doc_quotation_is_checked(self) -> None:
        quotes = check_quotes.doc_quotes('| Swap | "Way easier." (E06) |\nShe said "Swap" first, then "I did not have to search." (E03)')
        self.assertEqual([q[1] for q in quotes], ["Way easier.", "Swap", "I did not have to search."])
        self.assertEqual([q[2] for q in quotes], ["E06", None, "E03"])

    def test_long_unattributed_quote_fails(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = self._sources(Path(tmp))
            doc = Path(tmp) / "findings.md"
            doc.write_text('One said "I didn\'t have to search for anything." without an ID.\n', encoding="utf-8")
            result = check_quotes.run(None, str(doc), [str(src)])
        self.assertEqual(result["missing"][0]["reason"], "a quotation of 4+ words needs its Evidence ID")

    def test_ellipsis_and_curly_quotes(self) -> None:
        text = check_quotes.normalize("I opened the recipe, hit add all, then took out the soy sauce.")
        self.assertTrue(check_quotes.found_in(check_quotes.strip_outer_quotes("\u201cI opened the recipe \u2026 took out the soy sauce\u201d"), text))
        self.assertFalse(check_quotes.found_in("I removed the soy sauce", text))


if __name__ == "__main__":
    unittest.main()

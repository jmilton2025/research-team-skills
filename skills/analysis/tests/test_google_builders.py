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
    def test_body_has_one_sheet_per_tab_in_order(self) -> None:
        body = builder.build_body(FIXTURE)
        titles = [s["properties"]["title"] for s in body["sheets"]]
        self.assertEqual(titles, [t["name"] for t in FIXTURE["tabs"]])
        self.assertEqual(body["properties"]["title"], FIXTURE["title"])

    def test_every_cell_is_plain_text(self) -> None:
        body = builder.build_body(FIXTURE)
        for sheet in body["sheets"]:
            for row in sheet["data"][0]["rowData"]:
                for cell in row["values"]:
                    self.assertEqual(list(cell["userEnteredValue"]), ["stringValue"])

    def test_freeze_and_widths(self) -> None:
        body = builder.build_body(FIXTURE)
        by_title = {s["properties"]["title"]: s for s in body["sheets"]}
        group = by_title["Sessions"]["properties"]["gridProperties"]
        self.assertEqual((group["frozenRowCount"], group["frozenColumnCount"]), (1, 2))
        for sheet, tab in zip(body["sheets"], FIXTURE["tabs"]):
            self.assertEqual(len(sheet["data"][0]["columnMetadata"]), len(tab["header"]))

    def test_qa_rows_get_review_and_exclude_colors(self) -> None:
        requests = builder.qa_color_requests(FIXTURE)
        formulas = [r["addConditionalFormatRule"]["rule"]["booleanRule"]["condition"]["values"][0]["userEnteredValue"]
                    for r in requests]
        self.assertIn('=$J2="EXCLUDE"', formulas)
        self.assertIn('=$K2="REVIEW"', formulas)
        self.assertEqual(len(requests), 4)

    def test_roles_are_inferred_from_headers(self) -> None:
        for tab in FIXTURE["tabs"]:
            self.assertEqual(builder.infer_role(tab["header"]), tab["role"])


class DocRendererTests(unittest.TestCase):
    MARKDOWN = "\n".join([
        "TEST RUN · SIMULATED DATA",
        "",
        "Research  |  Smart Swaps · Pilot signals  |  Q1 2027",
        "",
        "Smart Swaps (3 participants · usability)",
        "",
        "Can shoppers find and trust swaps?",
        "",
        "Researcher Name  ·  December 2026",
        "",
        "## Executive Summary",
        "",
        "| Signal | Support |",
        "| --- | --- |",
        "| Swap found unaided | 2 of 3 participants |",
        "",
        "## Signals",
        "",
        "### 1 · Swap was found without help",
        "",
        f"**Support** {EM} 2 of 3 participants",
        "",
        f"**Quote** {EM} \"Way easier.\" {EM} Participant P01 (E03)",
        "",
        "## Appendix",
        "",
        f"**Links** {EM} [Coded Sheet] · [Project folder]",
        "",
        "*TEST RUN on simulated data.*",
    ])

    def test_masthead_bands_runins_and_table(self) -> None:
        page = renderer.markdown_to_html(self.MARKDOWN, "https://example.com/sheet")
        self.assertEqual(page.count("<h2"), 3)
        self.assertIn("font-size:18pt", page)
        self.assertIn("font-size:8pt", page)
        self.assertIn(f">Support</b> {EM}", page)
        self.assertIn("<table", page)
        self.assertIn('href="https://example.com/sheet"', page)
        self.assertIn(f"color:{renderer.style.QUOTE}", page)

    def test_band_requests_shade_every_heading_2(self) -> None:
        document = {"body": {"content": [
            {"startIndex": 1, "endIndex": 20, "paragraph": {"paragraphStyle": {"namedStyleType": "HEADING_2"}, "elements": []}},
            {"startIndex": 20, "endIndex": 40, "paragraph": {"paragraphStyle": {"namedStyleType": "NORMAL_TEXT"}, "elements": []}},
        ]}}
        requests = renderer.band_requests(document)
        shading = [r for r in requests if "updateParagraphStyle" in r and "shading" in r["updateParagraphStyle"]["fields"]]
        self.assertEqual(len(shading), 1)
        self.assertEqual(requests[0]["updateParagraphStyle"]["paragraphStyle"]["lineSpacing"], 100)


import check_quotes  # noqa: E402


class QuoteCheckTests(unittest.TestCase):
    def test_verbatim_found_and_missing(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "P02.txt"
            src.write_text("[00:16:40] P02: Is this one actually safe if you have a nut allergy?\n", encoding="utf-8")
            sheet = Path(tmp) / "sheet.json"
            sheet.write_text(json.dumps(FIXTURE), encoding="utf-8")
            result = check_quotes.run(str(sheet), None, [str(src)])
        self.assertEqual(result["checked"], 2)
        self.assertEqual([m["where"] for m in result["missing"]], ["Evidence E03"])

    def test_ellipsis_and_curly_quotes(self) -> None:
        sources = {"a": check_quotes.normalize("I opened the recipe, hit add all, then took out the soy sauce.")}
        self.assertTrue(check_quotes.found(check_quotes.strip_outer_quotes("\u201cI opened the recipe \u2026 took out the soy sauce\u201d"), sources))
        self.assertFalse(check_quotes.found("I removed the soy sauce", sources))

    def test_doc_quotes_need_four_words(self) -> None:
        quotes = check_quotes.doc_quotes('**Quote** \u2014 "Way easier." \u2014 Participant P01\nShe said "I did not have to search."')
        self.assertEqual([q[1] for q in quotes], ["I did not have to search."])


if __name__ == "__main__":
    unittest.main()

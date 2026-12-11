#!/usr/bin/env python3
"""Offline tests for the Needs layout: packet rules (analysis_contract) and the Doc writer (render_needs_doc)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import sys
import unittest

TEST_DIR = Path(__file__).resolve().parent
SCRIPT_DIR = TEST_DIR.parent / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))

import analysis_contract  # noqa: E402
import render_needs_doc as needs  # noqa: E402

PILOT = TEST_DIR / "fixtures" / "findings_pilot_mock.json"
SINGLE = TEST_DIR / "fixtures" / "single_session_mock.json"
SHEET_URL = "https://docs.google.com/spreadsheets/d/TESTSHEET/edit"


def pilot_needs_packet() -> dict:
    packet = json.loads(PILOT.read_text(encoding="utf-8"))
    packet["layout"] = "needs"
    packet["needs_report"] = {
        "subject": "Swap",
        "masthead": "Research  |  Smart Swaps · Pilot signals  |  Q4 2026",
        "title": "Smart Swaps usability",
        "question": "Can shoppers find, understand and trust ingredient swaps?",
        "byline": "Test researcher  ·  December 2026  ·  2 simulated sessions",
        "raci": {"responsible": "Test researcher (UX Research)", "accountable": "Test PM (Product)",
                 "consulted": "Test engineer (Engineering)", "informed": "Test team"},
        "snapshot": {
            "background": "Shoppers adapt recipes by hand; Swap offers one-tap ingredient swaps on the recipe page.",
            "objective": "Learn whether shoppers find and trust swaps before a larger round of sessions.",
            "research_questions": ["Can shoppers find Swap without help?", "Do shoppers trust a swapped ingredient?"],
            "test": "Two simulated moderated sessions on a prototype recipe page, with one swap task each.",
        },
        "summary": "Swap was found without help in one session, and one participant doubted a swap was safe.",
        "lens_lead": {"title": "What each participant tried", "status_columns": [1],
                      "header": ["Participant", "Found Swap?", "What they said"],
                      "rows": [["S-P01", "✓ Yes, on first scan", "Did not have to search"],
                               ["S-P02", "⚠ Partly: needed a hint", "Unsure a swap is allergy-safe"]]},
        "needs": [
            {"want": "Change an ingredient without hunting for the option",
             "validation_question": "Do more sessions find Swap without a hint?", "working": ["F1"], "friction": []},
            {"want": "Trust that a swap is safe for my household",
             "validation_question": "Does an allergy-safe label change trust?", "working": ["F3"], "friction": ["F2"]},
        ],
        "hmw": ["How might we make Swap findable on the first scan?",
                "How might we show that a swap is safe for an allergy?"],
        "profiles": {"S-P01": "Simulated shopper one", "S-P02": "Simulated shopper two"},
        "method_note": "Simulated pilot: 2 usable sessions coded in the Coded Sheet; every count comes from it.",
    }
    return packet


def multi_needs_packet() -> dict:
    packet = pilot_needs_packet()
    packet["mode"] = "multi_session"
    for need in packet["needs_report"]["needs"]:
        need["needs_to"] = need.pop("validation_question")
    packet["priority_actions"] = [
        {"code": "P0", "action": "Label allergy-safe swaps", "owner": "Design", "from": "Need 2",
         "confidence": "Low: simulated", "rests_on": ["Sessions"]},
        {"code": "Guardrail", "action": "Do not use simulated results for decisions", "confidence": "Applies to every row"},
    ]
    return packet


def fake_document(packet: dict, sheet_url: str | None = SHEET_URL, drop: str | None = None,
                  link_url: str | None = SHEET_URL) -> dict:
    """A Docs API resource whose paragraphs are the writer's plain-text lines (what Drive's HTML import keeps)."""
    content = []
    for line in needs.build_text(packet, sheet_url).splitlines():
        if drop and drop in line:
            continue
        runs = []
        parts = line.split("Coded Sheet")
        for i, part in enumerate(parts):
            if part:
                runs.append({"textRun": {"content": part}})
            if i < len(parts) - 1:
                runs.append({"textRun": {"content": "Coded Sheet", "textStyle": {"link": {"url": link_url}}}})
        runs.append({"textRun": {"content": "\n"}})
        content.append({"paragraph": {"elements": runs}})
    return {"title": packet["title"], "body": {"content": content}}


class NeedsPacketRules(unittest.TestCase):
    def errors(self, packet: dict) -> list[str]:
        return analysis_contract.validate_packet(packet).errors

    def test_pilot_needs_packet_validates(self) -> None:
        self.assertEqual(self.errors(pilot_needs_packet()), [])

    def test_unknown_and_reused_findings_are_rejected(self) -> None:
        packet = pilot_needs_packet()
        packet["needs_report"]["needs"][0]["working"] = ["F9"]
        packet["needs_report"]["needs"][1]["friction"] = ["F2", "F3"]
        errors = " | ".join(self.errors(packet))
        self.assertIn("unknown finding 'F9'", errors)
        self.assertIn("'F3' is used by more than one need", errors)

    def test_pilot_needs_use_validation_questions_not_needs_to(self) -> None:
        packet = pilot_needs_packet()
        packet["needs_report"]["needs"][0]["needs_to"] = "Make Swap bigger."
        self.assertTrue(any("validation_question, not needs_to" in e for e in self.errors(packet)))

    def test_counts_in_needs_text_are_rejected(self) -> None:
        packet = pilot_needs_packet()
        packet["needs_report"]["summary"] = "Swap was found by 1 of 2 participants."
        self.assertTrue(any("counts belong in findings" in e for e in self.errors(packet)))

    def test_hmw_must_be_how_might_we_questions(self) -> None:
        packet = pilot_needs_packet()
        packet["needs_report"]["hmw"] = ["Make Swap bigger"]
        self.assertTrue(any("How might we" in e for e in self.errors(packet)))

    def test_single_session_keeps_the_memo(self) -> None:
        packet = json.loads(SINGLE.read_text(encoding="utf-8"))
        packet["layout"] = "needs"
        self.assertTrue(any("n=1 keeps the single-session memo" in e for e in self.errors(packet)))

    def test_profiles_must_name_known_cases(self) -> None:
        packet = pilot_needs_packet()
        packet["needs_report"]["profiles"]["S-P09"] = "Unknown"
        self.assertTrue(any("not in method.participant_ids" in e for e in self.errors(packet)))

    def test_multi_session_needs_priority_actions(self) -> None:
        packet = multi_needs_packet()
        errors: list[str] = []
        analysis_contract._validate_needs_report(packet, "multi_session", errors)
        self.assertEqual(errors, [])
        packet["priority_actions"] = []
        analysis_contract._validate_needs_report(packet, "multi_session", errors)
        self.assertTrue(any("priority_actions" in e for e in errors))

    def test_raci_needs_all_four_roles(self) -> None:
        packet = pilot_needs_packet()
        del packet["needs_report"]["raci"]["consulted"]
        self.assertTrue(any("needs_report.raci" in e for e in self.errors(packet)))

    def test_snapshot_lines_are_required_and_short(self) -> None:
        packet = pilot_needs_packet()
        packet["needs_report"]["snapshot"]["objective"] = " ".join(["word"] * 46)
        del packet["needs_report"]["snapshot"]["test"]
        errors = " | ".join(self.errors(packet))
        self.assertIn("snapshot.objective must be one short line", errors)
        self.assertIn("snapshot.test is required", errors)

    def test_snapshot_questions_end_with_a_question_mark(self) -> None:
        packet = pilot_needs_packet()
        packet["needs_report"]["snapshot"]["research_questions"] = ["Find Swap"]
        self.assertTrue(any("research_questions" in e for e in self.errors(packet)))

    def test_snapshot_holds_no_counts(self) -> None:
        packet = pilot_needs_packet()
        packet["needs_report"]["snapshot"]["background"] = "Swap was found by 1 of 2 participants."
        self.assertTrue(any("snapshot.background holds a count" in e for e in self.errors(packet)))

    def test_numbered_finding_references_are_rejected(self) -> None:
        packet = pilot_needs_packet()
        packet["findings"][0]["analysis"] = "The mirror of Finding 3: found it fast."
        self.assertTrue(any("no finding numbers" in e for e in self.errors(packet)))

    def test_packets_without_layout_are_unchanged(self) -> None:
        packet = json.loads(PILOT.read_text(encoding="utf-8"))
        self.assertEqual(self.errors(packet), [])


class NeedsWriter(unittest.TestCase):
    def test_pilot_html_has_sections_banner_quotes_and_no_priorities(self) -> None:
        packet = pilot_needs_packet()
        page = needs.build_html(packet, SHEET_URL)
        for title in needs.section_titles(packet):
            self.assertIn(title, page)
        self.assertIn("TEST RUN", page)
        self.assertIn("Validation question:", page)
        self.assertNotIn("needs to:", page)
        self.assertNotIn(">Priority<", page)
        self.assertIn(f'href="{SHEET_URL}"', page)
        self.assertIn("allergy?", page)  # F2's verbatim quote is shown under friction
        self.assertIn("(E04)", page)

    def test_top_of_report_is_title_raci_snapshot_then_contents(self) -> None:
        packet = pilot_needs_packet()
        text = needs.build_text(packet, SHEET_URL)
        order = [packet["needs_report"]["title"], "Responsible", "Test PM (Product)", "Study snapshot", "Background",
                 "Objective", "Key research questions", "1. Can shoppers find Swap without help?", "What we tested",
                 "01", "Summary"]
        positions = [text.find(x) for x in order]
        self.assertNotIn(-1, positions, dict(zip(order, positions)))
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn("What is the goal of this report?", text)

    def test_multi_html_has_needs_to_and_priority_table(self) -> None:
        page = needs.build_html(multi_needs_packet(), SHEET_URL)
        self.assertIn("So Swap needs to:", page)
        self.assertIn(">Priority<", page)
        self.assertIn(needs.PRIORITY_FILL["P0"], page)

    def test_need_panels_are_light_green_with_dark_text(self) -> None:
        page = needs.build_html(pilot_needs_packet(), SHEET_URL)
        self.assertIn(f"background-color:{needs.PANEL_BG}", page)
        self.assertNotIn('color:#FFFFFF;font-weight:bold">Shoppers want to:', page)
        self.assertIn(f'color:{needs.KALE};font-weight:bold">Shoppers want to:', page)

    def test_status_columns_are_filled_and_others_are_not(self) -> None:
        page = needs.build_html(pilot_needs_packet(), SHEET_URL)
        self.assertIn(needs.OK_BG, page)
        self.assertIn(needs.WATCH_BG, page)
        self.assertNotIn(needs.BAD_BG, page)

    def test_quote_and_evidence_id_share_one_line_in_text_form(self) -> None:
        text = needs.build_text(pilot_needs_packet(), SHEET_URL)
        line = next(x for x in text.splitlines() if "allergy?" in x)
        self.assertIn("Participant S-P02 (E04)", line)

    def test_other_findings_are_findings_no_need_uses(self) -> None:
        packet = pilot_needs_packet()
        packet["needs_report"]["needs"][1]["working"] = []
        self.assertEqual([f["id"] for f in needs._other(packet)], ["F3"])
        self.assertIn("Other findings", needs.section_titles(packet))
        self.assertNotIn("Other findings", needs.section_titles(pilot_needs_packet()))

    def test_verify_accepts_a_faithful_doc(self) -> None:
        packet = pilot_needs_packet()
        checks = needs.verify(fake_document(packet), packet["title"], packet, SHEET_URL)
        self.assertTrue(checks["ok"], checks)

    def test_verify_catches_a_missing_quote_and_a_wrong_sheet_link(self) -> None:
        packet = pilot_needs_packet()
        missing = needs.verify(fake_document(packet, drop="allergy?"), packet["title"], packet, SHEET_URL)
        self.assertFalse(missing["ok"])
        self.assertIsNotNone(missing["first_missing"])
        wrong = needs.verify(fake_document(packet, link_url="https://example.org/other"), packet["title"], packet, SHEET_URL)
        self.assertFalse(wrong["sheet_link_ok"])

    def test_every_coded_sheet_mention_in_prose_is_linked(self) -> None:
        packet = pilot_needs_packet()
        packet["needs_report"]["method_note"] = "Every count comes from the Coded Sheet."
        page = needs.build_html(packet, SHEET_URL)
        method = page[page.index("Method.</b>"):]
        self.assertIn(f'<a href="{SHEET_URL}"', method[:400])
        self.assertTrue(needs.verify(fake_document(packet), packet["title"], packet, SHEET_URL)["ok"])

    def test_verify_requires_the_test_label_on_test_runs(self) -> None:
        packet = pilot_needs_packet()
        doc = fake_document(packet)
        doc["body"]["content"] = [el for el in doc["body"]["content"]
                                  if not any("TEST RUN" in r["textRun"]["content"] for r in el["paragraph"]["elements"])]
        self.assertFalse(needs.verify(doc, packet["title"], packet, SHEET_URL)["ok"])

    def test_create_refuses_a_packet_without_the_needs_layout(self) -> None:
        import tempfile
        packet = json.loads(PILOT.read_text(encoding="utf-8"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "f.json"
            path.write_text(json.dumps(packet), encoding="utf-8")
            out = needs.create(str(path), str(path), "root", SHEET_URL, str(Path(tmp) / "links.json"))
        self.assertFalse(out["ok"])
        self.assertIn("Needs layout", " ".join(out["errors"]))


def table_doc(widths_per_table: list[list[float]], margin: float = 72, tab_id: str | None = None) -> dict:
    content = []
    for i, widths in enumerate(widths_per_table):
        content.append({"startIndex": 10 + i * 100, "table": {"columns": len(widths), "tableStyle": {"tableColumnProperties": [
            {"widthType": "FIXED_WIDTH", "width": {"magnitude": w, "unit": "PT"}} for w in widths]}}})
    doc_tab = {"documentStyle": {"marginLeft": {"magnitude": margin}, "marginRight": {"magnitude": margin}},
               "body": {"content": content}}
    if tab_id:
        return {"tabs": [{"tabProperties": {"tabId": "t.other"}, "documentTab": {"body": {"content": []}}},
                         {"tabProperties": {"tabId": tab_id}, "documentTab": doc_tab}]}
    return {"title": "x", **doc_tab}


def apply(document: dict, requests: list[dict], tab_id: str | None = None) -> dict:
    """Apply the margin and column-width requests to a fake document, as the Docs API would."""
    doc_tab = needs._tab_document(document, tab_id)
    tables = {el["startIndex"]: el for el in doc_tab["body"]["content"]}
    for req in requests:
        if "updateDocumentStyle" in req:
            for key in ("marginLeft", "marginRight"):
                doc_tab["documentStyle"][key] = req["updateDocumentStyle"]["documentStyle"][key]
        else:
            col = req["updateTableColumnProperties"]
            table = tables[col["tableStartLocation"]["index"]]
            table["table"]["tableStyle"]["tableColumnProperties"][col["columnIndices"][0]] = col["tableColumnProperties"]
    return document


class NeedsWidth(unittest.TestCase):
    CONTENT = needs.PAGE_WIDTH - 2 * needs.SIDE_MARGIN

    def test_tables_stretch_to_the_research_plan_width_keeping_proportions(self) -> None:
        doc = table_doc([[84, 384], [468]])
        reqs = needs.layout_requests(doc)
        style = reqs[0]["updateDocumentStyle"]["documentStyle"]
        self.assertEqual(style["marginLeft"]["magnitude"], 54)
        self.assertEqual(style["pageSize"]["width"]["magnitude"], 792)
        wide = apply(doc, reqs)
        first = [c["width"]["magnitude"] for c in wide["body"]["content"][0]["table"]["tableStyle"]["tableColumnProperties"]]
        self.assertEqual(sum(first), self.CONTENT)
        self.assertAlmostEqual(first[0] / sum(first), 84 / 468, places=2)
        self.assertTrue(needs.layout_check(wide)["ok"])

    def test_a_report_tab_is_widened_without_touching_other_tabs(self) -> None:
        doc = table_doc([[140, 328]], tab_id="t.report")
        reqs = needs.layout_requests(doc, "t.report")
        self.assertTrue(all(r.get("updateDocumentStyle", {}).get("tabId", "t.report") == "t.report" for r in reqs))
        self.assertTrue(all(r["updateTableColumnProperties"]["tableStartLocation"]["tabId"] == "t.report"
                            for r in reqs if "updateTableColumnProperties" in r))
        self.assertTrue(needs.layout_check(apply(doc, reqs, "t.report"), "t.report")["ok"])
        with self.assertRaises(ValueError):
            needs.layout_requests(doc, "t.missing")

    def test_layout_check_flags_a_narrow_report(self) -> None:
        check = needs.layout_check(table_doc([[468], [84, 384]]))
        self.assertFalse(check["ok"])
        self.assertEqual(check["tables_not_full_width"], 2)

    def test_verify_fails_a_narrow_doc_and_skips_layout_when_no_style_is_returned(self) -> None:
        packet = pilot_needs_packet()
        doc = fake_document(packet)
        self.assertIsNone(needs.verify(doc, packet["title"], packet, SHEET_URL)["layout"])
        doc["documentStyle"] = {"marginLeft": {"magnitude": 72}, "marginRight": {"magnitude": 72}}
        self.assertFalse(needs.verify(doc, packet["title"], packet, SHEET_URL)["ok"])


if __name__ == "__main__":
    unittest.main()

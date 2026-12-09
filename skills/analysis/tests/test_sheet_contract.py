#!/usr/bin/env python3
"""Regression tests for the coded-sheet contract (stdlib only)."""

from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TEST_DIR = Path(__file__).resolve().parent
SCRIPT_DIR = TEST_DIR.parent / "scripts"
FIXTURE = TEST_DIR / "fixtures" / "coded_sheet_mock.json"
sys.path.insert(0, str(SCRIPT_DIR))

import sheet_contract  # noqa: E402


def load() -> dict:
    return json.loads(FIXTURE.read_text(encoding="utf-8"))


def tab(packet: dict, role: str) -> dict:
    return next(t for t in packet["tabs"] if t["role"] == role)


def col(t: dict, header: str) -> int:
    return t["header"].index(header)


class FixtureTests(unittest.TestCase):
    def test_fixture_is_valid(self) -> None:
        result = sheet_contract.validate_sheet(load())
        self.assertEqual(result.errors, [])
        self.assertEqual(result.counts["cases_coded"], 2)
        self.assertEqual(result.counts["codes"], 3)

    def test_fixture_is_labelled_simulated(self) -> None:
        packet = load()
        self.assertIn("SIMULATED DATA", packet["status_labels"])
        self.assertTrue(packet["title"].startswith("[TEST]"))


class StructureTests(unittest.TestCase):
    def assertError(self, packet: dict, fragment: str) -> None:
        errors = sheet_contract.validate_sheet(packet).errors
        self.assertTrue(
            any(fragment in e for e in errors),
            f"expected an error containing {fragment!r}, got {errors}",
        )

    def test_missing_required_tab(self) -> None:
        packet = load()
        packet["tabs"] = [t for t in packet["tabs"] if t["role"] != "decision_audit"]
        self.assertError(packet, "missing required tab role decision_audit")

    def test_empty_tab_rejected(self) -> None:
        packet = load()
        tab(packet, "decision_audit")["rows"] = []
        self.assertError(packet, "has no rows")

    def test_tab_order_enforced(self) -> None:
        packet = load()
        packet["tabs"].insert(0, packet["tabs"].pop(2))
        self.assertError(packet, "tab order")

    def test_group_header_must_be_exact(self) -> None:
        packet = load()
        tab(packet, "group")["header"][3] = "Recruitment check"
        self.assertError(packet, "Sessions: header must start with")

    def test_block_header_needs_block_id(self) -> None:
        packet = load()
        t = tab(packet, "group")
        t["header"][7] = "Make the lasagna dairy-free"
        self.assertError(packet, "block column header")

    def test_blank_block_cell_rejected(self) -> None:
        packet = load()
        tab(packet, "group")["rows"][0][8] = ""
        self.assertError(packet, "blank cell")

    def test_unknown_marker_rejected(self) -> None:
        packet = load()
        tab(packet, "group")["rows"][2][8] = "[Skipped]"
        self.assertError(packet, "unknown missingness marker")

    def test_duplicate_case_key_rejected(self) -> None:
        packet = load()
        tab(packet, "group")["rows"][1][0] = "S-P01"
        self.assertError(packet, "duplicate case key")

    def test_case_key_pattern(self) -> None:
        packet = load()
        tab(packet, "group")["rows"][2][0] = "bad key!"
        self.assertError(packet, "case key")

    def test_email_anywhere_rejected(self) -> None:
        packet = load()
        tab(packet, "evidence")["rows"][3][4] = "reach me at someone@example.com"
        self.assertError(packet, "email address")

    def test_phone_anywhere_rejected(self) -> None:
        packet = load()
        tab(packet, "decision_audit")["rows"][0][2] = "call 415-555-0134"
        self.assertError(packet, "phone number")

    def test_disposition_and_qa_flag_vocab(self) -> None:
        packet = load()
        rows = tab(packet, "group")["rows"]
        rows[0][2] = "Done"
        rows[1][-2] = "MAYBE"
        self.assertError(packet, "Study disposition")
        self.assertError(packet, "QA flag")

    def test_question_map_must_cover_every_block(self) -> None:
        packet = load()
        tab(packet, "question_map")["rows"].pop()
        self.assertError(packet, "no Question map row")

    def test_evidence_lane_must_fit_lens(self) -> None:
        packet = load()
        tab(packet, "question_map")["rows"][0][3] = "Voice of god"
        self.assertError(packet, "Evidence lane")


class CodingTests(unittest.TestCase):
    assertError = StructureTests.assertError

    def test_case_coding_holds_only_completed_non_pilot(self) -> None:
        packet = load()
        cc = tab(packet, "case_coding")
        extra = copy.deepcopy(cc["rows"][0])
        extra[0], extra[2] = "S-P03", "session-P03.txt"
        cc["rows"].append(extra)
        self.assertError(packet, "not a completed non-pilot case")

    def test_case_coding_missing_completed_case(self) -> None:
        packet = load()
        tab(packet, "case_coding")["rows"].pop()
        self.assertError(packet, "missing from Case Coding")

    def test_code_value_must_be_standard_or_declared(self) -> None:
        packet = load()
        cc = tab(packet, "case_coding")
        cc["rows"][0][col(cc, "TRUST_CONCERN")] = "No"
        cc["rows"][1][col(cc, "EFFORT_VS_EXPECTED")] = "Much harder"
        self.assertError(packet, "TRUST_CONCERN")
        self.assertError(packet, "EFFORT_VS_EXPECTED")

    def test_yes_needs_evidence_row(self) -> None:
        packet = load()
        ev = tab(packet, "evidence")
        ev["rows"] = [r for r in ev["rows"] if r[0] != "E04"]
        self.assertError(packet, "Yes without evidence")

    def test_counterexample_never_backs_a_yes(self) -> None:
        packet = load()
        row = next(r for r in tab(packet, "evidence")["rows"] if r[0] == "E04")
        row[9] = "counter:TRUST_CONCERN"
        self.assertError(packet, "Yes without evidence")
        row[9] = "counter:NOT_A_CODE"
        self.assertError(packet, "code NOT_A_CODE is not in Case Coding")

    def test_free_text_caps_are_not_codes(self) -> None:
        packet = load()
        row = next(r for r in tab(packet, "evidence")["rows"] if r[0] == "E02")
        row[9] = "Discoverability; contradicts E34; see REVIEW note"
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])

    def test_codebook_matches_code_columns(self) -> None:
        packet = load()
        tab(packet, "codebook")["rows"].pop(0)
        self.assertError(packet, "no Codebook row")

    def test_support_count_must_match(self) -> None:
        packet = load()
        tab(packet, "codebook")["rows"][0][5] = "2 of 2"
        self.assertError(packet, "support says 2 of 2")

    def test_choice_code_base_must_match(self) -> None:
        packet = load()
        tab(packet, "codebook")["rows"][2][5] = "base 3: Easier 2, Same 1"
        self.assertError(packet, "base")

    def test_fill_support_recomputes_counts(self) -> None:
        packet = load()
        book = tab(packet, "codebook")
        book["rows"][0][5] = "9 of 9 (note kept)"
        book["rows"][2][5] = "?"
        fixed = sheet_contract.fill_support(packet)
        rows = tab(fixed, "codebook")["rows"]
        self.assertEqual(rows[0][5], "1 of 2 (note kept)")
        self.assertEqual(rows[2][5], "base 2: Easier 1, Same 1")
        self.assertEqual(sheet_contract.validate_sheet(fixed).errors, [])

    def test_excluded_cases_leave_the_base(self) -> None:
        packet = load()
        cc = tab(packet, "case_coding")
        cc["rows"][1][-2] = "EXCLUDE"
        tab(packet, "group")["rows"][1][-2] = "EXCLUDE"
        fixed = sheet_contract.fill_support(packet)
        self.assertEqual(tab(fixed, "codebook")["rows"][0][5], "1 of 1")

    def test_qa_flag_must_match_group_tab(self) -> None:
        packet = load()
        tab(packet, "case_coding")["rows"][1][-2] = "OK"
        self.assertError(packet, "QA flag differs")


class EnforcementTests(unittest.TestCase):
    assertError = StructureTests.assertError

    def test_choice_tally_must_match(self) -> None:
        packet = load()
        next(r for r in tab(packet, "codebook")["rows"] if r[0] == "EFFORT_VS_EXPECTED")[5] = "base 2: Easier 999, Harder 67"
        self.assertError(packet, "tally")

    def test_choice_tally_must_list_every_choice_used(self) -> None:
        packet = load()
        next(r for r in tab(packet, "codebook")["rows"] if r[0] == "EFFORT_VS_EXPECTED")[5] = "base 2: Easier 1"
        self.assertError(packet, "tally")

    def test_marker_is_not_evidence(self) -> None:
        packet = load()
        next(r for r in tab(packet, "evidence")["rows"] if r[0] == "E04")[4] = "[No response]"
        self.assertError(packet, "missingness marker, not evidence")
        self.assertError(packet, "Yes without evidence")

    def _unmoderated_without_evidence(self) -> dict:
        packet = load()
        packet["lens"] = "unmoderated"
        for row in tab(packet, "question_map")["rows"]:
            row[3] = "Prompted study task"
        packet["tabs"] = [t for t in packet["tabs"] if t["role"] != "evidence"]
        return packet

    def test_yes_without_evidence_tab_needs_an_answer_block(self) -> None:
        packet = self._unmoderated_without_evidence()
        cc = tab(packet, "case_coding")
        cc["rows"][1][col(cc, "Evidence locator")] = "n/a"
        self.assertError(packet, "no usable answer")
        cc["rows"][0][col(cc, "Evidence locator")] = "T1"
        cc["rows"][1][col(cc, "Evidence locator")] = "Q1"
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])

    def test_locator_to_a_marker_cell_is_not_an_answer(self) -> None:
        packet = self._unmoderated_without_evidence()
        cc = tab(packet, "case_coding")
        cc["rows"][0][col(cc, "Evidence locator")] = "T1"
        cc["rows"][1][col(cc, "Evidence locator")] = "Q1"
        tab(packet, "group")["rows"][1][8] = "[No response]"
        self.assertError(packet, "no usable answer")

    def test_one_source_record_is_one_case(self) -> None:
        packet = load()
        tab(packet, "group")["rows"][1][1] = "session-P01.txt"
        self.assertError(packet, "Source data row session-P01.txt is used by more than one case")

    def test_choice_row_order_does_not_matter(self) -> None:
        packet = load()
        rows = tab(packet, "codebook")["rows"]
        rows.insert(0, rows.pop(2))
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])

    def test_duplicate_row_after_choice_code_fails(self) -> None:
        packet = load()
        rows = tab(packet, "codebook")["rows"]
        rows.append(list(rows[0][:5]) + ["99 of 99", "dup"])
        self.assertError(packet, "duplicate code")

    def test_same_session_on_two_group_tabs_fails(self) -> None:
        packet = load()
        copy_tab = copy.deepcopy(tab(packet, "group"))
        copy_tab["name"] = "Sessions B"
        for row in copy_tab["rows"]:
            row[0] = row[0].replace("S-", "B-")
        packet["tabs"].insert(2, copy_tab)
        self.assertError(packet, "Source data row session-P01.txt is used by more than one case")

    def test_na_evidence_text_is_not_evidence(self) -> None:
        packet = load()
        next(r for r in tab(packet, "evidence")["rows"] if r[0] == "E04")[4] = "n/a"
        self.assertError(packet, "is not evidence")
        self.assertError(packet, "Yes without evidence")

    def test_counts_only_yes_must_point_at_the_codes_block(self) -> None:
        packet = self._unmoderated_without_evidence()
        cc = tab(packet, "case_coding")
        cc["rows"][0][col(cc, "Evidence locator")] = "Q1"
        cc["rows"][1][col(cc, "Evidence locator")] = "Q1"
        self.assertError(packet, "in one of SWAP_FOUND_UNAIDED's blocks")

    def test_counts_only_codes_must_declare_blocks(self) -> None:
        packet = self._unmoderated_without_evidence()
        cc = tab(packet, "case_coding")
        cc["rows"][0][col(cc, "Evidence locator")] = "T1"
        cc["rows"][1][col(cc, "Evidence locator")] = "Q1"
        next(r for r in tab(packet, "codebook")["rows"] if r[0] == "SWAP_FOUND_UNAIDED")[3] = "Observed"
        self.assertError(packet, "must declare the code's Blocks")

    def test_contradiction_and_locator_columns_required(self) -> None:
        packet = load()
        cc = tab(packet, "case_coding")
        i = col(cc, "Contradiction / competing explanation")
        cc["header"].pop(i)
        for row in cc["rows"]:
            row.pop(i)
        self.assertError(packet, "Contradiction / competing explanation")


class ConditionalTabTests(unittest.TestCase):
    assertError = StructureTests.assertError

    def _cohort_tab(self) -> dict:
        return {
            "name": "Cohort why",
            "role": "cohort_why",
            "header": list(sheet_contract.COHORT_HEADER),
            "rows": [[
                "Sessions", "Why they swap", "1 of 2", "2 usable", "Recall / background",
                "T1", "Swap saves a search", "P02 needed a hint", "S-P01", "S-P01, S-P02",
            ]],
        }

    def _insert_cohort(self, packet: dict) -> None:
        index = next(i for i, t in enumerate(packet["tabs"]) if t["role"] == "evidence")
        packet["tabs"].insert(index, self._cohort_tab())

    def test_cohort_why_only_when_groups_by_past_behavior(self) -> None:
        packet = load()
        self._insert_cohort(packet)
        self.assertError(packet, "Cohort why is only for")

    def test_cohort_why_required_when_groups_by_past_behavior(self) -> None:
        packet = load()
        packet["groups_by_past_behavior"] = True
        self.assertError(packet, "missing required tab role cohort_why")

    def test_cohort_counts_must_match_keys(self) -> None:
        packet = load()
        packet["groups_by_past_behavior"] = True
        self._insert_cohort(packet)
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])
        tab(packet, "cohort_why")["rows"][0][2] = "2 of 2"
        self.assertError(packet, "Result says 2 of 2")

    def test_cohort_counts_distinct_eligible_same_cohort_keys(self) -> None:
        packet = load()
        packet["groups_by_past_behavior"] = True
        self._insert_cohort(packet)
        row = tab(packet, "cohort_why")["rows"][0]
        row[2], row[8], row[9] = "2 of 2", "S-P01, S-P01", "S-P01, S-P01"
        self.assertError(packet, "listed twice")
        row[2], row[8], row[9] = "1 of 1", "S-P03", "S-P03"
        self.assertError(packet, "not an eligible case")

    def test_cohort_count_needs_a_recognized_cohort(self) -> None:
        packet = load()
        packet["groups_by_past_behavior"] = True
        self._insert_cohort(packet)
        tab(packet, "cohort_why")["rows"][0][0] = "Everyone"
        self.assertError(packet, "needs a recognized cohort")

    def test_evidence_tab_required_except_unmoderated(self) -> None:
        packet = load()
        packet["tabs"] = [t for t in packet["tabs"] if t["role"] != "evidence"]
        self.assertError(packet, "missing required tab role evidence")

    def test_evidence_vocabularies(self) -> None:
        packet = load()
        row = tab(packet, "evidence")["rows"][0]
        row[5], row[6], row[8] = "heard", "sure", "quote"
        self.assertError(packet, "Origin")
        self.assertError(packet, "Attribution")
        self.assertError(packet, "Representation")

    def test_verbatim_row_must_be_participant_speech(self) -> None:
        packet = load()
        row = next(r for r in tab(packet, "evidence")["rows"] if r[0] == "E04")
        row[5] = "annotation"
        self.assertError(packet, "must be participant speech")

    def test_quotation_marks_mean_verbatim(self) -> None:
        packet = load()
        row = next(r for r in tab(packet, "evidence")["rows"] if r[0] == "E04")
        row[8] = "paraphrase"
        self.assertError(packet, "quotation marks mean verbatim participant speech")


class LabelTests(unittest.TestCase):
    assertError = StructureTests.assertError

    def test_test_title_and_status_row(self) -> None:
        packet = load()
        packet["title"] = "Smart Swaps coded sheet"
        tab(packet, "start_here")["rows"].pop(1)
        self.assertError(packet, "title must start with [TEST]")
        self.assertError(packet, "Status row")

    def test_start_here_needs_source_row_per_group(self) -> None:
        packet = load()
        rows = tab(packet, "start_here")["rows"]
        tab(packet, "start_here")["rows"] = [r for r in rows if r[0] != "Sessions source"]
        self.assertError(packet, "Sessions source")

    def test_unknown_lens_rejected(self) -> None:
        packet = load()
        packet["lens"] = "survey"
        self.assertError(packet, "lens must be one of")


class CliTests(unittest.TestCase):
    def _run(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [sys.executable, *args], capture_output=True, text=True, check=False
        )

    def test_validate_cli_exit_codes(self) -> None:
        ok = self._run(str(SCRIPT_DIR / "sheet_contract.py"), "validate", str(FIXTURE))
        self.assertEqual(ok.returncode, 0, ok.stdout + ok.stderr)
        self.assertTrue(json.loads(ok.stdout)["ok"])
        bad = load()
        bad["lens"] = "survey"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text(json.dumps(bad), encoding="utf-8")
            result = self._run(str(SCRIPT_DIR / "sheet_contract.py"), "validate", str(path))
        self.assertEqual(result.returncode, 1)

    def test_analysis_contract_sheet_subcommand(self) -> None:
        result = self._run(str(SCRIPT_DIR / "analysis_contract.py"), "sheet", str(FIXTURE))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(json.loads(result.stdout)["ok"])

    def test_fill_support_cli_writes_output(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "filled.json"
            result = self._run(
                str(SCRIPT_DIR / "sheet_contract.py"), "fill-support", str(FIXTURE), "--out", str(out)
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(out.is_file())


if __name__ == "__main__":
    unittest.main()

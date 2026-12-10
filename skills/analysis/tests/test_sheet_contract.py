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

    def test_mapped_restricted_block_requires_exact_marker_even_on_excluded_rows(self) -> None:
        packet = load()
        group = tab(packet, "group")
        header = "Q9 · Device identifier"
        marker = "[Restricted; not copied]"
        group["header"].insert(-2, header)
        for row in group["rows"]:
            row.insert(-2, marker)
        tab(packet, "question_map")["rows"].append(["Sessions", "Q9", header, "Restricted", "Export Q9", "n/a"])
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])
        for value in ("123e4567-e89b-12d3-a456-426614174000", "[Not asked]", "Said: " + marker, marker + " "):
            with self.subTest(value=value):
                group["rows"][-1][col(group, header)] = value
                self.assertError(packet, marker)

    def test_duplicate_case_key_rejected(self) -> None:
        packet = load()
        tab(packet, "group")["rows"][1][0] = "S-P01"
        self.assertError(packet, "duplicate case key")

    def test_plain_participant_key_from_the_deidentifier_is_allowed(self) -> None:
        packet = json.loads(json.dumps(load()).replace("S-P0", "P0"))
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])
        tab(packet, "group")["rows"][0][0] = "Ana"
        self.assertError(packet, "case key")

    def test_case_key_pattern(self) -> None:
        packet = load()
        tab(packet, "group")["rows"][2][0] = "bad key!"
        self.assertError(packet, "case key")

    def test_email_anywhere_rejected(self) -> None:
        packet = load()
        tab(packet, "evidence")["rows"][3][4] = "reach me at someone@example.com"
        self.assertError(packet, "email address")

    def test_pii_scan_covers_workbook_and_tab_names(self) -> None:
        for location, kind, value in (("title", "email address", "someone@example.com"),
                                      ("name", "phone number", "415-555-0134")):
            with self.subTest(location=location):
                packet = load()
                owner = packet if location == "title" else tab(packet, "decision_audit")
                owner[location] += " " + value
                self.assertError(packet, kind)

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

    def test_duplicate_code_column_cannot_overwrite_case_stats(self) -> None:
        packet = load()
        cc = tab(packet, "case_coding")
        code = "TRUST_CONCERN"
        cc["header"].insert(-2, code)
        for row in cc["rows"]:
            row.insert(-2, row[col(cc, code)])  # Even identical values leave the column ambiguous.
        self.assertError(packet, "duplicate code column TRUST_CONCERN")
        with self.assertRaisesRegex(ValueError, "duplicate code column TRUST_CONCERN"):
            sheet_contract.fill_support(packet)

    def test_code_locators_check_evidence_ids_but_allow_block_locators(self) -> None:
        packet = load()
        cc = tab(packet, "case_coding")
        loc = col(cc, "Evidence locator")
        cc["rows"][0][loc] = "T1; Q1"
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])
        cc["rows"][0][loc] = "T1 (E01); Q1 (E03)"
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])
        cc["rows"][0][loc] = "T1 (E01); Q1 (E99, E04)"
        self.assertError(packet, "unknown Evidence ID E99")
        self.assertError(packet, "E04 belongs to S-P02, not S-P01")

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

    def test_declared_choice_labels_with_commas_round_trip(self) -> None:
        packet = load()
        code = "EFFORT_VS_EXPECTED"
        book = next(r for r in tab(packet, "codebook")["rows"] if r[0] == code)
        book[2] = "Values: Easier | Easier, with help (v2)"
        cc = tab(packet, "case_coding")
        cc["rows"][1][col(cc, code)] = "Easier, with help (v2)"
        filled = sheet_contract.fill_support(packet)
        self.assertEqual(tab(filled, "codebook")["rows"][2][5], "base 2: Easier 1, Easier, with help (v2) 1")
        self.assertEqual(sheet_contract.validate_sheet(filled).errors, [])
        book[5] = "base 2: Easier, with help (v2) 1, Easier 1"
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])
        book[5] = "base 2: Easier 1, with help (v2) 1"
        self.assertError(packet, "choice tally")

    def test_declared_yes_no_choice_is_tallied_not_just_counted_as_support(self) -> None:
        packet = load()
        code = "TRUST_CONCERN"
        book = next(r for r in tab(packet, "codebook")["rows"] if r[0] == code)
        book[2] = "Values: Yes | No"
        cc = tab(packet, "case_coding")
        cc["rows"][0][col(cc, code)] = "No"
        book[5] = "base 2: No 1"
        with self.subTest("incomplete tally"):
            self.assertError(packet, "choice tally")
        fixed = sheet_contract.fill_support(packet)
        with self.subTest("computed tally"):
            self.assertEqual(tab(fixed, "codebook")["rows"][1][5], "base 2: Yes 1, No 1")
        book[5] = "base 2: Yes 1, No 1"
        with self.subTest("complete tally"):
            self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])

    def test_missing_declared_answers_require_out_of_base_coding(self) -> None:
        packet = load()
        case = tab(packet, "group")["rows"][1]
        case[7] = "[Not asked]"  # T1, the only eliciting block for SWAP_FOUND_UNAIDED
        cc = tab(packet, "case_coding")
        coded = cc["rows"][1]
        self.assertError(packet, "SWAP_FOUND_UNAIDED has no usable eliciting block")
        coded[col(cc, "SWAP_FOUND_UNAIDED")] = "Out of scope / no usable branch"
        # TRUST_CONCERN can still be elicited by Q1 alone.
        self.assertEqual(sheet_contract.validate_sheet(sheet_contract.fill_support(packet)).errors, [])
        case[8] = "Said: [No response]"  # Now neither of its two blocks is usable.
        self.assertError(packet, "TRUST_CONCERN has no usable eliciting block")
        self.assertError(packet, "EFFORT_VS_EXPECTED has no usable eliciting block")
        coded[col(cc, "TRUST_CONCERN")] = coded[col(cc, "EFFORT_VS_EXPECTED")] = "Out of scope / no usable branch"
        self.assertEqual(sheet_contract.validate_sheet(sheet_contract.fill_support(packet)).errors, [])

    def test_fill_support_excludes_missing_branches_even_before_recoding(self) -> None:
        packet = load()
        case = tab(packet, "group")["rows"][1]
        case[7:9] = ["[Not reached or unknown]", "[Not applicable on this route]"]
        filled = sheet_contract.fill_support(packet)
        self.assertEqual([r[5] for r in tab(filled, "codebook")["rows"]],
                         ["1 of 1", "0 of 1", "base 1: Easier 1"])
        self.assertError(filled, "TRUST_CONCERN has no usable eliciting block")
        self.assertEqual(sheet_contract.fill_support(filled), filled)
        tab(packet, "group")["rows"][0][7:9] = ["[No response]", "[Not asked]"]
        self.assertEqual([r[5] for r in tab(sheet_contract.fill_support(packet), "codebook")["rows"]], ["n/a"] * 3)

    def test_code_without_declared_blocks_keeps_usable_cases_in_base(self) -> None:
        packet = load()
        tab(packet, "codebook")["rows"][1][3] = "Spontaneous, throughout the session"
        tab(packet, "group")["rows"][1][7:9] = ["[No response]", "[Not asked]"]
        filled = sheet_contract.fill_support(packet)
        self.assertEqual(tab(filled, "codebook")["rows"][1][5], "1 of 2")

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

    def test_zero_padding_does_not_create_a_second_export_record(self) -> None:
        packet = load()
        for i, record in enumerate(("01", "1")):
            tab(packet, "group")["rows"][i][1] = tab(packet, "case_coding")["rows"][i][2] = record
        self.assertError(packet, "is used by more than one case")

    def test_same_numeric_source_reference_can_be_formatted_with_padding(self) -> None:
        packet = load()
        tab(packet, "group")["rows"][0][1] = "01"
        tab(packet, "case_coding")["rows"][0][2] = "1"
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])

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

    def test_observation_cannot_cite_another_cases_known_session_file(self) -> None:
        packet = load()
        for eid, case, wrong_source, owner in (("E01", "S-P01", "session-P02.txt", "S-P02"),
                                               ("E02", "S-P02", "transcripts/session-P03.txt", "S-P03")):
            with self.subTest(eid=eid):
                row = next(r for r in tab(packet, "evidence")["rows"] if r[0] == eid)
                row[2] = wrong_source
                self.assertError(packet, f"belongs to {owner}, not {case}")

    def test_bare_evidence_filename_only_identifies_an_unambiguous_record(self) -> None:
        packet = load()
        group, cc = tab(packet, "group"), tab(packet, "case_coding")
        observation = tab(packet, "evidence")["rows"][0]
        group["rows"][1][1] = cc["rows"][1][2] = "second/session.txt"
        observation[2] = "session.txt"
        self.assertError(packet, "belongs to S-P02, not S-P01")
        group["rows"][0][1] = cc["rows"][0][2] = "first/session.txt"
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])
        observation[2] = "second/session.txt"
        self.assertError(packet, "belongs to S-P02, not S-P01")

    def test_alternate_sources_and_shared_csv_have_no_implied_single_owner(self) -> None:
        packet = load()
        observations = tab(packet, "evidence")["rows"][:2]
        observations[0][2] = "field-notes.txt"
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])
        for i, row in enumerate(observations):
            tab(packet, "group")["rows"][i][1] = tab(packet, "case_coding")["rows"][i][2] = str(i + 1)
            row[2] = "shared.csv"
        self.assertEqual(sheet_contract.validate_sheet(packet).errors, [])

    def test_sheet_facts_exposes_evidence_labels_for_paired_checks(self) -> None:
        packet = load()
        row = tab(packet, "evidence")["rows"][0]
        row[6:8] = ["probable", "inferred"]
        evidence = sheet_contract.sheet_facts(packet)["evidence"]["E01"]
        expected = {"origin": "observed", "representation": "observed_description",
                    "attribution": "probable", "claim_status": "inferred"}
        self.assertEqual({k: evidence.get(k) for k in expected}, expected)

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

    def test_fill_support_cli_does_not_overwrite_input_on_duplicate_code(self) -> None:
        packet = load()
        cc = tab(packet, "case_coding")
        cc["header"][col(cc, "EFFORT_VS_EXPECTED")] = "TRUST_CONCERN"
        original = json.dumps(packet)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "input.json"
            out.write_text(original, encoding="utf-8")
            result = self._run(str(SCRIPT_DIR / "sheet_contract.py"), "fill-support", str(out), "--out", str(out))
            self.assertEqual(result.returncode, 1)
            self.assertIn("duplicate code column", json.loads(result.stdout)["errors"][0])
            self.assertEqual(out.read_text(encoding="utf-8"), original)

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

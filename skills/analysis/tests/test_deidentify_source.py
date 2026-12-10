#!/usr/bin/env python3
"""Offline tests for deidentify_source.py on a made-up tester export (no real people)."""

from __future__ import annotations

import contextlib
import csv
import io
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import unittest

TEST_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(TEST_DIR.parent / "scripts"))

import deidentify_source as deid  # noqa: E402

ROWS = [
    ["SIMULATED DATA - made-up testers for a skill test"],
    ["Tester name", "Email", "Slack handle", "Recipe name", "Q1 What did you think?", "Transcript link", "Session start"],
    ["Ana Lopez", "ana.lopez@example.com", "@analopez", "Chicken tacos",
     "Ana liked it. Ben Okafor showed me the swap. Call me at 415-555-0134.", "https://docs.google.com/document/d/x1", "2026-10-14 14:03:22"],
    ["Ben Okafor", "ben.okafor@example.com", "@benok", "Pasta",
     "I will add more. My manager Carla said it was slow. Mail ben.okafor@example.com", "https://docs.google.com/document/d/x2", "2026-10-15 09:00:00"],
    ["", "", "", "", "a row with no person", "", ""],
    ["Ana Lopez", "ana.lopez@example.com", "@analopez", "Soup", "Second session: ana preferred the list view.", "https://docs.google.com/document/d/x3", ""],
    ["Will Grant", "will.grant@example.com", "@wg", "Salad", "Will Grant said: will this save time? See www.example.com", "https://docs.google.com/document/d/x4", ""],
    ["Dee Park", "dee@example.com", "@dee", "Rice", "Fine.", "https://docs.google.com/document/d/x5", ""],
]


def run(first=None, **kw):
    return deid.deidentify([list(r) for r in ROWS], first=first, **kw)


class DeidentifyTests(unittest.TestCase):
    def test_case_keys_follow_first_appearance_and_first_n_keeps_all_rows(self) -> None:
        result = run(first=2)
        s = result["summary"]
        self.assertEqual(s["case_keys"], ["P01", "P02"])
        self.assertEqual(s["rows_per_case"], {"P01": 2, "P02": 1})
        self.assertEqual([r[:2] for r in result["rows"]], [["P01", "1"], ["P02", "2"], ["P01", "4"]])
        self.assertEqual(s["people_found"], 4)
        self.assertEqual(s["rows_without_a_person"], 1)

    def test_identifier_and_link_columns_are_dropped(self) -> None:
        s = run()["summary"]
        self.assertEqual(s["person_column"], "Tester name")
        self.assertEqual(set(s["dropped_columns"]), {"Tester name", "Email", "Slack handle", "Transcript link"})
        self.assertEqual(s["kept_columns"], ["Recipe name", "Q1 What did you think?", "Session start"])

    def test_names_contacts_and_links_leave_the_text(self) -> None:
        result = run(first=2)
        text = json.dumps(result["rows"])
        import re
        for raw in ("Ana", "ana", "Lopez", "Okafor", "Ben"):
            self.assertIsNone(re.search(r"(?<!\w)" + raw + r"(?!\w)", text), raw)
        for raw in ("@benok", "example.com", "415-555-0134", "https://"):
            self.assertNotIn(raw, text, raw)
        first = result["rows"][0][3]
        self.assertTrue(first.startswith("P01 liked it. P02 showed me the swap."), first)
        self.assertIn("[phone removed]", first)
        self.assertIn("2026-10-14 14:03:22", result["rows"][0][4])

    def test_people_outside_the_scope_become_another_participant(self) -> None:
        rows = run(first=1)["rows"]
        self.assertIn("[another participant] showed me the swap", rows[0][3])

    def test_a_first_name_that_is_a_common_word_is_only_replaced_as_a_full_name(self) -> None:
        will = next(r for r in run()["rows"] if r[2] == "Salad")
        self.assertEqual(will[3], "P03 said: will this save time? See [link removed]")
        ben = next(r for r in run()["rows"] if r[2] == "Pasta")
        self.assertIn("I will add more.", ben[3])

    def test_possible_names_are_flagged_by_location_only(self) -> None:
        check = run()["summary"]["check_by_hand"]
        self.assertEqual(check, [{"case": "P02", "source_row": 2, "column": "Q1 What did you think?",
                                  "reason": "a capitalized word after a relationship word may be a name"}])
        self.assertNotIn("Carla", json.dumps(check))

    def test_also_redact_removes_a_missed_name(self) -> None:
        ben = next(r for r in run(also_redact=["Carla"])["rows"] if r[2] == "Pasta")
        self.assertIn("My manager [name removed] said", ben[3])

    def test_cli_prints_no_raw_values_and_keeps_the_key_private(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "export.csv"
            with src.open("w", encoding="utf-8", newline="") as handle:
                csv.writer(handle).writerows(ROWS)
            out = Path(tmp) / "stripped.csv"
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                code = deid.main(["--csv", str(src), "--out", str(out), "--first", "2"])
            self.assertEqual(code, 0)
            for raw in ("Ana", "Lopez", "Okafor", "example.com", "Carla"):
                self.assertNotIn(raw, printed.getvalue())
            key = Path(tmp) / "stripped.csv.key.json"
            self.assertEqual(stat.S_IMODE(os.stat(key).st_mode), 0o600)
            self.assertEqual(json.loads(key.read_text())["P01"]["source_rows"], [1, 4])
            self.assertNotIn("Lopez", out.read_text(encoding="utf-8"))

    def test_title_block_and_group_row_above_the_header_are_skipped(self) -> None:
        title = [["Raw user feedback", "", "One participant per row."]] * 5
        groups = [["", "Background", "", "", "Task 1", "", ""]]
        result = deid.deidentify(title + groups + [list(r) for r in ROWS[1:]], first=2)
        self.assertEqual(result["summary"]["person_column"], "Tester name")
        self.assertEqual(result["summary"]["header_sheet_row"], 7)
        self.assertEqual(result["summary"]["case_keys"], ["P01", "P02"])

    def test_header_row_can_be_named(self) -> None:
        rows = [["Notes", "x"], ["Tester name", "Q1 What did you think?"], ["Ana Lopez", "Ana liked it."]]
        result = deid.deidentify(rows, header_row=2)
        self.assertEqual(result["rows"], [["P01", "1", "P01 liked it."]])

    def test_initials_inside_answer_ids_become_the_case_key(self) -> None:
        rows = [["Tester name", "Q1 What did you think?"],
                ["Ana Maria Lopez", "UF-AML-Q01-01 [00:01:02] liked it; see UF-BO-Q01-02. The UI is AML-free."],
                ["Ben Okafor", "UF-BO-Q01-01 fine"]]
        out = deid.deidentify(rows, first=1)["rows"]
        self.assertEqual(out, [["P01", "1", "UF-P01-Q01-01 [00:01:02] liked it; see UF-[another participant]-Q01-02. The UI is AML-free."]])

    def test_a_rows_own_answer_ids_win_over_another_testers_initials(self) -> None:
        rows = [["Tester name", "Q1 What did you think?", "Q2 Anything else?"],
                ["Ana Lopez", "UF-AML-Q01-01 liked it", "UF-AML-Q02-01 no; retake UF-AML2-Q02-01 yes"],
                ["Amy M Lee", "UF-AML-Q01-01 fine", "UF-AML-Q02-01 yes"]]
        out = deid.deidentify(rows, first=1)["rows"]
        self.assertEqual(out[0][2:], ["UF-P01-Q01-01 liked it", "UF-P01-Q02-01 no; retake UF-P01-S2-Q02-01 yes"])

    def test_no_person_column_is_an_error(self) -> None:
        with self.assertRaises(ValueError):
            deid.deidentify([["Q1", "Q2"], ["a", "b"]])

    # Regression tests for the Dec 9, 2026 audit: the person column was the first header that said "name".

    def test_a_recipe_name_column_left_of_the_tester_is_not_taken_for_the_person(self) -> None:
        rows = [["Recipe name", "User feedback", "Tester name", "Q1 What did you think?"],
                ["Chicken tacos", "liked the swap", "Ana Lopez", "Ana liked it. Ben Okafor helped."],
                ["Chicken tacos", "slow", "Ben Okafor", "Fine, said ben."]]
        result = deid.deidentify(rows)
        s = result["summary"]
        self.assertEqual(s["person_column"], "Tester name")
        self.assertEqual(s["dropped_columns"], ["Tester name"])
        self.assertEqual(s["kept_columns"], ["Recipe name", "User feedback", "Q1 What did you think?"])
        self.assertEqual(result["rows"], [["P01", "1", "Chicken tacos", "liked the swap", "P01 liked it. P02 helped."],
                                          ["P02", "2", "Chicken tacos", "slow", "Fine, said P02."]])

    def test_more_than_one_column_that_could_name_the_person_stops_and_lists_the_headers(self) -> None:
        rows = [["Participant", "Manager name", "Q1 What did you think?"],
                ["Ana Lopez", "Carla Diaz", "Ana liked it."]]
        with self.assertRaises(ValueError) as caught:
            deid.deidentify(rows)
        message = str(caught.exception)
        self.assertIn("'Participant'", message)
        self.assertIn("'Manager name'", message)
        self.assertIn("--person-column", message)
        for raw in ("Ana", "Lopez", "Carla", "Diaz"):
            self.assertNotIn(raw, message)
        result = deid.deidentify(rows, person_column="Participant")
        self.assertEqual(result["summary"]["person_column_source"], "--person-column")
        self.assertEqual(set(result["summary"]["dropped_columns"]), {"Participant", "Manager name"})
        self.assertNotIn("Lopez", json.dumps(result["rows"]))

    def test_the_cli_stops_on_an_ambiguous_person_column_without_printing_cells_or_writing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "export.csv"
            with src.open("w", encoding="utf-8", newline="") as handle:
                csv.writer(handle).writerows([["Tester name", "Respondent ID", "Q1"], ["Ana Lopez", "R-7731", "ok"]])
            out = Path(tmp) / "study-stripped.csv"
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                code = deid.main(["--csv", str(src), "--out", str(out)])
            self.assertEqual(code, 2)
            report = json.loads(printed.getvalue())
            self.assertFalse(report["ok"])
            self.assertIn("--person-column", report["errors"][0])
            for raw in ("Ana", "Lopez", "R-7731"):
                self.assertNotIn(raw, printed.getvalue())
            self.assertFalse(out.exists())

    def test_the_chosen_person_column_is_reported_for_confirmation(self) -> None:
        s = run()["summary"]
        self.assertEqual(s["person_column_source"], "auto")
        self.assertIn("person_column", s["confirm_before_reading"])
        self.assertIn("--person-column", s["confirm_before_reading"])

    def test_more_identifier_headers_are_dropped(self) -> None:
        rows = [["Tester name", "Address", "Respondent ID", "Worker ID", "Participant #", "Interviewee",
                 "Store address", "Q1 What did you think?"],
                ["Ana Lopez", "12 Elm Street", "R-7731", "W-55", "7", "Ana L.", "Market St", "Ana liked it."]]
        s = deid.deidentify(rows, person_column="Tester name")["summary"]
        self.assertEqual(set(s["dropped_columns"]), {"Tester name", "Address", "Respondent ID", "Worker ID",
                                                     "Participant #", "Interviewee"})
        self.assertEqual(s["kept_columns"], ["Store address", "Q1 What did you think?"])

    def test_a_form_question_that_asks_for_a_name_or_address_is_dropped(self) -> None:
        rows = [["Timestamp", "Email Address", "What is your name?", "What is your home address?",
                 "Did the app work on your phone?"],
                ["2026-10-14", "ana.l@example.com", "Ana Lopez", "12 Elm Street", "Yes, Ana Lopez here, it worked."]]
        result = deid.deidentify(rows)
        s = result["summary"]
        self.assertEqual(s["person_column"], "Email Address")
        self.assertEqual(s["kept_columns"], ["Timestamp", "Did the app work on your phone?"])
        self.assertEqual(result["rows"][0][3], "Yes, P01 here, it worked.")

    def test_a_single_name_is_replaced_in_any_case(self) -> None:
        rows = [["Tester name", "Q1 What did you think?"], ["Ana Lopez", "ANA said lopez was right; ana agreed."]]
        self.assertEqual(deid.deidentify(rows)["rows"][0][2], "P01 said P01 was right; P01 agreed.")

    def test_a_name_that_is_an_everyday_word_is_replaced_only_when_capitalized(self) -> None:
        rows = [["Tester name", "Q1 What did you think?"], ["Drew Hall", "Drew said she drew a map of the hall."]]
        self.assertEqual(deid.deidentify(rows)["rows"][0][2], "P01 said she drew a map of the hall.")

    def test_address_words_stay_case_sensitive(self) -> None:
        rows = [["Tester name", "Home address", "Q1 What did you think?"],
                ["Ana Lopez", "4 Main Street", "The main screen was clear. I live on Main Street."]]
        out = deid.deidentify(rows)["rows"][0][2]
        self.assertTrue(out.startswith("The main screen was clear. I live on P01"), out)
        self.assertNotIn("Main", out)
        self.assertNotIn("Street", out)

    def test_drop_column_removes_a_column_the_headers_did_not_reveal(self) -> None:
        s = run(drop_columns=["Session start"])["summary"]
        self.assertIn("Session start", s["dropped_columns"])
        self.assertNotIn("Session start", s["kept_columns"])
        with self.assertRaises(ValueError):
            run(drop_columns=["No such column"])

    def test_out_inside_the_skills_repo_is_refused(self) -> None:
        if deid.git_root(TEST_DIR) is None:
            self.skipTest("the skill is not inside a git work tree here")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "export.csv"
            with src.open("w", encoding="utf-8", newline="") as handle:
                csv.writer(handle).writerows(ROWS)
            out = TEST_DIR / "guard-test-stripped.csv"
            printed = io.StringIO()
            with contextlib.redirect_stdout(printed):
                code = deid.main(["--csv", str(src), "--out", str(out)])
            self.assertEqual(code, 2)
            self.assertIn("outside", json.loads(printed.getvalue())["errors"][0])
            self.assertFalse(out.exists())
            self.assertFalse((TEST_DIR / "guard-test-stripped.csv.key.json").exists())

    def test_out_folder_is_created_owner_only(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "export.csv"
            with src.open("w", encoding="utf-8", newline="") as handle:
                csv.writer(handle).writerows(ROWS)
            out = Path(tmp) / "analysis" / "study-stripped.csv"
            with contextlib.redirect_stdout(io.StringIO()):
                code = deid.main(["--csv", str(src), "--out", str(out)])
            self.assertEqual(code, 0)
            self.assertEqual(stat.S_IMODE(os.stat(out.parent).st_mode), 0o700)
            self.assertTrue(out.exists())


if __name__ == "__main__":
    unittest.main()

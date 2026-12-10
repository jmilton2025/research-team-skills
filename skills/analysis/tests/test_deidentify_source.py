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


if __name__ == "__main__":
    unittest.main()

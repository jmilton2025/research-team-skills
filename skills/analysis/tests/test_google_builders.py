#!/usr/bin/env python3
"""Offline tests for the gws Sheet builder and Doc renderer (no network calls)."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path
import sys
import threading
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
    """Stands in for gws: one folder, create/batch counters, and a switchable batch failure."""
    LONG_ID = "1AbCdEfGhIjKlMnOpQrStUvWxYz0123456"

    def __init__(self) -> None:
        self.files: list[dict] = []
        self.creates = 0
        self.batches = 0
        self.fail_batch = False
        self.incomplete = False
        self.hidden: set[str] = set()
        self.on_get = None

    def __call__(self, *args, params=None, body=None):
        if args[:3] == ("drive", "files", "list"):
            return {"files": [{"id": f["id"], "appProperties": dict(f.get("appProperties") or {})}
                              for f in self.files if f["id"] not in self.hidden and not f.get("trashed")], "incompleteSearch": self.incomplete}
        if args[:3] == ("drive", "files", "get"):
            found = next((f for f in self.files if f["id"] == params["fileId"]), None)
            if found is None:
                raise builder.GwsError("gws drive files get failed: 404 File not found")
            return dict(found)
        if args[:3] == ("drive", "files", "create"):
            self.creates += 1
            new = {"id": f"{self.LONG_ID}{self.creates}", "appProperties": dict(body.get("appProperties") or {}),
                   "name": body.get("name"), "parents": list(body.get("parents") or []), "mimeType": body.get("mimeType"),
                   "trashed": False}
            self.files.append(new)
            return {"id": new["id"]}
        if args[:3] == ("sheets", "spreadsheets", "get"):
            if self.on_get:
                self.on_get()
            return {"sheets": [{"properties": {"sheetId": 0, "title": "Sheet1"}}]}
        if args[:3] == ("sheets", "spreadsheets", "batchUpdate"):
            self.batches += 1
            if self.fail_batch:
                raise builder.GwsError(f"formatting failed for https://docs.google.com/spreadsheets/d/{self.LONG_ID}/edit id {self.LONG_ID}")
            return {}
        raise AssertionError(f"unexpected gws call {args}")


class WriterSafetyTests(unittest.TestCase):
    def setUp(self) -> None:
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        # Recovery/locking unit tests isolate the upstream source check. The real
        # gate and create/readback/retry are exercised in test_source_integrity.
        from unittest.mock import patch
        upstream = patch('source_contract.source_errors', return_value=[])
        upstream.start(); self.addCleanup(upstream.stop)
        self.links = str(Path(self.tmp.name) / "links.json")
        self.fake = FakeDrive()
        self._gws, self._verify, self._save = builder.gws, builder.verify, builder.save_links
        self._lock_env = os.environ.get("CODED_OUTPUT_LOCK_DIR")
        os.environ["CODED_OUTPUT_LOCK_DIR"] = str(Path(self.tmp.name) / "locks")
        builder.gws = self.fake
        self.readback_ok = True
        self.during_readback = None

        def fake_verify(sid, packet):
            if self.during_readback:
                self.during_readback()
            return {"ok": self.readback_ok, "title": packet["title"], "spreadsheet_id": sid,
                    "url": f"https://docs.google.com/spreadsheets/d/{sid}/edit"}

        builder.verify = fake_verify

    def tearDown(self) -> None:
        builder.gws, builder.verify, builder.save_links = self._gws, self._verify, self._save
        if self._lock_env is None:
            os.environ.pop("CODED_OUTPUT_LOCK_DIR", None)
        else:
            os.environ["CODED_OUTPUT_LOCK_DIR"] = self._lock_env
        self.tmp.cleanup()

    def test_failed_batch_then_retry_makes_one_sheet(self) -> None:
        self.fake.fail_batch = True
        with self.assertRaises(builder.GwsError) as caught:
            builder.create(FIXTURE, "folder", self.links)
        self.assertNotIn(FakeDrive.LONG_ID, str(caught.exception))
        self.assertNotIn("https://", str(caught.exception))
        self.fake.fail_batch = False
        outcome = builder.create(FIXTURE, "folder", self.links)
        self.assertTrue(outcome["ok"] and outcome["resumed"])
        self.assertEqual((self.fake.creates, len(self.fake.files)), (1, 1))

    def test_unrelated_same_title_file_is_never_touched(self) -> None:
        self.fake.files = [{"id": "X" * 30, "appProperties": {}}]
        outcome = builder.create(FIXTURE, "folder", self.links)
        self.assertEqual(outcome["stage"], "title_taken")
        self.assertEqual((self.fake.creates, self.fake.batches), (0, 0))
        self.assertNotIn("X" * 30, json.dumps(builder.public_view(outcome)))

    def test_marked_file_this_run_did_not_create_is_refused(self) -> None:
        self.fake.files = [{"id": "Y" * 30, "appProperties": dict(builder.MARKER)}]
        outcome = builder.create(FIXTURE, "folder", self.links)
        self.assertEqual(outcome["stage"], "title_taken")
        self.assertEqual(self.fake.batches, 0)

    def test_incomplete_search_stops_before_creating(self) -> None:
        self.fake.incomplete = True
        with self.assertRaises(builder.GwsError):
            builder.create(FIXTURE, "folder", self.links)
        self.assertEqual(self.fake.creates, 0)

    def test_concurrent_run_is_locked_out(self) -> None:
        with builder.creation_lock("folder", FIXTURE["title"]):
            with self.assertRaises(builder.GwsError) as caught:
                builder.create(FIXTURE, "folder", self.links)
        self.assertIn("already creating", str(caught.exception))
        self.assertEqual(self.fake.creates, 0)

    def _fail_first_batch(self) -> str:
        self.fake.fail_batch = True
        with self.assertRaises(builder.GwsError):
            builder.create(FIXTURE, "folder", self.links)
        self.fake.fail_batch = False
        return self.fake.files[0]["id"]

    def test_lock_is_held_through_readback(self) -> None:
        blocked = []

        def second_writer():
            try:
                with builder.creation_lock("folder", FIXTURE["title"]):
                    blocked.append(False)
            except builder.GwsError:
                blocked.append(True)

        self.during_readback = second_writer
        self.assertTrue(builder.create(FIXTURE, "folder", self.links)["ok"])
        self.assertEqual(blocked, [True])

    def test_pending_file_is_found_by_id_when_the_listing_omits_it(self) -> None:
        first = self._fail_first_batch()
        self.fake.hidden = {first}
        outcome = builder.create(FIXTURE, "folder", self.links)
        self.assertTrue(outcome["ok"] and outcome["resumed"])
        self.assertEqual(self.fake.creates, 1)

    def test_renamed_pending_file_is_refused(self) -> None:
        self._fail_first_batch()
        self.fake.files[0]["name"] = "Someone renamed this"
        outcome = builder.create(FIXTURE, "folder", self.links)
        self.assertEqual(outcome["stage"], "receipt_changed")
        self.assertEqual((self.fake.creates, self.fake.batches), (1, 1))

    def test_confirmed_trashed_pending_file_is_set_aside(self) -> None:
        first = self._fail_first_batch()
        self.fake.files[0]["trashed"] = True
        outcome = builder.create(FIXTURE, "folder", self.links)
        self.assertTrue(outcome["ok"])
        self.assertFalse(outcome["resumed"])
        statuses = {r["id"]: r["status"] for r in builder._ledger(self.links)}
        self.assertEqual(statuses[first], "gone")

    def test_delivered_sheet_is_never_rewritten(self) -> None:
        self.assertTrue(builder.create(FIXTURE, "folder", self.links)["ok"])
        again = builder.create(FIXTURE, "folder", self.links)
        self.assertTrue(again["ok"] and again["already_delivered"])
        self.assertEqual((self.fake.creates, self.fake.batches), (1, 1))
        self.readback_ok = False
        changed = builder.create(FIXTURE, "folder", self.links)
        self.assertEqual(changed["stage"], "delivered_changed")
        self.assertEqual(self.fake.batches, 1)
        self.assertEqual(len(json.loads(Path(self.links).read_text())), 1)

    def test_failed_link_write_is_safe_to_retry(self) -> None:
        def broken(*args, **kwargs):
            raise OSError("disk full")

        builder.save_links = broken
        with self.assertRaises(OSError):
            builder.create(FIXTURE, "folder", self.links)
        self.assertEqual([r["status"] for r in builder._ledger(self.links)], ["verified"])
        builder.save_links = self._save
        outcome = builder.create(FIXTURE, "folder", self.links)
        self.assertTrue(outcome["ok"] and outcome["resumed"])
        self.assertEqual(len(json.loads(Path(self.links).read_text())), 1)
        self.assertEqual([r["status"] for r in builder._ledger(self.links)], ["verified"])

    def test_receipts_survive_concurrent_writers(self) -> None:
        threads = [threading.Thread(target=builder.record_pending, args=(self.links, "sheet", f"T{i}", "f", f"id{i}"))
                   for i in range(25)]
        for th in threads:
            th.start()
        for th in threads:
            th.join()
        self.assertEqual(len(builder._ledger(self.links)), 25)

    def test_stale_lock_from_a_crashed_run_is_cleared(self) -> None:
        import hashlib
        lock_dir = builder.lock_dir()
        lock_dir.mkdir(parents=True, exist_ok=True)
        name = hashlib.sha256(f"folder|{FIXTURE['title']}".encode()).hexdigest()[:24] + ".lock"
        (lock_dir / name).write_text("999999", encoding="utf-8")
        self.assertTrue(builder.create(FIXTURE, "folder", self.links)["ok"])

    def test_export_redacts_known_ids_and_fails_on_a_bad_sheet(self) -> None:
        short_id = "AbCdEfGhIjKlMnOpQrStUv"  # 22 characters, below the long-ID pattern
        bad = json.loads(json.dumps(FIXTURE))
        cc = next(x for x in bad["tabs"] if x["role"] == "case_coding")
        cc["rows"][0][0] = short_id
        original = builder.export_packet
        builder.export_packet = lambda sid, meta=None: bad
        out = io.StringIO()
        try:
            from contextlib import redirect_stdout
            with redirect_stdout(out):
                code = builder.main(["export", short_id, "--out", str(Path(self.tmp.name) / "export.json")])
        finally:
            builder.export_packet = original
        self.assertEqual(code, 1)
        self.assertNotIn(short_id, out.getvalue())

    def test_default_folder_is_the_researchers_own_drive(self) -> None:
        calls = []

        def fake(*args, params=None, body=None):
            calls.append(args)
            return {"id": "MyDriveRootFolder01"}

        builder.gws = fake
        self.assertEqual(builder.resolve_folder(None), "MyDriveRootFolder01")
        self.assertEqual(builder.resolve_folder("root"), "MyDriveRootFolder01")
        self.assertEqual(builder.resolve_folder("SomeProjectFolder"), "SomeProjectFolder")
        self.assertEqual(len(calls), 2)
        self.assertNotIn("MyDriveRootFolder01", builder.sanitize("folder MyDriveRootFolder01"))

    def test_links_go_to_file_and_unverified_stay_in_recovery(self) -> None:
        self.assertEqual(builder.save_links(self.links, {"ok": True, "title": "t", "spreadsheet_id": "X", "url": "u"}), "links.json")
        self.assertEqual(builder.save_links(self.links, {"ok": False, "title": "t", "spreadsheet_id": "Y", "url": "u"}), "links.recovery.json")
        self.assertEqual(len(json.loads(Path(self.links).read_text())), 1)

    def test_timeout_and_readback_errors_print_no_ids(self) -> None:
        import subprocess
        folder = "1zwFAKEfolderIDthatIsLong_abcdefgh"
        original = builder.subprocess.run

        def boom(cmd, **kwargs):
            raise subprocess.TimeoutExpired(cmd=cmd, timeout=180)

        builder.subprocess.run = boom
        try:
            with self.assertRaises(builder.GwsError) as caught:
                self._gws("drive", "files", "list", params={"q": f"'{folder}' in parents"})
        finally:
            builder.subprocess.run = original
        self.assertNotIn(folder, str(caught.exception))
        view = builder.public_view({"ok": False, "readback_errors": [f"cell holds {folder}"], "spreadsheet_id": folder})
        self.assertNotIn(folder, json.dumps(view))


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
    TITLE = "[TEST] Smart Swaps findings"

    @staticmethod
    def _para(text: str, link: str | None = None, split: bool = False, heading: bool = False, shaded: bool = True) -> dict:
        runs = []
        if link and "Coded Sheet" in text:
            before, after = text.split("Coded Sheet", 1)
            label = [{"content": "Coded ", "textStyle": {"link": {"url": link}}}, {"content": "Sheet", "textStyle": {"link": {"url": link}}}] \
                if split else [{"content": "Coded Sheet", "textStyle": {"link": {"url": link}}}]
            runs = ([{"content": before}] if before else []) + label + [{"content": after + "\n"}]
        else:
            runs = [{"content": text + "\n"}]
        style_ = {"namedStyleType": "HEADING_2" if heading else "NORMAL_TEXT"}
        if heading and shaded:
            style_["shading"] = {"backgroundColor": {"color": {}}}
        return {"paragraph": {"paragraphStyle": style_, "elements": [{"textRun": r} for r in runs]}}

    def _doc(self, blocks: list | None = None, shaded: int | None = None, link: str | None = "same", split: bool = False) -> dict:
        blocks = blocks if blocks is not None else renderer.expected_blocks(self.MARKDOWN, self.SHEET)
        url = self.SHEET if link == "same" else link
        content, bands = [], 0
        for kind, value in blocks:
            if kind == "band":
                content.append(self._para(value, heading=True, shaded=shaded is None or bands < shaded))
                bands += 1
            elif kind == "p":
                content.append(self._para(value, link=url, split=split))
            else:
                content.append({"table": {"tableRows": [{"tableCells": [
                    {"content": [self._para(cell)]} for cell in row]} for row in value]}})
                content.append(self._para("\u00a0"))
        return {"title": self.TITLE, "body": {"content": content}}

    def _check(self, doc: dict, sheet_url: str | None = "same") -> dict:
        return renderer.verify(doc, self.TITLE, self.MARKDOWN, self.SHEET if sheet_url == "same" else sheet_url)

    def test_masthead_bands_runins_and_table(self) -> None:
        page = renderer.markdown_to_html(self.MARKDOWN, self.SHEET)
        self.assertEqual(page.count("<h2"), 3)
        self.assertIn("font-size:18pt", page)
        self.assertIn(f">Support</b> {EM}", page)
        self.assertIn(f'href="{self.SHEET}"', page)

    def test_complete_doc_verifies(self) -> None:
        self.assertTrue(self._check(self._doc())["ok"], self._check(self._doc()))

    def test_missing_finding_fails_readback(self) -> None:
        blocks = [b for b in renderer.expected_blocks(self.MARKDOWN, self.SHEET) if b != ("p", "1 \u00b7 Swap was found without help")]
        checks = self._check(self._doc(blocks))
        self.assertFalse(checks["ok"])
        self.assertFalse(checks["blocks_match"])

    def test_one_shaded_band_or_lost_link_fails(self) -> None:
        self.assertFalse(self._check(self._doc(shaded=1))["ok"])
        self.assertFalse(self._check(self._doc(link=None))["ok"])

    def test_changed_table_cell_fails_even_with_an_extra_matching_row(self) -> None:
        blocks = renderer.expected_blocks(self.MARKDOWN, self.SHEET)
        i = next(n for n, (kind, _) in enumerate(blocks) if kind == "table")
        rows = [list(r) for r in blocks[i][1]]
        rows[1][1] = "0 of 2 participants"
        rows.append(["Extra row", "1 of 2 participants"])
        blocks[i] = ("table", rows)
        checks = self._check(self._doc(blocks))
        self.assertFalse(checks["ok"])
        self.assertEqual(checks["first_mismatch"]["block"], i + 1)

    def test_swapped_table_cells_fail(self) -> None:
        blocks = renderer.expected_blocks(self.MARKDOWN, self.SHEET)
        i = next(n for n, (kind, _) in enumerate(blocks) if kind == "table")
        rows = [list(r) for r in blocks[i][1]]
        rows[1] = rows[1][::-1]
        blocks[i] = ("table", rows)
        self.assertFalse(self._check(self._doc(blocks))["ok"])

    def test_wrong_url_on_the_coded_sheet_link_fails(self) -> None:
        checks = self._check(self._doc(link="https://example.com/wrong"))
        self.assertFalse(checks["sheet_link_ok"])

    def test_coded_sheet_split_across_runs_passes(self) -> None:
        self.assertTrue(self._check(self._doc(split=True))["ok"])

    def test_sheet_url_is_required(self) -> None:
        self.assertFalse(self._check(self._doc(link=None), sheet_url=None)["sheet_link_ok"])
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            md = Path(tmp) / "findings.md"
            md.write_text(self.MARKDOWN, encoding="utf-8")
            outcome = renderer.create(str(md), self.TITLE, "folder", None, str(Path(tmp) / "links.json"))
            self.assertEqual(outcome["stage"], "validate")
            md.write_text(self.MARKDOWN.replace("[Coded Sheet]", "Coded Sheet: not created"), encoding="utf-8")
            unlinked = renderer.create(str(md), self.TITLE, "folder", self.SHEET, str(Path(tmp) / "links.json"))
        self.assertEqual(unlinked["stage"], "validate")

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

    def _files(self, src: Path) -> list[str]:
        return [str(src / "session-P01.txt"), str(src / "session-P02.txt")]

    def _sheet(self, tmp: Path) -> str:
        sheet = tmp / "sheet.json"
        sheet.write_text(json.dumps(FIXTURE), encoding="utf-8")
        return str(sheet)

    def test_whole_words_in_order(self) -> None:
        self.assertFalse(check_quotes.found_in("safe", check_quotes.normalize("Is this one unsafe for me?")))
        text = check_quotes.normalize("I opened the recipe, hit add all, then took out the soy sauce.")
        self.assertFalse(check_quotes.found_in("took out the soy sauce ... I opened the recipe", text))
        self.assertTrue(check_quotes.found_in("I opened the recipe ... took out the soy sauce", text))

    def test_quote_credited_to_the_wrong_participant_fails(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = self._sources(Path(tmp))
            doc = Path(tmp) / "findings.md"
            doc.write_text('**Quote** \u2014 "I didn\'t have to search for anything." \u2014 Participant S-P02 (E03)\n', encoding="utf-8")
            result = check_quotes.run(self._sheet(Path(tmp)), str(doc), self._files(src))
        self.assertTrue(any("not S-P02" in m["reason"] for m in result["missing"]), result)

    def test_quotation_split_over_lines_fails(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = self._sources(Path(tmp))
            doc = Path(tmp) / "findings.md"
            doc.write_text('Said "I didn\'t have to\nsearch for anything." (E03)\n', encoding="utf-8")
            result = check_quotes.run(self._sheet(Path(tmp)), str(doc), self._files(src))
        self.assertFalse(result["ok"])
        self.assertTrue(any("unbalanced" in m["reason"] for m in result["missing"]), result)

    def test_sources_must_be_listed_files(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = self._sources(Path(tmp))
            with self.assertRaises(ValueError):
                check_quotes.run(None, None, [str(src)])

    def test_evidence_quotes_resolve_to_their_own_source(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = self._sources(Path(tmp))
            sheet = Path(tmp) / "sheet.json"
            sheet.write_text(json.dumps(FIXTURE), encoding="utf-8")
            self.assertTrue(check_quotes.run(str(sheet), None, self._files(src))["ok"])
            moved = json.loads(json.dumps(FIXTURE))
            ev = next(x for x in moved["tabs"] if x["role"] == "evidence")
            next(r for r in ev["rows"] if r[0] == "E04")[2] = "session-P01.txt"
            sheet.write_text(json.dumps(moved), encoding="utf-8")
            result = check_quotes.run(str(sheet), None, self._files(src))
        self.assertFalse(result["ok"])
        self.assertEqual([m["where"] for m in result["missing"]], ["Evidence E04"])

    def test_draft_in_the_source_folder_cannot_verify_itself(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = self._sources(Path(tmp))
            doc = src / "findings.md"
            doc.write_text('**Quote** \u2014 "Swaps made dinner twice as fast for me." \u2014 Participant S-P01 (E03)\n', encoding="utf-8")
            result = check_quotes.run(None, str(doc), self._files(src) + [str(doc)])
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
            result = check_quotes.run(None, str(doc), self._files(src))
        self.assertEqual(result["missing"][0]["reason"], "a quotation of 4+ words needs its Evidence ID")

    def _run_with(self, files: dict[str, str], doc: str | None = None, sheet: dict | None = None) -> dict:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "sources"
            src.mkdir()
            for name, text in files.items():
                (src / name).write_text(text, encoding="utf-8")
            sheet_path = Path(tmp) / "sheet.json"
            sheet_path.write_text(json.dumps(sheet or FIXTURE), encoding="utf-8")
            doc_path = None
            if doc is not None:
                doc_path = Path(tmp) / "findings.md"
                doc_path.write_text(doc, encoding="utf-8")
            return check_quotes.run(str(sheet_path), str(doc_path) if doc_path else None, [str(src / n) for n in files])

    P01 = "[00:19:58] P01: I didn't have to search for anything.\n"

    def test_moderator_turn_is_not_participant_speech(self) -> None:
        result = self._run_with({
            "session-P01.txt": self.P01,
            "session-P02.txt": "[00:16:40] Moderator: Is this one actually safe if you have a nut allergy?\n[00:16:50] P02: Not sure.\n",
        })
        self.assertFalse(result["ok"])
        self.assertEqual([m["where"] for m in result["missing"]], ["Evidence E04"])
        self.assertIn("said by Moderator, not S-P02", result["missing"][0]["reason"])

    def test_another_participants_turn_fails(self) -> None:
        result = self._run_with({
            "session-P01.txt": self.P01,
            "session-P02.txt": "[00:16:40] P03: Is this one actually safe if you have a nut allergy?\n",
        })
        self.assertIn("said by P03, not S-P02", result["missing"][0]["reason"])

    def test_unlabelled_source_is_unverified(self) -> None:
        result = self._run_with({
            "session-P01.txt": self.P01,
            "session-P02.txt": "Is this one actually safe if you have a nut allergy?\n",
        })
        self.assertFalse(result["ok"])
        self.assertEqual(result["missing"], [])
        self.assertEqual([u["where"] for u in result["unverified"]], ["Evidence E04"])
        self.assertIn("no speaker label", result["unverified"][0]["reason"])

    def test_quote_across_two_turns_is_unverified(self) -> None:
        result = self._run_with({
            "session-P01.txt": self.P01,
            "session-P02.txt": "[00:16:40] P02: Is this one actually safe\n[00:16:42] Moderator: if you have a nut allergy?\n",
        })
        self.assertIn("more than one speaker turn", result["unverified"][0]["reason"])

    def test_continuation_lines_stay_with_their_speaker(self) -> None:
        result = self._run_with({
            "session-P01.txt": self.P01,
            "session-P02.txt": "[00:16:40] P02: Is this one actually safe\nif you have a nut allergy?\n",
        })
        self.assertTrue(result["ok"], result)

    def test_generic_participant_label_needs_a_file_named_for_the_case(self) -> None:
        ok = self._run_with({
            "session-P01.txt": self.P01,
            "session-P02.txt": "Participant: Is this one actually safe if you have a nut allergy?\n",
        })
        self.assertTrue(ok["ok"], ok)
        moved = json.loads(json.dumps(FIXTURE))
        next(r for r in next(x for x in moved["tabs"] if x["role"] == "evidence")["rows"] if r[0] == "E04")[2] = "all-sessions.txt"
        unsure = self._run_with({
            "session-P01.txt": self.P01,
            "all-sessions.txt": "Participant: Is this one actually safe if you have a nut allergy?\n",
        }, sheet=moved)
        self.assertEqual([u["where"] for u in unsure["unverified"]], ["Evidence E04"])

    def test_speaker_label_formats(self) -> None:
        def label(line: str) -> str | None:
            match = check_quotes.LABELLED_LINE.match(line)
            return (match.group("voice") or match.group("label")) if match else None
        self.assertEqual(label("[00:19:58] P01: hi"), "P01")
        self.assertEqual(label("P01 (00:19:58): hi"), "P01 (00:19:58)")
        self.assertEqual(label("Moderator (R1): ok"), "Moderator (R1)")
        self.assertEqual(label("<v P02>text"), "P02")
        self.assertIsNone(label("So I said: fine"))
        self.assertIsNone(label("00:01:02.000 --> 00:01:04.000"))
        moved = json.loads(json.dumps(FIXTURE))
        next(r for r in next(x for x in moved["tabs"] if x["role"] == "evidence")["rows"] if r[0] == "E04")[2] = "session-P02.vtt"
        vtt = self._run_with({
            "session-P01.txt": self.P01,
            "session-P02.vtt": "WEBVTT\n\n1\n00:16:40.000 --> 00:16:44.000\n<v P02>Is this one actually safe\n\n2\n00:16:44.000 --> 00:16:46.000\nif you have a nut allergy?\n",
        }, sheet=moved)
        self.assertTrue(vtt["ok"], vtt)

    def test_csv_record_and_field(self) -> None:
        moved = json.loads(json.dumps(FIXTURE))
        next(r for r in next(x for x in moved["tabs"] if x["role"] == "evidence")["rows"] if r[0] == "E04")[2] = "diary.csv"
        good = "Participant,Entry,Moderator note\nS-P02,Is this one actually safe if you have a nut allergy?,asked twice\n"
        self.assertTrue(self._run_with({"session-P01.txt": self.P01, "diary.csv": good}, sheet=moved)["ok"])
        note = "Participant,Entry,Moderator note\nS-P02,unsure,Is this one actually safe if you have a nut allergy?\n"
        result = self._run_with({"session-P01.txt": self.P01, "diary.csv": note}, sheet=moved)
        self.assertIn("Moderator note", result["missing"][0]["reason"])
        other = "Participant,Entry\nS-P03,Is this one actually safe if you have a nut allergy?\n"
        result = self._run_with({"session-P01.txt": self.P01, "diary.csv": other}, sheet=moved)
        self.assertIn("S-P03", result["missing"][0]["reason"])

    def test_csv_record_comes_from_the_source_data_row(self) -> None:
        moved = json.loads(json.dumps(FIXTURE))
        next(r for r in next(x for x in moved["tabs"] if x["role"] == "evidence")["rows"] if r[0] == "E04")[2] = "export.csv"
        group = next(x for x in moved["tabs"] if x["role"] == "group")
        next(r for r in group["rows"] if r[0] == "S-P02")[1] = "2"
        banner = "SIMULATED DATA - not real\nTester ID,Q4 Verbal\n"
        right = banner + "T-1,fine\nT-2,Is this one actually safe if you have a nut allergy?\n"
        self.assertTrue(self._run_with({"session-P01.txt": self.P01, "export.csv": right}, sheet=moved)["ok"])
        wrong = banner + "T-1,Is this one actually safe if you have a nut allergy?\nT-2,fine\n"
        result = self._run_with({"session-P01.txt": self.P01, "export.csv": wrong}, sheet=moved)
        self.assertIn("source record 1", result["missing"][0]["reason"])

    def test_doc_may_name_the_participant_part_of_the_case_key(self) -> None:
        result = self._run_with(self.SOURCES, doc='"I didn\'t have to search for anything." Participant P01 (E03)\n')
        self.assertTrue(result["ok"], result)
        result = self._run_with(self.SOURCES, doc='"I didn\'t have to search for anything." Participant P02 (E03)\n')
        self.assertFalse(result["ok"])

    def test_doc_quote_must_cite_a_verbatim_row(self) -> None:
        files = {
            "session-P01.txt": "[00:06:20] Observation: Found Swap on first scan of the ingredient list, unaided.\n" + self.P01,
            "session-P02.txt": "[00:16:40] P02: Is this one actually safe if you have a nut allergy?\n",
        }
        result = self._run_with(files, doc='She "Found Swap on first scan" (E01).\n')
        self.assertTrue(any("E01 is observed_description" in m["reason"] for m in result["missing"]), result)

    def test_doc_quote_attribution_follows_the_source_turn(self) -> None:
        files = {
            "session-P01.txt": "[00:19:58] Moderator: I didn't have to search for anything.\n",
            "session-P02.txt": "[00:16:40] P02: Is this one actually safe if you have a nut allergy?\n",
        }
        result = self._run_with(files, doc='"I didn\'t have to search for anything." Participant S-P01 (E03)\n')
        self.assertTrue(any(m["where"].startswith("Doc line") and "said by Moderator" in m["reason"] for m in result["missing"]), result)

    SOURCES = {
        "session-P01.txt": "[00:19:58] P01: I didn't have to search for anything.\n",
        "session-P02.txt": "[00:16:40] P02: Is this one actually safe if you have a nut allergy?\n",
    }

    def test_evidence_id_before_the_quote(self) -> None:
        result = self._run_with(self.SOURCES, doc='Participant S-P01 (E03): "I didn\'t have to search for anything."\n')
        self.assertTrue(result["ok"], result)

    def test_evidence_id_in_the_next_table_cell(self) -> None:
        result = self._run_with(self.SOURCES, doc='| Participant S-P01 | "I didn\'t have to search for anything." | E03 |\n')
        self.assertTrue(result["ok"], result)

    def test_speaker_named_before_the_quote_must_match(self) -> None:
        result = self._run_with(self.SOURCES, doc='Participant S-P02 said "I didn\'t have to search for anything." (E03)\n')
        self.assertTrue(any("not S-P02" in m["reason"] for m in result["missing"]), result)

    def test_two_quotes_in_one_sentence_keep_their_own_speakers(self) -> None:
        doc = ('Participant S-P01 said "I didn\'t have to search for anything." (E03), while Participant S-P02 asked '
               '"Is this one actually safe if you have a nut allergy?" (E04)\n')
        result = self._run_with(self.SOURCES, doc=doc)
        self.assertTrue(result["ok"], result)

    Q02 = "Is this one actually safe if you have a nut allergy?"

    def test_note_or_lowercase_role_ends_the_participant_turn(self) -> None:
        for label in ("Moderator note:", "moderator:", "interviewer:", "[Moderator note]",
                      "[Moderator note:", "[00:16:40] moderator notes:", "P02 (moderator):"):
            with self.subTest(label=label):
                line = f"{label} {self.Q02}" + ("]" if label == "[Moderator note:" else "")
                result = self._run_with({**self.SOURCES, "session-P02.txt": f"P02: Not sure.\n{line}\n"})
                self.assertEqual([m["where"] for m in result["missing"]], ["Evidence E04"], result)

    def test_explicit_participant_turn_restores_ownership_after_note(self) -> None:
        transcript = f"P02: Hello.\nModerator note: distracted\nrespondent: {self.Q02}\n"
        result = self._run_with({**self.SOURCES, "session-P02.txt": transcript})
        self.assertTrue(result["ok"], result)

    def test_inline_bracketed_moderator_note_is_not_speech(self) -> None:
        result = self._run_with({**self.SOURCES, "session-P02.txt": f"P02: Not sure. [Moderator note: {self.Q02}]\n"})
        self.assertFalse(result["ok"], result)

        result = self._run_with({**self.SOURCES, "session-P02.txt": f"P02: Wait. [Moderator note: pause] {self.Q02}\n"})
        self.assertTrue(result["ok"], result)

    def test_rerun_reads_current_speaker_in_same_source_file(self) -> None:
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            src = self._sources(Path(tmp))
            sheet, files = self._sheet(Path(tmp)), self._files(src)
            self.assertTrue(check_quotes.run(sheet, None, files)["ok"])
            (src / "session-P02.txt").write_text(f"Moderator: {self.Q02}\n", encoding="utf-8")
            result = check_quotes.run(sheet, None, files)
            self.assertFalse(result["ok"], result)

    @staticmethod
    def _sheet_for_e04(source: str) -> dict:
        sheet = json.loads(json.dumps(FIXTURE))
        evidence = next(t for t in sheet["tabs"] if t["role"] == "evidence")
        next(r for r in evidence["rows"] if r[0] == "E04")[2] = source
        return sheet

    def test_numeric_record_and_explicit_case_id_must_agree(self) -> None:
        sheet = self._sheet_for_e04("export.tsv")
        group = next(t for t in sheet["tabs"] if t["role"] == "group")
        group["rows"][1][1] = "1"
        for header, owner, mention, ok in (
            ("Participant ID", "P02", "P03", True), ("Case key", "S-P02", "P03", True),
            ("Tester ID", "T-9402", "P03", True), ("Participant ID", "recruit-879", "P03", True),
            ("Participant ID", "P03", "S-P02", False), ("Case key", "G2-P02", "P02", False),
            ("\ufeffParticipant ID", "P03", "P02", False), ("ParticipantID", "P03", "P02", False),
            ("Session ID", "P03", "P02", False), ("Participant", "Participant P03", "P02", False),
        ):
            with self.subTest(header=header, owner=owner):
                tsv = f"{header}\tMentioned peer\tAnswer\n{owner}\t{mention}\t{self.Q02}\n"
                result = self._run_with({"session-P01.txt": self.P01, "export.tsv": tsv}, sheet=sheet)
                self.assertEqual(result["ok"], ok, result)
                if not ok:
                    self.assertIn(owner.split()[-1], result["missing"][0]["reason"])

    def test_answer_cell_cannot_establish_record_ownership(self) -> None:
        sheet = self._sheet_for_e04("export.csv")
        csv = f"Participant,Favorite speaker,Answer\nP03,S-P02,{self.Q02}\n"
        result = self._run_with({"session-P01.txt": self.P01, "export.csv": csv}, sheet=sheet)
        self.assertFalse(result["ok"], result)
        self.assertIn("P03", result["missing"][0]["reason"])

    def test_generic_turn_file_must_not_name_a_different_full_case(self) -> None:
        for stem, ok in (("G2-P02", False), ("session-G2-P02", False), ("G2-P02-transcript", False),
                         ("S-P02", True), ("session-S-P02", True), ("interview_P02", True), ("P02-notes", True),
                         ("diary-P02", True), ("notes-P02", True)):
            with self.subTest(stem=stem):
                name = stem + ".txt"
                sheet = self._sheet_for_e04(name)
                result = self._run_with({"session-P01.txt": self.P01, name: f"Participant: {self.Q02}\n"}, sheet=sheet)
                self.assertEqual(result["ok"], ok, result)

    def test_short_speaker_label_does_not_override_contradictory_full_filename(self) -> None:
        sheet = self._sheet_for_e04("G2-P02.txt")
        files = {"session-P01.txt": self.P01, "G2-P02.txt": f"P02: {self.Q02}\n"}
        result = self._run_with(files, sheet=sheet)
        self.assertFalse(result["ok"], result)

    def test_csv_platform_or_observation_is_never_participant_speech(self) -> None:
        sheet = self._sheet_for_e04("export.csv")
        for column in ("Platform result", "Observation", "Observer notes", "Observed behavior", "platform_result"):
            with self.subTest(column=column):
                csv = f"Case key,Q1 verbal,{column}\nS-P02,Nothing else,{self.Q02}\n"
                result = self._run_with({"session-P01.txt": self.P01, "export.csv": csv}, sheet=sheet)
                self.assertFalse(result["ok"], result)
                self.assertIn(column, result["missing"][0]["reason"])

    def test_stem_fallback_only_when_source_reference_omits_extension(self) -> None:
        for reference, ok in (("session-P02", True), ("session-P02.vtt", False)):
            with self.subTest(reference=reference):
                sheet = self._sheet_for_e04(reference)
                result = self._run_with(self.SOURCES, sheet=sheet)
                self.assertEqual(result["ok"], ok, result)
                if not ok:
                    self.assertIn(reference, result["missing"][0]["reason"])

    def test_comments_hide_only_the_comment_not_visible_quotes(self) -> None:
        hidden = '<!-- a hidden "mistake\nParticipant P02 said "fake" --> '
        for visible, ok in (('Participant P01 said "search" (E03).', True),
                            ('Participant P02 said "search" (E03).', False)):
            with self.subTest(visible=visible):
                result = self._run_with(self.SOURCES, hidden + visible)
                self.assertEqual(result["ok"], ok, result)
                self.assertEqual(result["checked"], 3, result)
                if not ok:
                    self.assertEqual(result["missing"][0]["where"], "Doc line 2")
        result = self._run_with(self.SOURCES, '<!-- ignore --> Participant P02 said "search" (E03).')
        self.assertFalse(result["ok"], result)

    def _selection_sheet(self, cell: str, lens: str = "unmoderated", ledger: bool = False) -> dict:
        sheet = json.loads(json.dumps(FIXTURE))
        sheet["lens"] = lens
        if not ledger:
            sheet["tabs"] = [t for t in sheet["tabs"] if t["role"] != "evidence"]
        group = next(t for t in sheet["tabs"] if t["role"] == "group")
        group["rows"][1][group["header"].index("Q1 · What stands out most")] = cell
        return sheet

    def test_selection_requires_exact_usable_choice_in_the_cited_cell(self) -> None:
        doc = 'Participant S-P02, Q1: selected "No"'
        for cell, ok in (("Selected / typed response: No", True), ("No", True),
                         ("[No response]", False), ("Selected / typed response: [No response]", False),
                         ("Selected / typed response: No preference", False), ("Said: No", False),
                         ("Observed: No", False), ("Paraphrase: No", False)):
            with self.subTest(cell=cell):
                result = self._run_with(self.SOURCES, doc, self._selection_sheet(cell))
                self.assertEqual(result["ok"], ok, result)
        for bad_doc in (doc.replace("S-P02", "S-P01"), doc.replace("Q1", "Q9"),
                        doc.replace("selected", "explained"), doc.replace('"No"', '"[No response]"')):
            with self.subTest(doc=bad_doc):
                result = self._run_with(self.SOURCES, bad_doc, self._selection_sheet("Selected / typed response: No"))
                self.assertFalse(result["ok"], result)

    def test_selection_exception_is_only_for_counts_only_studies(self) -> None:
        for lens, ledger in (("unmoderated", True), ("usability", False), ("usability", True)):
            with self.subTest(lens=lens, ledger=ledger):
                sheet = self._selection_sheet("Selected / typed response: No", lens, ledger)
                if ledger:  # Tab presence, not the number of verbatim rows, defines the route.
                    next(t for t in sheet["tabs"] if t["role"] == "evidence")["rows"] = []
                result = self._run_with(self.SOURCES, 'Participant S-P02, Q1: selected "No"', sheet)
                self.assertFalse(result["ok"], result)
                self.assertIn("Evidence ID", result["missing"][0]["reason"])

    def test_credited_short_quote_needs_its_own_id_but_ui_label_does_not(self) -> None:
        for doc, ok in (('Participant S-P01 said "search".', False), ('"search" — Participant P01.', False),
                        ('| Participant S-P01 | "search" |', False), ('"search" — P01.', False), ('Participant P01 said "search" (E03).', True),
                        ('The label reads "search".', True), ('The participant clicked "search".', True),
                        ('Participant Alice said "search".', False), ('The label reads "invented".', False),
                        ('"search" (E03), while Participant P02 said "safe".', False)):
            with self.subTest(doc=doc):
                result = self._run_with(self.SOURCES, doc)
                self.assertEqual(result["ok"], ok, result)
                if not ok and "Participant" in doc:
                    self.assertIn("Evidence ID", result["missing"][0]["reason"])

    def test_adjacent_speaker_cells_and_post_citation_credits_must_agree(self) -> None:
        for template in ('| Participant CASE | "search" | E03 |', '| "search" (E03) | Participant CASE |',
                         '| "search" | E03 | Participant CASE |', '| CASE | "search" | E03 |', '| "search" | Participant CASE | E03 |',
                         '"search" (E03) — Participant CASE.', 'Participant S-P01: "search" (E03) — Participant CASE.'):
            for case in ("S-P01", "S-P02"):
                with self.subTest(template=template, case=case):
                    result = self._run_with(self.SOURCES, template.replace("CASE", case))
                    self.assertEqual(result["ok"], case == "S-P01", result)
                    if case != "S-P01":
                        self.assertIn("not S-P02", result["missing"][0]["reason"])

    def test_neighboring_quotes_keep_independent_credits_and_citations(self) -> None:
        examples = ('| Participant P01 | "search" | E03 | Participant P02 | "safe" | E04 |',
                    '"search" (E03) — Participant P01; "safe" (E04) — Participant P02.',
                    'Participant P01 (E03): "search"; Participant P02 (E04): "safe".',
                    '(E03) Participant P01 said "search", and (E04) Participant P02 said "safe".',
                    'Participant P01 (E03): "search" Participant P02 (E04): "safe".')
        for doc in examples:
            with self.subTest(doc=doc):
                self.assertTrue(self._run_with(self.SOURCES, doc)["ok"])
                result = self._run_with(self.SOURCES, doc.replace("Participant P02", "Participant P01"))
                self.assertEqual([(m["text"], "not P01" in m["reason"]) for m in result["missing"]],
                                 [("safe", True)], result)

    def test_consecutive_leading_ids_do_not_become_trailing_ids(self) -> None:
        doc = '(E03) "search" (E04) "safe"'
        self.assertEqual([q[2] for q in check_quotes.doc_quotes(doc)], ["E03", "E04"])
        self.assertTrue(self._run_with(self.SOURCES, doc)["ok"])

    def test_conflicting_citations_on_one_quote_do_not_silently_pick_a_winner(self) -> None:
        doc = 'Participant P01 (E03): "search" | E04 |'
        result = self._run_with(self.SOURCES, doc)
        self.assertFalse(result["ok"], result)
        self.assertIn("conflicting Evidence IDs", result["missing"][0]["reason"])

    def test_visible_quote_containing_pipe_is_still_checked(self) -> None:
        doc = '| Participant P01 | "made up | text" | E03 |'
        result = self._run_with(self.SOURCES, doc)
        self.assertEqual([m["text"] for m in result["missing"]], ["made up | text"], result)

    def test_credit_is_not_borrowed_from_a_separate_sentence(self) -> None:
        for doc, ok in (('Participant P01 said "search". Evidence E03 was coded separately.', False),
                        ('Participant P02 left. Participant P01 said "search" (E03).', True)):
            with self.subTest(doc=doc):
                result = self._run_with(self.SOURCES, doc)
                self.assertEqual(result["ok"], ok, result)

    def test_ellipsis_alone_cannot_supply_participant_speech(self) -> None:
        result = self._run_with(self.SOURCES, 'Participant P01: "…" (E03).')
        self.assertFalse(result["ok"], result)

    def test_ellipsis_and_curly_quotes(self) -> None:
        text = check_quotes.normalize("I opened the recipe, hit add all, then took out the soy sauce.")
        self.assertTrue(check_quotes.found_in(check_quotes.strip_outer_quotes("\u201cI opened the recipe \u2026 took out the soy sauce\u201d"), text))
        self.assertFalse(check_quotes.found_in("I removed the soy sauce", text))


if __name__ == "__main__":
    unittest.main()

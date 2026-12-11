"""Offline regressions for publication recovery and gws request size."""
from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import test_google_builders as helpers

builder = helpers.builder


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.links = str(Path(tmp.name) / 'links.json')
        self.fake = helpers.FakeDrive()
        self.packet = helpers.FIXTURE
        self.readback_ok = True
        for p in (patch('source_contract.source_errors', return_value=[]),
                  patch.object(builder, 'gws', self.fake),
                  patch.object(builder, 'lock_dir', return_value=Path(tmp.name) / 'locks'),
                  patch.object(builder, 'verify', side_effect=self.readback)):
            p.start()
            self.addCleanup(p.stop)

    def readback(self, sid, packet):
        return {'ok': self.readback_ok, 'title': packet['title'], 'spreadsheet_id': sid, 'url': 'mock-link'}

    def create(self):
        return builder.create(self.packet, 'folder', self.links)

    def test_legacy_verified_link_pending_receipt_never_rewrites(self):
        first = self.create()
        builder.set_status(self.links, first['spreadsheet_id'], builder.PENDING)
        self.readback_ok = False  # a person edited it after verification
        for _ in range(2):
            self.assertEqual(self.create().get('stage'), 'delivered_changed')
            self.assertEqual(self.fake.batches, 1)

    def test_missing_gws_or_inaccessible_file_never_retires_receipt(self):
        self.create()
        for error in ('gws not found; install Gohan', '404 File not found'):
            with self.subTest(error=error), patch.object(builder, 'gws', side_effect=builder.GwsError(error)):
                with self.assertRaises(builder.GwsError):
                    self.create()
                self.assertEqual(builder._ledger(self.links)[0]['status'], 'verified')
        self.assertTrue(self.create()['already_delivered'])
        self.assertEqual(self.fake.batches, 1)

    def test_missing_receipt_directory_does_not_orphan_a_created_file(self):
        self.links = str(Path(self.links).parent / 'private-subfolder' / 'links.json')
        self.assertTrue(self.create()['ok'])
        self.assertTrue(self.create()['already_delivered'])
        self.assertEqual(self.fake.creates, 1)

    def test_verified_receipt_before_link_failure_is_read_only_on_repeat(self):
        with patch.object(builder, 'save_links', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                self.create()
        self.assertEqual(builder._ledger(self.links)[0]['status'], 'verified')
        for _ in range(2):
            self.assertTrue(self.create()['already_delivered'])
        self.assertEqual(self.fake.batches, 1)


class ExportTests(unittest.TestCase):
    @staticmethod
    def read_worksheet(rows):
        def fake(*args, params):
            if args[-2:] == ("spreadsheets", "get"):
                return {"sheets": [{"properties": {"title": "Start here"}}]}
            return {"values": [["Label", "Text"]] + rows}
        with patch.object(builder, 'gws', side_effect=fake):
            return builder.export_packet('test')

    def test_hyphenated_or_explicit_lens_survives_export_without_meta(self):
        for description, lens in [('Diary check-in, three households', 'diary_checkin'),
                                  ('Meal usability study, unmoderated lens, n=12', 'unmoderated')]:
            with self.subTest(description=description):
                self.assertEqual(self.read_worksheet([['Study', description]])['lens'], lens)

    def test_export_keeps_internal_blank_rows(self):
        packet = self.read_worksheet([['Study', 'Interview'], [], ['Status', 'TEST RUN']])
        self.assertEqual(packet['tabs'][0]['rows'][1], ['', ''])


class BatchSizeTests(unittest.TestCase):
    def test_large_batch_reconstructs_every_cell_including_wide_rows(self):
        # Includes a wide row and long Unicode values. One original argv exceeds 1 MiB.
        value = {'userEnteredValue': {'stringValue': 'é' * 700}}
        rows = [{'values': [value] * m} for m in [180] + [12] * 80]
        fill = {'updateCells': {'start': {'sheetId': 3, 'rowIndex': 4, 'columnIndex': 2}, 'rows': rows,
                                'fields': 'userEnteredValue'}}
        structure = {'addSheet': {'properties': {'sheetId': 3, 'title': 'Test'}}}
        seen, sequence = {}, []
        for batch in builder.request_batches([structure, fill], 48000):
            self.assertLessEqual(len(builder.encode_body({'requests': batch}).encode()), 48000)
            for req in batch:
                sequence.append(next(iter(req)))
                if 'updateCells' not in req:
                    continue
                upd = req['updateCells']
                start = upd['start']
                self.assertEqual(start['sheetId'], 3)
                self.assertEqual(upd['fields'], 'userEnteredValue')
                for i, row in enumerate(upd['rows'], start['rowIndex']):
                    for j, cell in enumerate(row['values'], start['columnIndex']):
                        self.assertNotIn((i, j), seen)
                        seen[i, j] = cell
        self.assertEqual(sequence[0], 'addSheet')
        self.assertGreater(len(sequence), 2)
        self.assertEqual(seen, {(i, j): v for i, r in enumerate(rows, 4) for j, v in enumerate(r['values'], 2)})

    def test_oversized_indivisible_cell_refused_before_any_drive_write(self):
        packet = copy.deepcopy(helpers.FIXTURE)
        packet['tabs'][0]['rows'][0][1] += '漢' * 49000
        with patch('source_contract.source_errors', return_value=[]), patch.object(builder, 'gws') as call:
            with self.assertRaisesRegex(builder.GwsError, 'cell|connector'):
                builder.create(packet, 'folder', 'unused.json')
            call.assert_not_called()


if __name__ == '__main__':
    unittest.main()

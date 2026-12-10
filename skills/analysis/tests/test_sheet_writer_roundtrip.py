"""Offline create/recover/export round trip through the Sheet writer's CLI."""

import copy
import io
import json
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from test_google_builders import FIXTURE, FakeDrive, builder, sc


def moderate_packet():
    """51 copies of the synthetic pilot: 102 coded cases, plus 51 unfinished."""
    packet = copy.deepcopy(FIXTURE)
    tabs = {tab['role']: tab for tab in packet['tabs']}
    for role in ('group', 'case_coding', 'evidence'):
        # Namespace each participant and evidence ID, including in filenames and citations.
        tabs[role]['rows'] = [
            [re.sub(r'\b([PE])(\d{2})\b', rf'\g<1>{block:02d}\2', cell) for cell in row]
            for block in range(51) for row in tabs[role]['rows']
        ]
    summaries = {'Study': 'Simulated usability study, 153 sessions (102 usable)',
                 'Coding': 'Synthetic coding, codebook v1; 102 cases',
                 'Sessions source': '153 simulated session transcripts'}
    for row in tabs['start_here']['rows']:
        if row[0] in summaries:
            row[1] = summaries[row[0]]
    tabs['decision_audit']['rows'][0][1:4] = [
        '51 of 102 usable sessions found Swap unaided', '51 needed a hint; 51 unfinished',
        'Synthetic repetitions, not independent observations',
    ]
    return sc.fill_support(packet)


class SheetTransport(FakeDrive):
    """One native Sheet. Only emitted batch writes populate the grids read by values.get."""

    def __init__(self):
        super().__init__()
        self.order = [0]
        self.titles = {0: 'Sheet1'}
        self.grids = {0: []}
        self.batch_sizes = []
        self.value_reads = []

    def __call__(self, *args, params=None, body=None):
        if args[:2] == ('drive', 'files'):
            return super().__call__(*args, params=params, body=body)
        if args[:2] != ('sheets', 'spreadsheets') or params['spreadsheetId'] != self.files[0]['id']:
            raise AssertionError(f'unexpected Sheet call: {args}, {params}')
        if args[2:] == ('get',):
            return {'properties': {'title': self.files[0]['name']}, 'sheets': [
                {'properties': {'sheetId': sid, 'title': self.titles[sid]}} for sid in self.order]}
        if args[2:] == ('values', 'get'):
            by_range = {"'" + title.replace("'", "''") + "'": sid for sid, title in self.titles.items()}
            sid = by_range[params['range']]
            self.value_reads.append(self.titles[sid])
            return {'values': self.grids[sid]}
        if args[2:] != ('batchUpdate',):
            raise AssertionError(f'unexpected Sheet operation: {args}')
        self.batch_sizes.append(len(builder.encode_body(body).encode('utf-8')))
        if len(self.batch_sizes) == 2:  # Reject the whole second batch; the first stays applied.
            raise builder.GwsError('injected second batch failure')
        for request in body['requests']:
            self.apply(*next(iter(request.items())))
        return {}

    def apply(self, kind, op):
        if kind == 'addSheet':
            props = op['properties']
            sid = props['sheetId']
            if sid in self.grids or props['title'] in self.titles.values():
                raise AssertionError('new tab conflicts with an existing tab ID or title')
            self.order.insert(props['index'], sid)
            self.titles[sid] = props['title']
            self.grids[sid] = []
        elif kind == 'updateSheetProperties':
            props = op['properties']
            self.titles[props['sheetId']] = props['title']
        elif kind == 'deleteSheet':
            sid = op['sheetId']
            self.order.remove(sid)
            del self.titles[sid], self.grids[sid]
        elif kind == 'updateSpreadsheetProperties':
            self.files[0]['name'] = op['properties']['title']
        elif kind == 'updateCells':
            start = op['start']
            grid = self.grids[start['sheetId']]
            col = start['columnIndex']
            for r, row in enumerate(op['rows'], start['rowIndex']):
                while len(grid) <= r:
                    grid.append([])
                values = [cell['userEnteredValue']['stringValue'] for cell in row['values']]
                grid[r].extend([''] * (col - len(grid[r])))
                grid[r][col:col + len(values)] = values
        elif kind not in ('updateDimensionProperties', 'addConditionalFormatRule'):
            raise AssertionError(f'unexpected batch request: {kind}')


class SheetWriterRoundTripTests(unittest.TestCase):
    def cli(self, *args, expected=0):
        with redirect_stdout(io.StringIO()) as output:
            code = builder.main([str(arg) for arg in args])
        self.assertEqual(code, expected, output.getvalue())
        return json.loads(output.getvalue())

    def test_partial_batch_retry_delivers_exact_sheet_then_only_reads(self):
        packet = moderate_packet()
        check = sc.lint_sheet(packet)
        self.assertTrue(check.ok, check.errors)
        self.assertEqual(check.counts['cases_coded'], 102)
        whole = {'requests': builder.build_requests(packet, [{'sheetId': 0, 'title': 'Sheet1'}])}
        self.assertGreater(len(builder.encode_body(whole).encode('utf-8')), 1024**2)

        transport = SheetTransport()
        with tempfile.TemporaryDirectory() as tmp, patch('source_contract.source_errors', return_value=[]), \
             patch.object(builder, 'gws', transport), \
             patch.object(builder, 'lock_dir', return_value=Path(tmp) / 'locks'), \
             patch.object(builder, '_KNOWN_IDS', set()):
            source, links, exported = (Path(tmp) / name for name in ('input.json', 'links.json', 'export.json'))
            source.write_text(json.dumps(packet), encoding='utf-8')
            create = ('create', source, '--folder', 'test-folder', '--links-out', links)

            failed = self.cli(*create, expected=2)
            self.assertIn('injected second batch failure', failed['errors'][0])
            self.assertEqual(len(transport.batch_sizes), 2)
            self.assertTrue(any(transport.grids.values()), 'first batch must have written cells')
            self.assertFalse(links.exists(), 'partial Sheet must not have a delivery link')
            receipt, = json.loads(links.with_suffix('.recovery.json').read_text(encoding='utf-8'))
            sid = receipt['id']
            self.assertEqual(receipt['status'], builder.PENDING)

            recovered = self.cli(*create)
            self.assertTrue(recovered['resumed'])
            self.assertFalse(recovered['already_delivered'])
            self.assertTrue(recovered['readback_matches'])
            self.assertGreater(len(transport.batch_sizes) - 2, 1)
            self.assertLessEqual(max(transport.batch_sizes), builder.BATCH_BYTES)
            self.assertEqual([f['id'] for f in transport.files], [sid])
            # Export skips blank rows. Check physical positions too, so a gap at a
            # batch boundary cannot disappear during readback normalization.
            for tab_id, tab in zip(transport.order, packet['tabs']):
                grid = transport.grids[tab_id]
                expected = [tab['header'], *tab['rows']]
                self.assertEqual(len(grid), len(expected), f"physical row count: {tab['name']}")
                for n, (row, wanted) in enumerate(zip(grid, expected), 1):
                    self.assertEqual(row, wanted, f"{tab['name']} row {n}")
            self.cli('export', sid, '--out', exported)
            self.assertEqual(json.loads(exported.read_text(encoding='utf-8')), packet)
            verified = self.cli('verify', sid, source)
            self.assertEqual(verified['readback_counts'], check.counts)
            delivery, = json.loads(links.read_text(encoding='utf-8'))
            self.assertEqual(delivery['status'], 'verified')
            self.assertEqual(delivery['spreadsheet_id'], sid)
            self.assertEqual(delivery['url'], f'https://docs.google.com/spreadsheets/d/{sid}/edit')

            batches = len(transport.batch_sizes)
            transport.value_reads.clear()
            self.assertTrue(self.cli(*create)['already_delivered'])
            self.assertEqual(transport.value_reads, [t['name'] for t in packet['tabs']])
            self.assertEqual(len(transport.batch_sizes), batches)
            self.assertEqual(transport.creates, 1)
            self.assertEqual(json.loads(links.read_text(encoding='utf-8')), [delivery])


if __name__ == '__main__':
    unittest.main()

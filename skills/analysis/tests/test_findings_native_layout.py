"""Native findings layout regressions. Synthetic labels only; no credentials or Drive I/O."""
from copy import deepcopy
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import render_findings_doc as renderer


SHEET = 'https://example.test/coded'
TITLE = 'Layout sample'
COLORS = {'P0': 'BA0239', 'P1': 'FF7009', 'P2': '666666', 'Guardrail': '003D29'}
PRIORITIES = [['Priority', 'Action', 'Confidence basis'], *[[level, 'P1', 'Review'] for level in COLORS]]
LABELS = [['Label', 'Comment'], ['P0', 'No accent here']]
HEADING = 'Sample 🧭 heading'
MARKDOWN = '\n'.join(['## Findings', '### ' + HEADING, '**Support** — Example.',
                      *['| ' + ' | '.join(row) + ' |' for row in PRIORITIES], '',
                      *['| ' + ' | '.join(row) + ' |' for row in LABELS],
                      '**Links** — [Coded Sheet]'])


def foreground(hex_rgb):
    # Like the API, omit zero components and round float32 values.
    channels = [int(hex_rgb[i:i + 2], 16) for i in (0, 2, 4)]
    return {'color': {'rgbColor': {k: round(v / 255, 7) for k, v in zip(('red', 'green', 'blue'), channels) if v}}}


def fixed(width):
    return {'widthType': 'FIXED_WIDTH', 'width': {'magnitude': width, 'unit': 'PT'}}


def native_fixture():
    """Independently construct Docs-shaped styles, split runs, UTF-16 offsets and a link."""
    pos = 1

    def para(runs, name='NORMAL_TEXT'):
        nonlocal pos
        start = pos
        elements = []
        for text, style in runs:
            end = pos + len(text.encode('utf-16-le')) // 2
            elements.append({'startIndex': pos, 'endIndex': end, 'textRun': {
                'content': text, 'textStyle': {'weightedFontFamily': {'fontFamily': 'DM Sans'},
                                               **({'bold': True} if name.startswith('HEADING_') else {}), **style}}})
            pos = end
        style = {'namedStyleType': name}
        if name.startswith('HEADING_'):
            style.update(keepWithNext=True, keepLinesTogether=True)
        if name == 'HEADING_2':
            style['shading'] = {'backgroundColor': foreground('003D29')}
        return {'startIndex': start, 'endIndex': pos, 'paragraph': {'paragraphStyle': style, 'elements': elements}}

    def table(rows, widths, priority=False):
        nonlocal pos
        start = pos
        pos += 1
        result = []
        for r, row in enumerate(rows):
            pos += 1
            cells = []
            for c, text in enumerate(row):
                cell_start = pos
                pos += 1
                if r and c == 0 and priority:
                    fmt = {'bold': True, 'foregroundColor': foreground(COLORS[text])}
                    runs = [(text[:1], deepcopy(fmt)), (text[1:], deepcopy(fmt)), ('\n', {})]
                else:
                    runs = [(text + '\n', {'bold': True} if r == 0 else {})]
                cells.append({'startIndex': cell_start, 'content': [para(runs)], 'endIndex': pos})
            result.append({'tableCells': cells})
        return {'startIndex': start, 'endIndex': pos, 'table': {'columns': len(widths), 'rows': len(rows),
                'tableStyle': {'tableColumnProperties': [fixed(w) for w in widths]}, 'tableRows': result}}

    body = [para([('Findings\n', {})], 'HEADING_2'), para([(HEADING + '\n', {})], 'HEADING_3'),
            para([('Support', {'bold': True}), (' — Example.\n', {})]), table(PRIORITIES, [80, 194, 194], True),
            para([('\u00a0\n', {})]), table(LABELS, [80, 388]),
            para([('Links', {'bold': True}), (' — ', {}), ('Coded Sheet', {'link': {'url': SHEET}}), ('\n', {})])]
    return {'documentId': 'sample', 'title': TITLE, 'body': {'content': body}, 'documentStyle': {
        'pageSize': {'width': {'magnitude': 612, 'unit': 'PT'}},
        'marginLeft': {'magnitude': 72, 'unit': 'PT'}, 'marginRight': {'magnitude': 72, 'unit': 'PT'}}}


class NativeLayoutTests(unittest.TestCase):
    def delivery(self, doc, state='delivered'):
        with TemporaryDirectory() as tmp:
            md = Path(tmp) / 'sample.md'
            md.write_text(MARKDOWN, encoding='utf-8')
            with (patch.dict(os.environ, {'CODED_OUTPUT_LOCK_DIR': str(Path(tmp) / 'locks')}),
                  patch.object(renderer, 'claim_or_create', return_value=('sample', state, {})),
                  patch.object(renderer, 'gws', side_effect=lambda *args, **kw: doc if args[-1] == 'get' else {}) as api):
                result = renderer.create(str(md), TITLE, 'sample-folder', SHEET, str(Path(tmp) / 'links.json'))
        return result, [c.args[-1] for c in api.call_args_list]

    def test_native_batch_fixes_every_expected_range_without_coloring_lookalikes(self):
        doc = native_fixture()
        body = doc['body']['content']
        # Only the native indices locate labels correctly after the astral character.
        for _ in range(2):
            ops = renderer.band_requests(doc)
            cols = [(u['tableStartLocation']['index'], u['columnIndices'], u['tableColumnProperties'], u['fields'])
                    for op in ops if (u := op.get('updateTableColumnProperties'))]
            self.assertEqual(cols, [(body[i]['startIndex'], [c], fixed(w), 'widthType,width') for i, widths in
                                    [(3, [80, 194, 194]), (5, [80, 388])] for c, w in enumerate(widths)])
            keeps = {u['range']['startIndex'] for op in ops if (u := op.get('updateParagraphStyle'))
                     and u['paragraphStyle'].get('keepWithNext') and 'keepWithNext' in u['fields']}
            self.assertEqual(keeps, {b['startIndex'] for b in body[:2]})
            painted = {}
            for op in ops:
                u = op.get('updateTextStyle', {})
                color = u.get('textStyle', {}).get('foregroundColor')
                if color and 'foregroundColor' in u['fields'] and u['range']['startIndex'] >= body[3]['startIndex']:
                    channels = color['color']['rgbColor']
                    code = ''.join(f'{round(255 * channels.get(k, 0)):02X}' for k in ('red', 'green', 'blue'))
                    for ix in range(u['range']['startIndex'], u['range']['endIndex']):
                        painted[ix] = code
            expected = {}
            for level, row in zip(COLORS, body[3]['table']['tableRows'][1:]):
                elements = row['tableCells'][0]['content'][0]['paragraph']['elements']
                expected.update(dict.fromkeys(range(elements[0]['startIndex'], elements[-1]['startIndex']), COLORS[level]))
            self.assertEqual(painted, expected)

    def test_priority_lookup_does_not_collapse_an_internal_space_to_make_a_code(self):
        doc = native_fixture()
        cell = doc['body']['content'][3]['table']['tableRows'][1]['tableCells'][0]
        runs = cell['content'][0]['paragraph']['elements']
        runs.insert(1, {'textRun': {'content': ' '}})  # Visible text is now "P 0", not "P0".
        for request in renderer.band_requests(doc):
            op = request.get('updateTextStyle')
            if op and 'foregroundColor' in op['textStyle']:  # re-applying bold is fine; coloring a look-alike is not
                self.assertFalse(cell['startIndex'] <= op['range']['startIndex'] < cell['endIndex'])

    def test_pilot_summary_allocates_more_room_to_prose_and_fits_the_page(self):
        import style_instacart_green as style
        for width in (468, 504):
            widths = style.findings_column_widths(['Signal', 'Support', 'Weakest dimension', 'Validation question'], width)
            self.assertEqual(len(widths), 4)
            self.assertAlmostEqual(sum(widths), width)
            self.assertEqual(widths[0], 80)
            self.assertLess(widths[1], min(widths[2:]))

    def test_native_print_gate_fails_the_original_boundary_and_accepts_the_repeat(self):
        md = '## Signals\n### First signal\n**Support** — Another example.\n### Second signal\n**Support** — Distinct evidence starts here.'
        first = 'Signals\nFirst signal\nSupport — Another example.\n'
        heading = 'Second\nsignal'
        evidence = 'Support — Distinct evidence starts here.'
        for _ in range(2):
            for printed in (first + heading + '\f' + evidence, first + heading,
                            evidence + '\n' + first + heading + '\f' + evidence):
                self.assertFalse(renderer.printed_heading_check(md, printed)['ok'])
            passed = renderer.printed_heading_check(md, first + '\f' + heading + '\n' + evidence + '\f')
            self.assertTrue(passed['ok'], passed)
            self.assertEqual(passed['heading_pages'], [1, 1, 2])
            self.assertFalse(renderer.printed_heading_check(md, first + heading + '\n' + evidence)['ok'])
            with_blank = renderer.printed_heading_check(md, first + '\f\f' + heading + '\n' + evidence + '\f')
            self.assertEqual(with_blank['heading_pages'], [1, 1, 3])

    def test_conformant_delivery_and_read_only_repeat(self):
        for state in ('created', 'delivered'):
            result, calls = self.delivery(native_fixture(), state)
            self.assertTrue(result['ok'], result)
            self.assertEqual(calls, ['get', 'batchUpdate', 'get'] if state == 'created' else ['get'])

    def test_writer_requires_layout_even_if_a_connector_omits_document_id(self):
        doc = native_fixture()
        del doc['documentId']
        doc['body']['content'][1]['paragraph']['paragraphStyle'].pop('keepWithNext')
        result, _ = self.delivery(doc)
        self.assertFalse(result['ok'])
        self.assertFalse(result['verify']['native_layout']['ok'])

    def test_failed_readback_never_delivers_and_never_repairs_an_already_delivered_doc(self):
        for defect in ('equal-width', 'missing-widths', 'wrong-unit', 'wrong-second-width', 'black-label',
                       'swapped-color', 'unkept-band', 'unkept-heading', 'downgraded-heading', 'blank-after',
                       'explicit-break', 'break-before', 'terminal-heading'):
            doc = native_fixture()
            body = doc['body']['content']
            cols = body[3]['table']['tableStyle']['tableColumnProperties']
            runs = body[3]['table']['tableRows'][2]['tableCells'][0]['content'][0]['paragraph']['elements']
            if defect == 'equal-width': cols[:] = [fixed(156)] * 3
            if defect == 'missing-widths': cols.clear()
            if defect == 'wrong-unit': cols[0]['width']['unit'] = 'PX'
            if defect == 'wrong-second-width': cols[1] = fixed(80)
            if defect == 'black-label': runs[1]['textRun']['textStyle'].pop('foregroundColor')
            if defect == 'swapped-color': runs[1]['textRun']['textStyle']['foregroundColor'] = foreground('BA0239')
            if defect == 'unkept-band': body[0]['paragraph']['paragraphStyle'].pop('keepWithNext')
            if defect == 'unkept-heading': body[1]['paragraph']['paragraphStyle']['keepWithNext'] = False
            if defect == 'downgraded-heading': body[1]['paragraph']['paragraphStyle']['namedStyleType'] = 'NORMAL_TEXT'
            if defect == 'blank-after': body.insert(2, deepcopy(body[4]))
            if defect == 'explicit-break': body[2]['paragraph']['elements'].insert(0, {'pageBreak': {}})
            if defect == 'break-before': body[2]['paragraph']['paragraphStyle']['pageBreakBefore'] = True
            if defect == 'terminal-heading': body[-1]['paragraph']['paragraphStyle'].update(namedStyleType='HEADING_3', keepWithNext=True, keepLinesTogether=True)
            for state in ('created', 'delivered', 'delivered'):
                with self.subTest(defect=defect, state=state):
                    result, calls = self.delivery(doc, state)
                    self.assertFalse(result['ok'])
                    self.assertEqual(result['stage'], 'verify' if state == 'created' else 'delivered_changed')
                    if state == 'delivered': self.assertEqual(calls, ['get'])


if __name__ == '__main__':
    unittest.main()

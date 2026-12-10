"""Release regressions found in the P17 QA: Doc table parsing, Appendix link position, unfilled
skeleton links and short Sheet IDs in printed output. Expected values are written out by hand,
never derived from the code under test."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import test_google_builders as helpers

renderer = helpers.renderer
builder = helpers.builder

SHEET = 'https://docs.google.com/spreadsheets/d/test/edit'
PLAN = 'https://example.test/plan'


def run(text, url=None):
    return {'textRun': {'content': text, 'textStyle': {'link': {'url': url}} if url else {}}}


def para(*runs):
    return {'paragraph': {'elements': list(runs)}}


def cell(text):
    return {'content': [{'paragraph': {'elements': [{'textRun': {'content': text + '\n'}}]}}]}


def table_doc(rows):
    table = {'tableRows': [{'tableCells': [cell(c) for c in row]} for row in rows]}
    return {'title': 'T', 'body': {'content': [{'table': table}]}}


class TableParsingTests(unittest.TestCase):
    TABLE = '| Group | Result |\n|---|---|\n|  | 2 of 3 |\n| A \\| B | 1 of 3 |'

    def test_empty_edge_cells_are_real_cells(self):
        self.assertEqual(renderer._cells('||2 of 3|'), ['', '2 of 3'])
        self.assertEqual(renderer._cells('| | x | |'), ['', 'x', ''])
        self.assertEqual(renderer._cells('| a | b |'), ['a', 'b'])
        self.assertEqual(renderer._cells('|---|---|'), ['---', '---'])

    def test_escaped_pipe_is_text_not_a_column_break(self):
        self.assertEqual(renderer._cells('| A \\| B | 2 of 3 |'), ['A | B', '2 of 3'])

    def test_approved_rows_keep_the_empty_first_cell_and_the_pipe(self):
        self.assertEqual(renderer.expected_blocks(self.TABLE),
                         [('table', [['Group', 'Result'], ['', '2 of 3'], ['A | B', '1 of 3']])])

    def test_readback_rejects_a_shifted_row_and_accepts_the_right_one(self):
        shifted = table_doc([['Group', 'Result'], ['2 of 3'], ['A | B', '1 of 3']])
        right = table_doc([['Group', 'Result'], ['', '2 of 3'], ['A | B', '1 of 3']])
        self.assertFalse(renderer.verify(shifted, 'T', self.TABLE)['blocks_match'])
        self.assertTrue(renderer.verify(right, 'T', self.TABLE)['blocks_match'])

    def test_preview_table_has_two_columns_per_row(self):
        page = renderer.markdown_to_html(self.TABLE)
        self.assertEqual(page.count('<td'), 6)  # 3 rows x 2 columns
        self.assertIn('A | B', page)


class AppendixLinkTests(unittest.TestCase):
    MD = '**Links** — [Coded Sheet] · [Research plan](' + PLAN + ')'

    def doc(self, appendix_url):
        return {'title': 'Findings', 'body': {'content': [
            para(run('Summary says '), run('Coded Sheet', SHEET), run(' somewhere in the body.\n')),
            para(run('Links — '), run('Coded Sheet', appendix_url), run(' · '),
                 run('Research plan', PLAN), run('\n'))]}}

    def test_link_on_the_appendix_line_passes(self):
        check = renderer.sheet_link_check(self.doc(SHEET), self.MD, SHEET)
        self.assertTrue(check['appendix_linked'])

    def test_right_url_in_body_prose_does_not_cover_an_unlinked_appendix(self):
        check = renderer.sheet_link_check(self.doc(None), self.MD, SHEET)
        self.assertFalse(check['appendix_linked'])
        self.assertFalse(check['ok'])

    def test_wrong_url_on_the_appendix_line_fails(self):
        check = renderer.sheet_link_check(self.doc('https://example.test/other'), self.MD, SHEET)
        self.assertFalse(check['ok'])


class UnfilledLinkTests(unittest.TestCase):
    def test_bare_skeleton_labels_are_found(self):
        md = '**Links** — [Coded Sheet] · [Project folder] · [Research plan]'
        self.assertEqual(renderer.unfilled_links(md), ['Project folder', 'Research plan'])

    def test_linked_labels_comments_and_explicit_markers_are_fine(self):
        md = ('<!-- [Project folder] -->\n**Links** — [Coded Sheet] · [Research plan](' + PLAN + ')'
              ' · [Unavailable transcript]')
        self.assertEqual(renderer.unfilled_links(md), [])

    def test_create_refuses_before_touching_drive(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(renderer, 'claim_or_create') as claim:
            md = Path(tmp) / 'findings.md'
            md.write_text('**Links** — [Coded Sheet] · [Project folder]', encoding='utf-8')
            result = renderer.create(str(md), 'Findings', 'folder', SHEET, str(Path(tmp) / 'links.json'))
            self.assertFalse(result['ok'])
            self.assertEqual(result['stage'], 'validate')
            self.assertIn('[Project folder]', result['errors'][0])
            claim.assert_not_called()


class ShortSheetIdTests(unittest.TestCase):
    SHORT = 'Ab12Cd3'  # 7 characters, below the old 8-character floor

    def setUp(self):
        self.saved = set(builder._KNOWN_IDS)
        builder._KNOWN_IDS.clear()
        self.addCleanup(lambda: (builder._KNOWN_IDS.clear(), builder._KNOWN_IDS.update(self.saved)))
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def printed(self, argv, **patched):
        out = io.StringIO()
        with patch.multiple(builder, **patched), redirect_stdout(out):
            code = builder.main(argv)
        return code, out.getvalue()

    def test_export_error_never_prints_a_short_id(self):
        boom = RuntimeError('cannot read ' + self.SHORT)
        code, text = self.printed(['export', self.SHORT, '--out', str(Path(self.tmp.name) / 'x.json')],
                                  export_packet=lambda sid, meta=None: (_ for _ in ()).throw(boom))
        self.assertNotEqual(code, 0)
        self.assertNotIn(self.SHORT, text)

    def test_verify_error_never_prints_a_short_id(self):
        packet = Path(self.tmp.name) / 'p.json'
        packet.write_text('{}', encoding='utf-8')
        boom = RuntimeError('cannot read ' + self.SHORT)
        code, text = self.printed(['verify', self.SHORT, str(packet)],
                                  verify=lambda sid, pkt: (_ for _ in ()).throw(boom))
        self.assertNotEqual(code, 0)
        self.assertNotIn(self.SHORT, text)

    def test_short_ids_match_whole_tokens_only(self):
        builder._KNOWN_IDS.add('ab')
        self.assertEqual(builder.sanitize('table ab done'), 'table [id] done')

    def test_the_default_my_drive_word_is_not_an_id(self):
        builder.remember_id('root')
        self.assertEqual(builder.sanitize('default folder root'), 'default folder root')


if __name__ == '__main__':
    unittest.main()

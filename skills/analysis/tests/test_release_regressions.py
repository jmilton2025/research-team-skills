"""Release regressions found in the P17 QA: Doc table parsing, Appendix link position, unfilled
skeleton links and short Sheet IDs in printed output. Expected values are written out by hand,
never derived from the code under test."""
import copy
import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

TESTS = Path(__file__).resolve().parent
sys.path.insert(0, str(TESTS.parent / 'scripts'))

import analysis_contract as ac  # noqa: E402
import deidentify_source as deid  # noqa: E402
import test_findings_native_layout as native  # noqa: E402
import test_google_builders as helpers  # noqa: E402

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


class WriterStateTests(unittest.TestCase):
    """AN-29/30/31/32/37 ('needs a check'): each scenario reproduced against the fake Drive."""
    setUp = helpers.WriterSafetyTests.setUp
    tearDown = helpers.WriterSafetyTests.tearDown

    def lock_file(self):
        directory = builder.lock_dir()
        directory.mkdir(parents=True, exist_ok=True)
        name = hashlib.sha256(f"folder|{helpers.FIXTURE['title']}".encode()).hexdigest()[:24] + '.lock'
        return directory / name

    def create(self, links=None):
        return builder.create(helpers.FIXTURE, 'folder', links or self.links)

    def test_an_empty_lock_file_from_a_crash_does_not_block_a_retry(self):
        self.lock_file().write_text('')  # crashed between creating the lock and writing its PID
        self.assertTrue(self.create()['ok'])

    def test_a_held_lock_is_never_taken_over_whatever_the_file_says(self):
        with builder.creation_lock('folder', helpers.FIXTURE['title']):
            self.lock_file().write_text('999999')  # a dead-looking PID inside a live lock
            with self.assertRaises(builder.GwsError):
                self.create()
            self.assertTrue(self.lock_file().exists())
        self.assertEqual(self.fake.creates, 0)

    def test_a_failed_first_receipt_never_leads_to_a_second_file(self):
        with patch.object(builder, 'record_pending', side_effect=OSError('disk full')):
            with self.assertRaises(OSError):
                self.create()
        again = self.create()
        self.assertEqual(again['stage'], 'title_taken')
        self.assertEqual(self.fake.creates, 1)

    def test_a_different_links_file_cannot_make_a_duplicate(self):
        self.assertTrue(self.create()['ok'])
        again = self.create(str(Path(self.tmp.name) / 'other-links.json'))
        self.assertEqual(again['stage'], 'title_taken')
        self.assertEqual(self.fake.creates, 1)

    def test_a_trashed_delivered_sheet_is_not_silently_replaced(self):
        self.assertTrue(self.create()['ok'])
        self.fake.files[0]['trashed'] = True
        again = self.create()
        self.assertFalse(again['ok'])
        self.assertEqual(again['stage'], 'delivered_trashed')
        self.assertEqual(self.fake.creates, 1)
        self.assertEqual(len(json.loads(Path(self.links).read_text())), 1)

    def test_an_exact_retry_leaves_the_link_and_receipt_files_untouched(self):
        self.assertTrue(self.create()['ok'])
        records = json.loads(Path(self.links).read_text())
        records[0]['note'] = 'added by hand'
        Path(self.links).write_text(json.dumps(records, indent=2), encoding='utf-8')
        links_before = Path(self.links).read_bytes()
        receipts_before = builder.recovery_path(self.links).read_bytes()
        again = self.create()
        self.assertTrue(again['ok'] and again['already_delivered'])
        self.assertEqual(Path(self.links).read_bytes(), links_before)
        self.assertEqual(builder.recovery_path(self.links).read_bytes(), receipts_before)


class CounterOnlyEvidenceGuideTests(unittest.TestCase):
    """AN-38: the worked selection item in the packet guide stays complete."""

    def test_the_worked_example_has_every_required_field(self):
        guide = (TESTS.parent / 'references' / 'delivery-routing.md').read_text(encoding='utf-8')
        block = guide.split('```json\n', 1)[1].split('\n```', 1)[0]
        item = json.loads(block)
        required = {'id', 'task', 'participant_id', 'source', 'source_locator', 'evidence_origin', 'evidence_kind',
                    'attribution_certainty', 'claim_status', 'scope_status', 'text_representation', 'evidence_text'}
        self.assertEqual(required - set(item), set())
        self.assertEqual((item['text_representation'], item['evidence_kind']), ('selection', 'selection'))


class SkillStructureTests(unittest.TestCase):
    """Release checklist gate 1: the skill's shape stays installable and readable."""
    ROOT = TESTS.parent

    def markdown_files(self):
        return [self.ROOT / 'SKILL.md', *sorted((self.ROOT / 'references').glob('*.md'))]

    def test_skill_md_is_lean_and_its_description_says_when_to_use_it(self):
        text = (self.ROOT / 'SKILL.md').read_text(encoding='utf-8')
        self.assertLessEqual(len(text.splitlines()), 500)
        front = text.split('---', 2)[1]
        description = [ln for ln in front.splitlines() if ln.startswith('description:')][0][len('description:'):].strip()
        self.assertTrue(description.startswith('Use when'))
        self.assertLessEqual(len(description), 1024)

    def test_every_relative_link_resolves(self):
        import re
        broken = []
        for path in self.markdown_files():
            for target in re.findall(r'\]\(([^)#\s]+)(?:#[^)]*)?\)', path.read_text(encoding='utf-8')):
                if not re.match(r'(https?:|mailto:)', target) and not (path.parent / target).resolve().exists():
                    broken.append((path.name, target))
        self.assertEqual(broken, [])

    def test_every_reference_file_is_linked_from_somewhere(self):
        import re
        names = {p.name for p in (self.ROOT / 'references').glob('*.md')}
        everything = ' '.join(p.read_text(encoding='utf-8') for p in self.markdown_files())
        unlinked = sorted(n for n in names if not re.search(r'\]\((?:\.\./)?(?:references/)?' + re.escape(n), everything))
        self.assertEqual(unlinked, [])


class ContractAgreementTests(unittest.TestCase):
    """AN-01 / AN-12 / AN-13: the files that state the privacy contract and the delivery default must agree."""
    SKILL = TESTS.parent
    REPO = TESTS.parents[2]

    def test_every_statement_of_deidentify_first_names_the_transcript_exception(self):
        for path in (self.SKILL / 'SKILL.md', self.SKILL / 'references' / 'quality-gates.md', self.REPO / 'INSTALL.md'):
            text = path.read_text(encoding='utf-8').lower()
            with self.subTest(file=path.name):
                self.assertIn('transcript', text)
                self.assertIn('as written', text)

    def test_nothing_still_says_files_go_to_a_confirmed_folder(self):
        paths = [self.REPO / 'INSTALL.md', self.SKILL / 'SKILL.md', *sorted((self.SKILL / 'references').glob('*.md')),
                 self.SKILL / 'scripts' / 'build_coded_sheet.py', self.SKILL / 'scripts' / 'render_findings_doc.py']
        stale = [p.name for p in paths
                 if any(phrase in p.read_text(encoding='utf-8').lower()
                        for phrase in ('confirmed folder', 'confirmed project folder', 'same confirmed'))]
        self.assertEqual(stale, [])


class CsvQuoteFieldTests(unittest.TestCase):
    """AN-33: right participant, wrong field (Q2 text cited as Q1) must not verify."""
    _run_with = helpers.QuoteCheckTests._run_with
    P01 = helpers.QuoteCheckTests.P01
    QUOTE = 'Is this one actually safe if you have a nut allergy?'

    def sheet(self):
        moved = json.loads(json.dumps(helpers.FIXTURE))
        row = next(r for r in next(x for x in moved['tabs'] if x['role'] == 'evidence')['rows'] if r[0] == 'E04')
        row[2], row[3] = 'export.csv', 'record 2 · Q1 Verbal'
        next(r for r in next(x for x in moved['tabs'] if x['role'] == 'group')['rows'] if r[0] == 'S-P02')[1] = '2'
        return moved

    def csv(self, q1, q2):
        return f'Case key,Source row,Q1 Verbal,Q2 Verbal\nS-P01,1,fine,fine\nS-P02,2,{q1},{q2}\n'

    def test_the_cited_field_must_hold_the_quote(self):
        files = lambda text: {'session-P01.txt': self.P01, 'export.csv': text}
        self.assertTrue(self._run_with(files(self.csv(self.QUOTE, 'fine')), sheet=self.sheet())['ok'])
        wrong = self._run_with(files(self.csv('fine', self.QUOTE)), sheet=self.sheet())
        self.assertFalse(wrong['ok'])
        self.assertTrue(wrong['missing'])


class DocNormalizationTests(unittest.TestCase):
    """AN-39 / AN-41 / AN-43: title '#', cut-off cells and the fixed 'at a glance' labels."""

    def test_a_markdown_h1_title_is_just_the_title(self):
        self.assertEqual(renderer.expected_blocks('# [TEST] Smart Swaps findings\n\nBody line.'),
                         [('p', '[TEST] Smart Swaps findings'), ('p', 'Body line.')])
        self.assertNotIn('# [TEST]', renderer.markdown_to_html('# [TEST] Smart Swaps findings'))

    def test_a_section_band_keeps_its_hashes(self):
        self.assertEqual(renderer.expected_blocks('## Findings'), [('band', 'Findings')])

    def test_every_way_of_typing_an_at_a_glance_label_renders_the_same(self):
        for label in renderer.GLANCE_LABELS:
            forms = [label, f'**{label}**', f'### {label}', f'# {label}']
            with self.subTest(label=label):
                pages = {renderer.markdown_to_html(f) for f in forms}
                blocks = {json.dumps(renderer.expected_blocks(f)) for f in forms}
                self.assertEqual(len(pages), 1)
                self.assertEqual(blocks, {json.dumps([('p', label)])})

    def test_unclosed_parenthesis_in_a_table_cell_is_caught(self):
        cut = '| Signal | Confidence |\n|---|---|\n| Swap found | Low: cross-case support (base 2 |'
        whole = '| Signal | Confidence |\n|---|---|\n| Swap found | Low: cross-case support (base 2) |'
        self.assertEqual(renderer.cut_off_cells(cut), ['Low: cross-case support (base 2'])
        self.assertEqual(renderer.cut_off_cells(whole), [])

    def test_create_refuses_a_cut_off_cell_before_touching_drive(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(renderer, 'claim_or_create') as claim:
            md = Path(tmp) / 'findings.md'
            md.write_text('| Signal | Confidence |\n|---|---|\n| A | Low (base 2 |\n\n'
                          '**Links** — [Coded Sheet]', encoding='utf-8')
            result = renderer.create(str(md), 'Findings', 'folder', SHEET, str(Path(tmp) / 'links.json'))
            self.assertFalse(result['ok'])
            self.assertIn('cut off', result['errors'][0])
            claim.assert_not_called()


class DocFontTests(unittest.TestCase):
    """AN-10: the read-back must catch a Doc whose text is not in DM Sans (the import keeps it today)."""

    def test_no_style_request_changes_the_font_family(self):
        # Live finding: Google's HTML import keeps DM Sans and bold, and any family update clears bold (it cannot be
        # restored on a heading afterwards). So the style pass must never send one.
        for request in renderer.band_requests(native.native_fixture()):
            op = request.get('updateTextStyle')
            if op:
                self.assertNotIn('weightedFontFamily', op['textStyle'])
                self.assertNotIn('weightedFontFamily', op['fields'])

    def test_readback_fails_when_the_import_dropped_the_font(self):
        doc = native.native_fixture()
        self.assertEqual(renderer.native_layout_check(doc, native.MARKDOWN, native.SHEET)['font_runs_off'], 0)
        run = doc['body']['content'][2]['paragraph']['elements'][0]['textRun']  # the 'Support' paragraph
        del run['textStyle']['weightedFontFamily']
        check = renderer.native_layout_check(doc, native.MARKDOWN, native.SHEET)
        self.assertFalse(check['ok'])
        self.assertEqual(check['font_runs_off'], 1)
        self.assertIn('not in DM Sans', ' '.join(check['errors']))


class DocBoldTests(unittest.TestCase):
    """Found in the live run: the first version of the font fix un-bolded the whole Doc. The read-back now checks bold
    on section bands, headings, table headers and run-in labels, so that can never pass silently."""

    def test_readback_fails_when_a_label_or_band_lost_its_bold(self):
        doc = native.native_fixture()
        self.assertEqual(renderer.native_layout_check(doc, native.MARKDOWN, native.SHEET)['bold_missing'], 0)
        band = doc['body']['content'][0]['paragraph']['elements'][0]['textRun']['textStyle']
        band.pop('bold')
        label = doc['body']['content'][2]['paragraph']['elements'][0]['textRun']['textStyle']
        label.pop('bold')
        check = renderer.native_layout_check(doc, native.MARKDOWN, native.SHEET)
        self.assertEqual(check['bold_missing'], 2)
        self.assertFalse(check['ok'])
        self.assertIn('not bold', ' '.join(check['errors']))


class ProjectTagInTitleTests(unittest.TestCase):
    """AN-22: 'P17' (a project tag) in the packet title is not an undeclared participant."""

    def packet(self):
        return json.loads((TESTS / 'fixtures' / 'findings_pilot_mock.json').read_text(encoding='utf-8'))

    def test_project_tag_in_the_title_passes(self):
        packet = self.packet()
        packet['title'] = '[TEST] Smart Swaps usability findings, P17 pilot'
        self.assertEqual([e for e in ac.validate_packet(packet).errors if 'not in method.participant_ids' in e], [])

    def test_an_undeclared_participant_in_a_finding_still_fails(self):
        packet = copy.deepcopy(self.packet())
        packet['findings'][0]['analysis'] += ' Participant S-P09 said the same.'
        errors = ac.validate_packet(packet).errors
        self.assertTrue(any('not in method.participant_ids' in e and 'S-P09' in e for e in errors))


class FreeTextNameAndContextTests(unittest.TestCase):
    """AN-08 / AN-09: unknown names in free text and contextual columns are flagged, never printed."""

    ROWS = [
        ['Tester name', 'Store city', 'Children ages', 'Recipe name', 'Q1 Comments'],
        ['Ana Lopez', 'Fresno', '4 and 7', 'Tacos', 'My name is Marguerite and I liked it. Thanks Dilnoza for the help.'],
        ['Ben Okafor', 'Reno', '', 'Pasta', 'This is Walmart week. It was fine, hi Instacart.'],
    ]

    def result(self):
        return deid.deidentify([list(r) for r in self.ROWS])

    def test_names_after_introductions_are_flagged_by_location_only(self):
        summary = self.result()['summary']
        flagged = [c for c in summary['check_by_hand'] if 'introduction, greeting or title' in c['reason']]
        self.assertEqual([(c['case'], c['source_row'], c['column']) for c in flagged], [('P01', 1, 'Q1 Comments')])
        self.assertNotIn('Marguerite', json.dumps(summary))
        self.assertNotIn('Dilnoza', json.dumps(summary))

    def test_brands_and_days_are_not_flagged(self):
        summary = self.result()['summary']
        self.assertFalse([c for c in summary['check_by_hand'] if c['case'] == 'P02'])

    def test_contextual_columns_are_listed_for_review_by_header_only(self):
        summary = self.result()['summary']
        self.assertEqual(summary['review_columns'], ['Store city', 'Children ages'])
        self.assertNotIn('Fresno', json.dumps(summary))

    def test_a_listed_column_can_be_dropped(self):
        summary = deid.deidentify([list(r) for r in self.ROWS], drop_columns=['Store city', 'Children ages'])['summary']
        self.assertEqual(summary['review_columns'], [])
        self.assertEqual(summary['kept_columns'], ['Recipe name', 'Q1 Comments'])


if __name__ == '__main__':
    unittest.main()

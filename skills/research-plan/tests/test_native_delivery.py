"""Native acceptance regressions. All examples invented; no Drive access."""
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import team_layout as team

PLAN = PLAN_FILE = ROOT / 'tests/fixtures/team-plan.md'


class NativeDelivery(unittest.TestCase):
    def test_mock_lint_without_pdf_requires_exact_banner(self):
        src = PLAN.read_text()
        for mode, text, ok in [('mock', src, True), ('test', src, False), ('real', src, False),
                               ('mock', '\n'.join(l for l in src.splitlines() if '⚠' not in l), False)]:
            with self.subTest(mode=mode, ok=ok):
                self.assertEqual(not team.lint(text, run_type=mode)[0], ok)
        self.assertEqual(subprocess.run([sys.executable, ROOT/'scripts/team_layout.py', 'lint', PLAN, '--run-type', 'mock'], capture_output=True).returncode, 0)

    def test_missing_pdf_cannot_pass_final_cli(self):
        p = subprocess.run([sys.executable, ROOT/'scripts/team_layout.py', 'verify', 'unused.json', PLAN, '--run-type', 'mock'], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('--pdf', p.stderr)

    def test_font_repair_keeps_emphasis_and_utf16_ranges(self):
        def para(txt, start, bold=False):
            return {'startIndex': start, 'endIndex': start+team.utf16_len(txt)+1, 'paragraph': {'elements': [{'startIndex': start, 'textRun': {'content': txt+'\n', 'textStyle': {'bold': bold}}}]}}
        doc = {'body': {'content': [para('Area | Plan', 1), para('📔 Title', 14, True), para('Research Timeline', 27)]}}
        req = team.layout_requests(doc)
        font = [r['updateTextStyle'] for r in req if 'weightedFontFamily' in r.get('updateTextStyle', {}).get('fields','')]
        title = next(r for r in font if r['range']['startIndex'] == 14)
        self.assertEqual(title['range']['endIndex'], 14 + team.utf16_len('📔 Title'))
        self.assertEqual(title['textStyle']['weightedFontFamily']['fontFamily'], 'DM Serif Display')
        self.assertIs(title['textStyle']['bold'], True)
        self.assertTrue(any(r.get('updateParagraphStyle',{}).get('paragraphStyle',{}).get('pageBreakBefore') for r in req))

    def test_native_and_rendered_contract_are_independent(self):
        from copy import deepcopy
        import plan_native as native
        serif, sans = native.SERIF, native.SANS
        def para(text, family, bold=False):
            return {'paragraph': {'elements': [{'textRun': {'content': text, 'textStyle': {'bold': bold, 'weightedFontFamily': {'fontFamily': family}}}}]}}
        def table(*rows):
            return {'table': {'tableRows': [{'tableCells': [{'content': [p]} for p in row]} for row in rows]}}
        plan = {'crumb':'Area | Plan','title':'Trial'}; banner = team.BANNERS[0]
        doc = {'body': {'content': [para(plan['crumb'],serif), para('Trial',serif), para('Informed:',sans,True), para(banner,sans,True),
                   para('Project Plan Overview',serif), table([para('Topic',sans,True),para('Choose the next test',sans)]),
                   para('Research Timeline',serif), table([para('Appendix',serif)], [para('Resources',sans,True),para('None yet',sans)])]}}
        spans = [(native.visible(n['paragraph']), f) for n,f,_,_ in native.paragraphs(doc)]
        self.assertEqual(native.check(doc, plan, banner, [spans]), [])
        before,after = spans[:7],spans[7:]; before[-1:] = [('Choose the',sans)]
        self.assertTrue(any('split row Topic' in e for e in native.check(doc,plan,banner,[before,[('next test',sans)]+after])))
        notes = []                                 # a band at a page end is a note (2026-12-10), a paragraph heading still fails
        self.assertFalse(any('isolated heading' in e for e in native.check(doc,plan,banner,[spans[:-2],spans[-2:]],notes=notes)))
        self.assertEqual(notes, ['Page 1: the Appendix band ends the page; its rows start on page 2.'])
        cut = spans.index(('Research Timeline', serif)) + 1
        self.assertTrue(any('isolated heading Research Timeline' in e for e in native.check(doc,plan,banner,[spans[:cut],spans[cut:]])))
        wrong = deepcopy(doc); wrong['body']['content'].pop(3)
        self.assertTrue(any('banner' in e for e in native.check(wrong,plan,banner,[spans])))
        wrong = list(spans); wrong[0] = (wrong[0][0],sans)
        self.assertTrue(any('did not render' in e for e in native.check(doc,plan,banner,[wrong])))

    def test_publish_banner_gate_does_not_accept_comments(self):
        markup = team.to_html(PLAN.read_text()); team.check_html_banner(markup, 'mock')
        with self.assertRaises(team.LayoutError):
            team.check_html_banner(markup.replace(team.BANNERS[0], '<!--'+team.BANNERS[0]+'-->'), 'mock')


# ---- Footer, header, decision rule, page-break, banner-message and quote-label checks. Invented examples only. ----
import plan_native as native

SERIF, SANS = native.SERIF, native.SANS
MOCK_FOOTER = team.RUN_FOOTERS['mock']


def _para(text, family=SANS, bold=False):
    return {'paragraph': {'elements': [{'textRun': {'content': text, 'textStyle': {'bold': bold, 'weightedFontFamily': {'fontFamily': family}}}}]}}


def _table(*rows):
    return {'table': {'tableRows': [{'tableCells': [{'content': cell if isinstance(cell, list) else [cell]} for cell in row]} for row in rows]}}


def _doc(decision='Decision rule: go = ship it; revise = fix first; retest = test again.', footer=MOCK_FOOTER, long_row=5):
    """A small native Doc in reading order: opening, an overview with one long row, timeline, Appendix."""
    background = [_para(f'Background bullet {k} explains the example context in a few words.') for k in range(1, long_row + 1)]
    body = [_para('Area | Plan | Q1 2027', SERIF), _para('Trial plan', SERIF)] + ([_para(decision)] if decision else []) + [
        _para('Informed:', SANS, True), _para(team.BANNERS[0], SANS, True), _para('Project Plan Overview', SERIF),
        _table([_para('Topic', SANS, True), _para('Choose the next test')], [_para('Background', SANS, True), background]),
        _para('Research Timeline', SERIF),
        _table([_para('Appendix', SERIF)], [_para('Additional UXR docs', SANS, True), _para('TBD - test script')],
               [_para('Resources from XFN', SANS, True), _para('TBD - tickets')])]
    doc = {'body': {'content': body}}
    if footer:
        doc['documentStyle'] = {'defaultFooterId': 'kix.f'}
        doc['footers'] = {'kix.f': {'content': [_para(footer + '\n')]}}
    return doc


def _spans(doc):
    return [(native.visible(n['paragraph']), f) for n, f, _, _ in native.paragraphs(doc)]


def _at(spans, text='Research Timeline'):
    return next(k for k, (t, _) in enumerate(spans) if t == text)


def _pages(spans, *cuts, footer=MOCK_FOOTER):
    """Split the spans at the given indexes; every page also carries the page footer line."""
    edges = [0, *cuts, len(spans)]
    return [spans[a:b] + ([(footer, SANS)] if footer else []) for a, b in zip(edges, edges[1:])]


MINI = {'crumb': 'Area | Plan | Q1 2027', 'title': 'Trial plan',
        'decision_text': 'Decision rule: go = ship it; revise = fix first; retest = test again.'}


class PreLaunchQA(unittest.TestCase):
    # A one-line "do not cite" footer on every exported page of a mock or test plan
    def test_markdown_footer_is_required_for_mock_and_test_and_named_exactly(self):
        src = PLAN_FILE.read_text()
        self.assertEqual(team.lint(src, run_type='mock')[0], [])
        missing = '\n'.join(l for l in src.splitlines() if 'do not cite' not in l)
        failures = team.lint(missing, run_type='mock')[0]
        self.assertTrue(any(MOCK_FOOTER in f and 'U+2014' in f for f in failures), failures)
        comma = src.replace(MOCK_FOOTER, MOCK_FOOTER.replace(' — ', ', '))
        failures = team.lint(comma, run_type='mock')[0]
        self.assertTrue(any('found "Demo data, do not cit", expected "Demo data — do not ci"' in f and 'em dash "—" (U+2014) is missing' in f
                            for f in failures), failures)
        moved = missing.replace('# Research Timeline', '> ' + MOCK_FOOTER + '\n\n# Research Timeline')
        self.assertTrue(any('last line' in f for f in team.lint(moved, run_type='mock')[0]))
        test_run = src.replace(team.BANNERS[0].removeprefix('⚠️ '), team.BANNERS[1].removeprefix('⚠️ '))
        self.assertTrue(any(team.RUN_FOOTERS['test'] in f for f in team.lint(test_run, run_type='test')[0]))
        self.assertEqual(team.lint(test_run.replace(MOCK_FOOTER, team.RUN_FOOTERS['test']), run_type='test')[0], [])
        real = '\n'.join(l for l in src.splitlines() if '⚠' not in l)
        self.assertTrue(any('real run has no demo-data footer' in f for f in team.lint(real, run_type='real')[0]))
        self.assertEqual(team.lint('\n'.join(l for l in real.splitlines() if 'do not cite' not in l), run_type='real')[0], [])

    def test_html_carries_footer_on_screen_and_on_every_printed_page(self):
        markup = team.to_html(PLAN_FILE.read_text())
        self.assertTrue(markup.rstrip().endswith(f'<p class="demo">{MOCK_FOOTER}</p>\n</body></html>'), markup[-300:])
        self.assertIn('@page{@bottom-center{content:"' + MOCK_FOOTER + '"', markup)
        team.check_html_banner(markup, 'mock')
        for broken in (markup.replace(f'<p class="demo">{MOCK_FOOTER}</p>', ''),
                       markup.replace(f'<p class="demo">{MOCK_FOOTER}</p>', f'<p class="demo">{MOCK_FOOTER.replace(" — ", ", ")}</p>')):
            with self.assertRaisesRegex(team.LayoutError, 'footer'):
                team.check_html_banner(broken, 'mock')
        real = team.to_html('\n'.join(l for l in PLAN_FILE.read_text().splitlines() if '⚠' not in l and 'do not cite' not in l))
        self.assertNotIn('do not cite', real); self.assertNotIn('@page', real)
        team.check_html_banner(real, 'real')

    def test_doc_footer_requests_are_built_and_verified_on_every_page(self):
        imported = {'documentStyle': {}, 'body': {'content': [
            {'startIndex': 1, 'endIndex': 8, 'paragraph': {'elements': [{'textRun': {'content': 'Plan x\n'}}]}},
            {'startIndex': 8, 'endIndex': 9 + team.utf16_len(MOCK_FOOTER), 'paragraph': {'elements': [{'textRun': {'content': MOCK_FOOTER + '\n'}}]}}]}}
        setup = team.footer_setup_requests(imported, MOCK_FOOTER)
        self.assertIn({'createFooter': {'type': 'DEFAULT'}}, setup)
        self.assertEqual(setup[-1], {'deleteContentRange': {'range': {'startIndex': 8, 'endIndex': 8 + team.utf16_len(MOCK_FOOTER)}}})
        self.assertEqual(team.footer_setup_requests(imported, None), [])
        with self.assertRaisesRegex(team.LayoutError, 'partial'):
            team.footer_text_requests(imported, MOCK_FOOTER)
        made = {'documentStyle': {'defaultFooterId': 'kix.f'}, 'footers': {'kix.f': {'content': [{'endIndex': 1, 'paragraph': {'elements': [{'endIndex': 1, 'textRun': {'content': '\n'}}]}}]}}}
        reqs = team.footer_text_requests(made, MOCK_FOOTER)
        self.assertEqual(reqs[0], {'insertText': {'location': {'segmentId': 'kix.f', 'index': 0}, 'text': MOCK_FOOTER}})
        self.assertEqual(native.footer_problems(made, MOCK_FOOTER), [f'Every page footer must read exactly: {MOCK_FOOTER}'])
        doc = _doc(); spans = _spans(doc)
        self.assertEqual(native.check(doc, MINI, team.BANNERS[0], _pages(spans, _at(spans)), footer=MOCK_FOOTER), [])
        pages = _pages(spans, _at(spans)); pages[1] = pages[1][:-1]
        self.assertIn('Page 2: missing the footer', ' '.join(native.check(doc, MINI, team.BANNERS[0], pages, footer=MOCK_FOOTER)))
        # The footer must not hide a blank page: a page holding only the footer is still blank.
        blank = _pages(spans, _at(spans)) + [[(MOCK_FOOTER, SANS)]]
        self.assertIn('Page 3: blank', ' '.join(native.check(doc, MINI, team.BANNERS[0], blank, footer=MOCK_FOOTER)))
        # The footer may share a text span with a page number or with body text on that line.
        numbered = [page[:-1] + [(MOCK_FOOTER + ' ' + str(n), SANS)] for n, page in enumerate(_pages(spans, _at(spans)), 1)]
        self.assertEqual(native.check(doc, MINI, team.BANNERS[0], numbered, footer=MOCK_FOOTER), [])
        merged = _pages(spans, _at(spans)); last = merged[1].pop(-2)
        merged[1][-1] = (last[0] + ' ' + MOCK_FOOTER + ' 2', SANS)        # last body line and footer in one span
        self.assertEqual(native.check(doc, MINI, team.BANNERS[0], merged, footer=MOCK_FOOTER), [])
        blank = _pages(spans, _at(spans)) + [[(MOCK_FOOTER + ' 3', SANS)]]
        self.assertIn('Page 3: blank', ' '.join(native.check(doc, MINI, team.BANNERS[0], blank, footer=MOCK_FOOTER)))
        blank = _pages(spans, _at(spans)) + [[(MOCK_FOOTER, SANS), ('3', SANS)]]
        self.assertIn('Page 3: blank', ' '.join(native.check(doc, MINI, team.BANNERS[0], blank, footer=MOCK_FOOTER)))
        # An import leftover: the footer text also sits in the Doc body, not only in the page footer.
        leftover = _doc(); leftover['body']['content'].append(_para(MOCK_FOOTER))
        self.assertIn('also in the Doc body', ' '.join(native.footer_problems(leftover, MOCK_FOOTER)))
        self.assertIn('also in the Doc body', ' '.join(native.check(leftover, MINI, team.BANNERS[0], _pages(_spans(leftover), _at(_spans(leftover))), footer=MOCK_FOOTER)))
        real_leftover = _doc(footer=None); real_leftover['body']['content'].append(_para(MOCK_FOOTER))
        self.assertIn('also in the Doc body', ' '.join(native.footer_problems(real_leftover, None)))
        first_page = _doc(); first_page['documentStyle'].update(useFirstPageHeaderFooter=True, firstPageFooterId='kix.none')
        self.assertTrue(native.footer_problems(first_page, MOCK_FOOTER))
        self.assertEqual(native.footer_problems(_doc(footer=None), None), [])
        self.assertTrue(native.footer_problems(_doc(), None))   # a real run must not carry it

    # The conversion header no longer reads as authorization; the old header still parses
    def test_conversion_header_is_neutral_and_old_header_still_parses(self):
        src = PLAN_FILE.read_text()
        self.assertIn('| Section / element | Plan content |', src)
        self.assertNotIn('Approved content', src)
        old = src.replace('| Section / element | Plan content |', '| Section / element | Approved content |')
        self.assertEqual(team.parse(old)['rows'], team.parse(src)['rows'])
        self.assertEqual(team.lint(old, run_type='mock')[0], [])
        self.assertNotIn('Approved content', team.to_html(src)); self.assertNotIn('Plan content', team.to_html(src))

    # The decision rule sits right under the title; unassigned RACI roles stay visibly TBD
    def test_decision_rule_sits_under_the_title(self):
        src = PLAN_FILE.read_text(); plan = team.parse(src)
        self.assertTrue(plan['decision_text'].startswith('Decision rule: Proposed definitions, to confirm with the decision owner in Week 1: go ='))
        markup = team.to_html(src)
        title = markup.index('<p class="title">'); decision = markup.index('<p class="decision"><b>Decision rule:</b> <u>Proposed definitions')
        self.assertLess(title, decision); self.assertLess(decision, markup.index('<p class="updated">'))
        no_rule = src.replace('<br>- <u>Proposed definitions, to confirm with the decision owner in Week 1:</u> go = ship as designed; revise = fix named issues first; rethink = needs a new design.', '')
        fallback = team.parse(no_rule)
        self.assertEqual(fallback['decision'], 'Decide go, revise, or rethink for each design.')
        self.assertEqual(fallback['decision_text'], 'Proposed decision rule: Decide go, revise, or rethink for each design.')
        self.assertIn('<p class="decision"><b>Proposed decision rule:</b> Decide go, revise', team.to_html(no_rule))
        self.assertNotIn('<b>Decision rule:</b>', team.to_html(no_rule))
        self.assertEqual(plan['decision_label'], 'Decision rule:')
        doc = _doc(); spans = _spans(doc)
        self.assertEqual(native.check(doc, MINI, team.BANNERS[0], _pages(spans, _at(spans)), footer=MOCK_FOOTER), [])
        for broken in (_doc(decision=None), _doc(decision='Decision rule: something else')):
            self.assertIn('decision rule must appear once', ' '.join(native.check(broken, MINI, team.BANNERS[0], _pages(_spans(broken), _at(_spans(broken))), footer=MOCK_FOOTER)))
        proposed = dict(MINI, decision_text='Proposed decision rule: Decide go or retest.')
        doc = _doc(decision='Proposed decision rule: Decide go or retest.')
        self.assertEqual(native.check(doc, proposed, team.BANNERS[0], _pages(_spans(doc), _at(_spans(doc))), footer=MOCK_FOOTER), [])
        both = _doc(decision='Proposed decision rule: Decide go or retest.'); both['body']['content'].insert(3, _para(MINI['decision_text']))
        self.assertIn('decision rule must appear once', ' '.join(native.check(both, proposed, team.BANNERS[0], _pages(_spans(both), _at(_spans(both))), footer=MOCK_FOOTER)))
        moved = _doc(); moved['body']['content'].insert(4, moved['body']['content'].pop(2))
        self.assertIn('decision rule', ' '.join(native.check(moved, MINI, team.BANNERS[0], _pages(_spans(moved), _at(_spans(moved))), footer=MOCK_FOOTER)))

    def test_unassigned_raci_roles_render_as_plain_tbd(self):
        markup = team.to_html(PLAN_FILE.read_text())
        self.assertIn('<li><b>Informed:</b> [TBD — fill in]</li>', markup)
        self.assertNotIn('<span class="chip">[TBD', markup)

    # The verifier fails a long row split across pages and an Appendix band at a page break
    def test_long_row_split_across_pages_fails(self):
        doc = _doc(long_row=6); spans = _spans(doc)
        background = [k for k, (t, _) in enumerate(spans) if t.startswith('Background bullet')]
        cut = background[3]                       # bullets 1-3 on page 1, 4-6 on page 2
        problems = ' '.join(native.check(doc, MINI, team.BANNERS[0], _pages(spans, cut), footer=MOCK_FOOTER))
        self.assertIn('Page 1–2: split row Background', problems)
        start = [k for k, (t, _) in enumerate(spans) if t == 'Background'][0]
        self.assertEqual(native.check(doc, MINI, team.BANNERS[0], _pages(spans, start), footer=MOCK_FOOTER), [])

    def test_appendix_band_at_a_page_break_is_a_note_but_a_heading_still_fails(self):
        doc = _doc(); spans = _spans(doc)
        band = [k for k, (t, _) in enumerate(spans) if t == 'Appendix'][0]
        heading = [k for k, (t, _) in enumerate(spans) if t == 'Research Timeline'][0]
        notes = []                                # a band row can't be kept with the next row: NOTE only
        self.assertEqual(native.check(doc, MINI, team.BANNERS[0], _pages(spans, heading, band + 1), footer=MOCK_FOOTER, notes=notes), [])
        self.assertEqual(notes, ['Page 2: the Appendix band ends the page; its rows start on page 3.'])
        self.assertEqual(native.check(doc, MINI, team.BANNERS[0], _pages(spans, heading), footer=MOCK_FOOTER), [])
        problems = ' '.join(native.check(doc, MINI, team.BANNERS[0], _pages(spans, heading, heading + 1), footer=MOCK_FOOTER))
        self.assertIn('Page 2: isolated heading Research Timeline', problems)

    # Banner failures name the exact expected text, including the em dash
    def test_banner_messages_name_the_exact_expected_text(self):
        src = PLAN_FILE.read_text()
        comma = src.replace('TEST ARTIFACT — mock', 'TEST ARTIFACT, mock')
        failures = team.lint(comma, run_type='mock')[0]
        self.assertTrue(any(f.startswith('Wrong banner') and team.BANNERS[0] in f and 'em dash "—" (U+2014) is missing' in f
                            for f in failures), failures)
        missing = '\n'.join(l for l in src.splitlines() if '⚠' not in l)
        self.assertTrue(any(f.startswith('Missing banner') and team.BANNERS[0] in f for f in team.lint(missing, run_type='mock')[0]))
        p = subprocess.run([sys.executable, ROOT/'scripts/team_layout.py', 'lint', ROOT/'tests/fixtures/team-plan.md', '--run-type', 'test'], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0); self.assertIn(team.BANNERS[1], p.stdout); self.assertIn('U+2014', p.stdout)
        with self.assertRaisesRegex(team.LayoutError, re.escape(team.BANNERS[0])):
            team.check_html_banner(team.to_html(missing), 'mock')
        doc = _doc(); doc['body']['content'].pop(4)
        self.assertIn(team.BANNERS[0], ' '.join(native.check(doc, MINI, team.BANNERS[0], _pages(_spans(doc), _at(_spans(doc))), footer=MOCK_FOOTER)))

    # Task-script and probe wording after a Task:/Probe: label is not a source quote
    def test_task_and_probe_wording_does_not_trigger_confirm_quote(self):
        src = PLAN_FILE.read_text()
        def quotes(line):
            return team.lint(src.replace('- Write the test script.', line), run_type='mock')[2]
        self.assertEqual(quotes('- Probe: “What did you expect to happen next?”'), [])
        self.assertEqual(quotes('- Task 2: "Find the shortcut and add it to your list."'), [])
        self.assertEqual(quotes('- *Probe:* “What would you do instead here?”'), [])
        self.assertEqual(len(quotes('- A participant said “I could not find the shortcut anywhere.”')), 1)
        self.assertEqual(len(quotes('- Probe: “What did you expect here?” and “Where would you look first?”')), 1)


class LineOrder(unittest.TestCase):
    """P17 live run 2026-12-10 (found in /mod-guide): a RACI people chip printed after the rest of its line."""

    def test_chip_fragment_on_the_same_line_is_read_in_place(self):
        from page_evidence import line_order, PageEvidence
        spans = [(313, 170, "Responsible:", "DM Sans"), (313, 261, " ", ""),
                 (313, 368, " (UX Research) ", ""), (313, 271, "Priya Raman", "")]
        page = [(text, font) for _, _, text, font in line_order(spans)]
        evidence = PageEvidence([page])
        self.assertTrue(evidence.locate("Responsible: Priya Raman (UX Research)", "raci"))
        self.assertEqual(evidence.problems, [])

    def test_table_columns_on_different_lines_are_not_mixed(self):
        from page_evidence import line_order
        # Timeline label cell wraps to two lines, then the value cell starts back on the first line
        spans = [(100, 50, "Week 1: Setup &", ""), (119, 50, "launch", ""),
                 (100, 300, "Finalize the prototypes", ""), (119, 300, "and launch the test.", "")]
        self.assertEqual([s[2] for s in line_order(spans)], [s[2] for s in spans])

    def test_missing_text_still_fails(self):
        from page_evidence import PageEvidence
        evidence = PageEvidence([[("Responsible:", ""), ("(UX Research)", "")]])
        self.assertIsNone(evidence.locate("Responsible: Priya Raman (UX Research)", "raci"))
        self.assertTrue(evidence.problems)

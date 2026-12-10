"""Native acceptance regressions. All examples invented; no Drive access."""
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import team_layout as team

PLAN = ROOT / 'tests/fixtures/team-plan.md'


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
        self.assertTrue(any('isolated heading Appendix' in e for e in native.check(doc,plan,banner,[spans[:-2],spans[-2:]])))
        wrong = deepcopy(doc); wrong['body']['content'].pop(3)
        self.assertTrue(any('banner' in e for e in native.check(wrong,plan,banner,[spans])))
        wrong = list(spans); wrong[0] = (wrong[0][0],sans)
        self.assertTrue(any('did not render' in e for e in native.check(doc,plan,banner,[wrong])))

    def test_publish_banner_gate_does_not_accept_comments(self):
        markup = team.to_html(PLAN.read_text()); team.check_html_banner(markup, 'mock')
        with self.assertRaises(team.LayoutError):
            team.check_html_banner(markup.replace(team.BANNERS[0], '<!--'+team.BANNERS[0]+'-->'), 'mock')

"""Release wiring against a synthetic multi-group readback; no Docs service."""
import contextlib
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_native_prompt_gate import paragraph, tab, table

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'scripts'))
import release_script as release


class Release(unittest.TestCase):
    def test_checked_group_cannot_hide_another_groups_bad_row_or_missing_tab(self):
        group = tab('First group', [table([[paragraph('Q1  What changed?')]])])
        group['tabProperties']['tabId'] = 'first'
        spec = json.loads((HERE / 'fixtures/example-script-spec.json').read_text(encoding='utf-8'))
        spec['script'] = [spec['script'][0], {'label': 'Visit', 'groups': [{'type': 'Verbal response', 'questions': [{'n':1,'text':'What changed?'}]}]}, spec['script'][-1]]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for name, data in [('spec.json', json.dumps(spec)), ('program.md', '### Q1\nWhat changed?')]:
                (root / name).write_text(data, encoding='utf-8')
            args = ['--doc', str(root / 'reader.json'), '--spec', str(root / 'spec.json'), '--program', str(root / 'program.md'), '--expected','1','--tab-id','first','--total-expected','2']
            for second, code in [('Q1  Name one item. Explain why.',1), ('Q1  Name one item.',0), ('Q1  Name one item.',0)]:
                doc = {'tabs':[copy.deepcopy(group)]}
                doc['tabs'][0]['childTabs'] = [tab('Second group', [table([[paragraph(second)]])])]
                (root / 'reader.json').write_text(json.dumps(doc), encoding='utf-8')
                # The unchanged shared style verifier has its own suite. Simulate
                # a layout PASS to prove that it alone cannot release bad wording.
                with patch.object(release.layout,'verify',return_value=[]), patch.object(release.layout,'_call',side_effect=AssertionError('unexpected network')), contextlib.redirect_stdout(io.StringIO()) as log:
                    self.assertEqual(release.main(args),code,log.getvalue())
                    self.assertIn('COMPOUND' if code else 'PASS:',log.getvalue())

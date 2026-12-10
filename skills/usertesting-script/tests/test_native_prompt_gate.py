"""Offline Docs API shapes, including the multi-question-per-table-row team design."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'


def paragraph(*runs, bullet=False):
    p = {'elements': [{'textRun': {'content': s}} for s in runs]}
    if bullet:
        p['bullet'] = {'listId': 'options'}
    return {'paragraph': p}


def table(*rows):
    return {'table': {'tableRows': [{'tableCells': [{'content': cell} for cell in row]} for row in rows]}}


def tab(title, content, children=()):
    return {'tabProperties': {'title': title}, 'documentTab': {'body': {'content': content}}, 'childTabs': children}


def fixture(extra=()):
    p = paragraph
    prompts = table([[p('Script')], []], [[p('Task')], [p('Verbal response'), p('Q', '1  Where would you start?'), *extra,
                     p('Q2  Show the next step.'), p('Why this? Why that?', bullet=True)]],
                    [[p('Notes for the Programmer')], []], [[p('Q5')], [p('What? Why? TODO')]])
    return {'tabs': [tab('First group', [p('Q2 2030 · Mobile · Ten minutes'), table([[prompts]])], [tab('Next task', [table([[p('Q3')], [p('What changed?')]])]),
                     tab('Setup notes', [p('Q4  Why? What?')])])]}


def check(doc, expected=3):
    with tempfile.TemporaryDirectory() as tmp:
        f = Path(tmp) / 'reader.json'
        f.write_text(json.dumps(doc), encoding='utf-8')
        return subprocess.run([sys.executable, '-B', str(SCRIPTS / 'check_one_question.py'), str(f), '--expected', str(expected)], capture_output=True, text=True)


class Gate(unittest.TestCase):
    def test_nested_native_good_and_repeat(self):
        for _ in range(2):
            r = check(fixture())
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn('0 of 3 Q cards', r.stdout)

    def test_second_ask_in_numbered_paragraph_or_continuation(self):
        for doc in [fixture([paragraph('What would you do next?')]), {'body': {'content': [table([[paragraph('Q1  What? Why?')]])]}}]:
            r = check(doc, 3 if 'tabs' in doc else 1)
            self.assertEqual(r.returncode, 1, r.stdout)
            self.assertIn('COMPOUND (2 asks)', r.stdout)
            self.assertIn('Q1', r.stdout)

    def test_blank_card_zero_count_wrong_budget_and_builder_leak_block(self):
        for doc, n in [(fixture(), 4), ({'body': {'content': []}}, 1), ({'body': {'content': [table([[paragraph('Q1')]])]}}, 1),
                       (fixture([paragraph('Set skip in builder.')]), 3)]:
            self.assertEqual(check(doc, n).returncode, 1)

    def test_nested_continuation_cannot_hide_a_second_ask_in_same_row(self):
        doc = json.loads((SCRIPTS.parent / 'tests/fixtures/nested-compound-reader.json').read_text(encoding='utf-8'))
        result = check(doc, 1)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn('COMPOUND (2 asks)', result.stdout)

    def test_duplicate_card_does_not_substitute_for_a_missing_slot(self):
        doc = {'body': {'content': [table([[paragraph('Q1  What changed?')]], [[paragraph('Q1  Where next?')]])]}}
        self.assertEqual(check(doc, 2).returncode, 1)

    def test_bad_json_is_not_treated_as_plain_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'reader.json'; f.write_text('What now?', encoding='utf-8')
            r = subprocess.run([sys.executable, '-B', str(SCRIPTS / 'check_one_question.py'), str(f)], capture_output=True)
            self.assertEqual(r.returncode, 2)

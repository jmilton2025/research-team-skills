"""Synthetic, offline pre-delivery receipt checks."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / 'scripts' / 'review_gate.py'
spec = importlib.util.spec_from_file_location('report_review_gate', SCRIPT)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


class ReviewGateTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name); self.draft = self.folder / 'report.md'
        self.draft.write_text('Two of four found the link. Do not infer a lift.\n')
        self.notes = [dict(role=role, reviewer=name, draft_sha256=hashlib.sha256(self.draft.read_bytes()).hexdigest(), reviewed_at='2025-01-02T14:00:00Z', verdict='ready', open_must_fixes=[], unverified_claims=[], checked='Reviewed the decision, scope and source limitations.') for role, name in [('evidence','independent-a'),('stakeholder','independent-b')]]

    def run_gate(self):
        files=[]
        for j, obj in enumerate(self.notes):
            f=self.folder/f'receipt{j}.json';f.write_text(json.dumps(obj));files.append(f)
        return gate.check(self.draft, 'editor', files)

    def test_both_pass_then_any_changed_report_reopens(self):
        self.assertFalse(self.run_gate()); self.assertFalse(self.run_gate())
        self.draft.write_text('The new label improves conversion.'); self.assertTrue(self.run_gate())

    def test_missing_self_or_duplicate_does_not_count(self):
        self.notes.pop();self.assertTrue(self.run_gate()); self.notes.append(dict(self.notes[0], role='stakeholder'));self.assertTrue(self.run_gate());self.notes[1]['reviewer']='EDITOR';self.assertTrue(self.run_gate())

    def test_open_unverified_or_future_or_naive_time_cannot_clear(self):
        for k,v in [('verdict','fix_first'),('unverified_claims',['missing source']),('open_must_fixes',['overclaim']),('reviewed_at','2099-01-01T00:00:00Z'),('reviewed_at','2025-01-01'),('checked',' ')]:
            with self.subTest(k=k,v=v):
                old=self.notes[1][k];self.notes[1][k]=v;self.assertTrue(self.run_gate());self.notes[1][k]=old

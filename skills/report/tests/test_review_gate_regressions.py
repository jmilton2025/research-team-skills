"""Regression cases for the review gate: paired and conflicting evidence (P17 QA, RE-27)."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "review_gate.py"
spec = importlib.util.spec_from_file_location("report_review_gate_regressions", SCRIPT)
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)


def receipt(role, reviewer, draft, **over):
    note = dict(role=role, reviewer=reviewer, draft_sha256=hashlib.sha256(draft.read_bytes()).hexdigest(),
                reviewed_at="2026-12-09T18:00:00-08:00", verdict="ready", open_must_fixes=[],
                unverified_claims=[], checked="Checked every count against the coded Sheet.")
    note.update(over)
    return note


class GateRegressions(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name); self.draft = self.dir / "report.md"

    def write(self, notes):
        files = []
        for i, note in enumerate(notes):
            f = self.dir / f"r{i}.json"; f.write_text(json.dumps(note)); files.append(f)
        return files

    def test_paired_evidence_passes_only_when_both_reviews_are_ready(self):
        self.draft.write_text("3 of 8 missed the code; 2 of 8 found it right away.\n")
        ok = self.write([receipt("evidence", "rev-evidence-1", self.draft), receipt("stakeholder", "rev-stakeholder-1", self.draft)])
        self.assertEqual(gate.check(self.draft, "drafting-session", ok), [])
        held = self.write([receipt("evidence", "rev-evidence-1", self.draft, verdict="fix_first", open_must_fixes=["denominator"]),
                           receipt("stakeholder", "rev-stakeholder-1", self.draft)])
        self.assertTrue(gate.check(self.draft, "drafting-session", held))

    def test_conflicting_evidence_blocks_until_the_fixed_draft_is_rereviewed(self):
        self.draft.write_text("Most riders missed the pickup code.\n")
        old = [receipt("evidence", "rev-evidence-1", self.draft, verdict="fix_first",
                       unverified_claims=["'Most riders' is contradicted by P03 and P06"]),
               receipt("stakeholder", "rev-stakeholder-1", self.draft)]
        self.assertTrue(gate.check(self.draft, "drafting-session", self.write(old)))
        self.draft.write_text("5 of 8 riders missed the pickup code; P03 and P06 found it right away.\n")
        stale = [receipt("evidence", "rev-evidence-1", self.draft), dict(old[1])]
        self.assertTrue(gate.check(self.draft, "drafting-session", self.write(stale)), "stale stakeholder receipt must block")
        fresh = [receipt("evidence", "rev-evidence-1", self.draft), receipt("stakeholder", "rev-stakeholder-1", self.draft)]
        self.assertEqual(gate.check(self.draft, "drafting-session", self.write(fresh)), [])

    def test_no_rollout_claim_needed_and_cli_exit_codes(self):
        self.draft.write_text("2 of 4 found the link. Do not infer a lift.\n")
        files = self.write([receipt("evidence", "rev-evidence-1", self.draft), receipt("stakeholder", "rev-stakeholder-1", self.draft)])
        run = lambda *extra: subprocess.run([sys.executable, str(SCRIPT), str(self.draft), "--author", "drafting-session", *extra],
                                            capture_output=True, text=True)
        good = run("--review", str(files[0]), "--review", str(files[1]))
        self.assertEqual(good.returncode, 0, good.stdout)
        self.assertTrue(json.loads(good.stdout)["ready_for_requested_delivery"])
        bad = run("--review", str(files[0]))
        self.assertEqual(bad.returncode, 1)
        self.assertFalse(json.loads(bad.stdout)["ready_for_requested_delivery"])


if __name__ == "__main__":
    unittest.main()

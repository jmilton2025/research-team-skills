"""Offline teammate install smoke. Run: python3 -B tests/test_analysis_install.py -v"""

import csv
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[1]
SKILLS = {
    'research-plan', 'mod-guide', 'analysis', 'report', 'two-reviewer-agent-check',
    'usertesting-plan', 'usertesting-script', 'usertesting-html', 'usertesting-orchestrator',
}


class TeamInstallTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='team install ')
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name) / 'study'
        self.work.mkdir()
        self.home = self.work.parent / 'new home'
        self.home.mkdir()
        self.skills = self.home / '.claude' / 'skills'
        self.analysis = self.skills / 'analysis'
        # No inherited credentials, CLI profiles, shell startup files or PYTHONPATH.
        self.env = {'HOME': str(self.home), 'PATH': '/usr/bin:/bin'}

    def command(self, *args, expected=0):
        result = subprocess.run(args, cwd=self.work, env=self.env, capture_output=True,
                                text=True, timeout=30)
        self.assertEqual(result.returncode, expected, f'{args}: {result.stdout}\n{result.stderr}')
        return result.stdout

    def install(self):
        self.command(REPO / 'install.sh')

    def cli(self, script, *args, expected=0):
        # -S excludes site packages; -B prevents writes through the install symlink.
        return self.command(sys.executable, '-B', '-S', self.analysis / 'scripts' / script,
                            *args, expected=expected)

    def test_fresh_install_and_rerun(self):
        def check_links():
            self.assertEqual({p.name for p in self.skills.iterdir()}, SKILLS)
            for name in SKILLS:
                link = self.skills / name
                self.assertTrue(link.is_symlink(), name)
                self.assertEqual(link.resolve(strict=True), REPO / 'skills' / name)
                self.assertTrue((link / 'SKILL.md').is_file(), name)

        self.install()
        check_links()
        # A correct relative link from a manual setup should not even be rewritten.
        self.analysis.unlink()
        relative = os.path.relpath(REPO / 'skills/analysis', self.skills.resolve())
        self.analysis.symlink_to(relative)
        self.install()
        check_links()
        self.assertEqual(os.readlink(self.analysis), relative)
        self.assertEqual({p.name for p in self.skills.parent.iterdir()}, {'skills'})

    def test_personal_copies_and_legacy_backups_survive_collisions(self):
        self.skills.mkdir(parents=True)
        legacy = self.skills / 'analysis.bak'
        legacy.write_text('old backup')
        other = self.skills / 'unrelated'
        other.write_text('not ours')
        self.analysis.write_text('first personal copy')
        self.install()
        self.assertEqual(legacy.read_text(), 'old backup')
        self.analysis.unlink()
        self.analysis.mkdir()
        (self.analysis / 'SKILL.md').write_text('second personal copy')
        self.install()
        self.install()
        self.assertEqual(self.analysis.resolve(), REPO / 'skills/analysis')
        saved = list((self.skills.parent / 'skill-backups').glob('*/analysis'))
        self.assertCountEqual([p.read_text() if p.is_file() else (p / 'SKILL.md').read_text()
                               for p in saved], ['first personal copy', 'second personal copy'])
        self.assertEqual(legacy.read_text(), 'old backup')
        self.assertEqual(other.read_text(), 'not ours')

    def test_foreign_and_dangling_links_survive_as_links(self):
        self.skills.mkdir(parents=True)
        personal = self.skills / 'personal'
        personal.mkdir()
        self.analysis.symlink_to('personal')
        report = self.skills / 'report'
        report.symlink_to('missing')
        self.install()
        self.install()
        for name, target in [('analysis', 'personal'), ('report', 'missing')]:
            saved = list((self.skills.parent / 'skill-backups').glob(name + '.*/*'))
            self.assertEqual([p.name for p in saved], [name])
            self.assertEqual(os.readlink(saved[0]), target)
            self.assertEqual((self.skills / name).resolve(), REPO / 'skills' / name)
        self.assertEqual(list(personal.iterdir()), [])

    def stub_checkout(self, names):
        checkout = self.work / 'stub checkout'
        checkout.mkdir()
        shutil.copy2(REPO / 'install.sh', checkout)
        for name in names:
            (checkout / 'skills' / name).mkdir(parents=True)
            (checkout / 'skills' / name / 'SKILL.md').touch()
        return checkout

    def test_manually_linked_skills_root_leaves_checkout_intact(self):
        checkout = self.stub_checkout(SKILLS)
        self.skills.parent.mkdir()
        self.skills.symlink_to(checkout / 'skills')
        self.command(checkout / 'install.sh')
        for name in SKILLS:
            self.assertFalse((checkout / 'skills' / name).is_symlink(), name)
            self.assertTrue((self.skills / name / 'SKILL.md').is_file(), name)

    def test_foreign_skills_root_is_not_modified(self):
        other = self.work / 'personal collection'
        other.mkdir()
        self.skills.parent.mkdir()
        self.skills.symlink_to(other)
        self.command(REPO / 'install.sh', expected=1)
        self.assertEqual(list(other.iterdir()), [])

    def test_incomplete_checkout_stops_before_install(self):
        partial = self.stub_checkout(SKILLS - {'usertesting-orchestrator'})
        self.command(partial / 'install.sh', expected=1)
        self.assertFalse(self.skills.exists())

    def test_installed_reference_paths_and_cli_help(self):
        self.install()
        instructions = (self.analysis / 'SKILL.md').read_text(encoding='utf-8')
        refs = set(re.findall(r'\]\((references/[^)#]+\.md)(?:#[^)]*)?\)', instructions))
        self.assertIn('references/coded-sheet-blueprint.md', refs)
        for ref in refs:
            self.assertTrue((self.analysis / ref).is_file(), ref)
        for script in ('source_contract.py', 'check_connections.py', 'check_quotes.py', 'build_coded_sheet.py',
                       'render_findings_doc.py', 'render_needs_doc.py'):
            with self.subTest(script=script):
                self.assertIn('usage:', self.cli(script, '--help'))

    def test_installed_public_sheet_and_findings(self):
        self.install()
        fixtures = self.analysis / 'tests/fixtures'
        packet = json.loads((fixtures / 'coded_sheet_mock.json').read_text(encoding='utf-8'))
        # Independent synthetic export: exercise the installed deidentifier and lock,
        # rather than generating the supposed source by exporting the coded packet.
        with (self.work / 'study.csv').open('w', newline='') as f:
            csv.writer(f).writerows([
                ['Tester name', 'Observation', 'Answer', 'Third day'],
                ['Redwood', 'Found Swap on first scan of the ingredient list, unaided.', "I didn't have to search for anything.", ''],
                ['Cobalt', 'Asked where the swaps were; moderator pointed to the Swap button.',
                 'Is this one actually safe if you have a nut allergy?', 'Did not cook.'],
                ['Slate', '', '', ''],
            ])
        receipt = json.loads(self.cli('deidentify_source.py', '--csv', 'study.csv', '--out', 'stripped.csv'))
        blocks = {'T1':'Observation', 'Q1':'Answer', 'D3':'Third day'}
        scope = {'groups':{'Sessions':{'file':'stripped.csv', 'sha256':receipt['stripped_sha256'],
                                       'case_prefix':'S-', 'blocks':blocks}}}
        (self.work / 'scope.json').write_text(json.dumps(scope))
        pin = self.cli('source_contract.py', 'freeze', 'scope.json', '--out', 'intake.lock').strip()
        tabs = {tab['role']:tab for tab in packet['tabs']}
        with (self.work / 'stripped.csv').open(newline='') as f:
            sources = {'S-'+r['Case key']: r for r in csv.DictReader(f)}
        group = tabs['group']
        group['header'].insert(-2,'D3 · Third day')
        tabs['question_map']['rows'].append(['Sessions', 'D3', 'D3 · Third day', 'Post-task answer', 'Third day', 'Optional check-in'])
        for row in group['rows']:
            src = sources[row[0]]; row[1] = src['Source row']
            row[7:-2] = [src[col] or '[No response]' for col in blocks.values()]
        for row in tabs['case_coding']['rows']:
            row[2] = sources[row[0]]['Source row']
        for row in tabs['evidence']['rows']:
            col = 'Observation' if row[5] in {'observed','annotation'} else 'Answer'
            row[2:4] = ['stripped.csv', f"record {sources[row[1]]['Source row']} · {col}"]
        codebook = next(t for t in packet['tabs'] if t['role'] == 'codebook')
        # Prove fill-support recomputes a cell, not just that an already-valid fixture passes.
        col = codebook['header'].index('Sessions support and base')
        expected_support = codebook['rows'][0][col]
        codebook['rows'][0][col] = '999 of 999'
        (self.work / 'input.json').write_text(json.dumps(packet))
        self.cli('sheet_contract.py', 'fill-support', 'input.json', '--out', 'sheet.json')
        filled = json.loads((self.work / 'sheet.json').read_text(encoding='utf-8'))
        result = next(t for t in filled['tabs'] if t['role'] == 'codebook')
        self.assertEqual(result['rows'][0][col], expected_support)
        self.assertFalse(json.loads(self.cli('sheet_contract.py','validate','sheet.json',expected=1))['source_verified'])
        self.env.update(ANALYSIS_SOURCE_LOCK=str(self.work / 'intake.lock'), ANALYSIS_SOURCE_PIN=pin)
        self.assertTrue(json.loads(self.cli('sheet_contract.py','validate','sheet.json'))['source_verified'])
        content = json.loads((fixtures / 'findings_pilot_mock.json').read_text())
        ledger = {r[0]:r for r in tabs['evidence']['rows']}
        for finding in content['findings']:
            for citation in finding['evidence']:
                citation['source'], citation['source_locator'] = ledger[citation['id']][2:4]
        findings = self.work / 'findings.json'
        findings.write_text(json.dumps(content))

        def validate(path, expected=0):
            return json.loads(self.cli('analysis_contract.py', 'validate', path, '--sheet',
                                       'sheet.json', expected=expected))

        self.assertEqual(validate(findings)['sheet_crosscheck'], [])
        canonical = (self.work / 'sheet.json').read_bytes()
        next(t for t in filled['tabs'] if t['role']=='group')['rows'][0][-3] = 'Entry: Did not cook.'
        (self.work/'sheet.json').write_text(json.dumps(filled))
        rejected = json.loads(self.cli('sheet_contract.py','validate','sheet.json',expected=1))
        self.assertTrue(any('D3' in e for e in rejected['errors']))
        self.assertFalse(validate(findings,expected=1)['source_verified'])
        (self.work/'sheet.json').write_bytes(canonical)
        for _ in range(2): self.assertTrue(validate(findings)['source_verified'])
        # A valid standalone finding with the wrong support must not pass the paired check.
        mismatch = json.loads(findings.read_text(encoding='utf-8'))
        mismatch['findings'][0]['support'] = '999 of 999'
        (self.work / 'mismatch.json').write_text(json.dumps(mismatch))
        self.assertTrue(validate('mismatch.json', expected=1)['sheet_crosscheck'])


if __name__ == '__main__':
    unittest.main()

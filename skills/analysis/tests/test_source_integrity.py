"""Offline regression: the authorized input is independent of the proposed Sheet."""
import copy
import csv
import hashlib
import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_google_builders import builder, sc, FIXTURE


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tab(packet, role):
    return next(t for t in packet['tabs'] if t['role'] == role)


class SourceIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.csv = self.root / 'entries.csv'
        with self.csv.open('w', newline='') as f:
            csv.writer(f).writerows([
                ['Case key', 'Source row', 'First', 'Later', 'Third day'],
                ['S-P01', '2', 'Opened the list.', 'Blue', ''],
                ['S-P02', '5', 'Asked for help.', 'Green', 'Did not cook.'],
                ['S-P03', '8', '', '', '  '],
            ])
        self.spec = {'groups': {'Sessions': {'file': str(self.csv), 'sha256': digest(self.csv),
                     'blocks': {'T1': 'First', 'Q1': 'Later', 'D3': 'Third day'}}}}
        self.lock = self.root / 'source.lock'
        self.lock.write_text(json.dumps(self.spec))
        env = patch.dict(os.environ, {'ANALYSIS_SOURCE_LOCK': str(self.lock), 'ANALYSIS_SOURCE_PIN': digest(self.lock)})
        env.start(); self.addCleanup(env.stop)
        self.sheet = copy.deepcopy(FIXTURE)
        group = tab(self.sheet, 'group')
        group['header'].insert(-2, 'D3 · Third day')
        for r, ref, answers in zip(group['rows'], ['2','5','8'], [
                ['Opened the list.', 'Blue', '[No response]'],
                ['Asked for help.', 'Green', 'Entry: Did not cook.'],
                ['[No response]']*3]):
            r[1] = ref; r[7:-2] = answers
        qm = tab(self.sheet, 'question_map')['rows']; qm.append(['Sessions', 'D3', group['header'][-3], 'Post-task answer', 'Third day', 'Scheduled check-in'])
        cases = tab(self.sheet, 'case_coding')['rows']
        cases[0][2], cases[1][2] = '2', '5'
        ev = tab(self.sheet, 'evidence')['rows']
        for row, ref, text in zip(ev, ['2 · First','5 · First','2 · Later','5 · Later'],
                                  ['Opened the list.', 'Asked for help.', '"Blue"', '"Green"']):
            row[2:5] = ['entries.csv', 'record '+ref, text]
        self.assertTrue(sc.validate_sheet(self.sheet).ok, sc.validate_sheet(self.sheet).errors)

    def cli(self):
        p = self.root / 'proposed.json'; p.write_text(json.dumps(self.sheet))
        with redirect_stdout(io.StringIO()) as out:
            rc = sc.main(['validate', str(p)])
        return rc, json.loads(out.getvalue())

    def test_missing_day_clean_repaired_and_repeat(self):
        self.assertEqual(self.cli()[0], 0)
        row = tab(self.sheet, 'group')['rows'][0]
        row[-3] = 'Entry: Did not cook.'  # genuine answer, wrong case; this cell was empty
        self.assertNotEqual(self.cli()[0], 0)
        row[-3] = '[No response]'
        for _ in range(2): self.assertEqual(self.cli()[0], 0)

    def test_wrong_evidence_locations_and_content(self):
        r = tab(self.sheet, 'evidence')['rows'][0]
        for index, bad in [(2,'other.csv'), (3,'record 5 · First'), (3,'record 2 · Later'),
                           (3,'record 2 · Third day'), (4,'Not in the input.')]:
            with self.subTest(index=index, bad=bad):
                old = r[index]; r[index] = bad
                self.assertNotEqual(self.cli()[0], 0); r[index] = old

    def test_bad_input_stops_before_any_google_call(self):
        self.sheet['source_verified'] = True
        tab(self.sheet,'group')['rows'][0][-3] = 'Entry: Did not cook.'
        with patch.object(builder, 'gws') as google:
            result = builder.create(self.sheet, 'root', str(self.root/'links.json'))
            self.assertFalse(result['ok']); google.assert_not_called()

    def test_changed_bytes_and_rewritten_lock_do_not_match_intake_pin(self):
        self.csv.write_bytes(self.csv.read_bytes().replace(b'Blue', b'Grey'))
        self.assertNotEqual(self.cli()[0], 0)
        self.spec['groups']['Sessions']['sha256'] = digest(self.csv)
        self.lock.write_text(json.dumps(self.spec)); self.assertNotEqual(self.cli()[0], 0)

    def test_no_external_authority_is_not_ready_even_with_inline_source(self):
        self.sheet['source_lock'] = self.spec
        with patch.dict(os.environ, {'ANALYSIS_SOURCE_LOCK':'', 'ANALYSIS_SOURCE_PIN':''}):
            self.assertNotEqual(self.cli()[0], 0)

    def authorize(self):
        self.spec['groups']['Sessions']['sha256'] = digest(self.csv)
        self.lock.write_text(json.dumps(self.spec)); os.environ['ANALYSIS_SOURCE_PIN'] = digest(self.lock)

    def test_missing_is_not_an_exclusion_or_a_copy_from_another_block(self):
        row = tab(self.sheet, 'group')['rows'][0]
        for col, value in [(7,'Blue'), (7,'[No response]'), (7,'Observed: Opened the list. and stopped'),
                           (7,'Opened the list. (E03)'), (-3,'[Not asked]'), (1,'5')]:
            with self.subTest(col=col, value=value):
                old = row[col]; row[col] = value
                self.assertNotEqual(self.cli()[0], 0); row[col] = old
        tab(self.sheet, 'group')['rows'].pop()  # uncoded unfinished case still belongs in source scope
        self.assertNotEqual(self.cli()[0], 0)

    def test_ambiguous_or_ragged_intake_fails_privately(self):
        original = self.csv.read_text()
        for bad in [original.replace('First,Later','First,First'), original+'S-P04,9,Private text\n',
                    original.replace('S-P02,5','S-P02,2')]:
            self.csv.write_text(bad); self.authorize()
            code, report = self.cli(); self.assertNotEqual(code, 0)
            self.assertNotIn('Private text', json.dumps(report))

    def test_source_bound_transport_readback_and_repeat(self):
        from test_sheet_writer_roundtrip import SheetTransport
        api = SheetTransport(); links = str(self.root / 'links.json')
        with patch.object(builder, 'gws', api), patch.object(builder, 'lock_dir', return_value=self.root/'locks'):
            self.assertTrue(builder.create(self.sheet,'folder',links)['ok'])
            writes = len(api.batch_sizes)
            self.assertTrue(builder.create(self.sheet,'folder',links)['already_delivered'])
            self.assertEqual((api.creates,len(api.batch_sizes)), (1,writes))
            changed = copy.deepcopy(self.sheet); tab(changed,'group')['rows'][0][-3] = 'Did not cook.'
            self.assertFalse(builder.create(changed,'folder',links)['ok'])
            with patch.object(builder,'export_packet',return_value=changed):
                result = builder.verify('synthetic-id', self.sheet)
                self.assertFalse(result['ok']); self.assertTrue(result['readback_errors'])

    def test_repeated_case_long_export_keeps_unlogged_block_missing(self):
        from source_contract import load_intake
        self.csv.write_text('Case key,Source row,Slot,Value\nP01,3,D1,Tea\nP01,7,D3,No\n')
        self.spec['groups']['Sessions'].update(block_column='Slot',blocks={b:'Value' for b in ('D1','D2','D3')}); self.authorize()
        src = load_intake()
        self.assertEqual(src.rows['Sessions','P01'], '3')
        self.assertEqual(src.cells['Sessions','P01','D2'], '[No response]')
        self.assertEqual(src.passages['P01','entries.csv','record 7 · Value'][1], 'No')

    def test_audited_empty_type_does_not_hide_an_observed_answer(self):
        self.spec['groups']['Sessions']['blank_markers'] = {'2':{'D3':'[Not asked]'}}; self.authorize()
        row = tab(self.sheet,'group')['rows'][0]; row[-3] = '[Not asked]'
        self.assertEqual(self.cli()[0],0)
        self.spec['groups']['Sessions']['blank_markers']['2']['T1'] = '[Not asked]'; self.authorize()
        self.assertNotEqual(self.cli()[0],0)

    def findings(self):
        fixture = Path(__file__).parent / 'fixtures' / 'findings_pilot_mock.json'
        findings = json.loads(fixture.read_text()); rows = {r[0]:r for r in tab(self.sheet,'evidence')['rows']}
        for finding in findings['findings']:
            for e in finding['evidence']:
                r = rows[e['id']]; e.update(source=r[2], source_locator=r[3], evidence_text=r[4])
        url = 'https://docs.google.com/spreadsheets/d/synthetic-id/edit'
        findings['links'] = [{'label':'Coded Sheet','url':url}]
        return findings, url

    def test_readiness_and_doc_claim_do_not_accept_packet_assertions(self):
        import analysis_contract as ac
        import render_findings_doc as doc
        from publication_preflight import doc_source_errors
        findings, url = self.findings(); title = findings['title']
        s, f, md = [self.root/n for n in ('sheet.json','findings.json','draft.md')]
        f.write_text(json.dumps(findings)); md.write_text('**Links** — [Coded Sheet]')
        def validate():
            s.write_text(json.dumps(self.sheet))
            with redirect_stdout(io.StringIO()) as out: code = ac.main(['validate',str(f),'--sheet',str(s)])
            return code, json.loads(out.getvalue())
        self.assertEqual(validate()[0], 0)
        with patch.object(builder, 'export_packet', return_value=copy.deepcopy(self.sheet)):
            self.assertEqual(doc_source_errors(url,s,f,title,md.read_text()), [])
        with patch.object(builder, 'export_packet', return_value=dict(self.sheet, title='Different native Sheet')):
            self.assertTrue(doc_source_errors(url,s,f,title,md.read_text()))
        tab(self.sheet,'group')['rows'][0][-3] = 'Did not cook.'
        self.assertNotEqual(validate()[0],0)
        with patch.object(builder,'gws') as g, patch.object(doc,'_import') as upload, patch.object(doc,'gws') as writes:
            result = doc.create(str(md),title,'folder',url,str(self.root/'links.json'),sheet_packet=s,findings_packet=f)
            self.assertFalse(result['ok']); self.assertEqual(result['stage'],'source_preflight')
            g.assert_not_called(); upload.assert_not_called(); writes.assert_not_called()

    def test_project_title_tag_not_a_participant_but_claim_still_is(self):
        import analysis_contract as ac
        f, _ = self.findings(); f['title'] = '[TEST] P42 A · Study signals'
        self.assertTrue(ac.validate_packet(f).ok)
        f['findings'][0]['analysis'] += ' Participant P42 agreed.'
        self.assertFalse(ac.validate_packet(f).ok)

    def test_freeze_cannot_replace_intake_hash_and_never_overwrites(self):
        import subprocess, sys
        cmd = [sys.executable, str(Path(sc.__file__).with_name('source_contract.py')), 'freeze', str(self.lock), '--out', str(self.root/'sealed')]
        self.assertEqual(subprocess.run(cmd,capture_output=True).returncode, 0)
        self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode, 0)
        self.csv.write_text(self.csv.read_text().replace('Blue','Grey')); cmd[-1] += '-new'
        self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode, 0)
        self.assertFalse(Path(cmd[-1]).exists())

    def test_transcript_line_scope_is_not_a_file_wide_text_search(self):
        import source_contract as source
        transcript = self.root / 'session-P01.txt'
        transcript.write_text('P01: blue\nP01: yellow\nP01: private excluded line\n')
        self.spec['groups'] = {'Sessions':{'sessions':[{'case':'P01','file':str(transcript),
            'sha256':digest(transcript),'blocks':{'T1':[1,2],'Q1':'[Not asked]'}}]}}
        self.lock.write_text(json.dumps(self.spec)); os.environ['ANALYSIS_SOURCE_PIN'] = digest(self.lock)
        index = source.load_intake()
        self.assertEqual(index.passages['P01',transcript.name,'line 2'][1], 'P01: yellow')
        self.assertNotIn(('P01',transcript.name,'line 3'),index.passages)

    def test_outcome_wrapper_needs_separately_pinned_classification(self):
        r = tab(self.sheet,'group')['rows'][0]; r[7] = 'Outcome: Completed; Observed: Opened the list.'
        self.assertNotEqual(self.cli()[0],0)
        self.spec['groups']['Sessions']['outcome_labels'] = {'2':{'T1':'Completed'}}; self.authorize()
        self.assertEqual(self.cli()[0],0)
        r[7] = r[7].replace('Completed;', 'Not completed;'); self.assertNotEqual(self.cli()[0],0)

    def test_public_python_validators_are_also_source_bound(self):
        import analysis_contract as ac
        findings, _ = self.findings()
        self.assertEqual(ac.crosscheck_sheet(findings, self.sheet), [])
        tab(self.sheet, 'group')['rows'][0][-3] = 'Did not cook.'
        self.assertFalse(sc.validate_sheet(self.sheet).ok)
        self.assertTrue(ac.crosscheck_sheet(findings, self.sheet))

if __name__ == '__main__':
    unittest.main()

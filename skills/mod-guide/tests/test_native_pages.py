import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))


class NativePages(unittest.TestCase):
    def test_blank_or_orphan_not_a_pass(self):
        from guide_delivery import check_guide_pages as check
        def check_guide_pages(pages, spec):
            return check([[(text, "")] for text in pages], spec)
        spec = {'topic': 'Topic', 'title': 'Interview Guide', 'context': ['Remote'], 'raci': [], 'kind': 'guide', 'key_information': [['Goal', 'Learn']], 'script': [{'label': 'Start', 'groups': [{'type':'Probes', 'questions':[{'bullet':'Tell me more'}]}]}], 'programmer_notes': [['Checklist','Set up']]}
        intro = 'Topic Interview Guide Remote Study Overview Key Information Goal Learn Script Start Probes'
        end = 'Tell me more Notes for the Moderator Checklist Set up'
        self.assertFalse(check_guide_pages([intro+' '+end], spec))
        self.assertTrue(any('isolated' in x for x in check_guide_pages([intro,end], spec)))
        self.assertTrue(any('blank' in x for x in check_guide_pages([intro+' '+end, ' '], spec)))
        self.assertTrue(check_guide_pages(['Unrelated document'], spec))

    def test_missing_pdf_blocks(self):
        p = subprocess.run([sys.executable, ROOT/'scripts/guide_delivery.py', 'verify', '--spec','unused','--doc','unused'], capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn('--pdf', p.stderr)

    def test_real_pdf_page_boundaries_survive_extraction(self):
        # Generate tiny text PDFs in a temp dir: portable, no private export or PDF-writer package.
        from tempfile import TemporaryDirectory
        from page_evidence import read_pages, PageEvidence
        from guide_delivery import check_items
        def pdf(path, pages):
            objects = ['<< /Type /Catalog /Pages 2 0 R >>', '', '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
            kids = []
            for lines in pages:
                n = len(objects)+1; kids.append(f'{n} 0 R')
                objects.append(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {n+1} 0 R >>')
                stream = 'BT /F1 12 Tf 40 740 Td '+' '.join(f'({line}) Tj 0 -20 Td' for line in lines)+' ET\n'
                objects.append(f'<< /Length {len(stream)} >>\nstream\n{stream}endstream')
            objects[1] = f'<< /Type /Pages /Count {len(kids)} /Kids [{" ".join(kids)}] >>'
            buf = bytearray(b'%PDF-1.4\n'); offsets = [0]
            for n, obj in enumerate(objects, 1):
                offsets.append(len(buf)); buf.extend(f'{n} 0 obj\n{obj}\nendobj\n'.encode())
            xref = len(buf); buf.extend(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode())
            for offset in offsets[1:]: buf.extend(f'{offset:010} 00000 n \n'.encode())
            buf.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode()); path.write_bytes(buf)
        items = [('body','Intro'),('type','Probes'),('body','First prompt')]
        with TemporaryDirectory() as d:
            path = Path(d)/'test.pdf'
            for pages, issue in [([['Intro','Probes'],['First prompt']], 'isolated'),
                                 ([['Intro'],['Probes','First prompt'],[]], 'blank'),
                                 ([['Intro'],['Probes','First prompt']], None)]:
                pdf(path,pages); evidence = PageEvidence(read_pages(path)); check_items(evidence,items)
                if issue: self.assertTrue(any(issue in e for e in evidence.problems))
                else: self.assertEqual(evidence.problems, [])

    def test_pagination_batch_is_revision_bound_and_preserves_final_newline(self):
        from unittest.mock import patch
        import guide_delivery as guide
        def p(start,text):
            return {'startIndex':start, 'paragraph':{'elements':[{'textRun':{'content':text}}]}}
        tab = {'table':{'tableRows':[{'tableCells':[{'content':[p(5,'Script')]}]}]}}
        doc = {'revisionId':'fixture-revision','body':{'content':[tab,p(31,'\n'),p(32,'\n')]}}
        with patch.object(guide.template, 'verify',return_value=[]), patch.object(guide.template,'table_rows',return_value=[{'cells':[[('band','Script',{})]]}]):
            batch = guide.pagination_batch(doc,{})
            self.assertEqual(batch['writeControl'],{'requiredRevisionId':'fixture-revision'})
            self.assertTrue(batch['requests'][0]['updateParagraphStyle']['paragraphStyle']['keepWithNext'])
            self.assertEqual(batch['requests'][-1],{'deleteContentRange':{'range':{'startIndex':31,'endIndex':32}}})
            doc['body']['content'][1] = p(31,'Approved notes\n')
            self.assertFalse(any('deleteContentRange' in r for r in guide.pagination_batch(doc,{})['requests']))

    def test_guide_spec_native_contract_does_not_need_a_pdf(self):
        import json
        from guide_delivery import validate_guide
        spec = json.loads((ROOT/'tests/fixtures/example-guide-spec.json').read_text())
        validate_guide(spec)
        spec['notes_band'] = 'Programmer Notes'
        with self.assertRaisesRegex(ValueError,'moderator guide template'):
            validate_guide(spec)


class LineOrder(unittest.TestCase):
    """P17 live run 2026-12-10: a RACI people chip printed after the rest of its line."""

    def test_chip_fragment_on_the_same_line_is_read_in_place(self):
        from page_evidence import line_order, PageEvidence
        spans = [(313, 170, "Responsible:", "DM Sans"), (313, 261, " ", ""),
                 (313, 368, " (UX Research) (DRI) ", ""), (313, 271, "Jedida Milton", "")]
        page = [(text, font) for _, _, text, font in line_order(spans)]
        evidence = PageEvidence([page])
        self.assertTrue(evidence.locate("Responsible: Jedida Milton (UX Research) (DRI)", "raci"))
        self.assertEqual(evidence.problems, [])

    def test_table_columns_on_different_lines_are_not_mixed(self):
        from page_evidence import line_order
        # label cell wraps to two lines, then the value cell starts back on the first line
        spans = [(100, 50, "Introduction & think-aloud", ""), (119, 50, "(2 min)", ""),
                 (100, 300, "Read aloud", ""), (119, 300, "Thanks for joining", "")]
        self.assertEqual([s[2] for s in line_order(spans)], [s[2] for s in spans])

    def test_missing_text_still_fails(self):
        from page_evidence import PageEvidence
        evidence = PageEvidence([[("Responsible:", ""), ("(UX Research)", "")]])
        self.assertIsNone(evidence.locate("Responsible: Jedida Milton (UX Research)", "raci"))
        self.assertTrue(evidence.problems)


if __name__ == "__main__":
    unittest.main()

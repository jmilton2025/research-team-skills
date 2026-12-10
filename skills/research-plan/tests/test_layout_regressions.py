#!/usr/bin/env python3
"""Regression tests for the Codex review of PR #4 (Doc builder findings 5-6). Synthetic data, mocked gws."""
from __future__ import annotations

import json
import re
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
from html.parser import HTMLParser

SKILL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL_DIR / "scripts"))
import team_layout as tl  # noqa: E402

FIXTURE = (SKILL_DIR / "tests" / "fixtures" / "team-plan.md").read_text()
GREEN = {"color": {"rgbColor": {"red": 0.851, "green": 0.918, "blue": 0.827}}}


def para(*els):
    return {"paragraph": {"elements": list(els)}}


def text(t, url=None):
    style = {"link": {"url": url}} if url else {}
    return {"textRun": {"content": t, "textStyle": style}}


def person(name, email):
    return {"person": {"personProperties": {"name": name, "email": email}}}


def rich(uri):
    return {"richLink": {"richLinkProperties": {"uri": uri}}}


def cell(*paras, green=False):
    c = {"content": list(paras)}
    if green:
        c["tableCellStyle"] = {"backgroundColor": GREEN}
    return c


def table(rows):
    return {"table": {"columns": max(len(r) for r in rows), "rows": len(rows), "tableRows": [{"tableCells": r} for r in rows]}}


PEOPLE = {"Example Researcher": "researcher@example.com", "Example Owner": "owner@example.com",
          "Example Engineer": "engineer@example.com", "Example Designer": "designer@example.com"}


def source_paragraph(line):
    # Independent synthetic Docs import: list numbers/bullets are paragraph metadata, not text;
    # formatting may split a sentence across runs and the paragraph ends in a native newline.
    match = re.match(r"(?:- |\d+\. )(.*)", line)
    words = re.sub(r"</?u>|\*", "", match[1] if match else line)
    els, last = [], 0
    for link in re.finditer(r"\[([^\]]+)\]\((https?://[^)]+)\)", words):
        els.extend([text(words[last:link.start()]), text(link[1], url=link[2])]); last = link.end()
    tail = words[last:]
    els.extend([text(tail[:3]), text(tail[3:] + "\n")]); els[-2]["textRun"]["textStyle"]["bold"] = True
    p = para(*els)
    if match:
        p["paragraph"]["bullet"] = {"listId": "synthetic-list", "nestingLevel": 0}
    return p


def good_doc():
    plan = tl.parse(FIXTURE)
    raci = [para(text("Respon"), text("sible: "), person("Example Researcher", PEOPLE["Example Researcher"]), text(" (UX Research)\n")),
            para(text("Accountable: "), person("Example Owner", PEOPLE["Example Owner"]), text(" (Product)\n")),
            para(text("Consulted: "), person("Example Engineer", PEOPLE["Example Engineer"]), text(" (Engineering), "),
                 person("Example Designer", PEOPLE["Example Designer"]), text(" (Design)\n")),
            para(text("Informed: [TBD — fill in]\n"))]
    rows, band = [], ""
    for r in plan["rows"]:
        if r["band"] == "APPENDIX":
            continue
        if r["band"] and r["band"] != band:
            band = r["band"]; rows.append([cell(para(text(tl.BANDS[band])))])
        rows.append([cell(para(text(r["label"]))), cell(*(source_paragraph(line) for line in r["lines"]))])
    unit, cols, phases = tl.weeks(plan["milestones"])
    trows = [[cell(para(text("Phase")))] + [cell(para(text(f"{unit} {c}"))) for c in cols]]
    for name, span, sentence in phases:
        trows.append([cell(para(text(name)))] + [cell(source_paragraph(sentence if c == min(span) else ""), green=c in span) for c in cols])
    arows = [[cell(para(text("Appendix")))],
             [cell(para(text("Additional UXR docs"))), cell(para(rich("https://docs.google.com/document/d/example-study/edit")), para(text("TBD - test script")))],
             [cell(para(text("Resources from XFN"))), cell(para(rich("https://docs.google.com/document/d/example-prd")), para(text("Example ticket", url="https://example.atlassian.net/browse/EX-1")))]]
    return {"documentStyle": {"pageSize": {"width": {"magnitude": 792}}},
            "body": {"content": raci + [table(rows), table(trows), table(arows)]}}


class ImportedRaci(HTMLParser):
    """Small offline import fixture. Read the HTML actually uploaded; mark styled person ranges.

    Model only the RACI list, including Docs' UTF-16 offsets and split styling runs. The three
    tables come from the independently constructed good_doc() fixture, not the verifier.
    """
    def __init__(self, markup):
        super().__init__(); self.in_list = self.in_chip = False; self.rows = []; self.ranges = {}; self.pos = 1
        self.els = None; self.feed(markup); self.close()

    def handle_starttag(self, tag, attrs):
        if tag == 'ul' and dict(attrs).get('class') == 'raci': self.in_list = True
        if not self.in_list: return
        if tag == 'li': self.els = []
        if tag == 'span' and dict(attrs).get('class') == 'chip': self.in_chip = True

    def handle_endtag(self, tag):
        if not self.in_list: return
        if tag == 'span': self.in_chip = False
        if tag == 'li':
            self.handle_data('\n'); self.rows.append(para(*self.els)); self.els = None
        if tag == 'ul': self.in_list = False

    def handle_data(self, words):
        if self.els is None or not words: return
        start = self.pos
        for piece in ([words[:3], words[3:]] if self.in_chip else [words]):
            if not piece: continue
            end = self.pos + len(piece.encode('utf-16-le')) // 2
            self.els.append(dict(text(piece), startIndex=self.pos, endIndex=end)); self.pos = end
        if self.in_chip: self.ranges[(start, self.pos)] = words


class LayoutRegressionTest(unittest.TestCase):
    def test_correct_doc_passes(self):
        self.assertEqual(tl.verify_content(good_doc(), FIXTURE, PEOPLE), [])

    # Finding 5 — verify compares against the approved plan, not just keywords anywhere
    def test_codex_counterexample_fails(self):
        plan = tl.parse(FIXTURE)
        everything = " ".join(list(tl.BANDS.values()) + tl.REQUIRED)
        bad = {"documentStyle": {"pageSize": {"width": {"magnitude": 792}}}, "body": {"content": [
            para(person("Someone Else", "else@example.com")),
            table([[cell(para(text(everything))), cell(para(text("x")))]]),
            table([[cell(para(text("Phase")))]] + [[cell(para(text("dummy")))] for _ in plan["milestones"]]),
            table([[cell(para(text("Appendix")))], [cell(para(text("Additional UXR docs"))), cell(para(rich("https://docs.google.com/document/d/unrelated")))]])]}}
        problems = tl.verify_content(bad, FIXTURE, PEOPLE)
        joined = " | ".join(problems)
        for expected in ("Overview rows", "Timeline row 1", "RACI", "Appendix"):
            self.assertIn(expected, joined)

    def test_wrong_period_and_misplaced_chip_fail(self):
        doc = good_doc()
        timeline = doc["body"]["content"][5]["table"]["tableRows"]
        timeline[1]["tableCells"][1].pop("tableCellStyle")          # Phase 1 loses its Week 1 bar
        doc["body"]["content"][4]["table"]["tableRows"][1]["tableCells"][1]["content"].append(para(person("Example Owner", "owner@example.com")))
        problems = " | ".join(tl.verify_content(doc, FIXTURE, PEOPLE))
        self.assertIn("Timeline row 1", problems)
        self.assertIn("outside the RACI", problems)

    def test_overview_approved_values_and_links(self):
        for corrupt in ("empty", "replace", "swap", "wrong link", "missing subheading"):
            with self.subTest(corrupt=corrupt):
                doc = good_doc()
                rows = doc["body"]["content"][4]["table"]["tableRows"]
                topic = rows[0]["tableCells"][1]; bg = rows[3]["tableCells"][1]
                if corrupt == "empty": topic["content"] = []
                if corrupt == "replace": topic["content"] = [para(text("Different approved-looking topic"))]
                if corrupt == "swap": topic["content"], bg["content"] = bg["content"], topic["content"]
                if corrupt == "wrong link": bg["content"][1]["paragraph"]["elements"][1]["textRun"]["textStyle"]["link"]["url"] = "https://example.org/other"
                if corrupt == "missing subheading": del bg["content"][0]
                self.assertIn("Overview", " ".join(tl.verify_content(doc, FIXTURE, PEOPLE)))

    def test_milestone_sentences_position_and_fill(self):
        for change in ("wrong sentence", "moved sentence", "extra content", "red", "gray", "missing cell"):
            with self.subTest(change=change):
                doc = good_doc(); cells = doc["body"]["content"][5]["table"]["tableRows"][3]["tableCells"]
                if change == "wrong sentence": cells[2]["content"] = [para(text("Other milestone."))]
                if change == "moved sentence": cells[2]["content"], cells[3]["content"] = cells[3]["content"], cells[2]["content"]
                if change == "extra content": cells[1]["content"] = [para(text("Not approved"))]
                if change == "missing cell": cells.pop()
                if change in ("red", "gray"):
                    rgb = {"red": 1} if change == "red" else {"red": .8, "green": .8, "blue": .8}
                    cells[2]["tableCellStyle"] = {"backgroundColor": {"color": {"rgbColor": rgb}}}
                self.assertIn("Timeline", " ".join(tl.verify_content(doc, FIXTURE, PEOPLE)))

    def test_roles_not_global_people_count(self):
        for change in ("moved role", "outside", "duplicate", "missing TBD", "missing map", "empty map", "wrong address"):
            with self.subTest(change=change):
                doc = good_doc(); rows = doc["body"]["content"]; mapping = dict(PEOPLE)
                if change in ("moved role", "outside"):
                    chip = rows[0]["paragraph"]["elements"].pop(2)
                    if change == "moved role": rows[1]["paragraph"]["elements"].insert(1, chip)
                    else: rows.insert(0, para(text("Opening: "), chip))
                if change == "duplicate": rows.insert(0, para(text("Responsible:")))
                if change == "missing TBD": rows[3] = para(text("Informed:"))
                if change == "wrong address": mapping["Example Engineer"] = "other@example.com"
                if change == "empty map": mapping = {}
                if change == "missing map":
                    del mapping["Example Researcher"]; rows[0]["paragraph"]["elements"].pop(2)
                problems = " ".join(tl.verify_content(doc, FIXTURE, mapping))
                self.assertIn("RACI", problems)
                if change == "outside": self.assertIn("outside the RACI", problems)
        self.assertEqual(tl.verify_content(good_doc(), FIXTURE), [])

    def test_google_file_must_be_rich_and_external_must_be_plain_link(self):
        for row, idx, el in ((1, 0, text("Example study", "https://docs.google.com/document/d/example-study")),
                             (2, 1, rich("https://example.atlassian.net/browse/EX-1"))):
            with self.subTest(row=row):
                doc = good_doc(); items = doc["body"]["content"][6]["table"]["tableRows"][row]["tableCells"][1]["content"]
                items[idx] = para(el)
                self.assertIn("Appendix", " ".join(tl.verify_content(doc, FIXTURE, PEOPLE)))

    def test_appendix_descriptions_and_split_link_labels(self):
        uri = "https://example.atlassian.net/browse/EX-1"
        doc = good_doc(); md = FIXTURE.replace("- [Example ticket]", "- Issue: [Example ticket]")
        ref = doc["body"]["content"][-1]["table"]["tableRows"][-1]["tableCells"][-1]["content"]
        ref[-1] = para(text("Issue: "), text("Example ", uri), text("ticket", uri), text("\n"))
        self.assertEqual(tl.lint(md)[0], []); self.assertEqual(tl.verify_content(doc, md, PEOPLE), [])
        ref[-1]["paragraph"]["elements"][2]["textRun"]["textStyle"].clear()
        self.assertIn("Appendix", " ".join(tl.verify_content(doc, md, PEOPLE)))

    def test_schema_rounding_on_green_cell_passes(self):
        doc = good_doc(); row = doc["body"]["content"][5]["table"]["tableRows"][1]["tableCells"]
        row[1]["tableCellStyle"] = {"backgroundColor": {"color": {"rgbColor": {"red": .853, "green": .917, "blue": .826}}}}
        self.assertEqual(tl.verify_content(doc, FIXTURE, PEOPLE), [])

    def test_required_appendix_placeholder_survives_lint_and_verify(self):
        md = FIXTURE.replace("- [Example study](https://docs.google.com/document/d/example-study)<br>- *TBD - test script*", "[TBD — fill in]")
        doc = good_doc(); val = doc["body"]["content"][6]["table"]["tableRows"][1]["tableCells"][1]
        val["content"] = [para(text("[TBD — fill in]\n"))]
        self.assertFalse(tl.lint(md)[0]); self.assertEqual(tl.verify_content(doc, md, PEOPLE), [])
        val["content"] = []; self.assertIn("Appendix", " ".join(tl.verify_content(doc, md, PEOPLE)))

    def test_verify_command_reuses_publish_people_file(self):
        instructions = (SKILL_DIR / "SKILL.md").read_text()
        self.assertRegex(instructions, r'team_layout\.py publish [^\n]+ --people people\.json')
        self.assertIn("team_layout.py verify final-doc.json APPROVED.md --people people.json", instructions)

    def test_mixed_role_render_publish_verify_round_trip(self):
        # One TBD between two confirmed people, including a non-BMP character before the second
        # chip; a styled name can occupy >1 text run and names can have different directory labels.
        md = FIXTURE.replace("Example Engineer (Engineering), Example Designer (Design)",
                             "Example Engineer (Engineering), [TBD — fill in] (🟢 Ops), Example Designer (Design)")
        doc = good_doc(); observed = []; imported = None
        for i, el in enumerate(doc['body']['content'][4:]): el['startIndex'] = 500 + i * 1000
        # Mock raw Docs offsets for paragraph/style writes; tables are spaced apart so the
        # fake importer can keep its independent RACI range map at the start of the Doc.
        for table_el in doc['body']['content'][4:]:
            pos = table_el['startIndex'] + 1
            for row in table_el['table']['tableRows']:
                for cell_ in row['tableCells']:
                    for node in cell_['content']:
                        node['startIndex'] = pos
                        for run in node['paragraph']['elements']:
                            run['startIndex'] = pos
                            pos += tl.utf16_len(run.get('textRun', {}).get('content', '\ufffc'))
        def gws(_binary, *args, body=None, cwd=None):
            nonlocal imported
            if args[:3] == ('drive', 'files', 'create'):
                imported = ImportedRaci((Path(cwd) / args[args.index('--upload') + 1]).read_text())
                self.assertEqual(list(imported.ranges.values()), list(PEOPLE))
                doc['body']['content'][:4] = imported.rows; observed.append('import')
                return {'id': 'fixture-doc'}
            if args[:3] == ('docs', 'documents', 'get'):
                observed.append('fetch'); return dict(doc, revisionId=str(len(observed)))
            self.assertEqual(args[:3], ('docs', 'documents', 'batchUpdate'))
            self.assertEqual(body['writeControl']['requiredRevisionId'], str(len(observed)))
            req = body['requests']
            if 'updateDocumentStyle' in req[0]:
                observed.append('layout')
                # Mock run: the same revision-bound batch makes one page footer for every page.
                self.assertIn({'createFooter': {'type': 'DEFAULT'}}, req)
                doc['documentStyle']['defaultFooterId'] = 'kix.footer'
                doc['footers'] = {'kix.footer': {'content': [{'endIndex': 1, 'paragraph': {'elements': [{'endIndex': 1, 'textRun': {'content': '\n'}}]}}]}}
                return {}
            if any(r.get('insertText', {}).get('location', {}).get('segmentId') == 'kix.footer' for r in req):
                observed.append('footer')
                inserted = next(r['insertText'] for r in req if 'insertText' in r)
                self.assertEqual((inserted['location']['index'], inserted['text']), (0, tl.RUN_FOOTERS['mock']))
                doc['footers']['kix.footer']['content'] = [para(text(inserted['text'] + '\n'))]
                return {}
            observed.append('chips'); self.assertEqual(len(req), 2 * len(PEOPLE))
            for delete, insert in zip(req[::2], req[1::2]):
                rng = delete['deleteContentRange']['range']; a, b = rng['startIndex'], rng['endIndex']
                name = imported.ranges.pop((a, b)); payload = insert['insertPerson']
                self.assertEqual(payload['location']['index'], a)
                self.assertEqual(payload['personProperties']['email'], PEOPLE[name])
                for row in imported.rows:
                    els = row['paragraph']['elements']
                    replace = [i for i, x in enumerate(els) if 'startIndex' in x and a <= x['startIndex'] < b]
                    if replace:
                        els[replace[0]:replace[-1]+1] = [person('Directory display name', PEOPLE[name])]; break
                else: self.fail('Chip range was not in a role paragraph')
            return {}
        with tempfile.TemporaryDirectory() as tmp:
            html = Path(tmp) / 'plan.html'; html.write_text(tl.to_html(md)); people_path = Path(tmp) / 'people.json'
            people_path.write_text(json.dumps(PEOPLE))
            with mock.patch.object(tl, 'gws', side_effect=gws):
                result = tl.publish(str(html), 'Example', 'fixture-folder', str(people_path), sys.executable, run_type="mock")
            self.assertEqual(result['names_without_email'], []); self.assertEqual(result['chips'], len(PEOPLE))
            self.assertEqual(observed, ['import', 'fetch', 'layout', 'fetch', 'chips', 'fetch', 'footer']); self.assertFalse(imported.ranges)
            self.assertEqual(tl.verify_content(doc, md, json.loads(people_path.read_text())), [])
            import plan_native
            self.assertEqual(plan_native.footer_problems(doc, tl.RUN_FOOTERS['mock']), [])

    def test_incomplete_mapping_refused_before_upload(self):
        with tempfile.TemporaryDirectory() as tmp:
            html = Path(tmp) / 'plan.html'; html.write_text(tl.to_html(FIXTURE))
            mapping = Path(tmp) / 'people.json'; mapping.write_text('{}')
            with mock.patch.object(tl, 'gws') as api, self.assertRaises(tl.LayoutError):
                tl.publish(str(html), 'Example', 'folder', str(mapping), sys.executable, run_type="mock")
            api.assert_not_called()

    # Finding 6 — publish uploads the file it was given
    def test_publish_uploads_from_the_files_own_folder(self):
        tmp = Path(tempfile.mkdtemp())
        study, other = tmp / "study", tmp / "other"
        study.mkdir(); other.mkdir()
        (study / "plan.html").write_text("<p>study A</p>"); (other / "plan.html").write_text("<p>study B</p>")
        log = tmp / "gws.log"
        fake = other / "dispatcher"
        (other / "gws").symlink_to(fake.name)
        fake.write_text(f"""#!/bin/sh
[ "${{0##*/}}" = gws ] || exit 2
echo "$PWD|$*" >> {log}
case "$*" in
  *"files create"*) echo '{{"id":"DOC1","webViewLink":"https://docs.google.com/document/d/DOC1"}}' ;;
  *"documents get"*) echo '{{"revisionId":"r1","body":{{"content":[]}}}}' ;;
  *) echo '{{}}' ;;
esac
""")
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        cwd = os.getcwd(); os.chdir(other)
        try:
            tl.publish(str(study / "plan.html"), "Plan", "FOLDER", None, "./gws", run_type="real")
        finally:
            os.chdir(cwd)
        first = log.read_text().splitlines()[0]
        self.assertTrue(first.startswith(str(study.resolve()) + "|") or first.startswith(str(study) + "|"), first)

    def test_publish_refuses_missing_file_before_creating(self):
        tmp = Path(tempfile.mkdtemp())
        log = tmp / "gws.log"; fake = tmp / "gws"
        fake.write_text(f"#!/bin/sh\necho called >> {log}\necho '{{}}'\n"); fake.chmod(0o755)
        with self.assertRaises(tl.LayoutError):
            tl.publish(str(tmp / "nope.html"), "Plan", "FOLDER", None, str(fake), run_type="real")
        self.assertFalse(log.exists())


if __name__ == "__main__":
    unittest.main()

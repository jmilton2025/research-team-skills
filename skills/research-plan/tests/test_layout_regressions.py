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


CHIP_STYLE = {"fontSize": {"magnitude": tl.RACI_PT, "unit": "PT"}, "weightedFontFamily": {"fontFamily": "DM Sans"}}


def person(name, email, style=CHIP_STYLE):
    # publish styles each chip like its RACI line (9pt, the line's font); the fixture models that result.
    return {"person": {"personProperties": {"name": name, "email": email}, "textStyle": json.loads(json.dumps(style))}}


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
          "Example Engineer": "engineer@example.com", "Example Designer": "designer@example.com",
          "Example Writer": "writer@example.com"}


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
        space = {"magnitude": tl.LIST_ITEM_SPACE_PT, "unit": "PT"}   # publish adds space around each list item
        p["paragraph"]["paragraphStyle"] = {"spaceAbove": dict(space), "spaceBelow": dict(space),
                                            "spacingMode": "NEVER_COLLAPSE"}
    return p


def good_doc():
    plan = tl.parse(FIXTURE)
    raci = [para(text("Respon"), text("sible: "), person("Example Researcher", PEOPLE["Example Researcher"]), text(" (UX Research)\n")),
            para(text("Accountable: "), person("Example Owner", PEOPLE["Example Owner"]), text(" (Product)\n")),
            para(text("Consulted: "), person("Example Engineer", PEOPLE["Example Engineer"]), text(" (Engineering), "),
                 person("Example Designer", PEOPLE["Example Designer"]), text(", "),
                 person("Example Writer", PEOPLE["Example Writer"]), text(" (Design)\n")),
            para(text("Informed: [TBD — fill in]\n"))]
    for p in raci:                                   # the RACI line is 9pt text (the HTML's .raci li size)
        for x in p["paragraph"]["elements"]:
            if "textRun" in x:
                x["textRun"]["textStyle"]["fontSize"] = {"magnitude": tl.RACI_PT, "unit": "PT"}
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
            run = text(piece); run["textRun"]["textStyle"]["fontSize"] = {"magnitude": tl.RACI_PT, "unit": "PT"}
            self.els.append(dict(run, startIndex=self.pos, endIndex=end)); self.pos = end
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
        md = FIXTURE.replace("Example Engineer (Engineering), Example Designer, Example Writer (Design)",
                             "Example Engineer (Engineering), [TBD — fill in] (🟢 Ops), Example Designer, Example Writer (Design)")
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
                        node['endIndex'] = pos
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
            observed.append('chips'); self.assertEqual(len(req), 3 * len(PEOPLE))
            for delete, insert, style in zip(req[::3], req[1::3], req[2::3]):
                rng = delete['deleteContentRange']['range']; a, b = rng['startIndex'], rng['endIndex']
                name = imported.ranges.pop((a, b)); payload = insert['insertPerson']
                self.assertEqual(payload['location']['index'], a)
                self.assertEqual(payload['personProperties']['email'], PEOPLE[name])
                # Same revision-bound batch: the new chip (one index wide) takes the RACI line's 9pt size.
                # Docs ignores a font family on person chips, so none is sent (live run, 2026-12-10).
                self.assertEqual(style['updateTextStyle']['range'], {'startIndex': a, 'endIndex': a + 1})
                self.assertEqual(style['updateTextStyle']['textStyle'], {'fontSize': {'magnitude': 9, 'unit': 'PT'}})
                self.assertEqual(style['updateTextStyle']['fields'], 'fontSize')
                for row in imported.rows:
                    els = row['paragraph']['elements']
                    replace = [i for i, x in enumerate(els) if 'startIndex' in x and a <= x['startIndex'] < b]
                    if replace:
                        els[replace[0]:replace[-1]+1] = [person('Directory display name', PEOPLE[name],
                                                                {**style['updateTextStyle']['textStyle']})]; break
                else: self.fail('Chip range was not in a role paragraph')
            return {}
        with tempfile.TemporaryDirectory() as tmp:
            html = Path(tmp) / 'plan.html'; html.write_text(tl.to_html(md)); people_path = Path(tmp) / 'people.json'
            people_path.write_text(json.dumps(PEOPLE))
            with mock.patch.object(tl, 'gws', side_effect=gws), \
                    mock.patch.object(tl, 'fix_band_breaks', return_value={'passes': 0, 'moved': [], 'still_isolated': []}) as bands:
                result = tl.publish(str(html), 'Example', 'fixture-folder', str(people_path), sys.executable, run_type="mock")
            bands.assert_called_once()        # the post-render band pass runs last, in the file's own folder
            self.assertEqual(bands.call_args.args[4], str(Path(tmp).resolve()))
            self.assertEqual(result['band_breaks'], {'passes': 0, 'moved': [], 'still_isolated': []})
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


class FlowChangeTest(unittest.TestCase):
    """2026-12-10 flow change: chip text style, plain-text names, list spacing, trailing paragraph."""

    def raci_chips(self, doc):
        return [x for e in doc["body"]["content"][:4] for x in e["paragraph"]["elements"] if "person" in x]

    def test_chip_size_and_font_must_match_the_raci_line(self):
        for change in ("size", "font", "unset"):
            with self.subTest(change=change):
                doc = good_doc(); chip = self.raci_chips(doc)[2]
                if change == "size": chip["person"]["textStyle"]["fontSize"]["magnitude"] = 11
                if change == "font": chip["person"]["textStyle"]["weightedFontFamily"]["fontFamily"] = "Arial"
                if change == "unset": chip["person"].pop("textStyle")
                self.assertIn("people chip", " ".join(tl.verify_content(doc, FIXTURE, PEOPLE)))
        doc = good_doc()                      # the chip is compared to the line's own size, and the line must be 9pt
        for x in doc["body"]["content"][1]["paragraph"]["elements"]:
            if "textRun" in x: x["textRun"]["textStyle"]["fontSize"]["magnitude"] = 10
        joined = " ".join(tl.verify_content(doc, FIXTURE, PEOPLE))
        self.assertIn("RACI Accountable: the line is 10pt; it must be 9pt", joined)
        self.assertIn("RACI Accountable: a people chip is 9pt", joined)
        doc = good_doc()                      # live Docs: 9pt kept, family dropped (like the template's own chips)
        for chip in self.raci_chips(doc):
            chip["person"]["textStyle"].pop("weightedFontFamily")
        self.assertEqual(tl.verify_content(doc, FIXTURE, PEOPLE), [])
        doc = good_doc()                      # the line's own font (here Arial runs) is the target, not a fixed name
        for e in doc["body"]["content"][:4]:
            for x in e["paragraph"]["elements"]:
                (x["person"] if "person" in x else x["textRun"])["textStyle"]["weightedFontFamily"] = {"fontFamily": "Arial"}
        self.assertEqual(tl.verify_content(doc, FIXTURE, PEOPLE), [])

    def test_chip_requests_style_each_chip_like_its_line(self):
        doc = {"body": {"content": [{"startIndex": 1, "endIndex": 40, "paragraph": {"elements": [
            {"startIndex": 1, "textRun": {"content": "Consulted: Example Engineer (Engineering)\n",
                                         "textStyle": {"weightedFontFamily": {"fontFamily": "DM Sans"}, "fontSize": {"magnitude": 9, "unit": "PT"}}}}]}}]}}
        reqs, missing = tl.chip_requests(doc, {"Example Engineer": "engineer@example.com"})
        self.assertEqual(missing, [])
        self.assertEqual([next(iter(r)) for r in reqs], ["deleteContentRange", "insertPerson", "updateTextStyle"])
        start = 1 + len("Consulted: ")
        self.assertEqual(reqs[2]["updateTextStyle"], {"range": {"startIndex": start, "endIndex": start + 1},
                         "textStyle": {"fontSize": {"magnitude": 9, "unit": "PT"}}, "fields": "fontSize"})

    def test_plain_text_names_carry_no_chip_shading(self):
        mapping = dict(PEOPLE, **{"Example Writer": ""})
        doc = good_doc(); consulted = doc["body"]["content"][2]["paragraph"]["elements"]
        gray = {"color": {"rgbColor": {"red": 0.91, "green": 0.918, "blue": 0.929}}}
        consulted[-2:] = [{"textRun": {"content": "Example Writer", "textStyle": {"backgroundColor": gray}}}, text(" (Design)\n")]
        self.assertIn("plain text is shaded like a chip ('Example Writer')", " ".join(tl.verify_content(doc, FIXTURE, mapping)))
        consulted[-2]["textRun"]["textStyle"] = {}
        self.assertEqual(tl.verify_content(doc, FIXTURE, mapping), [])
        # publish clears the HTML's chip background on every RACI line in the first batch, before chips go in
        for i, e in enumerate(doc["body"]["content"]):
            e["startIndex"], e["endIndex"] = 100 * i + 1, 100 * i + 60
        reqs = tl.raci_unshade_requests(doc)
        self.assertEqual(len(reqs), 4)
        self.assertEqual(reqs[2], {"updateTextStyle": {"range": {"startIndex": 201, "endIndex": 259}, "textStyle": {},
                                                       "fields": "backgroundColor"}})
        with mock.patch.object(tl.plan_native, "style_requests", return_value=[]), \
                mock.patch.object(tl, "list_spacing_requests", return_value=[]):
            self.assertTrue(all(r in tl.layout_requests(doc) for r in reqs))

    def test_empty_mapping_keeps_a_plain_text_name_without_blocking(self):
        mapping = dict(PEOPLE, **{"Example Writer": ""})
        doc = good_doc(); consulted = doc["body"]["content"][2]["paragraph"]["elements"]
        consulted[-2:] = [text("Example Writer (Design)\n")]
        self.assertEqual(tl.verify_content(doc, FIXTURE, mapping), [])
        self.assertIn("RACI Consulted", " ".join(tl.verify_content(good_doc(), FIXTURE, mapping)))  # a chip there is wrong
        line = {"startIndex": 1, "paragraph": {"elements": [{"startIndex": 1, "textRun": {
            "content": "Consulted: Example Engineer (Engineering), Example Designer, Example Writer (Design)\n"}}]}}
        plain_names = []
        reqs, missing = tl.chip_requests({"body": {"content": [line]}}, mapping, plain_names)
        self.assertEqual((missing, plain_names), ([], ["Example Writer"]))
        self.assertEqual(sum("insertPerson" in r for r in reqs), 2)
        with tempfile.TemporaryDirectory() as tmp:     # publish accepts "" and reports the name; a missing entry still blocks
            html = Path(tmp) / "plan.html"; html.write_text(tl.to_html(FIXTURE))
            people = Path(tmp) / "people.json"; people.write_text(json.dumps(mapping))
            calls = []
            def gws(_binary, *args, body=None, cwd=None):
                calls.append(args[:3])
                if args[:3] == ("drive", "files", "create"): return {"id": "doc", "webViewLink": "https://docs.google.com/document/d/doc"}
                if args[:3] == ("docs", "documents", "get"):
                    return {"revisionId": "r", "documentStyle": {"defaultFooterId": "f"}, "body": {"content": [line]},
                            "footers": {"f": {"content": [para(text(tl.RUN_FOOTERS["mock"] + "\n"))]}}}
                return {}
            with mock.patch.object(tl, "gws", side_effect=gws), mock.patch.object(tl.page_evidence, "preflight"):
                result = tl.publish(str(html), "Example", "folder", str(people), sys.executable, run_type="mock")
            self.assertEqual(result["names_plain_text"], ["Example Writer"]); self.assertEqual(result["chips"], 2)
            del mapping["Example Writer"]; people.write_text(json.dumps(mapping))
            with mock.patch.object(tl, "gws") as api, self.assertRaises(tl.LayoutError):
                tl.publish(str(html), "Example", "folder", str(people), sys.executable, run_type="mock")
            api.assert_not_called()

    def test_overview_list_items_get_space_before_and_after(self):
        doc = good_doc(); pos = 1
        for row in doc["body"]["content"][4]["table"]["tableRows"]:
            for c in row["tableCells"]:
                for node in c["content"]:
                    node["startIndex"], node["endIndex"] = pos, pos + 10; pos += 10
        reqs = tl.list_spacing_requests(doc)
        bullets = [n for row in doc["body"]["content"][4]["table"]["tableRows"] if len(row["tableCells"]) == 2
                   for n in row["tableCells"][1]["content"] if "bullet" in n["paragraph"]]
        self.assertEqual(len(reqs), len(bullets)); self.assertTrue(bullets)
        self.assertEqual(reqs[0]["updateParagraphStyle"]["paragraphStyle"],
                         {"spaceAbove": {"magnitude": tl.LIST_ITEM_SPACE_PT, "unit": "PT"}, "spaceBelow": {"magnitude": tl.LIST_ITEM_SPACE_PT, "unit": "PT"},
                          "spacingMode": "NEVER_COLLAPSE"})
        self.assertEqual(reqs[0]["updateParagraphStyle"]["fields"], "spaceAbove,spaceBelow,spacingMode")
        for i, el in enumerate(doc["body"]["content"]):
            el.setdefault("startIndex", 1000 + i)
        with mock.patch.object(tl.plan_native, "style_requests", return_value=[]):   # font repair is tested elsewhere
            self.assertTrue(all(r in tl.layout_requests(doc) for r in reqs), "layout batch carries the list spacing")
        bullets[0]["paragraph"]["paragraphStyle"].pop("spaceBelow")
        self.assertIn("list item", " ".join(tl.verify_content(doc, FIXTURE, PEOPLE)))
        for b in bullets:                     # approved list items shown as plain paragraphs: not silently "spaced"
            b["paragraph"].pop("bullet")
        self.assertIn("the Doc shows none as a list", " ".join(tl.verify_content(doc, FIXTURE, PEOPLE)))

    def footer_doc(self):
        doc = good_doc()
        for i, el in enumerate(doc["body"]["content"]):
            el["startIndex"], el["endIndex"] = i * 100 + 1, i * 100 + 90
        footer = tl.RUN_FOOTERS["mock"]
        doc["body"]["content"].append({"startIndex": 701, "endIndex": 702 + tl.utf16_len(footer),
                                       "paragraph": {"elements": [text(footer + "\n")]}})
        return doc, footer

    def test_moved_footer_leaves_a_final_paragraph_that_takes_no_space(self):
        doc, footer = self.footer_doc()
        setup = tl.footer_setup_requests(doc, footer); trail = tl.trailing_paragraph_requests(doc, footer)
        self.assertIn({"deleteContentRange": {"range": {"startIndex": 701, "endIndex": 701 + tl.utf16_len(footer)}}}, setup)
        self.assertEqual(trail, [
            {"updateParagraphStyle": {"range": {"startIndex": 701, "endIndex": 702},
             "paragraphStyle": {"spaceAbove": {"magnitude": 0, "unit": "PT"}, "spaceBelow": {"magnitude": 0, "unit": "PT"}, "lineSpacing": 100},
             "fields": "spaceAbove,spaceBelow,lineSpacing"}},
            {"updateTextStyle": {"range": {"startIndex": 701, "endIndex": 702}, "textStyle": {"fontSize": {"magnitude": 1, "unit": "PT"}},
             "fields": "fontSize"}}])
        # An empty final paragraph after the moved footer: indexes shift by the deleted footer text.
        doc["body"]["content"].append({"startIndex": doc["body"]["content"][-1]["endIndex"], "endIndex": doc["body"]["content"][-1]["endIndex"] + 1,
                                       "paragraph": {"elements": [text("\n")]}})
        self.assertEqual(tl.trailing_paragraph_requests(doc, footer)[0]["updateParagraphStyle"]["range"], {"startIndex": 702, "endIndex": 703})
        doc["body"]["content"][-1]["paragraph"]["elements"] = [text("Body text the plan approved\n")]
        self.assertEqual(tl.trailing_paragraph_requests(doc, footer), [])          # never restyle real content
        real = good_doc(); real["body"]["content"].append({"startIndex": 700, "endIndex": 701, "paragraph": {"elements": [text("\n")]}})
        self.assertEqual(tl.trailing_paragraph_requests(real, None)[1]["updateTextStyle"]["range"], {"startIndex": 700, "endIndex": 701})

    def test_verify_tolerates_the_tiny_trailing_paragraph(self):
        doc = good_doc()
        doc["body"]["content"].append({"paragraph": {"elements": [{"textRun": {"content": "\n", "textStyle": {"fontSize": {"magnitude": 1, "unit": "PT"}}}}],
                                       "paragraphStyle": {"spaceAbove": {"magnitude": 0, "unit": "PT"}, "spaceBelow": {"magnitude": 0, "unit": "PT"}}}})
        self.assertEqual(tl.verify_content(doc, FIXTURE, PEOPLE), [])

    # Live run 2026-12-10: with 6pt list spacing, "Key Information" ended page 1 alone and "Project
    # Details" ended page 2 alone. publish now pushes such a band to the next page by itself.
    def band_layout(self, doc, isolated=("Key Information",), footer=None):
        """Synthetic PDF evidence for doc: everything up to and including each isolated band on one page."""
        import plan_native
        pages, page, top = [], [], 60
        for el, family, role, row in plan_native.paragraphs(doc):
            txt = plan_native.visible(el["paragraph"])
            label = txt == "TL;DR Summary of findings"
            span_top = 380 if label else 470 if txt in isolated else top
            page.append((span_top, 60 if role in ("label", "band") else 222, 21 if role == "band" else 13, txt, family.replace(" ", "")))
            top += 1
            if txt in isolated:
                if footer: page.append((563, 54, 10, footer, "DMSans"))
                pages.append({"height": 612.0, "spans": page}); page, top = [], 60
        if footer: page.append((563, 54, 10, footer, "DMSans"))
        return pages + [{"height": 612.0, "spans": page}]

    def indexed_doc(self):
        doc = good_doc()
        content = doc["body"]["content"]
        content.insert(6, {"paragraph": {"elements": [text(" \n")]}})          # the spacer before the Appendix table
        for i, e in enumerate(content):
            e["startIndex"], e["endIndex"] = 1000 * i + 1, 1000 * i + 900
        return doc

    def test_isolated_band_gets_pushed_by_the_row_before_it(self):
        import plan_native
        doc = self.indexed_doc(); layout = self.band_layout(doc)
        pages = [[(t, f) for *_, t, f in p["spans"]] for p in layout]
        self.assertEqual(plan_native.heading_breaks(doc, pages), [(1, "Key Information")])
        self.assertIn("Page 1: isolated heading Key Information",
                      plan_native.check(doc, tl.parse(FIXTURE), None, pages))   # the same finding verify reports
        reqs, bands = tl.band_break_requests(doc, layout, None)
        self.assertEqual(bands, ["Key Information"])
        # bottom margin at 612 - 54 = 558; the band row (21 + 6 + 9 + 2 = 38pt) is centred on it, so the
        # TL;DR row (label at 380, row top 373) must reach 558 - 19 = 539: a 166pt minimum height.
        self.assertEqual(reqs, [{"updateTableRowStyle": {"tableStartLocation": {"index": 4001}, "rowIndices": [1],
                                 "tableRowStyle": {"minRowHeight": {"magnitude": 166.0, "unit": "PT"}}, "fields": "minRowHeight"}}])
        footer = tl.RUN_FOOTERS["mock"]                   # a mock run's page footer is stripped before the check
        self.assertEqual(tl.band_break_requests(doc, self.band_layout(doc, footer=footer), footer)[0], reqs)
        self.assertEqual(tl.band_break_requests(doc, self.band_layout(doc, isolated=()), None), ([], []))
        # Two isolated bands: fix only the first this pass (moving it shifts every later position).
        two, bands = tl.band_break_requests(doc, self.band_layout(doc, isolated=("Key Information", "Project Details")), None)
        self.assertEqual(bands, ["Key Information", "Project Details"]); self.assertEqual(two, reqs)

    def test_isolated_appendix_band_gets_space_after_the_paragraph_before_its_table(self):
        doc = self.indexed_doc()
        doc["body"]["content"][6]["paragraph"]["paragraphStyle"] = {"spaceBelow": {"magnitude": 4, "unit": "PT"}}
        reqs, bands = tl.band_break_requests(doc, self.band_layout(doc, isolated=("Appendix",)), None)
        self.assertEqual(bands, ["Appendix"])
        # band row top 470 - 7 = 463 must move to 539: 76pt more than the 4pt already below the spacer.
        self.assertEqual(reqs, [{"updateParagraphStyle": {"range": {"startIndex": 6001, "endIndex": 6900},
                                 "paragraphStyle": {"spaceBelow": {"magnitude": 80.0, "unit": "PT"}}, "fields": "spaceBelow"}}])

    def test_fix_band_breaks_rechecks_with_fresh_revisions_and_stops(self):
        doc = self.indexed_doc()
        for still, expected_batches in ((False, 1), (True, tl.BAND_FIX_PASSES)):
            with self.subTest(still_isolated=still):
                revisions, batches, exports = iter(range(1, 10)), [], []
                def fetch():
                    return dict(doc, revisionId=f"r{next(revisions)}")
                def batch(reqs, rev):
                    batches.append((rev, reqs))
                def gws(_binary, *args, body=None, cwd=None):
                    exports.append((args, cwd)); return {}
                layouts = lambda _pdf: self.band_layout(doc, isolated=("Key Information",) if still or not batches else ())
                with mock.patch.object(tl, "gws", side_effect=gws), mock.patch.object(tl.page_evidence, "read_layout", side_effect=layouts):
                    report = tl.fix_band_breaks("gws", "DOC", fetch, batch, "/private/work", None)
                self.assertEqual(len(batches), expected_batches)
                self.assertEqual([rev for rev, _ in batches], [f"r{k}" for k in range(1, expected_batches + 1)])  # each from a fresh fetch
                self.assertTrue(all("updateTableRowStyle" in r[0] for _, r in batches))
                self.assertEqual(exports[0], (("drive", "files", "export", "--params", json.dumps({"fileId": "DOC", "mimeType": "application/pdf"}),
                                               "--output", tl.LAYOUT_PDF), "/private/work"))
                self.assertEqual(len(exports), expected_batches + 1)          # every fix is re-checked once more
                self.assertEqual(report["still_isolated"], ["Key Information"] if still else [])
                self.assertEqual(report["passes"], expected_batches)

    def test_tbd_only_decision_row_puts_no_decision_rule_under_the_title(self):
        import plan_native
        md = FIXTURE.replace("| **What decisions will be made with this research?** | - Decide go, revise, or rethink for each design.<br>- "
                             "<u>Proposed definitions, to confirm with the decision owner in Week 1:</u> go = ship as designed; revise = "
                             "fix named issues first; rethink = needs a new design. |",
                             "| **What decisions will be made with this research?** | [TBD — fill in] |")
        self.assertNotEqual(md, FIXTURE)
        plan = tl.parse(md)
        self.assertEqual((plan["decision"], plan["decision_text"]), (None, None))
        self.assertNotIn('class="decision"', tl.to_html(md))
        doc = {"body": {"content": [{"paragraph": {"elements": [text(plan["crumb"] + "\n")]}},
                                    {"paragraph": {"elements": [text(plan["title"] + "\n")]}},
                                    {"paragraph": {"elements": [text("Proposed decision rule: [TBD — fill in]\n")]}}]}}
        self.assertIn("no decision rule goes under the title", " ".join(plan_native.check(doc, plan, None, [[("x", "DMSans")]])))
        doc["body"]["content"].pop()
        self.assertNotIn("decision", " ".join(plan_native.check(doc, plan, None, [[("x", "DMSans")]])))

    def test_page_ending_table_without_a_spilled_page_has_no_blank_page(self):
        # Page evidence for a mock run whose Appendix table ends at the bottom of page 2. Before the
        # fix, the 8pt/14pt-above final paragraph spilled onto page 3, which held only the page footer.
        import plan_native
        from page_evidence import PageEvidence
        footer = tl.RUN_FOOTERS["mock"]
        body = [[("Research Project Plan", "DMSerifDisplay"), (footer, "DMSans"), ("1", "DMSans")],
                [("Appendix Additional UXR docs Example study", "DMSans"), (footer, "DMSans"), ("2", "DMSans")]]
        spilled = body + [[(footer, "DMSans"), ("3", "DMSans")]]
        kept, problems = plan_native.strip_footer(spilled, footer)
        self.assertEqual(problems, [])
        self.assertIn("Page 3: blank or has no readable text", PageEvidence(kept).problems)
        kept, problems = plan_native.strip_footer(body, footer)     # the no-space final paragraph never spills
        self.assertEqual((problems, PageEvidence(kept).problems), ([], []))


if __name__ == "__main__":
    unittest.main()

"""Offline tests for scripts/script_doc_layout.py (no network)."""
import copy
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scripts"))
import script_doc_layout as L  # noqa: E402

SPEC = json.loads((HERE / "fixtures" / "example-script-spec.json").read_text(encoding="utf-8"))


def empty_doc():
    return {"revisionId": "r1", "body": {"content": [{"startIndex": 0, "endIndex": 1, "sectionBreak": {}},
                                                     {"startIndex": 1, "endIndex": 2, "paragraph": {"elements": [{"textRun": {"content": "\n"}}]}}]}}


class StyleValues(unittest.TestCase):
    def test_design_tokens_match_reference_doc(self):
        s = L.STYLE
        self.assertEqual((s["page"]["width_pt"], s["page"]["height_pt"], s["page"]["margin_pt"]), (792, 612, 72))
        self.assertEqual(s["table"]["column_widths_pt"], [144, 554.4])
        self.assertEqual(s["table"]["bands"], ["Key Information", "Script", "Notes for the Programmer"])
        self.assertEqual(s["colors"]["green"], "#003D29")
        self.assertEqual(s["colors"]["band_text"], "#F3F3F3")
        self.assertEqual(s["top"]["title"]["size"], 26)
        self.assertEqual(s["top"]["heading"]["text"], "Study Overview")
        self.assertEqual(s["table"]["option"]["bullet"], "BULLET_CHECKBOX")


class Spec(unittest.TestCase):
    def test_example_spec_is_valid(self):
        L.validate_spec(SPEC)

    def test_questions_must_be_numbered_in_order(self):
        bad = copy.deepcopy(SPEC)
        bad["script"][1]["groups"][0]["questions"][0]["n"] = 5
        with self.assertRaises(L.SpecError):
            L.validate_spec(bad)

    def test_raci_order_enforced(self):
        bad = copy.deepcopy(SPEC)
        bad["raci"][0], bad["raci"][1] = bad["raci"][1], bad["raci"][0]
        with self.assertRaises(L.SpecError):
            L.validate_spec(bad)

    def test_script_ends_with_thank_you_card(self):
        bad = copy.deepcopy(SPEC)
        bad["script"].pop()
        with self.assertRaises(L.SpecError):
            L.validate_spec(bad)


class Plan(unittest.TestCase):
    def test_table_has_three_bands_and_all_rows(self):
        rows = L.table_rows(SPEC)
        bands = [r["cells"][0][0][1] for r in rows if r["band"]]
        self.assertEqual(bands, L.STYLE["table"]["bands"])
        self.assertEqual(len(rows), 3 + len(SPEC["key_information"]) + len(SPEC["script"]) + len(SPEC["programmer_notes"]))

    def test_one_type_label_per_group_and_q_numbers(self):
        rows = L.table_rows(SPEC)
        paras = [p for r in rows for p in r["cells"][1]]
        types = [p for p in paras if p[0] == "type"]
        groups = sum(len(i.get("groups", [])) for i in SPEC["script"])
        self.assertEqual(len(types), groups)
        qs = [p for p in paras if p[0] == "question"]
        self.assertEqual([p[2]["number"] for p in qs], [f"Q{n}" for n in range(1, len(qs) + 1)])
        self.assertTrue(all(p[1].startswith(p[2]["number"] + "  ") for p in qs))

    def test_first_type_label_has_no_space_above_but_later_ones_do(self):
        item = next(i for i in L.table_rows(SPEC) if any(p[0] == "instruction" for p in i["cells"][1]))
        types = [p for p in item["cells"][1] if p[0] == "type"]
        self.assertFalse(types[0][2]["first"])  # follows the italic instruction
        plain = next(r for r in L.table_rows(SPEC) if r["cells"][1] and r["cells"][1][0][0] == "type")
        self.assertTrue(plain["cells"][1][0][2]["first"])

    def test_phase1_writes_top_block_in_design(self):
        reqs = L.phase1(empty_doc(), SPEC)
        text = next(r["insertText"]["text"] for r in reqs if "insertText" in r)
        lines = text.split("\n")
        self.assertEqual(lines[0], SPEC["topic"])
        self.assertEqual(lines[1], SPEC["title"])
        self.assertEqual(lines[2], "Q4 2026  ·  UserTesting or Maze  ·  Smartphone  ·  20 minutes")
        self.assertIn("Study Overview", lines)
        self.assertIn(L.PLACEHOLDER, lines)
        fonts = {r["updateTextStyle"]["textStyle"].get("weightedFontFamily", {}).get("fontFamily") for r in reqs if "updateTextStyle" in r}
        self.assertEqual(fonts - {None}, {"DM Serif Display", "DM Sans"})
        self.assertEqual(sum(1 for r in reqs if "createParagraphBullets" in r), 4)

    def test_no_test_banner_on_real_runs(self):
        real = dict(SPEC, test_artifact=False)
        text = next(r["insertText"]["text"] for r in L.phase1(empty_doc(), real) if "insertText" in r)
        self.assertNotIn("TEST ARTIFACT", text)

    def test_phase2_refuses_a_doc_that_already_has_a_table(self):
        doc = empty_doc()
        doc["body"]["content"].append({"startIndex": 2, "endIndex": 9, "table": {"rows": 1, "tableRows": []}})
        with self.assertRaises(L.SpecError):
            L.phase2(doc, SPEC)


class GuideLayout(unittest.TestCase):
    """2026-12-07 guide layout: checkbox and bullet value lines, people chips."""

    def guide(self):
        g = copy.deepcopy(SPEC)
        g["kind"] = "guide"
        g["raci"][0] = ["Responsible", "Pat Lee (UX Research)"]
        g["raci"][2] = ["Consulted", "Sam Ortiz (Engineering), Leo Park (Design)"]
        at = "@"
        g["people"] = {"Pat Lee": "pat.lee" + at + "example.com", "Leo Park": "leo.park" + at + "example.com"}
        g["programmer_notes"] = [["Pre-session checklist", [{"check": "Prototype link tested"}, {"check": "Recording on"}]],
                                 ["Post-session debrief", [{"bullet": "Task outcomes"}]]]
        return g

    def test_notes_band_and_value_kinds(self):
        rows = L.table_rows(self.guide())
        self.assertIn("Notes for the Moderator", [r["cells"][0][0][1] for r in rows if r["band"]])
        kinds = [p[0] for r in rows for p in r["cells"][1]]
        self.assertEqual(kinds.count("option") >= 2, True)
        self.assertIn("bullet", kinds)

    def test_raci_names_split(self):
        self.assertEqual(L.raci_names("Sam Ortiz (Engineering), Leo Park (Design)"), ["Sam Ortiz", "Leo Park"])
        self.assertEqual(L.raci_names("[TBD \u2014 fill in]"), [])

    def test_phase6_chips_only_names_with_email(self):
        g = self.guide()
        L.validate_spec(g)
        reqs = L.phase1(empty_doc(), g)
        text = next(r["insertText"]["text"] for r in reqs if "insertText" in r)
        # simulate the Doc after phase 1: one paragraph per line, starting at index 1
        content, i = [], 1
        for line in text.split("\n")[:-1]:
            content.append({"startIndex": i, "endIndex": i + L.u16(line) + 1,
                            "paragraph": {"elements": [{"startIndex": i, "textRun": {"content": line + "\n"}}]}})
            i += L.u16(line) + 1
        ops = L.phase6({"body": {"content": content}}, g)
        emails = [r["insertPerson"]["personProperties"]["email"] for r in ops if "insertPerson" in r]
        self.assertEqual(sorted(emails), sorted(g["people"].values()))
        starts = [r["insertPerson"]["location"]["index"] for r in ops if "insertPerson" in r]
        self.assertEqual(starts, sorted(starts, reverse=True))


class ExampleGuide(unittest.TestCase):
    def test_example_guide_spec_validates(self):
        guide = json.loads((HERE.parents[1] / "mod-guide" / "tests" / "fixtures" / "example-guide-spec.json").read_text(encoding="utf-8"))
        L.validate_spec(guide)
        labels = [r["cells"][0][0][1] for r in L.table_rows(guide)]
        self.assertIn("Notes for the Moderator", labels)
        self.assertIn("Session flow", labels)
        self.assertNotIn("Recording and privacy", labels)


class Verify(unittest.TestCase):
    def test_empty_doc_fails_with_reasons(self):
        fails = L.verify(empty_doc(), SPEC)
        self.assertTrue(any("landscape" in f for f in fails))
        self.assertTrue(any("expected 1 table" in f for f in fails))


if __name__ == "__main__":
    unittest.main()

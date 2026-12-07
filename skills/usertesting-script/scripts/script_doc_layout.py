#!/usr/bin/env python3
"""Build and verify a script or moderation guide Google Doc in the team design.

The design lives in ../references/script-doc-style.json. The content lives in a
spec JSON (schema in ../references/script-doc-design.md). The script never
invents content: every word in the Doc comes from the spec.

Commands
  validate --spec S                  check the spec only (no network)
  plan --phase N --doc D --spec S    print the batchUpdate requests for phase N
                                     (1..6) against fetched Doc JSON D. Use this
                                     with any Docs connector: apply the requests,
                                     fetch the Doc again, run the next phase.
  build --doc-id ID --spec S         run phases 1..6 with gws (each write is
                                     bound to the revision it was planned on)
  verify --doc D --spec S            read-back check of a fetched Doc

Phases: 1 page + top block + table placeholder, 2 insert table, 3 merge the
band rows + widths + fills, 4 fill the cells, 5 style the cells, 6 turn RACI
names with a work email in spec['people'] into Google people chips.
Exit codes: 0 ok, 1 verify failed / bad spec, 2 tool or network error.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
STYLE_PATH = HERE.parent / "references" / "script-doc-style.json"
PLACEHOLDER = "[[SCRIPT_TABLE]]"


def load_style() -> dict[str, Any]:
    return json.loads(STYLE_PATH.read_text(encoding="utf-8"))


STYLE = load_style()
C = STYLE["colors"]
F = STYLE["fonts"]


def u16(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def pt(value: float) -> dict[str, Any]:
    return {"magnitude": value, "unit": "PT"}


def rgb(hex_value: str) -> dict[str, Any]:
    h = hex_value.lstrip("#")
    return {"color": {"rgbColor": {"red": int(h[0:2], 16) / 255, "green": int(h[2:4], 16) / 255, "blue": int(h[4:6], 16) / 255}}}


def hex_of(color: dict[str, Any] | None) -> str | None:
    if not color:
        return None
    c = color.get("color", {}).get("rgbColor")
    if c is None:
        return None
    return "#%02X%02X%02X" % tuple(int(round(c.get(k, 0) * 255)) for k in ("red", "green", "blue"))


# ---------------------------------------------------------------- spec

class SpecError(ValueError):
    pass


def validate_spec(spec: dict[str, Any]) -> None:
    def need(cond: bool, msg: str) -> None:
        if not cond:
            raise SpecError(msg)

    for key in ("topic", "title", "context", "raci", "key_information", "script", "programmer_notes"):
        need(key in spec, f"spec is missing '{key}'")
    need(isinstance(spec["context"], list) and spec["context"], "context must be a non-empty list")
    roles = [r[0] for r in spec["raci"]]
    need(roles == ["Responsible", "Accountable", "Consulted", "Informed"], "raci must list Responsible, Accountable, Consulted, Informed in that order")
    for row in spec["key_information"] + spec["programmer_notes"]:
        need(isinstance(row, list) and len(row) == 2 and all(row), f"label/value row must have 2 non-empty parts: {row!r}")
    seen: list[int] = []
    for item in spec["script"]:
        need(item.get("label"), f"script part without a label: {item!r}")
        need(("card" in item) != ("groups" in item), f"script part '{item['label']}' needs exactly one of 'card' or 'groups'")
        for group in item.get("groups", []):
            need(group.get("type"), f"group without a type label in '{item['label']}'")
            need(group.get("questions"), f"empty group in '{item['label']}'")
            for q in group["questions"]:
                if "bullet" in q:
                    need(isinstance(q["bullet"], str) and q["bullet"], f"empty bullet in '{item['label']}'")
                    continue
                need(isinstance(q.get("n"), int) and q.get("text"), f"question needs 'n' and 'text' (or 'bullet') in '{item['label']}'")
                seen.append(q["n"])
    need(seen == list(range(1, len(seen) + 1)), f"questions must run Q1..Q{len(seen)} in order, got {seen}")
    if spec.get("kind", "script") == "script":
        need(spec["script"][0].get("card") and spec["script"][-1].get("card"), "the script starts with the intro card and ends with the thank-you card")
    need(spec.get("kind", "script") in ("script", "guide"), "kind must be 'script' or 'guide'")


def table_rows(spec: dict[str, Any]) -> list[dict[str, Any]]:
    """Every table row with its cell paragraphs: (kind, text, extra)."""
    bands = band_names(spec)
    rows: list[dict[str, Any]] = []

    def band(name: str) -> None:
        rows.append({"band": True, "cells": [[("band", name, {})], []]})

    def kv(label: str, value: Any, kind: str = "value") -> None:
        values = value if isinstance(value, list) else [value]
        cell = []
        for v in values:
            if isinstance(v, dict) and "check" in v:
                cell.append(("option", v["check"], {}))      # checkbox line (e.g. pre-session checklist)
            elif isinstance(v, dict) and "bullet" in v:
                cell.append(("bullet", v["bullet"], {}))     # round bullet (e.g. post-session debrief)
            else:
                cell.append((kind, v, {}))
        rows.append({"band": False, "cells": [[("label", label, {})], cell]})

    band(bands[0])
    for label, value in spec["key_information"]:
        kv(label, value)
    band(bands[1])
    gap = STYLE["table"]["question"]["number_gap"]
    for item in spec["script"]:
        if "card" in item:
            kv(item["label"], item["card"], "card")
            continue
        paras: list[tuple[str, str, dict[str, Any]]] = []
        if item.get("instruction"):
            paras.append(("instruction", item["instruction"], {}))
        for group in item["groups"]:
            paras.append(("type", group["type"], {"first": not paras}))
            for q in group["questions"]:
                if "bullet" in q:
                    paras.append(("bullet", q["bullet"], {}))
                    continue
                number = f"Q{q['n']}"
                paras.append(("question", f"{number}{gap}{q['text']}", {"number": number}))
                for option in q.get("options", []):
                    paras.append(("option", option, {}))
        rows.append({"band": False, "cells": [[("label", item["label"], {})], paras]})
    band(bands[2])
    for label, value in spec["programmer_notes"]:
        kv(label, value)
    return rows


def band_names(spec: dict[str, Any]) -> list[str]:
    """Key Information, Script, then the notes band (programmer for a script, moderator for a guide)."""
    bands = list(STYLE["table"]["bands"])
    bands[2] = spec.get("notes_band") or STYLE["table"]["notes_band_by_kind"][spec.get("kind", "script")]
    return bands


def top_paragraphs(spec: dict[str, Any]) -> list[tuple[str, str, dict[str, Any]]]:
    top = STYLE["top"]
    paras = [("topic", spec["topic"], {}), ("title", spec["title"], {}),
             ("context", top["context"]["separator"].join(spec["context"]), {})]
    if spec.get("test_artifact"):
        paras.append(("warning", "⚠️ TEST ARTIFACT — generated for a mock-run / demo, not a real deliverable. Do not file or share as real research.", {}))
    for role, who in spec["raci"]:
        paras.append(("raci", f"{role}: {who}", {"label": f"{role}:"}))
    paras.append(("heading", top["heading"]["text"], {}))
    paras.append(("placeholder", PLACEHOLDER, {}))
    return paras


# ---------------------------------------------------------------- doc helpers

def body(doc: dict[str, Any]) -> list[dict[str, Any]]:
    if "body" in doc:
        return doc["body"]["content"]
    return doc["tabs"][0]["documentTab"]["body"]["content"]


PEOPLE_BY_EMAIL: dict[str, str] = {}


def para_text(p: dict[str, Any]) -> str:
    """Paragraph text; a people chip reads as the spec name for its email (else the chip's own name)."""
    out = []
    for e in p.get("elements", []):
        if "person" in e:
            props = e["person"].get("personProperties", {})
            out.append(PEOPLE_BY_EMAIL.get(props.get("email", "").lower(), props.get("name", "")))
        else:
            out.append(e.get("textRun", {}).get("content", ""))
    return "".join(out)


def raci_names(value: str) -> list[str]:
    """Names in a RACI value: 'Priya Raman (Product), Leo Park (Design)' -> ['Priya Raman', 'Leo Park']."""
    import re
    names = []
    for part in re.split(r",\s*(?![^()]*\))", value):
        name = re.sub(r"\s*\(.*?\)\s*$", "", part).strip()
        if name and not name.startswith("[TBD"):
            names.append(name)
    return names


def phase6(doc: dict[str, Any], spec: dict[str, Any]) -> list[dict[str, Any]]:
    """Turn every RACI name that has a work email in spec['people'] into a Google people chip."""
    people = {k: v.strip() for k, v in spec.get("people", {}).items() if v and "@" in v}
    ops: list[tuple[int, int, str]] = []
    roles = {f"{role}:": who for role, who in spec["raci"]}
    for el in body(doc):
        if "table" in el:
            break
        para = el.get("paragraph")
        if not para or any("textRun" not in x for x in para.get("elements", [])):
            continue
        words = para_text(para)
        label = next((r for r in roles if words.startswith(r)), None)
        if not label:
            continue
        cursor = len(label)
        for name in raci_names(roles[label]):
            pos = words.find(name, cursor)
            if pos < 0:
                continue
            cursor = pos + len(name)
            if name in people:
                start = para["elements"][0]["startIndex"] + u16(words[:pos])
                ops.append((start, start + u16(name), people[name]))
    reqs: list[dict[str, Any]] = []
    for start, end, email in sorted(ops, reverse=True):
        reqs.append({"deleteContentRange": {"range": {"startIndex": start, "endIndex": end}}})
        reqs.append({"insertPerson": {"location": {"index": start}, "personProperties": {"email": email}}})
    return reqs


def text_req(start: int, end: int, *, font: str | None = None, size: float | None = None, bold: bool | None = None,
             italic: bool | None = None, color: str | None = None) -> dict[str, Any]:
    style: dict[str, Any] = {}
    if font:
        style["weightedFontFamily"] = {"fontFamily": F[font]}
    if size is not None:
        style["fontSize"] = pt(size)
    if bold is not None:
        style["bold"] = bold
    if italic is not None:
        style["italic"] = italic
    if color:
        style["foregroundColor"] = rgb(C.get(color, color))
    return {"updateTextStyle": {"range": {"startIndex": start, "endIndex": end}, "textStyle": style, "fields": ",".join(style)}}


def para_req(start: int, end: int, *, named: str | None = None, line: float | None = None, above: float | None = None,
             below: float | None = None, fill: str | None = None) -> dict[str, Any]:
    style: dict[str, Any] = {}
    if named:
        style["namedStyleType"] = named
    if line is not None:
        style["lineSpacing"] = line
    if above is not None:
        style["spaceAbove"] = pt(above)
    if below is not None:
        style["spaceBelow"] = pt(below)
    if fill:
        style["shading"] = {"backgroundColor": rgb(C[fill])}
    return {"updateParagraphStyle": {"range": {"startIndex": start, "endIndex": end}, "paragraphStyle": style, "fields": ",".join(style)}}


def tables(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return [el for el in body(doc) if "table" in el]


# ---------------------------------------------------------------- phases

def phase1(doc: dict[str, Any], spec: dict[str, Any]) -> list[dict[str, Any]]:
    page = STYLE["page"]
    ds = {"pageSize": {"width": pt(page["width_pt"]), "height": pt(page["height_pt"])}}
    for side in ("marginTop", "marginBottom", "marginLeft", "marginRight"):
        ds[side] = pt(page["margin_pt"])
    reqs: list[dict[str, Any]] = [{"updateDocumentStyle": {"documentStyle": ds, "fields": ",".join(ds)}}]
    end = body(doc)[-1]["endIndex"]
    if end > 2:
        reqs.append({"deleteContentRange": {"range": {"startIndex": 1, "endIndex": end - 1}}})
    paras = top_paragraphs(spec)
    full = "".join(p[1] + "\n" for p in paras)
    reqs.append({"insertText": {"location": {"index": 1}, "text": full}})
    top = STYLE["top"]
    styles: list[dict[str, Any]] = []
    bullets: list[tuple[int, int]] = []
    i = 1
    for kind, text, extra in paras:
        s, e = i, i + u16(text)
        i = e + 1
        if kind == "placeholder":
            styles.append(para_req(s, e + 1, named="NORMAL_TEXT", line=115, above=0, below=0))
            styles.append(text_req(s, e, font="sans", size=10, bold=False, italic=False, color="ink"))
            continue
        t = top[kind]
        styles.append(para_req(s, e + 1, named=t["named"], line=t.get("line_spacing"), above=t.get("space_above"),
                               below=t.get("space_below"), fill=t.get("fill")))
        styles.append(text_req(s, e, font=t["font"], size=t["size"], bold=t.get("bold", False), italic=False,
                               color=t.get("color", "ink")))
        if kind == "raci":
            styles.append(text_req(s, s + u16(extra["label"]), bold=True))
            bullets.append((s, e + 1))
    reqs += styles
    for s, e in bullets:
        reqs.append({"createParagraphBullets": {"range": {"startIndex": s, "endIndex": e}, "bulletPreset": top["raci"]["bullet"]}})
    return reqs


def phase2(doc: dict[str, Any], spec: dict[str, Any]) -> list[dict[str, Any]]:
    if tables(doc):
        raise SpecError("phase 2: the Doc already has a table; start again from phase 1")
    hits = [el for el in body(doc) if "paragraph" in el and para_text(el["paragraph"]).strip() == PLACEHOLDER]
    if len(hits) != 1:
        raise SpecError(f"phase 2: expected 1 table placeholder, found {len(hits)}")
    s, e = hits[0]["startIndex"], hits[0]["endIndex"]
    return [{"deleteContentRange": {"range": {"startIndex": s, "endIndex": e - 1}}},
            {"insertTable": {"location": {"index": s}, "rows": len(table_rows(spec)), "columns": 2}}]


def _table(doc: dict[str, Any], spec: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    found = tables(doc)
    rows = table_rows(spec)
    if len(found) != 1 or found[0]["table"]["rows"] != len(rows):
        raise SpecError(f"expected 1 table with {len(rows)} rows")
    return found[0], rows


def phase3(doc: dict[str, Any], spec: dict[str, Any]) -> list[dict[str, Any]]:
    el, rows = _table(doc, spec)
    ts = el["startIndex"]
    reqs: list[dict[str, Any]] = []
    for ci, width in enumerate(STYLE["table"]["column_widths_pt"]):
        reqs.append({"updateTableColumnProperties": {"tableStartLocation": {"index": ts}, "columnIndices": [ci],
                                                     "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": pt(width)},
                                                     "fields": "widthType,width"}})
    for r, row in enumerate(rows):
        fill = C["green"] if row["band"] else C["cell_fill"]
        reqs.append({"updateTableCellStyle": {
            "tableRange": {"tableCellLocation": {"tableStartLocation": {"index": ts}, "rowIndex": r, "columnIndex": 0},
                           "rowSpan": 1, "columnSpan": 2},
            "tableCellStyle": {"backgroundColor": rgb(fill), "contentAlignment": "TOP"},
            "fields": "backgroundColor,contentAlignment"}})
    for r, row in enumerate(rows):
        if row["band"]:
            reqs.append({"mergeTableCells": {"tableRange": {
                "tableCellLocation": {"tableStartLocation": {"index": ts}, "rowIndex": r, "columnIndex": 0},
                "rowSpan": 1, "columnSpan": 2}}})
    return reqs


def phase4(doc: dict[str, Any], spec: dict[str, Any]) -> list[dict[str, Any]]:
    el, rows = _table(doc, spec)
    inserts: list[tuple[int, str]] = []
    for r, row in enumerate(rows):
        cells = el["table"]["tableRows"][r]["tableCells"]
        for c, paras in enumerate(row["cells"]):
            if not paras:
                continue
            cell = cells[c]
            if para_text(cell["content"][0]["paragraph"]).strip() or len(cell["content"]) > 1:
                raise SpecError(f"phase 4: cell r{r}c{c} is not empty; start again from phase 1")
            inserts.append((cell["content"][0]["startIndex"], "\n".join(p[1] for p in paras)))
    return [{"insertText": {"location": {"index": ix}, "text": tx}} for ix, tx in sorted(inserts, reverse=True)]


def phase5(doc: dict[str, Any], spec: dict[str, Any]) -> list[dict[str, Any]]:
    el, rows = _table(doc, spec)
    t = STYLE["table"]
    reqs: list[dict[str, Any]] = []
    bullets: list[tuple[int, int]] = []
    for r, row in enumerate(rows):
        cells = el["table"]["tableRows"][r]["tableCells"]
        for c, plan in enumerate(row["cells"]):
            cell_paras = [ce["paragraph"] | {"_s": ce["startIndex"], "_e": ce["endIndex"]} for ce in cells[c]["content"] if "paragraph" in ce]
            if not plan:
                continue
            if len(cell_paras) != len(plan):
                raise SpecError(f"phase 5: cell r{r}c{c} has {len(cell_paras)} paragraphs, expected {len(plan)}")
            for (kind, text, extra), p in zip(plan, cell_paras):
                s, e = p["_s"], p["_e"]
                if para_text(p).rstrip("\n") != text:
                    raise SpecError(f"phase 5: cell r{r}c{c} text mismatch: {para_text(p)[:60]!r}")
                if kind == "band":
                    b = t["band"]
                    reqs.append(para_req(s, e, named=b["named"], line=b["line_spacing"], above=b["space_above"], below=b["space_below"]))
                    reqs.append(text_req(s, e - 1, font=b["font"], size=b["size"], bold=True, italic=False, color="band_text"))
                    continue
                spec_t = t[{"type": "type_label"}.get(kind, kind)]
                above = spec_t.get("space_above_after_first", 0) if kind == "type" and not extra.get("first") else 0
                reqs.append(para_req(s, e, named="NORMAL_TEXT", line=spec_t["line_spacing"], above=above, below=0))
                reqs.append(text_req(s, e - 1, font="sans", size=spec_t["size"], bold=bool(spec_t.get("bold")),
                                     italic=bool(spec_t.get("italic")), color="ink"))
                if kind == "question":
                    reqs.append(text_req(s, s + u16(extra["number"]), bold=True, color=t["question"]["number_color"]))
                if kind in ("option", "bullet"):
                    bullets.append((s, e, t[kind]["bullet"]))
    # merge runs of consecutive options into one bullet range each
    merged: list[list[Any]] = []
    for s, e, preset in bullets:
        if merged and merged[-1][1] == s and merged[-1][2] == preset:
            merged[-1][1] = e
        else:
            merged.append([s, e, preset])
    for s, e, preset in merged:
        reqs.append({"createParagraphBullets": {"range": {"startIndex": s, "endIndex": e}, "bulletPreset": preset}})
    return reqs


PHASES = {1: phase1, 2: phase2, 3: phase3, 4: phase4, 5: phase5, 6: phase6}


# ---------------------------------------------------------------- verify

def _runs(p: dict[str, Any]) -> list[dict[str, Any]]:
    return [e["textRun"] for e in p.get("elements", []) if "textRun" in e and e["textRun"]["content"].strip()]


NAMED: dict[str, dict[str, Any]] = {}


def _ts(run: dict[str, Any], named: str = "NORMAL_TEXT") -> dict[str, Any]:
    """Effective text style: the run's own value, else its named style's, else Normal text's."""
    st = dict(NAMED.get("NORMAL_TEXT", {}))
    st.update(NAMED.get(named, {}))
    st.update(run.get("textStyle", {}))
    return {"font": st.get("weightedFontFamily", {}).get("fontFamily"), "size": st.get("fontSize", {}).get("magnitude"),
            "bold": bool(st.get("bold")), "italic": bool(st.get("italic")), "color": hex_of(st.get("foregroundColor"))}


def verify(doc: dict[str, Any], spec: dict[str, Any]) -> list[str]:
    fails: list[str] = []
    tab = doc["tabs"][0]["documentTab"] if "tabs" in doc else doc
    ds = tab.get("documentStyle", {})
    page = STYLE["page"]
    if ds.get("pageSize", {}).get("width", {}).get("magnitude") != page["width_pt"] or ds.get("pageSize", {}).get("height", {}).get("magnitude") != page["height_pt"]:
        fails.append("page is not landscape 792 x 612")
    for side in ("marginTop", "marginBottom", "marginLeft", "marginRight"):
        if ds.get(side, {}).get("magnitude") != page["margin_pt"]:
            fails.append(f"{side} is not {page['margin_pt']}pt")
    content = body(doc)
    paras = [el["paragraph"] for el in content if "paragraph" in el and para_text(el["paragraph"]).strip()]
    expected_top = [p for p in top_paragraphs(spec) if p[0] != "placeholder"]
    lists = tab.get("lists", {})
    PEOPLE_BY_EMAIL.clear()
    PEOPLE_BY_EMAIL.update({v.strip().lower(): k for k, v in spec.get("people", {}).items() if v and "@" in v})
    NAMED.clear()
    for ns in tab.get("namedStyles", {}).get("styles", []):
        NAMED[ns["namedStyleType"]] = ns.get("textStyle", {})
    top = STYLE["top"]
    for (kind, text, extra), p in zip(expected_top, paras):
        got = para_text(p).rstrip("\n")
        if got != text:
            fails.append(f"top {kind}: text is {got[:50]!r}, expected {text[:50]!r}")
            continue
        t = top[kind]
        if p.get("paragraphStyle", {}).get("namedStyleType") != t["named"]:
            fails.append(f"top {kind}: style is {p['paragraphStyle'].get('namedStyleType')}, expected {t['named']}")
        run = _ts(_runs(p)[-1], t["named"])
        want_color = C.get(t.get("color", "ink"))
        if run["font"] != F[t["font"]] or run["size"] != t["size"] or run["color"] not in (want_color, None if want_color == C["ink"] else want_color):
            fails.append(f"top {kind}: font {run['font']} {run['size']}pt {run['color']}, expected {F[t['font']]} {t['size']}pt {want_color}")
        if kind == "raci" and not ("bullet" in p and _ts(_runs(p)[0])["bold"]):
            fails.append(f"top raci '{extra['label']}' needs a bullet and a bold label")
        if kind == "raci":
            chips = {e["person"].get("personProperties", {}).get("email", "").lower() for e in p.get("elements", []) if "person" in e}
            value = text.split(":", 1)[1]
            for name in raci_names(value):
                email = spec.get("people", {}).get(name, "")
                if email and "@" in email and email.strip().lower() not in chips:
                    fails.append(f"RACI name '{name}' is not a people chip")
    if len(paras) < len(expected_top):
        fails.append(f"top block has {len(paras)} paragraphs, expected {len(expected_top)}")
    found = tables(doc)
    rows = table_rows(spec)
    if len(found) != 1:
        return fails + [f"expected 1 table, found {len(found)}"]
    table = found[0]["table"]
    if table["rows"] != len(rows):
        return fails + [f"table has {table['rows']} rows, expected {len(rows)}"]
    widths = [cp.get("width", {}).get("magnitude") for cp in table.get("tableStyle", {}).get("tableColumnProperties", [])]
    if widths != STYLE["table"]["column_widths_pt"]:
        fails.append(f"column widths {widths}, expected {STYLE['table']['column_widths_pt']}")
    q_seen = 0
    for r, row in enumerate(rows):
        cells = table["tableRows"][r]["tableCells"]
        style0 = cells[0].get("tableCellStyle", {})
        if row["band"]:
            if style0.get("columnSpan") != 2:
                fails.append(f"row {r} band '{row['cells'][0][0][1]}' is not merged across both columns")
            if hex_of(style0.get("backgroundColor")) != C["green"]:
                fails.append(f"row {r} band fill is {hex_of(style0.get('backgroundColor'))}")
        for c, plan in enumerate(row["cells"]):
            if not plan:
                continue
            got = [ce["paragraph"] for ce in cells[c]["content"] if "paragraph" in ce]
            if [para_text(g).rstrip("\n") for g in got] != [p[1] for p in plan]:
                fails.append(f"row {r} col {c}: text differs from the spec")
                continue
            for (kind, text, extra), g in zip(plan, got):
                runs = _runs(g)
                first = _ts(runs[0]) if runs else {}
                if kind == "band" and (first.get("font") != F["serif"] or first.get("color") != C["band_text"] or first.get("size") != 14):
                    fails.append(f"row {r} band text style {first}")
                if kind in ("label", "type") and not all(_ts(x)["bold"] for x in runs):
                    fails.append(f"row {r} {kind} '{text[:30]}' is not bold")
                if kind in ("card", "instruction") and not all(_ts(x)["italic"] for x in runs):
                    fails.append(f"row {r} {kind} is not italic")
                if kind == "question":
                    q_seen += 1
                    if not (first.get("bold") and first.get("color") == C["green"]):
                        fails.append(f"{extra['number']}: number is not bold green")
                if kind == "bullet":
                    lid = g.get("bullet", {}).get("listId")
                    level = lists.get(lid, {}).get("listProperties", {}).get("nestingLevels", [{}])[0]
                    if not lid or not level.get("glyphSymbol"):
                        fails.append(f"row {r} bullet '{text[:30]}' is not a round bullet")
                if kind == "option":
                    lid = g.get("bullet", {}).get("listId")
                    level = lists.get(lid, {}).get("listProperties", {}).get("nestingLevels", [{}])[0]
                    if not lid or level.get("glyphSymbol"):
                        fails.append(f"row {r} option '{text[:30]}' is not a checkbox")
                if kind not in ("band",) and runs and any(_ts(x)["font"] != F["sans"] for x in runs):
                    fails.append(f"row {r} {kind} is not in {F['sans']}")
    total_q = sum(1 for item in spec["script"] for g in item.get("groups", []) for q in g["questions"] if "bullet" not in q)
    if q_seen != total_q:
        fails.append(f"found {q_seen} questions, expected {total_q}")
    return fails


# ---------------------------------------------------------------- gws runner

def _gws() -> str:
    exe = shutil.which("gws") or os.path.expanduser("~/.config/gohan/bin/gws")
    if not os.path.exists(exe):
        raise SystemExit("gws not found; use 'plan' with your own Docs connector instead")
    return exe


def _call(args: list[str], payload: dict[str, Any] | None = None) -> dict[str, Any]:
    cmd = [_gws()] + args + (["--json", json.dumps(payload, separators=(",", ":"))] if payload is not None else [])
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        sys.stderr.write("gws failed: " + res.stderr[-800:] + "\n")
        raise SystemExit(2)
    out = res.stdout
    return json.loads(out[out.index("{"):]) if "{" in out else {}


def fetch(doc_id: str) -> dict[str, Any]:
    return _call(["docs", "documents", "get", "--params", json.dumps({"documentId": doc_id})])


def send(doc_id: str, requests: list[dict[str, Any]], revision: str) -> None:
    if requests:
        _call(["docs", "documents", "batchUpdate", "--params", json.dumps({"documentId": doc_id})],
              {"requests": requests, "writeControl": {"requiredRevisionId": revision}})


def build(doc_id: str, spec: dict[str, Any]) -> list[str]:
    for n in sorted(PHASES):
        doc = fetch(doc_id)
        send(doc_id, PHASES[n](doc, spec), doc["revisionId"])
        if n == 1 and STYLE["page"].get("pageless"):
            doc = fetch(doc_id)
            try:
                send_quiet(doc_id, [{"updateDocumentStyle": {"documentStyle": {"documentFormat": {"documentMode": "PAGELESS"}},
                                                             "fields": "documentFormat"}}], doc["revisionId"])
            except SystemExit:
                pass  # older API: page view stays; content and styles are unaffected
    return verify(fetch(doc_id), spec)


def send_quiet(doc_id: str, requests: list[dict[str, Any]], revision: str) -> None:
    cmd = [_gws(), "docs", "documents", "batchUpdate", "--params", json.dumps({"documentId": doc_id}),
           "--json", json.dumps({"requests": requests, "writeControl": {"requiredRevisionId": revision}})]
    if subprocess.run(cmd, capture_output=True, text=True).returncode != 0:
        raise SystemExit(2)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate"); v.add_argument("--spec", required=True)
    p = sub.add_parser("plan"); p.add_argument("--phase", type=int, required=True, choices=sorted(PHASES)); p.add_argument("--doc", required=True); p.add_argument("--spec", required=True)
    b = sub.add_parser("build"); b.add_argument("--doc-id", required=True); b.add_argument("--spec", required=True)
    c = sub.add_parser("verify"); c.add_argument("--doc", required=True); c.add_argument("--spec", required=True)
    args = ap.parse_args(argv)
    spec = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    try:
        validate_spec(spec)
        if args.cmd == "validate":
            print(f"spec ok: {len(table_rows(spec))} table rows")
            return 0
        if args.cmd == "plan":
            doc = json.loads(Path(args.doc).read_text(encoding="utf-8"))
            print(json.dumps({"requests": PHASES[args.phase](doc, spec)}, ensure_ascii=False, indent=1))
            return 0
        if args.cmd == "verify":
            fails = verify(json.loads(Path(args.doc).read_text(encoding="utf-8")), spec)
        else:
            fails = build(args.doc_id, spec)
    except SpecError as exc:
        print(f"FAIL: {exc}")
        return 1
    if fails:
        print(f"FAIL: {len(fails)} design check(s) failed")
        for f in fails:
            print(" - " + f)
        return 1
    print("PASS: Doc matches the script design (layout, fonts, colors, bands, question numbers, checkboxes, text)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

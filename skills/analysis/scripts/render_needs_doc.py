#!/usr/bin/env python3
"""Create a findings Google Doc in the Needs layout from the approved findings packet with gws.

Run outside the Claude Code sandbox: gws reads the system keychain.

  create FINDINGS.json --sheet-packet SHEET.json --sheet-url URL --links-out links.json [--folder FOLDER_ID]
  html FINDINGS.json --out page.html [--sheet-url URL]     (offline preview; nothing printed but a summary)
  text FINDINGS.json --out report.md [--sheet-url URL]     (plain-text form, for check_quotes.py --doc)
  widen DOC_ID [--tab TAB_ID]                              (an existing report, or a report tab pasted into a study Doc)

The Needs layout (references/needs-layout.md) is the default findings Doc for two or more usable cases.
Top: the masthead, a RACI table and a study snapshot (background, objective, key research questions and
the test in one sentence, from the research plan). Sections: 01 summary, 02 the lens lead table, 03 one panel per shopper need (Shoppers want to /
So <subject> needs to / What's working / Where participants hit friction), 04 what to do first (or what to
validate next for pilot signals), 05 other findings, 06 how might we (analyst-written), 07 method, links
and limits. Every count, quote and Evidence ID comes from the findings packet, which must already pass
analysis_contract.py validate --sheet. The Doc title is the packet title.

Delivery mirrors render_findings_doc.py: the same publication preflight (validated Sheet, packet, quote
audit, native Sheet), the same creation lock and recovery record, a delivered Doc is only re-read, and the
read-back must show every expected line in order, the test label on test runs, and the verified Sheet URL
on every "Coded Sheet" label. Printed output never contains a file ID or link.
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

import style_instacart_green as style  # noqa: E402
from build_coded_sheet import (  # noqa: E402
    MARKER, MY_DRIVE, GwsError, claim_or_create, creation_lock, finalize, find_gws, gws, remember_id,
    resolve_folder, sanitize,
)

DOC_MIME = "application/vnd.google-apps.document"
EM = "—"
FONT = f"'{style.SANS}', Arial, sans-serif"
KALE, LIME, CARROT, CASHEW, POM, OCHRE = style.KALE, style.LIME, style.CARROT, style.CASHEW, style.POMEGRANATE, style.OCHRE
QUOTE, GRAY, LINE = style.QUOTE, style.GRAY, "#D9D9D9"
PAGE_WIDTH, PAGE_HEIGHT, SIDE_MARGIN = 792, 612, 54  # the team's research-plan width: 684 pt of content
PANEL_BG = "#EEF6F0"  # subtle light green need panel (research lead, 2026-12-11)
PANEL_NOTE = "#3C7D4E"
OK_BG, WATCH_BG, BAD_BG = "#E3F4E3", "#FFEBD9", "#F9E0E7"
PRIORITY_FILL = {"P0": POM, "P1": CARROT, "P2": OCHRE, "Guardrail": KALE}
NUMBER_WORDS = {1: "One", 2: "Two", 3: "Three", 4: "Four", 5: "Five", 6: "Six"}
RACI_ROLES = (("responsible", "Responsible"), ("accountable", "Accountable"), ("consulted", "Consulted"),
              ("informed", "Informed"))
SNAPSHOT_ROWS = (("background", "Background"), ("objective", "Objective"),
                 ("research_questions", "Key research questions"), ("test", "What we tested"))


def esc(text: Any) -> str:
    return html.escape(str(text), quote=False)


# ----------------------------------------------------------------------------- model

def _findings(packet: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    return {f["id"]: f for f in packet.get("findings", [])}


def _pilot(packet: Mapping[str, Any]) -> bool:
    return packet.get("mode") == "pilot_signals"


def _referenced(report: Mapping[str, Any]) -> list[str]:
    return [fid for need in report.get("needs", []) for fid in list(need.get("working", [])) + list(need.get("friction", []))]


def _quote(finding: Mapping[str, Any]) -> Mapping[str, Any] | None:
    for item in finding.get("evidence", []):
        if item.get("text_representation") in ("verbatim", "normalized_verbatim"):
            return item
    return None


def _ids(finding: Mapping[str, Any]) -> list[str]:
    return [e["id"] for e in finding.get("evidence", []) if e.get("id")]


def section_titles(packet: Mapping[str, Any]) -> list[str]:
    report = packet["needs_report"]
    n = len(report["needs"])
    titles = ["Summary", report["lens_lead"]["title"],
              f"{NUMBER_WORDS.get(n, str(n))} shopper need{'s' if n != 1 else ''}",
              "What to validate next" if _pilot(packet) else "What to do first"]
    if _other(packet):
        titles.append("Other findings")
    titles += ["How might we", "Method, links and limits"]
    return titles


def _other(packet: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    used = set(_referenced(packet["needs_report"]))
    return [f for f in packet.get("findings", []) if f["id"] not in used]


def _summary_lines(packet: Mapping[str, Any]) -> list[str]:
    report = packet["needs_report"]
    lines = [report["summary"]]
    if report.get("fix_first"):
        lines.append(report["fix_first"])
    return lines


def _finding_head(finding: Mapping[str, Any]) -> str:
    return f"{finding['title'].rstrip('.')} ({finding['support']})."


def _quote_line(item: Mapping[str, Any]) -> str:
    return f"{item['evidence_text']} {EM} Participant {item['participant_id']} ({item['id']})"


def _status_lines(packet: Mapping[str, Any]) -> list[str]:
    labels = packet.get("status_labels") or []
    lines = [" · ".join(labels)] if labels else []
    if packet.get("test_artifact_warning"):
        lines.append(packet["test_artifact_warning"])
    if packet["needs_report"].get("provenance_line"):
        lines.append(packet["needs_report"]["provenance_line"])
    return lines


def expected_lines(packet: Mapping[str, Any]) -> list[str]:
    """The text the returned Doc must contain, in order (normalized whitespace)."""
    report = packet["needs_report"]
    found = _findings(packet)
    out = _status_lines(packet) + [report["masthead"], report["title"]]
    if report.get("question"):
        out.append(report["question"])
    out.append(report["byline"])
    for key, label in RACI_ROLES:
        out += [label, report["raci"][key]]
    out.append("Study snapshot")
    for key, label in SNAPSHOT_ROWS:
        value = report["snapshot"][key]
        out += [label] + (list(value) if isinstance(value, list) else [value])
    titles = section_titles(packet)
    out += titles  # contents list
    out += [titles[0]] + _summary_lines(packet)
    out += [titles[1]] + [c for row in report["lens_lead"]["rows"] for c in row]
    out.append(titles[2])
    for need in report["needs"]:
        out.append(need["want"])
        out.append(need.get("validation_question") or need["needs_to"])
        for fid in need.get("working", []):
            out.append(_finding_head(found[fid]))
        for fid in need.get("friction", []):
            out.append(_finding_head(found[fid]))
            q = _quote(found[fid])
            if q:
                out.append(q["evidence_text"])
    out.append(titles[3])
    if _pilot(packet):
        out += [found[fid]["next_research_step"]["text"] for need in report["needs"] for fid in need.get("friction", [])
                if found[fid].get("next_research_step", {}).get("text")]
    else:
        out += [a["action"] for a in packet.get("priority_actions", [])]
    if _other(packet):
        out.append("Other findings")
        out += [f["title"] for f in _other(packet)]
    out += ["How might we"] + list(report["hmw"]) + ["Method, links and limits", "Coded Sheet"]
    return [re.sub(r"\s+", " ", x).strip() for x in out if str(x).strip()]


# ----------------------------------------------------------------------------- HTML

def _p(text: str, size: float = 11, color: str = "#1F1F1F", bold: bool = False, italic: bool = False,
       mt: float = 0, mb: float = 6) -> str:
    css = f"margin:{mt}pt 0 {mb}pt 0;font-family:{FONT};font-size:{size}pt;color:{color}"
    if bold:
        css += ";font-weight:bold"
    if italic:
        css += ";font-style:italic"
    return f'<p style="{css}">{text}</p>'


def _cell(text: str, size: float = 10, color: str = "#1F1F1F", bold: bool = False, align: str = "left") -> str:
    return (f'<p style="margin:0;font-family:{FONT};font-size:{size}pt;color:{color};text-align:{align};'
            f'{"font-weight:bold;" if bold else ""}">{text}</p>')


def _grid(rows: list[list[Any]], widths: list[str] | None = None, header_bg: str | None = None,
          border: str = LINE, pad: float = 5) -> str:
    out = ['<table style="border-collapse:collapse;width:100%">']
    for i, row in enumerate(rows):
        out.append("<tr>")
        for j, item in enumerate(row):
            content, bg = item if isinstance(item, tuple) else (item, None)
            if i == 0 and header_bg and bg is None:
                bg = header_bg
            width = f"width:{widths[j]};" if widths else ""
            fill = f"background-color:{bg};" if bg else ""
            out.append(f'<td style="{width}border:1pt solid {border};padding:{pad}pt;vertical-align:top;{fill}">{content}</td>')
        out.append("</tr>")
    out.append("</table>")
    return "".join(out) + _p("&nbsp;", 4, mb=0)


def _box(inner: str, bg: str, border: str | None = None, pad: float = 8) -> str:
    edge = f"border:1pt solid {border}" if border else "border:none"
    return (f'<table style="border-collapse:collapse;width:100%"><tr><td style="background-color:{bg};{edge};'
            f'padding:{pad}pt;vertical-align:top">{inner}</td></tr></table>' + _p("&nbsp;", 4, mb=0))


def _link(label: str, url: str) -> str:
    return f'<a href="{html.escape(url)}" style="color:{KALE}">{esc(label)}</a>'


def _rich(text: Any, sheet: str) -> str:
    """Escape authored prose and link every mention of the Coded Sheet (the read-back requires it)."""
    return esc(text).replace("Coded Sheet", _link("Coded Sheet", sheet))


def _cell_fill(text: str) -> str | None:
    """Status cells start with ✓ / ⚠ / ✗ or Yes / Partly / No (needs-layout.md); anything else stays white."""
    head = text.strip().lower()
    if head.startswith(("✓", "yes:", "yes ")) or head == "yes":
        return OK_BG
    if head.startswith(("✗", "no:", "no ")) or head == "no":
        return BAD_BG
    if head.startswith(("⚠", "partly")):
        return WATCH_BG
    return None


def build_html(packet: Mapping[str, Any], sheet_url: str | None = None) -> str:
    report = packet["needs_report"]
    found = _findings(packet)
    pilot = _pilot(packet)
    sheet = sheet_url or "#coded-sheet"
    titles = section_titles(packet)
    subject = report.get("subject", "the feature")
    b: list[str] = []
    status = _status_lines(packet)
    if status:
        b.append(_box("".join(_p(esc(line), 10 if i == 0 else 9, POM, bold=i == 0, mb=2) for i, line in enumerate(status)),
                      "#FBEDF1", border="#F2C4D0", pad=6))
    b.append(_p(esc(report["masthead"]), 8, KALE, italic=True, mb=2))
    b.append(_p(esc(report["title"]), 22, KALE, bold=True, mb=2))
    if report.get("question"):
        b.append(_p(esc(report["question"]), 11, KALE, mb=2))
    b.append(_p(esc(report["byline"]), 10, LIME, bold=True, mb=8))
    b.append(_grid([[(_cell(f"<b>{label}</b>", 9, KALE), CASHEW), _cell(esc(report["raci"][key]), 9)]
                    for key, label in RACI_ROLES], widths=["18%", "82%"], pad=3))
    snap_rows = []
    for key, label in SNAPSHOT_ROWS:
        value = report["snapshot"][key]
        if isinstance(value, list):
            body = "".join(_p(f"{i}. {esc(q)}", 10, mb=2) for i, q in enumerate(value, 1))
        else:
            body = _p(_rich(value, sheet), 10, mb=0)
        snap_rows.append([(_cell(f"<b>{label}</b>", 9, KALE), None), body])
    b.append(_p("Study snapshot", 12, KALE, bold=True, mt=4, mb=4))
    b.append(_grid(snap_rows, widths=["18%", "82%"], border=LINE, pad=5))
    b.append(_grid([[(_cell(f"{i:02d}", 14, LIME, True), None), (_cell(esc(t), 11, KALE, True), None)]
                    for i, t in enumerate(titles, 1)], widths=["9%", "91%"], border="#FFFFFF", pad=1))

    def h2(i: int) -> str:
        return _p(f'<span style="color:{LIME}">{i:02d}</span>  {esc(titles[i - 1])}', 14, KALE, bold=True, mt=12, mb=6)

    def src(eids: list[str]) -> str:
        return _p(f"Source: {_link('Coded Sheet', sheet)} · Evidence {', '.join(eids)}", 8, GRAY, mt=2, mb=10)

    # 01 summary
    b.append(h2(1))
    lines = _summary_lines(packet)
    inner = _p(_rich(lines[0], sheet), 13, KALE, bold=True, mb=4)
    inner += "".join(_p(_rich(x, sheet), 10, mb=0) for x in lines[1:])
    b.append(_box(inner, CASHEW, pad=10))
    # 02 lens lead
    b.append(h2(2))
    lead = report["lens_lead"]
    rows = [[_cell(esc(h), 9, KALE, True) for h in lead["header"]]]
    status_cols = set(lead.get("status_columns", []))
    for row in lead["rows"]:
        rows.append([(_cell(esc(c), 9, bold=j == 0), _cell_fill(c) if j in status_cols else None) for j, c in enumerate(row)])
    b.append(_grid(rows, header_bg=CASHEW, pad=4))
    if status_cols:
        b.append(_p("Green = worked · orange = friction · red = broke.", 8, GRAY, mb=4))
    # 03 needs
    b.append(h2(3))
    for i, need in enumerate(report["needs"], 1):
        left = (_p(f"Need {i}", 9, PANEL_NOTE, bold=True, mb=4) + _p("Shoppers want to:", 10, KALE, bold=True, mb=2)
                + _p(esc(need["want"]), 15, KALE, bold=True, mb=0))
        if pilot:
            lead_line = (f'<b>Validation question:</b> <span style="color:{POM};font-weight:bold">'
                         f'{esc(need["validation_question"])}</span>')
        else:
            lead_line = (f'<b>So {esc(subject)} needs to:</b> <span style="color:{POM};font-weight:bold">'
                         f'{esc(need["needs_to"])}</span>')
        right = [_p(lead_line, 11, KALE, mb=8), _p("What's working", 10, LIME, bold=True, mb=2)]
        if not need.get("working"):
            right.append(_p("Nothing at this step was coded as working.", 10, GRAY, italic=True, mb=6))
        eids: list[str] = []
        for fid in need.get("working", []):
            f = found[fid]
            eids += _ids(f)
            right.append(_p(f"<b>{esc(_finding_head(f))}</b> {_rich(f['analysis'], sheet)} ({', '.join(_ids(f))})", 10, mb=6))
        right.append(_p("Where participants hit friction", 10, LIME, bold=True, mt=2, mb=2))
        if not need.get("friction"):
            right.append(_p("No friction was coded for this need.", 10, GRAY, italic=True, mb=6))
        for fid in need.get("friction", []):
            f = found[fid]
            eids += _ids(f)
            right.append(_p(f"<b>{esc(_finding_head(f))}</b> {_rich(f['analysis'], sheet)}", 10, mb=2))
            q = _quote(f)
            if q:
                right.append(_p(f"<i>{esc(q['evidence_text'])}</i><span style=\"font-size:9pt;color:{GRAY}\"> {EM} "
                                f"Participant {esc(q['participant_id'])} ({esc(q['id'])})</span>", 10, QUOTE, mt=2, mb=6))
        b.append(_grid([[(left, PANEL_BG), ("".join(right), None)]], widths=["30%", "70%"], border=LINE, pad=10))
        b.append(src(sorted(set(eids), key=lambda x: int(re.sub(r"\D", "", x) or 0))))
    # 04 what to do first / what to validate next
    b.append(h2(4))
    if pilot:
        rows = [[_cell(h, 9, KALE, True) for h in ["Signal", "Support", "Validation question"]]]
        for need in report["needs"]:
            for fid in need.get("friction", []):
                f = found[fid]
                rows.append([_cell(esc(f["title"]), 10), _cell(esc(f["support"]), 10),
                             _cell(esc(f.get("next_research_step", {}).get("text", "")), 10)])
        b.append(_grid(rows, widths=["42%", "20%", "38%"], header_bg=CASHEW, pad=4))
    else:
        rows = [[_cell(h, 9, KALE, True) for h in ["Priority", "Action", "Owner", "From", "Confidence"]]]
        for a in packet.get("priority_actions", []):
            rows.append([(_cell(esc(a["code"]), 9 if len(a["code"]) > 2 else 10, "#FFFFFF", True, "center"),
                          PRIORITY_FILL.get(a["code"], KALE)),
                         _cell(esc(a["action"]), 10, bold=a["code"] == "Guardrail"), _cell(esc(a.get("owner", "")), 9),
                         _cell(esc(a.get("from", "")), 9), _cell(esc(a["confidence"]), 9, GRAY)])
        b.append(_grid(rows, widths=["14%", "38%", "15%", "10%", "23%"], header_bg=CASHEW, pad=4))
    n = 5
    # 05 other findings
    other = _other(packet)
    if other:
        b.append(h2(n))
        rows = [[_cell(h, 9, KALE, True) for h in ["Finding", "Support", "Evidence"]]]
        for f in other:
            rows.append([_cell(esc(f["title"]), 10), _cell(esc(f["support"]), 10), _cell(", ".join(_ids(f)), 10)])
        b.append(_grid(rows, widths=["62%", "22%", "16%"], header_bg=CASHEW, pad=4))
        n += 1
    if report.get("profiles"):
        b.append(_p(esc(report.get("profiles_title", "Who took part")), 10, KALE, bold=True, mt=4, mb=4))
        keys = list(report["profiles"])
        b.append(_grid([[_cell(esc(k), 9, KALE, True) for k in keys], [_cell(esc(report["profiles"][k]), 9) for k in keys]],
                       header_bg=CASHEW))
    # 06 how might we
    b.append(h2(n))
    b.append(_p("Analyst-written questions for the team, drawn from the needs above; not participant evidence.", 9, GRAY, italic=True, mb=4))
    b.append(_grid([[(_cell(f"HMW {i}", 10, LIME, True), CASHEW), (_cell(esc(h), 11, KALE, True), None)]
                    for i, h in enumerate(report["hmw"], 1)], widths=["12%", "88%"], pad=6))
    # 07 method, links and limits
    b.append(h2(n + 1))
    b.append(_p("<b>Method.</b> " + _rich(report["method_note"], sheet), 9, mb=6))
    others = [x for x in packet.get("links", []) if x.get("label") != "Coded Sheet" and str(x.get("url", "")).startswith("http")]
    b.append(_p("<b>Links.</b> " + " · ".join([_link("Coded Sheet", sheet)] + [_link(x["label"], x["url"]) for x in others]), 9, mb=6))
    b.append(_p("<b>Limitations.</b> " + _rich(" ".join(x["text"] for x in packet.get("limitations", [])), sheet), 9, mb=6))
    if report.get("provenance_footer"):
        b.append(_p(esc(report["provenance_footer"]), 8, GRAY, italic=True))
    return (f'<html><head><meta charset="utf-8"><title>{esc(packet["title"])}</title></head>'
            f'<body style="font-family:{FONT};font-size:11pt;color:#1F1F1F">{"".join(b)}</body></html>')


def build_text(packet: Mapping[str, Any], sheet_url: str | None = None) -> str:
    """Plain-text form of the Doc: one block per line, for check_quotes.py --doc and the preflight audit."""
    page = build_html(packet, sheet_url)
    text = re.sub(r"</(p|td|tr)>", "\n", page)
    text = html.unescape(re.sub(r"<[^>]+>", "", text))
    return "\n".join(line.strip() for line in text.splitlines() if line.strip()) + "\n"


# ----------------------------------------------------------------------------- read-back

def _runs(elements: list[dict[str, Any]], out: list[dict[str, Any]]) -> None:
    for el in elements:
        if "paragraph" in el:
            out.extend(e["textRun"] for e in el["paragraph"].get("elements", []) if "textRun" in e)
        elif "table" in el:
            for row in el["table"].get("tableRows", []):
                for cell in row.get("tableCells", []):
                    _runs(cell.get("content", []), out)


def verify(document: Mapping[str, Any], title: str, packet: Mapping[str, Any], sheet_url: str | None) -> dict[str, Any]:
    runs: list[dict[str, Any]] = []
    _runs(document.get("body", {}).get("content", []), runs)
    text = re.sub(r"\s+", " ", " ".join(r.get("content", "") for r in runs)).replace("’", "'").replace("“", '"').replace("”", '"')
    want = [x.replace("’", "'").replace("“", '"').replace("”", '"') for x in expected_lines(packet)]
    pos, missing = 0, []
    for line in want:
        at = text.find(line, pos)
        if at < 0:
            missing.append(sanitize(line[:80]))
        else:
            pos = at + len(line)
    sheet_runs = [r for r in runs if "Coded Sheet" in r.get("content", "")]
    linked = [r for r in sheet_runs if (r.get("textStyle", {}).get("link", {}) or {}).get("url") == sheet_url]
    test = packet.get("test_artifact") is True
    checks = {
        "title_ok": document.get("title") == title,
        "lines_expected": len(want),
        "lines_in_order": len(want) - len(missing),
        "first_missing": missing[0] if missing else None,
        "sheet_link_ok": bool(sheet_url) and bool(sheet_runs) and len(linked) == len(sheet_runs),
        "test_label_present": ("TEST RUN" in text) if test else None,
    }
    layout = layout_check(document)
    checks["layout"] = layout
    checks["ok"] = (checks["title_ok"] and not missing and checks["sheet_link_ok"] and checks["test_label_present"] is not False
                    and (layout is None or layout["ok"]))
    return checks


def _pt(value: float) -> dict[str, Any]:
    return {"magnitude": value, "unit": "PT"}


def _tab_document(document: Mapping[str, Any], tab_id: str | None) -> Mapping[str, Any]:
    """The documentTab for tab_id (documents.get with includeTabsContent), else the classic single-body document."""
    if not tab_id:
        return document

    def walk(tabs: list[Mapping[str, Any]]) -> Mapping[str, Any] | None:
        for tab in tabs:
            if tab.get("tabProperties", {}).get("tabId") == tab_id:
                return tab.get("documentTab", {})
            found = walk(tab.get("childTabs", []))
            if found is not None:
                return found
        return None

    found = walk(document.get("tabs", []))
    if found is None:
        raise ValueError("tab not found in the document")
    return found


def _tables(doc_tab: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    return [el for el in doc_tab.get("body", {}).get("content", []) if "table" in el]


def layout_requests(document: Mapping[str, Any], tab_id: str | None = None) -> list[dict[str, Any]]:
    """Widen the report: landscape page, 54 pt side margins and every table stretched to the 684 pt content width.

    Drive's HTML import fixes tables at a portrait width (468 pt), which leaves wide empty sides, most visibly in a
    pageless Doc. Column proportions are kept."""
    content = PAGE_WIDTH - 2 * SIDE_MARGIN
    where = {"tabId": tab_id} if tab_id else {}
    requests: list[dict[str, Any]] = [{"updateDocumentStyle": {
        "documentStyle": {"pageSize": {"width": _pt(PAGE_WIDTH), "height": _pt(PAGE_HEIGHT)},
                          "marginLeft": _pt(SIDE_MARGIN), "marginRight": _pt(SIDE_MARGIN)},
        "fields": "pageSize,marginLeft,marginRight", **where}}]
    for el in _tables(_tab_document(document, tab_id)):
        columns = el["table"].get("tableStyle", {}).get("tableColumnProperties", [])
        widths = [c.get("width", {}).get("magnitude", 0) for c in columns]
        if not widths or not sum(widths):
            widths = [1] * el["table"].get("columns", 1)
        new = [max(5, round(w * content / sum(widths))) for w in widths]
        new[-1] += content - sum(new)
        for index, width in enumerate(new):
            requests.append({"updateTableColumnProperties": {
                "tableStartLocation": {"index": el["startIndex"], **where}, "columnIndices": [index],
                "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": _pt(width)}, "fields": "width,widthType"}})
    return requests


def layout_check(document: Mapping[str, Any], tab_id: str | None = None) -> dict[str, Any] | None:
    """Margins and table widths as layout_requests sets them; None when the resource carries no document style."""
    doc_tab = _tab_document(document, tab_id)
    style = doc_tab.get("documentStyle")
    if not style:
        return None
    content = PAGE_WIDTH - 2 * SIDE_MARGIN
    margins = [style.get(k, {}).get("magnitude") for k in ("marginLeft", "marginRight")]
    totals = [round(sum(c.get("width", {}).get("magnitude", 0) for c in el["table"].get("tableStyle", {}).get("tableColumnProperties", [])))
              for el in _tables(doc_tab)]
    narrow = sum(1 for t in totals if abs(t - content) > 2)
    return {"ok": margins == [SIDE_MARGIN, SIDE_MARGIN] and narrow == 0, "margins": margins,
            "tables": len(totals), "tables_not_full_width": narrow}


def widen(doc_id: str, tab_id: str | None = None) -> dict[str, Any]:
    """Apply layout_requests to an existing Doc or one tab of it (e.g. a report pasted into a study Doc), then re-read."""
    params = {"documentId": doc_id, **({"includeTabsContent": True} if tab_id else {})}
    before = gws("docs", "documents", "get", params=params)
    gws("docs", "documents", "batchUpdate", params={"documentId": doc_id}, body={"requests": layout_requests(before, tab_id)})
    return layout_check(gws("docs", "documents", "get", params=params), tab_id) or {"ok": False}


def _import(page: str, title: str, folder: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "findings.html"
        path.write_text(page, encoding="utf-8")
        try:
            proc = subprocess.run(
                [find_gws(), "drive", "files", "create",
                 "--params", json.dumps({"supportsAllDrives": True, "fields": "id"}),
                 "--json", json.dumps({"name": title, "mimeType": DOC_MIME, "parents": [folder], "appProperties": MARKER}),
                 "--upload", path.name, "--upload-content-type", "text/html"],
                capture_output=True, text=True, timeout=180, check=False, cwd=tmp)
        except subprocess.TimeoutExpired:
            raise GwsError("Doc import timed out after 180 seconds") from None
    if proc.returncode != 0:
        raise GwsError("Doc import failed: " + " | ".join((proc.stderr or proc.stdout).strip().splitlines()[-3:]))
    return json.loads(proc.stdout)["id"]


def create(findings_path: str, sheet_path: str, folder: str, sheet_url: str | None, links_out: str) -> dict[str, Any]:
    packet = json.loads(Path(findings_path).read_text(encoding="utf-8"))
    title = packet.get("title", "")
    import analysis_contract  # local import keeps the offline commands light
    result = analysis_contract.validate_packet(packet)
    if not result.ok:
        return {"ok": False, "stage": "validate", "title": title, "errors": result.errors}
    if packet.get("layout") != "needs":
        return {"ok": False, "stage": "validate", "title": title,
                "errors": ["this writer renders the Needs layout; set layout to 'needs' with a needs_report block"]}
    if not sheet_url:
        return {"ok": False, "stage": "validate", "title": title, "errors": ["pass --sheet-url with the verified Sheet's link"]}
    page = build_html(packet, sheet_url)
    text = build_text(packet, sheet_url)
    from publication_preflight import doc_source_errors
    folder = resolve_folder(folder)
    with creation_lock(folder, title):
        doc_id, state, refusal = claim_or_create(
            "doc", title, folder, DOC_MIME, links_out, lambda: _import(page, title, folder),
            preflight=lambda: doc_source_errors(sheet_url, sheet_path, findings_path, title, text))
        if refusal:
            return refusal
        if state != "delivered":
            document = gws("docs", "documents", "get", params={"documentId": doc_id})
            gws("docs", "documents", "batchUpdate", params={"documentId": doc_id}, body={"requests": layout_requests(document)})
        checks = verify(gws("docs", "documents", "get", params={"documentId": doc_id}), title, packet, sheet_url)
        outcome: dict[str, Any] = {"ok": checks["ok"], "title": title, "doc_id": doc_id,
                                   "url": f"https://docs.google.com/document/d/{doc_id}/edit", "verify": checks}
        if not checks["ok"]:
            outcome["stage"] = "verify"
            outcome["errors"] = ["the returned Doc failed content verification; see verify"]
        return finalize(links_out, outcome, "doc", doc_id, state)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("create")
    make.add_argument("findings")
    make.add_argument("--sheet-packet", required=True, help="locally verified Sheet packet")
    make.add_argument("--sheet-url", required=True, help="link of the verified Coded Sheet")
    make.add_argument("--links-out", required=True, help="JSON file that keeps the file IDs and links")
    make.add_argument("--folder", default=MY_DRIVE,
                      help="Drive folder ID; default: the researcher's own My Drive (private until they share it)")
    wide = sub.add_parser("widen", help="widen an existing report Doc, or one tab of it, to the 684 pt research-plan width")
    wide.add_argument("doc_id")
    wide.add_argument("--tab", help="tab ID (t.xxxx) when the report is a tab inside a larger Doc")
    for name in ("html", "text"):
        offline = sub.add_parser(name, help=f"write the {name} form to a file (no network)")
        offline.add_argument("findings")
        offline.add_argument("--out", required=True)
        offline.add_argument("--sheet-url")
    args = parser.parse_args(argv)
    if args.command == "widen":
        try:
            result = widen(args.doc_id, args.tab)
        except Exception as exc:  # never let a traceback print IDs
            print(json.dumps({"ok": False, "errors": [sanitize(f"{type(exc).__name__}: {exc}")]}))
            return 1
        print(json.dumps(result))
        return 0 if result.get("ok") else 1
    if args.command in ("html", "text"):
        packet = json.loads(Path(args.findings).read_text(encoding="utf-8"))
        out = (build_html if args.command == "html" else build_text)(packet, args.sheet_url)
        Path(args.out).write_text(out, encoding="utf-8")
        print(json.dumps({"wrote": sanitize(Path(args.out).name), "characters": len(out)}))
        return 0
    remember_id(args.folder)
    try:
        outcome = create(args.findings, args.sheet_packet, args.folder, args.sheet_url, args.links_out)
    except Exception as exc:  # never let a traceback print IDs
        print(json.dumps({"ok": False, "errors": [sanitize(f"{type(exc).__name__}: {exc}")]}))
        return 1
    printed = {k: v for k, v in outcome.items() if k not in ("doc_id", "url")}
    print(json.dumps(printed, ensure_ascii=False))
    return 0 if outcome.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Create an Instacart Green findings Google Doc from skeleton Markdown with gws.

Run outside the Claude Code sandbox: gws reads the system keychain.

  create FINDINGS.md --title "[TEST] ... findings" --folder FOLDER_ID --links-out links.json --sheet-url URL
  check-pages FINDINGS.md PRINT.txt     (read-only Google print export, converted with pdftotext -layout)
  html FINDINGS.md --out page.html [--sheet-url URL]      (offline preview; nothing printed but a summary)

Steps: Markdown (one skeleton variant) -> styled HTML -> Drive import as a Google Doc inside the
folder -> Docs API pass for bands, heading pagination, priority labels and column widths -> read back and
compare the returned Doc with the approved Markdown block by block: every paragraph in order, every
section band, every table row by row and cell by cell, and the Sheet URL on every "Coded Sheet"
label (Google may split a label across text runs; each run must carry the URL). --sheet-url and a
[Coded Sheet] placeholder on the Links line are both required. A retry resumes only a Doc this run imported (found by the ID in its recovery record and
carrying the skill's Drive marker); a delivered Doc is only re-read, never rewritten; any other
same-title Doc is refused before anything is formatted. The lock is held through read-back.
Printed output never contains a file ID or link; IDs go only to --links-out or its
.recovery.json sibling.
"""

from __future__ import annotations

import argparse
import html
from itertools import groupby
from math import isclose
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from typing import Any, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

import style_instacart_green as style  # noqa: E402
from build_coded_sheet import (  # noqa: E402
    MARKER, MY_DRIVE, GwsError, claim_or_create, creation_lock, finalize, find_gws, gws, public_view, remember_id,
    resolve_folder, rgb, sanitize, scrub,
)

DOC_MIME = "application/vnd.google-apps.document"
EM = "—"
RUN_IN = re.compile(r"^\*\*([^*]+)\*\*\s*" + EM + r"\s*(.*)$")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
ITALIC = re.compile(r"(?<![*\w])\*([^*]+)\*(?![*\w])")
TABLE_RULE = re.compile(r":?-{3,}:?")
MARKDOWN_LINK = re.compile(r"\[([^\[\]\n]+)\]\((https?://(?:[^\s()<>]+|\([^\s()<>]*\))+)\)")
STATUS_WORDS = ("TEST RUN", "SIMULATED DATA", "DRAFT REAL STUDY")


SKELETON_LINK_LABELS = ("Project folder", "Session / transcript", "Sessions / transcripts", "Research plan")


def cut_off_cells(markdown: str) -> list[str]:
    """Table cells with an unclosed parenthesis: the text was most likely cut off before it was written."""
    return [cell[:40] for line in _lines(markdown) if line.startswith("|")
            for cell in _cells(line) if cell.count("(") > cell.count(")")]


def unfilled_links(markdown: str) -> list[str]:
    """Skeleton link labels still written as a bare [Label] with no URL; they would reach the Doc as literal brackets."""
    visible = "\n".join(_lines(markdown))
    return [label for label in SKELETON_LINK_LABELS if re.search(r"\[" + re.escape(label) + r"\](?!\()", visible)]


GLANCE_LABELS = ("Validation at a glance", "Signals at a glance", "Priority at a glance", "Other findings",
                 "Other signals", "Participant context (not a finding)")
GLANCE_LINE = re.compile(r"^(?:#{1,6}\s+|\*\*)?(" + "|".join(re.escape(x) for x in GLANCE_LABELS) + r")(?:\*\*)?:?$")


def _lines(markdown: str) -> list[str]:
    """The visible Markdown lines, normalized once so the preview, the expected Doc and the layout check agree:
    a leading '# ' (the title written as a Markdown H1) is dropped, and the fixed 'at a glance' labels are always
    bold text, however they were typed (plain, bold or as a heading)."""
    lines = []
    for ln in (ln.rstrip() for ln in re.sub(r"<!--.*?-->", "", markdown, flags=re.S).splitlines()):
        ln = re.sub(r"^# (?=\S)", "", ln)
        glance = GLANCE_LINE.match(ln)
        lines.append(f"**{glance.group(1)}**" if glance else ln)
    return lines


def _cells(line: str) -> list[str]:
    """Split one Markdown table row into cells.

    Drops exactly one leading and one trailing pipe (an empty first or last cell is a real cell),
    and reads an escaped pipe (backslash + pipe) as text, not as a column break.
    """
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|") and not text.endswith("\\|"):
        text = text[:-1]
    return [cell.strip().replace("\\|", "|") for cell in re.split(r"(?<!\\)\|", text)]


def _styled_text(text: str) -> str:
    escaped = html.escape(text, quote=False)
    return ITALIC.sub(r"<i>\1</i>", BOLD.sub(r"<b>\1</b>", escaped))


def inline(text: str, sheet_url: str | None) -> str:
    # Match URLs before escaping or adding markup, so URL characters are never styled.
    def literal(fragment: str) -> str:
        out = _styled_text(fragment)
        if sheet_url:
            out = out.replace("[Coded Sheet]", f'<a href="{html.escape(sheet_url)}">Coded Sheet</a>')
        return out

    parts, offset = [], 0
    for match in MARKDOWN_LINK.finditer(text):
        parts.append(literal(text[offset:match.start()]))
        parts.append(f'<a href="{html.escape(match[2])}">{_styled_text(match[1])}</a>')
        offset = match.end()
    return "".join(parts) + literal(text[offset:])


def p(text: str, css: str) -> str:
    return f'<p style="margin:0;font-family:\'{style.SANS}\';{css}">{text}</p>'


def table(lines: list[str], sheet_url: str | None) -> str:
    rows = [r for r in (_cells(line) for line in lines) if not all(TABLE_RULE.fullmatch(c) for c in r)]
    head, body = rows[0], rows[1:]
    th = "".join(
        f'<td style="background-color:{style.CASHEW};color:{style.KALE};font-weight:bold;'
        f'font-family:\'{style.SANS}\';font-size:10pt;padding:4px">{inline(c, sheet_url)}</td>' for c in head)
    trs = "".join(
        "<tr>" + "".join(
            f'<td style="font-family:\'{style.SANS}\';font-size:10pt;padding:4px">{inline(c, sheet_url)}</td>' for c in r
        ) + "</tr>" for r in body)
    return f'<table style="border-collapse:collapse;width:100%" border="1"><tr>{th}</tr>{trs}</table>'


def markdown_to_html(markdown: str, sheet_url: str | None = None) -> str:
    lines = _lines(markdown)
    parts: list[str] = []
    masthead = 0
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("|"):
            block = []
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i])
                i += 1
            parts.append(table(block, sheet_url))
            parts.append(p("&nbsp;", "font-size:10pt"))
            continue
        i += 1
        if line.startswith("## "):
            masthead = 99
            parts.append(f'<h2 style="font-family:\'{style.SANS}\';font-size:12pt;color:{style.WHITE};'
                         f'font-weight:bold;margin:0">{inline(line[3:], sheet_url)}</h2>')
        elif line.startswith("### "):
            parts.append(f'<h3 style="font-family:\'{style.SANS}\';font-size:13pt;color:{style.KALE};'
                         f'font-weight:bold">{inline(line[4:], sheet_url)}</h3>')
        elif masthead == 0 and any(word in line for word in STATUS_WORDS):
            parts.append(p(f"<b>{inline(line, sheet_url)}</b>", f"font-size:9pt;color:{style.POMEGRANATE}"))
        elif masthead < 99 and line.startswith("Research"):
            parts.append(p(f"<i>{inline(line, sheet_url)}</i>", f"font-size:8pt;color:{style.KALE}"))
            masthead = 1
        elif masthead == 1:
            parts.append(p(f"<b>{inline(line, sheet_url)}</b>", f"font-size:18pt;color:{style.KALE}"))
            masthead = 2
        elif masthead == 2:
            parts.append(p(inline(line, sheet_url), f"font-size:10pt;color:{style.KALE}"))
            masthead = 3
        elif masthead == 3:
            parts.append(p(f"<b>{inline(line, sheet_url)}</b>", f"font-size:12pt;color:{style.LIME}"))
            masthead = 4
        else:
            match = RUN_IN.match(line)
            if match:
                label, rest = match.groups()
                body = inline(rest, sheet_url)
                if label.strip() == "Quote":
                    body = f'<i style="color:{style.QUOTE}">{body}</i>'
                color = style.KALE if label.strip() in ("Method", "Links", "Limitations") else style.OCHRE
                parts.append(p(f'<b style="color:{color}">{html.escape(label)}</b> {EM} {body}', "font-size:10pt"))
            elif line.startswith("*") and line.endswith("*") and not line.startswith("**"):
                parts.append(p(f"<i>{inline(line.strip('*'), sheet_url)}</i>", f"font-size:9pt;color:{style.KALE}"))
            else:
                parts.append(p(inline(line, sheet_url), "font-size:10pt"))
    return "<html><head><meta charset=\"utf-8\"></head><body>" + "".join(parts) + "</body></html>"


def _plain(text: str, sheet_url: str | None) -> str:
    text = MARKDOWN_LINK.sub(r"\1", text).replace("**", "")
    text = ITALIC.sub(r"\1", text)
    if sheet_url:
        text = text.replace("[Coded Sheet]", "Coded Sheet")
    return _norm(text)


def _norm(text: str) -> str:
    text = text.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", text.replace(" ", " ")).strip()


def expected_blocks(markdown: str, sheet_url: str | None = None) -> list[tuple[str, Any]]:
    """The approved Doc in reading order: ('band', text), ('p', text) or ('table', [[cell, ...], ...])."""
    blocks: list[tuple[str, Any]] = []
    lines = _lines(markdown)
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = _cells(lines[i])
                if not all(TABLE_RULE.fullmatch(c) for c in cells):
                    rows.append([_plain(c, sheet_url) for c in cells])
                i += 1
            blocks.append(("table", rows))
            continue
        i += 1
        if line.startswith("## "):
            blocks.append(("band", _plain(line[3:], sheet_url)))
            continue
        if line.startswith("### "):
            line = line[4:]
        elif line.startswith("*") and line.endswith("*") and not line.startswith("**"):
            line = line.strip("*")
        text = _plain(line, sheet_url)
        if text:
            blocks.append(("p", text))
    return blocks


def expected_parts(markdown: str, sheet_url: str | None = None) -> dict[str, Any]:
    """Counts the returned Doc must match: blocks, section bands and tables."""
    blocks = expected_blocks(markdown, sheet_url)
    return {"blocks": len(blocks), "bands": sum(1 for kind, _ in blocks if kind == "band"),
            "tables": sum(1 for kind, _ in blocks if kind == "table")}


def _walk(elements: list[dict[str, Any]], runs: list[dict[str, Any]]) -> None:
    for el in elements:
        for run in el.get("paragraph", {}).get("elements", []):
            if "textRun" in run:
                runs.append(run["textRun"])
        for row in el.get("table", {}).get("tableRows", []):
            for cell in row.get("tableCells", []):
                _walk(cell.get("content", []), runs)


def _text_width(document: dict) -> float:
    settings = document.get("documentStyle", {})
    page = settings.get("pageSize", {}).get("width", {}).get("magnitude", 612)
    margins = sum(settings.get(key, {"magnitude": 72}).get("magnitude", 0) for key in ("marginLeft", "marginRight"))
    return page - margins


def _cell_runs(cell: dict) -> list[dict]:
    return [el for block in cell.get("content", []) for el in block.get("paragraph", {}).get("elements", [])
            if "textRun" in el]


def _table_headers(table: dict) -> list[str]:
    rows = table.get("tableRows", [])
    return [_run_text([e["textRun"] for e in _cell_runs(cell)]) for cell in rows[0]["tableCells"]] if rows else []


def _priority_labels(table: dict, headers: list[str]):
    """Exact Priority header and exact product code; never paint participant IDs or prose."""
    for c, header in enumerate(headers):
        if header.casefold() != "priority":
            continue
        for r, row in enumerate(table["tableRows"][1:], 1):
            if c >= len(row["tableCells"]):
                continue  # Content verification reports malformed rows.
            runs = _cell_runs(row["tableCells"][c])
            code = _run_text([el["textRun"] for el in runs]).upper()
            if code in style.PRIORITY_COLORS:
                yield r, c, style.priority_color(code), [el for el in runs if el["textRun"]["content"].strip()]


def _table_requests(element: dict, available: float) -> list[dict]:
    table = element["table"]
    headers = _table_headers(table)
    requests = [{"updateTableColumnProperties": {
        "tableStartLocation": {"index": element["startIndex"]}, "columnIndices": [c], "fields": "widthType,width",
        "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": {"magnitude": w, "unit": "PT"}},
    }} for c, w in enumerate(style.findings_column_widths(headers, available))]
    for _, _, color, runs in _priority_labels(table, headers):
        for el in runs:
            text = el["textRun"]["content"]
            # Use Docs' UTF-16 indices, not Python string lengths. Exclude terminal newlines.
            end = el["endIndex"] - (len(text) - len(text.rstrip("\n")))
            requests.append({"updateTextStyle": {
                "range": {"startIndex": el["startIndex"], "endIndex": end},
                "textStyle": {"foregroundColor": {"color": {"rgbColor": rgb(color)}}, "bold": True},
                "fields": "foregroundColor,bold",
            }})
    return requests


LABEL_AT_START = re.compile(r"^([A-Z][A-Za-z/ ]{1,38}?) " + EM + " ")


def _utf16(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def _is_bold(text_style: dict) -> bool:
    return bool(text_style.get("bold")) or (text_style.get("weightedFontFamily", {}).get("weight") or 400) >= 700


def _visible_runs(elements: list[dict[str, Any]], in_table: bool = False, header: bool = False):
    """Every visible text run, tables included, with its paragraph kind and where it sits."""
    for element in elements:
        para = element.get("paragraph")
        if para is not None:
            runs = [e for e in para.get("elements", []) if "textRun" in e]
            text = "".join(e["textRun"].get("content", "") for e in runs)
            kind = para.get("paragraphStyle", {}).get("namedStyleType")
            first = runs[0]["startIndex"] if runs else element.get("startIndex", 0)
            for e in runs:
                content = e["textRun"].get("content", "")
                if content.strip():
                    yield {"start": e["startIndex"], "end": e["endIndex"] - (len(content) - len(content.rstrip("\n"))),
                           "style": e["textRun"].get("textStyle", {}), "kind": kind, "in_table": in_table,
                           "header": header, "para_start": first, "para_text": text}
        for r, row in enumerate(element.get("table", {}).get("tableRows", [])):
            for cell in row.get("tableCells", []):
                yield from _visible_runs(cell.get("content", []), True, r == 0)


def _labels(markdown: str | None) -> set[str] | None:
    """The run-in labels the approved Markdown uses (Support, Analysis ...), or None to accept any."""
    if markdown is None:
        return None
    return {m[1].strip() for m in (RUN_IN.match(line) for line in _lines(markdown)) if m}


def _required_bold(body: list[dict[str, Any]], labels: set[str] | None) -> list[tuple[int, int]]:
    """Spans the style requires in bold: section bands, finding headings, table header rows, run-in labels."""
    spans, seen = [], set()
    for run in _visible_runs(body):
        if run["kind"] in ("HEADING_2", "HEADING_3") or run["header"]:
            spans.append((run["start"], run["end"]))
        if not run["in_table"] and run["para_start"] not in seen:
            seen.add(run["para_start"])
            match = LABEL_AT_START.match(run["para_text"])
            if match and (labels is None or match[1] in labels):
                spans.append((run["para_start"], run["para_start"] + _utf16(match[1])))
    return spans


def _bold_missing(body: list[dict[str, Any]], labels: set[str] | None) -> int:
    """How many required spans (bands, headings, table headers, labels) are not bold in the returned Doc."""
    runs = list(_visible_runs(body))
    missing = 0
    for start, end in _required_bold(body, labels):
        hit = [r for r in runs if r["start"] < end and r["end"] > start]
        if hit and not all(_is_bold(r["style"]) for r in hit):
            missing += 1
    return missing


def band_requests(document: dict[str, Any]) -> list[dict[str, Any]]:
    """Native post-import pass. Only absolute style updates: safe to replay on a pending Doc."""
    body = document.get("body", {}).get("content", [])
    end = body[-1]["endIndex"] if body else 2
    requests: list[dict[str, Any]] = [{
        "updateParagraphStyle": {
            "range": {"startIndex": 1, "endIndex": end - 1},
            "paragraphStyle": {"lineSpacing": 100},
            "fields": "lineSpacing",
        }
    }]
    # Never send a font-family change here. The HTML import keeps DM Sans and bold (checked on a live Doc), and in
    # Google Docs any family update clears bold, which cannot be restored on a heading afterwards.
    for element in body:
        if "table" in element:
            requests.extend(_table_requests(element, _text_width(document)))
            continue
        kind = element.get("paragraph", {}).get("paragraphStyle", {}).get("namedStyleType")
        if kind not in ("HEADING_2", "HEADING_3"):
            continue
        rng = {"startIndex": element["startIndex"], "endIndex": element["endIndex"] - 1}
        props = {"keepWithNext": True, "keepLinesTogether": True}
        if kind == "HEADING_2":
            props.update(shading={"backgroundColor": {"color": {"rgbColor": rgb(style.KALE)}}},
                         spaceAbove={"magnitude": 0, "unit": "PT"}, spaceBelow={"magnitude": 0, "unit": "PT"},
                         lineSpacing=100)
            requests.append({"updateTextStyle": {
                "range": rng,
                "textStyle": {"bold": True, "fontSize": {"magnitude": 12, "unit": "PT"},
                              "foregroundColor": {"color": {"rgbColor": rgb(style.WHITE)}}},
                "fields": "bold,fontSize,foregroundColor,backgroundColor",
            }})
        requests.append({"updateParagraphStyle": {"range": rng, "paragraphStyle": props, "fields": ",".join(props)}})
    return requests


def _run_text(runs: list[dict[str, Any]]) -> str:
    return _norm("".join(r.get("content", "") for r in runs))


def doc_blocks(document: dict[str, Any]) -> list[tuple[str, Any]]:
    """The returned Doc in reading order, in the same shape as expected_blocks()."""
    blocks: list[tuple[str, Any]] = []
    for el in document.get("body", {}).get("content", []):
        para = el.get("paragraph")
        if para is not None:
            text = _run_text([r["textRun"] for r in para.get("elements", []) if "textRun" in r])
            if text:
                kind = "band" if para.get("paragraphStyle", {}).get("namedStyleType") == "HEADING_2" else "p"
                blocks.append((kind, text))
        if "table" in el:
            rows = []
            for row in el["table"].get("tableRows", []):
                cells = []
                for cell in row.get("tableCells", []):
                    runs: list[dict[str, Any]] = []
                    _walk(cell.get("content", []), runs)
                    cells.append(_run_text(runs))
                rows.append(cells)
            blocks.append(("table", rows))
    return blocks


def _paragraph_links(elements: list[dict[str, Any]], out: list[tuple[str, list[str | None]]]) -> None:
    """(text, link URL of each character) for every paragraph, table cells included."""
    for el in elements:
        para = el.get("paragraph")
        if para is not None:
            text, urls = "", []
            for run in para.get("elements", []):
                tr = run.get("textRun")
                if tr:
                    content = tr.get("content", "")
                    text += content
                    urls += [tr.get("textStyle", {}).get("link", {}).get("url")] * len(content)
            out.append((text, urls))
        for row in el.get("table", {}).get("tableRows", []):
            for cell in row.get("tableCells", []):
                _paragraph_links(cell.get("content", []), out)


def sheet_link_check(document: dict[str, Any], markdown: str, sheet_url: str | None) -> dict[str, Any]:
    """Every '[Coded Sheet]' in the Markdown must come back as 'Coded Sheet' linked, run by run, to SHEET_URL."""
    visible = "\n".join(_lines(markdown))
    wanted = visible.count("[Coded Sheet]")
    paragraphs: list[tuple[str, list[str | None]]] = []
    _paragraph_links(document.get("body", {}).get("content", []), paragraphs)
    linked = wrong = 0
    for text, urls in paragraphs:
        for match in re.finditer(r"Coded\s+Sheet", text):
            span = set(urls[match.start():match.end()])
            if sheet_url and span == {sheet_url}:
                linked += 1
            elif span - {None}:
                wrong += 1
    expected_sources = [(_plain(m[1], None), m[2]) for m in MARKDOWN_LINK.finditer(visible) if m[1] != "Coded Sheet"]
    labels = {label for label, _ in expected_sources}
    found_sources = []
    for text, urls in paragraphs:
        for url, chars in groupby(zip(text, urls), key=lambda pair: pair[1]):
            label = _norm("".join(char for char, _ in chars))
            if url and label in labels:
                found_sources.append((label, url))
    sources_ok = found_sources == expected_sources
    # The Appendix Links line must itself carry the link: a correct URL on the same words in body prose
    # does not count when the Appendix label is left unlinked.
    appendix_expected = any(match and match[1].strip() == "Links" and "[Coded Sheet]" in match[2]
                            for match in (RUN_IN.match(line) for line in _lines(markdown)))
    appendix_ok = True
    if appendix_expected:
        appendix_ok = False
        for text, urls in paragraphs:
            if _norm(text).startswith("Links " + EM):
                found = re.search(r"Coded\s+Sheet", text)
                appendix_ok = bool(found and sheet_url and set(urls[found.start():found.end()]) == {sheet_url})
                break
    ok = (wrong == 0 and (wanted == 0 or (bool(sheet_url) and linked == wanted)) and sources_ok and appendix_ok)
    return {"ok": ok, "expected": wanted, "linked": linked, "wrong": wrong, "url_given": bool(sheet_url),
            "appendix_linked": appendix_ok,
            "source_links_expected": len(expected_sources), "source_links_match": sources_ok}


def _same_color(text_style: dict, expected: str) -> bool:
    stored = text_style.get("foregroundColor", {}).get("color", {}).get("rgbColor")
    # Absent RGB is not black; only absent individual channels represent zero.
    return isinstance(stored, dict) and all(isclose(stored.get(k, 0), v, abs_tol=1e-5)
                                            for k, v in rgb(expected).items())


def _heading_has_follower(body: list[dict], i: int, kind: str) -> bool:
    if any("pageBreak" in el or "columnBreak" in el for el in body[i]["paragraph"].get("elements", [])):
        return False
    following = body[i + 1] if i + 1 < len(body) else {}
    if "table" in following:
        return kind == "HEADING_2" and any(_table_headers(following["table"]))
    para = following.get("paragraph", {})
    props = para.get("paragraphStyle", {})
    next_kind = props.get("namedStyleType", "NORMAL_TEXT")
    if props.get("pageBreakBefore") or next_kind not in ("NORMAL_TEXT", "HEADING_3"):
        return False
    if kind == "HEADING_3" and next_kind != "NORMAL_TEXT":
        return False
    for el in para.get("elements", []):
        if "pageBreak" in el or "columnBreak" in el:
            return False
        if el.get("textRun", {}).get("content", "").strip():
            return True
    return False  # A spacer is not evidence, even if the heading sticks to it.


def _runs_outside_font(elements: list[dict[str, Any]]) -> int:
    """How many visible text runs (tables included) are not in the analysis font."""
    off = 0
    for element in elements:
        for run in element.get("paragraph", {}).get("elements", []):
            text_run = run.get("textRun")
            if text_run and text_run.get("content", "").strip():
                if text_run.get("textStyle", {}).get("weightedFontFamily", {}).get("fontFamily") != style.SANS:
                    off += 1
        for row in element.get("table", {}).get("tableRows", []):
            for cell in row.get("tableCells", []):
                off += _runs_outside_font(cell.get("content", []))
    return off


def native_layout_check(document: dict, markdown: str, sheet_url: str | None) -> dict:
    """Check stored layout properties, not rendered page numbers (not in documents.get)."""
    body = document.get("body", {}).get("content", [])
    wanted = [(kind, _plain(line[len(prefix):], sheet_url)) for line in _lines(markdown)
              for prefix, kind in (("## ", "HEADING_2"), ("### ", "HEADING_3")) if line.startswith(prefix)]
    headings, tables, errors = [], [], []
    labels = 0
    if document.get("documentStyle", {}).get("documentFormat", {}).get("documentMode") == "PAGELESS":
        errors.append("heading pagination requires paged layout")
    for i, element in enumerate(body):
        para = element.get("paragraph", {})
        props = para.get("paragraphStyle", {})
        kind = props.get("namedStyleType")
        if kind in ("HEADING_2", "HEADING_3"):
            headings.append((kind, _run_text([e["textRun"] for e in para.get("elements", []) if "textRun" in e])))
            if props.get("keepWithNext") is not True or props.get("keepLinesTogether") is not True:
                errors.append(f"heading {len(headings)}: missing keep settings")
            if not _heading_has_follower(body, i, kind):
                errors.append(f"heading {len(headings)}: no attached content")
        if "table" not in element:
            continue
        table = element["table"]
        headers = _table_headers(table)
        widths = style.findings_column_widths(headers, _text_width(document)) if headers else []
        stored = table.get("tableStyle", {}).get("tableColumnProperties", [])
        tables.append(widths)
        if not widths or len(stored) != len(widths):
            errors.append(f"table {len(tables)}: missing column properties")
        for c, (actual, target) in enumerate(zip(stored, widths), 1):
            dim = actual.get("width", {})
            if (actual.get("widthType") != "FIXED_WIDTH" or dim.get("unit") != "PT"
                    or not isclose(dim.get("magnitude", 0), target, abs_tol=0.1)):
                errors.append(f"table {len(tables)} column {c}: expected fixed {target:g} pt")
        for r, c, color, runs in _priority_labels(table, headers):
            labels += 1
            if not all(_same_color(el["textRun"].get("textStyle", {}), color) for el in runs):
                errors.append(f"table {len(tables)} row {r + 1} column {c + 1}: expected priority color {color}")
    if headings != wanted:
        errors.append("heading levels or text do not match the approved Markdown")
    off_font = _runs_outside_font(body)
    if off_font:
        errors.append(f"{off_font} text runs are not in {style.SANS}")
    not_bold = _bold_missing(body, _labels(markdown))
    if not_bold:
        errors.append(f"{not_bold} section bands, headings, table headers or labels are not bold")
    return {"ok": not errors, "headings": len(headings), "target_column_widths_pt": tables,
            "priority_labels": labels, "font_runs_off": off_font, "bold_missing": not_bold, "errors": errors}


def printed_heading_check(markdown: str, print_text: str) -> dict:
    """Use Google's paged print export (pdftotext -layout); never flatten across form feeds.

    Match a full heading on its own line(s), then the beginning of its own next block.
    Ambiguous or missing matches are not evidence. Return no study text in the receipt.
    """
    if "\f" not in print_text:
        return {"ok": False, "pages": None, "heading_pages": [], "errors": ["no native print page delimiters"]}
    raw_pages = print_text.split("\f")
    if not raw_pages[-1].strip():
        raw_pages.pop()  # pdftotext terminator; retain actual blank pages and their page numbers.
    pages = ["\n".join(_norm(line) for line in p.splitlines()) for p in raw_pages]
    lines = [line for line in _lines(markdown) if line.strip()]
    found_pages, errors = [], []
    for i, line in enumerate(lines):
        if not line.startswith(("## ", "### ")):
            continue
        title = _plain(line.split(" ", 1)[1], None)
        pattern = r"^" + r"\s+".join(map(re.escape, title.split())) + r"$"
        matches = [(n, m.end()) for n, page in enumerate(pages, 1) for m in re.finditer(pattern, page, re.M)]
        page_num = matches[0][0] if len(matches) == 1 else None
        found_pages.append(page_num)
        follower = lines[i + 1] if i + 1 < len(lines) else ""
        if follower.startswith("|"):
            follower = _cells(follower)[0]
        elif follower.startswith(("## ", "### ")):
            follower = follower.split(" ", 1)[1]
        prefix = _plain(follower, None).split()[:4]
        if page_num is None or not prefix or pages[page_num - 1][matches[0][1]:].split()[:len(prefix)] != prefix:
            errors.append(f"heading {len(found_pages)}: could not verify heading and following content on one page")
    if not found_pages:
        errors.append("no Markdown section or finding headings to inspect")
    return {"ok": not errors, "pages": len(pages), "heading_pages": found_pages, "errors": errors}


def verify(document: dict[str, Any], title: str, markdown: str, sheet_url: str | None = None,
           *, require_native_layout: bool = False) -> dict[str, Any]:
    """Compare content, order, links and bands. Native Docs also require stored layout.

    Older content-only callers supply just title + body (no documentId). Their result
    has native_layout=None and is not a delivery receipt. The writer always requires
    a layout check, even if a connector returns a partial resource without its ID.
    """
    body = document.get("body", {}).get("content", [])
    runs: list[dict[str, Any]] = []
    _walk(body, runs)
    text = _norm(" ".join(r.get("content", "") for r in runs))
    want = expected_blocks(markdown, sheet_url)
    got = doc_blocks(document)
    mismatch = next((i for i in range(max(len(want), len(got)))
                     if i >= len(want) or i >= len(got) or want[i] != got[i]), None)
    bands = [el for el in body if el.get("paragraph", {}).get("paragraphStyle", {}).get("namedStyleType") == "HEADING_2"]
    shaded = [el for el in bands if el["paragraph"]["paragraphStyle"].get("shading", {}).get("backgroundColor")]
    link = sheet_link_check(document, markdown, sheet_url)
    first = None
    if mismatch is not None:
        first = {"block": mismatch + 1,
                 "expected": sanitize(json.dumps(want[mismatch], ensure_ascii=False)[:160]) if mismatch < len(want) else "(nothing)",
                 "found": sanitize(json.dumps(got[mismatch], ensure_ascii=False)[:160]) if mismatch < len(got) else "(nothing)"}
    checks = {
        "title_ok": document.get("title") == title,
        "blocks_expected": len(want),
        "blocks_found": len(got),
        "blocks_match": mismatch is None,
        "first_mismatch": first,
        "bands_expected": sum(1 for kind, _ in want if kind == "band"),
        "bands_shaded": len(shaded),
        "sheet_link": link,
        "sheet_link_ok": link["ok"],
        "test_label_present": ("TEST RUN" in text) if title.startswith("[TEST]") else None,
    }
    layout = native_layout_check(document, markdown, sheet_url) if require_native_layout or "documentId" in document else None
    checks["native_layout"] = layout
    checks["ok"] = (
        (layout is None or layout["ok"]) and
        checks["title_ok"] and mismatch is None and len(bands) == checks["bands_expected"] == len(shaded)
        and link["ok"] and checks["test_label_present"] is not False
    )
    return checks


def _import(markdown: str, title: str, folder: str, sheet_url: str | None) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "findings.html"
        page.write_text(markdown_to_html(markdown, sheet_url), encoding="utf-8")
        try:
            proc = subprocess.run(
                [find_gws(), "drive", "files", "create",
                 "--params", json.dumps({"supportsAllDrives": True, "fields": "id"}),
                 "--json", json.dumps({"name": title, "mimeType": DOC_MIME, "parents": [folder], "appProperties": MARKER}),
                 "--upload", page.name, "--upload-content-type", "text/html"],
                capture_output=True, text=True, timeout=180, check=False, cwd=tmp)
        except subprocess.TimeoutExpired:
            raise GwsError("Doc import timed out after 180 seconds") from None
    if proc.returncode != 0:
        raise GwsError("Doc import failed: " + " | ".join((proc.stderr or proc.stdout).strip().splitlines()[-3:]))
    return json.loads(proc.stdout)["id"]


def create(markdown_path: str, title: str, folder: str, sheet_url: str | None, links_out: str,
           *, sheet_packet: str | None = None, findings_packet: str | None = None) -> dict[str, Any]:
    markdown = Path(markdown_path).read_text(encoding="utf-8")
    link_lines = [match[2].strip() for line in _lines(markdown)
                  if (match := RUN_IN.match(line)) and match[1] == "Links"]
    if not sheet_url or not any(line.startswith("[Coded Sheet]") for line in link_lines):
        return {"ok": False, "stage": "validate", "title": title,
                "errors": ["the Doc must link its Coded Sheet: keep [Coded Sheet] on the Links line and pass --sheet-url "
                           "with the verified Sheet's link"]}
    unfilled = unfilled_links(markdown)
    if unfilled:
        return {"ok": False, "stage": "validate", "title": title,
                "errors": ["the Links line still has unfilled skeleton labels: " + ", ".join(f"[{x}]" for x in unfilled)
                           + "; give each a real link or delete it (keep an '[Unavailable ...]' marker only when the "
                             "source truly has no link)"]}
    cut = cut_off_cells(markdown)
    if cut:
        return {"ok": False, "stage": "validate", "title": title,
                "errors": [f"a table cell looks cut off (unclosed parenthesis): {', '.join(repr(c) for c in cut)}; "
                           "finish the text before the Doc is created"]}
    from publication_preflight import doc_source_errors
    folder = resolve_folder(folder)
    with creation_lock(folder, title):
        doc_id, state, refusal = claim_or_create(
            "doc", title, folder, DOC_MIME, links_out, lambda: _import(markdown, title, folder, sheet_url),
            preflight=lambda: doc_source_errors(sheet_url, sheet_packet, findings_packet, title, markdown))
        if refusal:
            return refusal
        if state != "delivered":
            document = gws("docs", "documents", "get", params={"documentId": doc_id})
            gws("docs", "documents", "batchUpdate", params={"documentId": doc_id}, body={"requests": band_requests(document)})
        checks = verify(gws("docs", "documents", "get", params={"documentId": doc_id}), title, markdown, sheet_url,
                        require_native_layout=True)
        outcome: dict[str, Any] = {"ok": checks["ok"], "title": title, "doc_id": doc_id,
                                   "url": f"https://docs.google.com/document/d/{doc_id}/edit", "verify": checks}
        if not checks["ok"]:
            outcome["stage"] = "verify"
            outcome["errors"] = ["the returned Doc failed content or native layout verification; see verify"]
        return finalize(links_out, outcome, "doc", doc_id, state)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("create")
    make.add_argument("markdown")
    make.add_argument("--title", required=True)
    make.add_argument("--folder", default=MY_DRIVE,
                      help="Drive folder ID; default: the researcher's own My Drive (private until they share it)")
    make.add_argument("--links-out", required=True, help="JSON file that keeps the file IDs and links")
    make.add_argument("--sheet-packet", required=True, help="locally verified Sheet packet")
    make.add_argument("--findings-packet", required=True, help="approved findings JSON derived from the verified Sheet")
    make.add_argument("--sheet-url", required=True, help="link of the verified Coded Sheet")
    html_only = sub.add_parser("html", help="write the HTML preview to a file (no network)")
    html_only.add_argument("markdown")
    html_only.add_argument("--out", required=True)
    html_only.add_argument("--sheet-url")
    pages = sub.add_parser("check-pages", help="verify heading pagination in a native print export (no network)")
    pages.add_argument("markdown")
    pages.add_argument("print_text", help="pdftotext -layout output; keep the form-feed page boundaries")
    args = parser.parse_args(argv)
    if args.command == "check-pages":
        result = printed_heading_check(Path(args.markdown).read_text(encoding="utf-8"),
                                       Path(args.print_text).read_text(encoding="utf-8"))
        print(json.dumps(result))
        return 0 if result["ok"] else 1
    if args.command == "html":
        page = markdown_to_html(Path(args.markdown).read_text(encoding="utf-8"), args.sheet_url)
        Path(args.out).write_text(page, encoding="utf-8")
        print(json.dumps({"wrote": sanitize(Path(args.out).name), "characters": len(page)}))
        return 0
    remember_id(args.folder)
    try:
        outcome = create(args.markdown, args.title, args.folder, args.sheet_url, args.links_out,
                         sheet_packet=args.sheet_packet, findings_packet=args.findings_packet)
    except Exception as exc:  # never let a traceback print IDs
        print(json.dumps({"ok": False, "errors": [sanitize(f"{type(exc).__name__}: {exc}")]}))
        return 2
    view = public_view(outcome) | {"verify": scrub(outcome.get("verify"))}
    print(json.dumps(view, ensure_ascii=False, indent=2))
    return 0 if outcome["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Create an Instacart Green findings Google Doc from skeleton Markdown with gws.

Run outside the Claude Code sandbox: gws reads the system keychain.

  create FINDINGS.md --title "[TEST] ... findings" --folder FOLDER_ID --links-out links.json [--sheet-url URL]
  html FINDINGS.md --out page.html [--sheet-url URL]      (offline preview; nothing printed but a summary)

Steps: Markdown (one skeleton variant) -> styled HTML -> Drive import as a Google Doc inside the
folder -> Docs API pass for thin Kale section bands and single line spacing -> read back and
compare the returned text, table count, section bands and Sheet link with the approved Markdown.
A retry finds the Doc an earlier attempt imported and resumes into it instead of importing again.
Printed output never contains a file ID or link; IDs go only to --links-out or its
.recovery.json sibling.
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
from typing import Any, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

import style_instacart_green as style  # noqa: E402
from build_coded_sheet import GwsError, find_gws, find_in_folder, gws, public_view, rgb, sanitize, save_links  # noqa: E402

DOC_MIME = "application/vnd.google-apps.document"
EM = "—"
RUN_IN = re.compile(r"^\*\*([^*]+)\*\*\s*" + EM + r"\s*(.*)$")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
ITALIC = re.compile(r"(?<![*\w])\*([^*]+)\*(?![*\w])")
TABLE_RULE = re.compile(r":?-{3,}:?")
STATUS_WORDS = ("TEST RUN", "SIMULATED DATA", "DRAFT REAL STUDY")


def _lines(markdown: str) -> list[str]:
    return [ln.rstrip() for ln in re.sub(r"<!--.*?-->", "", markdown, flags=re.S).splitlines()]


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def inline(text: str, sheet_url: str | None) -> str:
    out = html.escape(text, quote=False)
    out = BOLD.sub(r"<b>\1</b>", out)
    out = ITALIC.sub(r"<i>\1</i>", out)
    if sheet_url:
        out = out.replace("[Coded Sheet]", f'<a href="{html.escape(sheet_url)}">Coded Sheet</a>')
    return out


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
    text = text.replace("**", "")
    text = ITALIC.sub(r"\1", text)
    if sheet_url:
        text = text.replace("[Coded Sheet]", "Coded Sheet")
    return _norm(text)


def _norm(text: str) -> str:
    text = text.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", text.replace(" ", " ")).strip()


def expected_parts(markdown: str, sheet_url: str | None = None) -> dict[str, Any]:
    """What the returned Doc must contain: every text fragment, the band count and the table count."""
    fragments: list[str] = []
    bands = tables = 0
    in_table = False
    for line in _lines(markdown):
        if not line.strip():
            in_table = False
            continue
        if line.startswith("|"):
            if not in_table:
                tables += 1
                in_table = True
            fragments += [_plain(c, sheet_url) for c in _cells(line) if c and not TABLE_RULE.fullmatch(c)]
            continue
        in_table = False
        if line.startswith("## "):
            bands += 1
            line = line[3:]
        elif line.startswith("### "):
            line = line[4:]
        elif line.startswith("*") and line.endswith("*") and not line.startswith("**"):
            line = line.strip("*")
        fragments.append(_plain(line, sheet_url))
    return {"fragments": [f for f in fragments if f], "bands": bands, "tables": tables}


def _walk(elements: list[dict[str, Any]], runs: list[dict[str, Any]]) -> None:
    for el in elements:
        for run in el.get("paragraph", {}).get("elements", []):
            if "textRun" in run:
                runs.append(run["textRun"])
        for row in el.get("table", {}).get("tableRows", []):
            for cell in row.get("tableCells", []):
                _walk(cell.get("content", []), runs)


def band_requests(document: dict[str, Any]) -> list[dict[str, Any]]:
    body = document.get("body", {}).get("content", [])
    end = body[-1]["endIndex"] if body else 2
    requests: list[dict[str, Any]] = [{
        "updateParagraphStyle": {
            "range": {"startIndex": 1, "endIndex": end - 1},
            "paragraphStyle": {"lineSpacing": 100},
            "fields": "lineSpacing",
        }
    }]
    for element in body:
        para = element.get("paragraph")
        if not para or para.get("paragraphStyle", {}).get("namedStyleType") != "HEADING_2":
            continue
        rng = {"startIndex": element["startIndex"], "endIndex": element["endIndex"]}
        requests.append({"updateParagraphStyle": {
            "range": rng,
            "paragraphStyle": {"shading": {"backgroundColor": {"color": {"rgbColor": rgb(style.KALE)}}},
                               "spaceAbove": {"magnitude": 0, "unit": "PT"}, "spaceBelow": {"magnitude": 0, "unit": "PT"},
                               "lineSpacing": 100},
            "fields": "shading,spaceAbove,spaceBelow,lineSpacing",
        }})
        requests.append({"updateTextStyle": {
            "range": {"startIndex": rng["startIndex"], "endIndex": rng["endIndex"] - 1},
            "textStyle": {"bold": True, "fontSize": {"magnitude": 12, "unit": "PT"},
                          "foregroundColor": {"color": {"rgbColor": rgb(style.WHITE)}},
                          "weightedFontFamily": {"fontFamily": style.SANS}},
            "fields": "bold,fontSize,foregroundColor,weightedFontFamily,backgroundColor",
        }})
    return requests


def verify(document: dict[str, Any], title: str, markdown: str, sheet_url: str | None = None) -> dict[str, Any]:
    """Compare the returned Doc with the approved Markdown: text, bands, tables, Sheet link, title."""
    body = document.get("body", {}).get("content", [])
    runs: list[dict[str, Any]] = []
    _walk(body, runs)
    text = _norm(" ".join(r.get("content", "") for r in runs))
    want = expected_parts(markdown, sheet_url)
    missing = [f for f in want["fragments"] if f not in text]
    bands = [el for el in body if el.get("paragraph", {}).get("paragraphStyle", {}).get("namedStyleType") == "HEADING_2"]
    shaded = [el for el in bands if el["paragraph"]["paragraphStyle"].get("shading", {}).get("backgroundColor")]
    tables = sum(1 for el in body if "table" in el)
    link_ok = True if not sheet_url else any(r.get("textStyle", {}).get("link", {}).get("url") == sheet_url for r in runs)
    checks = {
        "title_ok": document.get("title") == title,
        "fragments_expected": len(want["fragments"]),
        "fragments_missing": len(missing),
        "first_missing": [sanitize(m) for m in missing[:3]],
        "section_bands": len(bands),
        "bands_expected": want["bands"],
        "bands_shaded": len(shaded),
        "tables": tables,
        "tables_expected": want["tables"],
        "sheet_link_ok": link_ok,
        "test_label_present": ("TEST RUN" in text) if title.startswith("[TEST]") else None,
    }
    checks["ok"] = (
        checks["title_ok"] and not missing and len(bands) == want["bands"] == len(shaded)
        and tables == want["tables"] and link_ok and checks["test_label_present"] is not False
    )
    return checks


def _import(markdown: str, title: str, folder: str, sheet_url: str | None) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "findings.html"
        page.write_text(markdown_to_html(markdown, sheet_url), encoding="utf-8")
        proc = subprocess.run(
            [find_gws(), "drive", "files", "create",
             "--params", json.dumps({"supportsAllDrives": True, "fields": "id"}),
             "--json", json.dumps({"name": title, "mimeType": DOC_MIME, "parents": [folder]}),
             "--upload", page.name, "--upload-content-type", "text/html"],
            capture_output=True, text=True, timeout=180, check=False, cwd=tmp)
    if proc.returncode != 0:
        raise GwsError("Doc import failed: " + " | ".join((proc.stderr or proc.stdout).strip().splitlines()[-3:]))
    return json.loads(proc.stdout)["id"]


def create(markdown_path: str, title: str, folder: str, sheet_url: str | None) -> dict[str, Any]:
    markdown = Path(markdown_path).read_text(encoding="utf-8")
    existing = find_in_folder(title, folder, DOC_MIME)
    if len(existing) > 1:
        return {"ok": False, "stage": "duplicates", "title": title, "ids": existing,
                "errors": [f"{len(existing)} Docs with this title are already in the folder; keep one, remove the others in Drive, then retry"]}
    resumed = bool(existing)
    if resumed:
        doc_id = existing[0]
    else:
        doc_id = _import(markdown, title, folder, sheet_url)
        after = find_in_folder(title, folder, DOC_MIME)
        if len(after) > 1:
            return {"ok": False, "stage": "overlap", "title": title, "ids": after,
                    "errors": ["another run created a Doc with the same title at the same time; keep one, remove the others in Drive, then retry"]}
    document = gws("docs", "documents", "get", params={"documentId": doc_id})
    gws("docs", "documents", "batchUpdate", params={"documentId": doc_id}, body={"requests": band_requests(document)})
    checks = verify(gws("docs", "documents", "get", params={"documentId": doc_id}), title, markdown, sheet_url)
    outcome: dict[str, Any] = {"ok": checks["ok"], "title": title, "doc_id": doc_id,
                               "url": f"https://docs.google.com/document/d/{doc_id}/edit", "verify": checks, "resumed": resumed}
    if not checks["ok"]:
        outcome["stage"] = "verify"
        outcome["errors"] = ["the returned Doc does not match the approved Markdown; see verify"]
    return outcome


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("create")
    make.add_argument("markdown")
    make.add_argument("--title", required=True)
    make.add_argument("--folder", required=True)
    make.add_argument("--links-out", required=True, help="JSON file that keeps the file IDs and links")
    make.add_argument("--sheet-url")
    html_only = sub.add_parser("html", help="write the HTML preview to a file (no network)")
    html_only.add_argument("markdown")
    html_only.add_argument("--out", required=True)
    html_only.add_argument("--sheet-url")
    args = parser.parse_args(argv)
    if args.command == "html":
        page = markdown_to_html(Path(args.markdown).read_text(encoding="utf-8"), args.sheet_url)
        Path(args.out).write_text(page, encoding="utf-8")
        print(json.dumps({"wrote": Path(args.out).name, "characters": len(page)}))
        return 0
    try:
        outcome = create(args.markdown, args.title, args.folder, args.sheet_url)
    except GwsError as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}))
        return 2
    view = public_view(outcome) | {"verify": outcome.get("verify"), "links_file": save_links(args.links_out, outcome, "doc")}
    print(json.dumps(view, ensure_ascii=False, indent=2))
    return 0 if outcome["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Create an Instacart Green findings Google Doc from skeleton Markdown with gws.

Run outside the Claude Code sandbox: gws reads the system keychain.

  create FINDINGS.md --title "[TEST] ... findings" --folder FOLDER_ID [--links-out links.json] [--sheet-url URL]

Steps: Markdown (one skeleton variant) -> styled HTML -> Drive import as a Google Doc in the
folder -> Docs API pass for thin Kale section bands and single line spacing -> read back.
`[Coded Sheet]` in the Links line becomes a hyperlink when --sheet-url is given.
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
from build_coded_sheet import GwsError, find_gws, find_in_folder, gws, rgb  # noqa: E402

DOC_MIME = "application/vnd.google-apps.document"

EM = "—"
RUN_IN = re.compile(r"^\*\*([^*]+)\*\*\s*" + EM + r"\s*(.*)$")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
ITALIC = re.compile(r"(?<![*\w])\*([^*]+)\*(?![*\w])")
STATUS_WORDS = ("TEST RUN", "SIMULATED DATA", "DRAFT REAL STUDY")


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
    rows = [[c.strip() for c in line.strip().strip("|").split("|")] for line in lines]
    rows = [r for r in rows if not all(re.fullmatch(r":?-{3,}:?", c) for c in r)]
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
    lines = [ln.rstrip() for ln in re.sub(r"<!--.*?-->", "", markdown, flags=re.S).splitlines()]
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
        elif masthead < 99 and any(word in line for word in STATUS_WORDS) and masthead == 0:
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


def verify(document: dict[str, Any], title: str) -> dict[str, Any]:
    body = document.get("body", {}).get("content", [])
    text = "".join(
        run.get("textRun", {}).get("content", "")
        for el in body for run in el.get("paragraph", {}).get("elements", [])
    )
    bands = [el for el in body if el.get("paragraph", {}).get("paragraphStyle", {}).get("namedStyleType") == "HEADING_2"]
    shaded = [el for el in bands if el["paragraph"]["paragraphStyle"].get("shading", {}).get("backgroundColor")]
    return {
        "title_ok": document.get("title") == title,
        "section_bands": len(bands),
        "bands_shaded": len(shaded),
        "tables": sum(1 for el in body if "table" in el),
        "test_label_present": ("TEST RUN" in text) if title.startswith("[TEST]") else None,
        "characters": len(text),
    }


def create(markdown_path: str, title: str, folder: str, sheet_url: str | None) -> dict[str, Any]:
    source = Path(markdown_path).read_text(encoding="utf-8")
    existing = find_in_folder(title, folder, DOC_MIME)
    if existing:
        raise GwsError(f"a Doc titled {title!r} is already in the folder; open it instead of creating another")
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "findings.html"
        page.write_text(markdown_to_html(source, sheet_url), encoding="utf-8")
        proc = subprocess.run(
            [find_gws(), "drive", "files", "create",
             "--params", json.dumps({"supportsAllDrives": True, "fields": "id,webViewLink"}),
             "--json", json.dumps({"name": title, "mimeType": "application/vnd.google-apps.document", "parents": [folder]}),
             "--upload", page.name, "--upload-content-type", "text/html"],
            capture_output=True, text=True, timeout=180, check=False, cwd=tmp)
        if proc.returncode != 0:
            raise GwsError("Doc import failed: " + " | ".join((proc.stderr or proc.stdout).strip().splitlines()[-3:]))
        created = json.loads(proc.stdout)
    doc_id, url = created["id"], created.get("webViewLink", "")
    document = gws("docs", "documents", "get", params={"documentId": doc_id})
    gws("docs", "documents", "batchUpdate", params={"documentId": doc_id}, body={"requests": band_requests(document)})
    checked = verify(gws("docs", "documents", "get", params={"documentId": doc_id}), title)
    ok = checked["title_ok"] and checked["bands_shaded"] == checked["section_bands"] > 0 and checked["test_label_present"] is not False
    return {"ok": ok, "title": title, "doc_id": doc_id, "url": url, "verify": checked}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    make = sub.add_parser("create")
    make.add_argument("markdown")
    make.add_argument("--title", required=True)
    make.add_argument("--folder", required=True)
    make.add_argument("--sheet-url")
    make.add_argument("--links-out")
    html_only = sub.add_parser("html", help="print the HTML only (no network)")
    html_only.add_argument("markdown")
    html_only.add_argument("--sheet-url")
    args = parser.parse_args(argv)
    if args.command == "html":
        print(markdown_to_html(Path(args.markdown).read_text(encoding="utf-8"), args.sheet_url))
        return 0
    try:
        outcome = create(args.markdown, args.title, args.folder, args.sheet_url)
    except GwsError as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}))
        return 2
    if args.links_out:
        target = Path(args.links_out)
        links = json.loads(target.read_text(encoding="utf-8")) if target.is_file() else []
        links.append({"title": outcome["title"], "url": outcome["url"], "doc_id": outcome["doc_id"], "kind": "doc"})
        target.write_text(json.dumps(links, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in outcome.items() if k not in ("url", "doc_id")} | {"link_saved_to": args.links_out},
                     ensure_ascii=False, indent=2))
    return 0 if outcome["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

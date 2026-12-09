#!/usr/bin/env python3
"""Check that quoted evidence is word for word in the source files.

  check_quotes.py --sheet SHEET.json [--doc FINDINGS.md] SOURCE [SOURCE ...]

Checks every Evidence-tab row whose Representation is verbatim or normalized_verbatim,
and every quotation of 4+ words in the findings Doc. Whitespace, curly quotes and CSV
doubled quotes are normalized; an ellipsis splits a quote into parts that must each
appear in one source file. Offline; prints {ok, checked, missing}.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any, Iterable, Sequence

QUOTE_IN_TEXT = re.compile(r"[\"“]([^\"“”]{3,}?)[\"”]")
ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…)\s*")


def normalize(text: str) -> str:
    text = text.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    text = text.replace('""', '"')
    return re.sub(r"\s+", " ", text).strip()


def strip_outer_quotes(text: str) -> str:
    text = normalize(text)
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        return text[1:-1].strip()
    return text


def load_sources(paths: Iterable[str]) -> dict[str, str]:
    sources: dict[str, str] = {}
    for raw in paths:
        path = Path(raw)
        files = sorted(p for p in path.rglob("*") if p.is_file()) if path.is_dir() else [path]
        for f in files:
            if f.suffix.lower() in {".txt", ".csv", ".md", ".tsv"} and f.name not in {"TRAPS.md", "ANSWER-KEY.md", "README.md"}:
                sources[str(f)] = normalize(f.read_text(encoding="utf-8", errors="replace"))
    return sources


def found(quote: str, sources: dict[str, str]) -> bool:
    parts = [p.strip(" ,.;") for p in ELLIPSIS.split(quote) if p.strip(" ,.;")]
    if not parts:
        return True
    return any(all(part in text for part in parts) for text in sources.values())


def evidence_quotes(sheet: dict[str, Any]) -> list[tuple[str, str]]:
    out = []
    for tab in sheet.get("tabs", []):
        if tab.get("role") != "evidence":
            continue
        header = tab["header"]
        i_id, i_text, i_rep = header.index("Evidence ID"), header.index("Evidence text"), header.index("Representation")
        for row in tab["rows"]:
            if row[i_rep] in {"verbatim", "normalized_verbatim"}:
                out.append((f"Evidence {row[i_id]}", strip_outer_quotes(row[i_text])))
    return out


def doc_quotes(markdown: str) -> list[tuple[str, str]]:
    out = []
    for n, line in enumerate(markdown.splitlines(), 1):
        if line.lstrip().startswith("|") and "Quote" not in line:
            continue
        for match in QUOTE_IN_TEXT.finditer(line):
            text = normalize(match.group(1))
            if len(text.split()) >= 4 and not text.startswith("["):
                out.append((f"Doc line {n}", text))
    return out


def run(sheet_path: str | None, doc_path: str | None, source_paths: Sequence[str]) -> dict[str, Any]:
    sources = load_sources(source_paths)
    quotes: list[tuple[str, str]] = []
    if sheet_path:
        quotes += evidence_quotes(json.loads(Path(sheet_path).read_text(encoding="utf-8")))
    if doc_path:
        quotes += doc_quotes(Path(doc_path).read_text(encoding="utf-8"))
    missing = [{"where": where, "text": text} for where, text in quotes if not found(text, sources)]
    return {"ok": not missing and bool(sources), "sources": len(sources), "checked": len(quotes), "missing": missing}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sheet")
    parser.add_argument("--doc")
    parser.add_argument("sources", nargs="+")
    args = parser.parse_args(argv)
    result = run(args.sheet, args.doc, args.sources)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

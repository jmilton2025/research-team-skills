#!/usr/bin/env python3
"""Check that quoted evidence is word for word in its own source file.

  check_quotes.py --sheet SHEET.json [--doc FINDINGS.md] SOURCE_FILE [SOURCE_FILE ...]

Sources are the approved source files, listed one by one (folders are refused).

Evidence rows (Representation verbatim or normalized_verbatim) must appear in the source file
named in their Source column. Every quotation in the findings Doc, in prose or tables and of any
length, is checked: a quotation followed by its Evidence ID must appear, whole words in order, in that
Evidence row's text and in that row's source file, and the participant it is credited to must be
the row's case; a quotation that does not open and close on one line fails; an unattributed quotation of 4+ words fails; a shorter one
(a label such as "Swap") must appear in at least one source file.

Generated files are never sources: the Doc and Sheet passed in, any .json or .html file, and
files named findings*, *-log.md, TRAPS.md, ANSWER-KEY.md, README.md or OPEN-*.md.
Whitespace, curly quotes and CSV doubled quotes are normalized; an ellipsis splits a quote into
parts that must each appear in the same file. Offline; prints {ok, sources, checked, missing}.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
from typing import Any, Iterable, Sequence

QUOTE_IN_TEXT = re.compile(r"[\"“]([^\"“”]+?)[\"”]")
EVIDENCE_ID = re.compile(r"\b(E\d{2,})\b")
ELLIPSIS = re.compile(r"\s*(?:\.\.\.|…)\s*")
SOURCE_SUFFIXES = {".txt", ".csv", ".tsv", ".md", ".vtt", ".srt"}
NEVER_SOURCES = {"TRAPS.md", "ANSWER-KEY.md", "README.md"}


def normalize(text: str) -> str:
    text = text.replace("‘", "'").replace("’", "'").replace("“", '"').replace("”", '"')
    text = text.replace('""', '"').replace(" ", " ")
    return re.sub(r"\s+", " ", text).strip()


def strip_outer_quotes(text: str) -> str:
    text = normalize(text)
    if len(text) >= 2 and text[0] == '"' and text[-1] == '"':
        return text[1:-1].strip()
    return text


def found_in(quote: str, text: str) -> bool:
    """Whole-word match of every ellipsis-separated part, in order ('safe' never matches 'unsafe')."""
    parts = [p.strip(" ,.;") for p in ELLIPSIS.split(normalize(quote)) if p.strip(" ,.;")]
    position = 0
    for part in parts:
        match = re.compile(r"(?<!\w)" + re.escape(part) + r"(?!\w)").search(text, position)
        if not match:
            return False
        position = match.end()
    return True


def _is_generated(path: Path, excluded: set[Path]) -> bool:
    name = path.name
    return (
        path.resolve() in excluded
        or path.suffix.lower() not in SOURCE_SUFFIXES
        or name in NEVER_SOURCES
        or name.lower().startswith("findings")
        or name.endswith("-log.md")
        or name.startswith("OPEN-")
    )


def load_sources(paths: Iterable[str], excluded: Iterable[str] = ()) -> dict[str, str]:
    """{file path: normalized text} for the approved source files, listed one by one."""
    skip = {Path(p).resolve() for p in excluded if p}
    sources: dict[str, str] = {}
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            raise ValueError(f"pass the approved source files one by one, not a folder: {path.name}")
        if not _is_generated(path, skip):
            sources[str(path)] = normalize(path.read_text(encoding="utf-8", errors="replace"))
    return sources


def resolve_source(name: str, sources: dict[str, str]) -> str | None:
    """The source file an Evidence row names, matched by file name (or by stem when unambiguous)."""
    name = Path(normalize(name)).name
    exact = [p for p in sources if Path(p).name == name]
    if len(exact) == 1:
        return exact[0]
    stem = Path(name).stem
    by_stem = [p for p in sources if Path(p).stem == stem]
    return by_stem[0] if len(by_stem) == 1 else None


def evidence_rows(sheet: dict[str, Any]) -> dict[str, dict[str, str]]:
    rows: dict[str, dict[str, str]] = {}
    for tab in sheet.get("tabs", []):
        if tab.get("role") != "evidence":
            continue
        h = tab["header"]
        for r in tab["rows"]:
            rows[r[h.index("Evidence ID")]] = {
                "case": r[h.index("Case key")],
                "text": r[h.index("Evidence text")],
                "source": r[h.index("Source")],
                "representation": r[h.index("Representation")],
            }
    return rows


SPEAKER = re.compile(r"Participant\s+([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)")


def unbalanced_lines(markdown: str) -> list[int]:
    """Line numbers whose quotation marks do not open and close on the same line."""
    bad = []
    for n, line in enumerate(markdown.splitlines(), 1):
        if line.count('"') % 2 or line.count("\u201c") != line.count("\u201d"):
            bad.append(n)
    return bad


def doc_quotes(markdown: str) -> list[tuple[str, str, str | None, str | None]]:
    """(where, quotation, Evidence ID or None, named participant or None) for every quotation, tables included."""
    out: list[tuple[str, str, str | None, str | None]] = []
    for n, line in enumerate(markdown.splitlines(), 1):
        if line.lstrip().startswith("<!--"):
            continue
        matches = list(QUOTE_IN_TEXT.finditer(line))
        for i, match in enumerate(matches):
            text = normalize(match.group(1))
            if not text or (text.startswith("[") and text.endswith("]")):
                continue
            stop = matches[i + 1].start() if i + 1 < len(matches) else len(line)
            cell_end = line.find("|", match.end())
            if cell_end != -1:
                stop = min(stop, cell_end)
            eid = EVIDENCE_ID.search(line, match.end(), stop)
            speaker = SPEAKER.search(line, match.end(), stop)
            out.append((f"Doc line {n}", text, eid.group(1) if eid else None, speaker.group(1) if speaker else None))
    return out


def run(sheet_path: str | None, doc_path: str | None, source_paths: Sequence[str]) -> dict[str, Any]:
    sources = load_sources(source_paths, excluded=[sheet_path, doc_path])
    evidence = evidence_rows(json.loads(Path(sheet_path).read_text(encoding="utf-8"))) if sheet_path else {}
    missing: list[dict[str, str]] = []
    checked = 0

    for eid, row in evidence.items():
        if row["representation"] not in {"verbatim", "normalized_verbatim"}:
            continue
        checked += 1
        source = resolve_source(row["source"], sources)
        quote = strip_outer_quotes(row["text"])
        if source is None:
            missing.append({"where": f"Evidence {eid}", "text": quote, "reason": f"source file '{row['source']}' not found"})
        elif not found_in(quote, sources[source]):
            missing.append({"where": f"Evidence {eid}", "text": quote, "reason": f"not word for word in {Path(source).name}"})

    if doc_path:
        markdown = Path(doc_path).read_text(encoding="utf-8")
        for n in unbalanced_lines(markdown):
            missing.append({"where": f"Doc line {n}", "text": "", "reason": "unbalanced quotation mark: open and close each quotation on one line"})
        for where, quote, eid, speaker in doc_quotes(markdown):
            checked += 1
            if eid:
                row = evidence.get(eid)
                source = resolve_source(row["source"], sources) if row else None
                if row is None:
                    missing.append({"where": where, "text": quote, "reason": f"{eid} is not on the Evidence tab"})
                elif speaker and speaker != row["case"]:
                    missing.append({"where": where, "text": quote, "reason": f"{eid} is {row['case']}'s quote, not {speaker}'s"})
                elif not found_in(quote, normalize(strip_outer_quotes(row["text"]))):
                    missing.append({"where": where, "text": quote, "reason": f"not in Evidence {eid}'s text"})
                elif source is None or not found_in(quote, sources[source]):
                    missing.append({"where": where, "text": quote, "reason": f"not word for word in {eid}'s source file"})
            elif len(quote.split()) >= 4:
                missing.append({"where": where, "text": quote, "reason": "a quotation of 4+ words needs its Evidence ID"})
            elif not any(found_in(quote, text) for text in sources.values()):
                missing.append({"where": where, "text": quote, "reason": "not in any source file"})
    return {"ok": not missing and bool(sources), "sources": len(sources), "checked": checked, "missing": missing}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sheet")
    parser.add_argument("--doc")
    parser.add_argument("sources", nargs="+")
    args = parser.parse_args(argv)
    try:
        result = run(args.sheet, args.doc, args.sources)
    except ValueError as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())

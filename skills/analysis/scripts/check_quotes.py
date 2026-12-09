#!/usr/bin/env python3
"""Check that quoted evidence is word for word in its own source file.

  check_quotes.py --sheet SHEET.json [--doc FINDINGS.md] SOURCE_FILE [SOURCE_FILE ...]

Sources are the approved source files, listed one by one (folders are refused).

Evidence rows (Representation verbatim or normalized_verbatim) must appear in the source file
named in their Source column, inside one speaker turn (transcripts) or one cell (CSV/TSV records)
that belongs to the row's case: a turn labelled with the case key (or its participant part, P01 for
S-P01), or a generic Participant/Respondent label in a file named for the case; a CSV/TSV cell
outside a moderator/note column, in the record the Sheet's group tab names for the case (its
"Source data row": the 1-based record after the header; banner lines above the header are skipped)
or, failing that, in a record that holds the case key. A moderator, note or observation turn, or
another participant's turn, fails. A quote the checker cannot tie to a speaker (no speaker labels, a
name it cannot map to a case key, or text running across turns) is reported as unverified, and the
check does not pass until it is resolved or reworded without quotation marks.

Every quotation in the findings Doc, in prose or tables and of any length, is checked. Its Evidence
ID may follow it, precede it in the same clause, or sit alone in the next table cell. A quotation
with an Evidence ID must cite a verbatim row, appear whole words in order in that row's text, pass
the same speaker check, and be credited (when the clause names a Participant, before or after the
quote) to the row's case. A quoted selection on a counts-only Sheet, written
`Participant G1-P02, Q4: selected "No"`, must appear in that case's Q4 cell on the Sheet. A
quotation that does not open and close on one line fails; any other unattributed quotation of 4+
words fails; a shorter one (a label such as "Swap") must appear in at least one source file.

Generated files are never sources: the Doc and Sheet passed in, any .json or .html file, and
files named findings*, *-log.md, TRAPS.md, ANSWER-KEY.md, README.md or OPEN-*.md.
Whitespace, curly quotes and CSV doubled quotes are normalized; an ellipsis splits a quote into
parts that must each appear, in order, in the same turn. Offline; prints
{ok, sources, checked, missing, unverified}.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from functools import lru_cache
import io
import json
from pathlib import Path
import re
import sys
from typing import Any, Iterable, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

import sheet_contract as sc  # noqa: E402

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
VERBATIM = {"verbatim", "normalized_verbatim"}

# A transcript line: optional timestamp, then a speaker label of 1-3 capitalized words (or a VTT voice tag).
TIMESTAMP = r"(?:[\[(]?\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?[\])]?\s*(?:-->\s*\S+\s*)?[-\u2013]?\s*)?"
LABELLED_LINE = re.compile(
    r"^\s*" + TIMESTAMP
    + r"(?:<v\s+(?P<voice>[^>]+)>|(?P<label>(?=[^:]*[A-Za-z])[A-Z0-9][\w.'-]*(?:\s+[A-Z0-9][\w.'-]*){0,2}"
    + r"(?:\s*\([^)]*\))?)\s*:)\s*(?P<text>.*)$"
)
CUE_LINE = re.compile(r"^\s*(?:WEBVTT.*|\d+|" + TIMESTAMP + r")\s*$")
NOT_SPEECH_LABEL = re.compile(
    r"\b(moderator|mod|interviewer|facilitator|researcher|host|observer|observation|note|notes|annotation"
    r"|comment|system|task|prompt|question|platform)\b", re.I)
NOT_SPEECH_COLUMN = re.compile(r"\b(moderator|interviewer|facilitator|researcher|observer|note|notes|annotation)\b", re.I)
GENERIC_PARTICIPANT = re.compile(r"^(participant|respondent|interviewee|user|tester|customer|shopper)$", re.I)
ID_TOKEN = re.compile(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")
PARTICIPANT_LIKE = re.compile(r"^(?:[A-Z0-9]+-)*P\d{2,}$")


@dataclass(frozen=True)
class Turn:
    speaker: str | None  # transcript speaker label, or the CSV column header
    text: str
    record: tuple[str, ...] = ()  # CSV/TSV: every cell of the row
    is_cell: bool = False
    record_no: int = 0  # CSV/TSV: 1-based record number after the header


def _case_ids(case: str) -> set[str]:
    """S-P01 -> {S-P01, P01}: the key and its trailing parts that carry a letter."""
    parts = case.strip().upper().split("-")
    return {"-".join(parts[i:]) for i in range(len(parts)) if re.search(r"[A-Z]", "-".join(parts[i:]))}


@lru_cache(maxsize=None)
def turns(path: str) -> tuple[Turn, ...]:
    """Speaker turns of a transcript, or one turn per cell of a CSV/TSV export."""
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    suffix = Path(path).suffix.lower()
    if suffix in {".csv", ".tsv"}:
        rows = [r for r in csv.reader(io.StringIO(raw), delimiter="\t" if suffix == ".tsv" else ",") if any(c.strip() for c in r)]
        start = next((i for i, r in enumerate(rows) if sum(1 for c in r if c.strip()) >= 2), None)
        if start is None:
            return ()
        header = rows[start]
        out = []
        for number, row in enumerate(rows[start + 1:], 1):
            record = tuple(normalize(c) for c in row)
            for i, cell in enumerate(row):
                out.append(Turn(header[i] if i < len(header) else "", normalize(cell), record, True, number))
        return tuple(out)
    out: list[Turn] = []
    speaker: str | None = None
    buffer: list[str] = []
    for line in raw.splitlines():
        if CUE_LINE.match(line):
            continue
        match = LABELLED_LINE.match(line)
        if match:
            if buffer:
                out.append(Turn(speaker, normalize(" ".join(buffer))))
            speaker = (match.group("voice") or match.group("label")).strip()
            buffer = [match.group("text")]
        else:
            buffer.append(line)
    if buffer:
        out.append(Turn(speaker, normalize(" ".join(buffer))))
    return tuple(out)


def _whose(turn: Turn, case: str, path: str, record_ref: str = "") -> tuple[str, str]:
    """('ok' | 'other' | 'unresolved', who) for one turn against the case it is credited to.
    RECORD_REF is the case's Source data row on the Sheet."""
    ids = _case_ids(case)
    if turn.is_cell:
        if NOT_SPEECH_COLUMN.search(turn.speaker or ""):
            return "other", f"the '{turn.speaker}' column"
        if record_ref.strip().isdigit():
            if turn.record_no == int(record_ref):
                return "ok", case
            return "other", f"source record {turn.record_no} (the Sheet puts {case} on record {record_ref.strip()})"
        cells = {c.upper() for c in turn.record}
        if cells & ids:
            return "ok", case
        others = sorted(c for c in turn.record if PARTICIPANT_LIKE.match(c.upper()))
        return ("other", f"the record of {others[0]}") if others else ("unresolved", "a record with no case key")
    if turn.speaker is None:
        return "unresolved", "a source line with no speaker label"
    label = re.sub(r"\([^)]*\)", "", turn.speaker).strip()
    if NOT_SPEECH_LABEL.search(label):
        return "other", label
    tokens = {tok.upper() for tok in ID_TOKEN.findall(label)}
    if tokens & ids:
        return "ok", turn.speaker
    if GENERIC_PARTICIPANT.match(label):
        stem = {tok.upper() for tok in re.findall(r"[A-Za-z0-9]+", Path(path).stem)} | {Path(path).stem.upper()}
        if stem & ids:
            return "ok", label
        return "unresolved", f"a generic '{label}' label in a file not named for {case}"
    if any(PARTICIPANT_LIKE.match(tok) for tok in tokens):
        return "other", label
    return "unresolved", f"speaker '{label}', which cannot be tied to a case key"


def attribute(quote: str, case: str, path: str, record_ref: str = "") -> tuple[str, str]:
    """Resolve the turn that holds the quote: ('ok' | 'other' | 'unresolved' | 'absent', reason)."""
    hits = [turn for turn in turns(path) if found_in(quote, turn.text)]
    if not hits:
        joined = " ".join(turn.text for turn in turns(path))
        if found_in(quote, joined):
            return "unresolved", f"in {Path(path).name}, but it runs across more than one speaker turn or record"
        return "absent", f"not word for word in {Path(path).name}"
    verdicts = [_whose(turn, case, path, record_ref) for turn in hits]
    if any(v == "ok" for v, _ in verdicts):
        return "ok", ""
    unresolved = [who for v, who in verdicts if v == "unresolved"]
    if unresolved:
        return "unresolved", f"cannot tie it to {case}: it is in {unresolved[0]} ({Path(path).name})"
    return "other", f"said by {verdicts[0][1]}, not {case} ({Path(path).name})"


def unbalanced_lines(markdown: str) -> list[int]:
    """Line numbers whose quotation marks do not open and close on the same line."""
    bad = []
    for n, line in enumerate(markdown.splitlines(), 1):
        if line.count('"') % 2 or line.count("\u201c") != line.count("\u201d"):
            bad.append(n)
    return bad


SELECTION_LEAD = re.compile(r"Participant\s+([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)\s*,\s*([A-Z]\d+[a-z]?)\s*:\s*(?:[A-Za-z]+\s+){0,2}$")
LONE_ID_CELL = re.compile(r"\s*\(?(E\d{2,})\)?\s*")


def doc_quotes(markdown: str) -> list[tuple[str, str, str | None, tuple[str, ...], tuple[str, str] | None]]:
    """(where, quotation, Evidence ID, participants named in its clause, (case, block) of a quoted selection)
    for every quotation, tables included. A clause runs from the previous quotation (or table-cell
    edge) to the next one; its Evidence ID may follow the quote, precede it, or fill the next cell."""
    out: list[tuple[str, str, str | None, tuple[str, ...], tuple[str, str] | None]] = []
    for n, line in enumerate(markdown.splitlines(), 1):
        if line.lstrip().startswith("<!--"):
            continue
        matches = list(QUOTE_IN_TEXT.finditer(line))
        for i, match in enumerate(matches):
            text = normalize(match.group(1))
            if not text or (text.startswith("[") and text.endswith("]")):
                continue
            cell_start = line.rfind("|", 0, match.start()) + 1
            cell_end = line.find("|", match.end())
            cell_end = len(line) if cell_end == -1 else cell_end
            before = line[max(cell_start, matches[i - 1].end() if i else 0):match.start()]
            after = line[match.end():min(cell_end, matches[i + 1].start() if i + 1 < len(matches) else len(line))]
            ids_before = list(EVIDENCE_ID.finditer(before))
            id_after = EVIDENCE_ID.search(after)
            eid, zone_start = None, ids_before[-1].end() if ids_before else 0
            if id_after:
                eid, after = id_after.group(1), after[:id_after.end()]
            elif ids_before:
                eid = ids_before[-1].group(1)
                zone_start = ids_before[-2].end() if len(ids_before) > 1 else 0
            elif not after.strip() and cell_end < len(line):
                next_end = line.find("|", cell_end + 1)
                lone = LONE_ID_CELL.fullmatch(line[cell_end + 1:next_end if next_end != -1 else len(line)])
                eid = lone.group(1) if lone else None
            speakers = tuple(SPEAKER.findall(before[zone_start:]) + SPEAKER.findall(after))
            lead = SELECTION_LEAD.search(before)
            selection = (lead.group(1), lead.group(2)) if lead and not eid else None
            out.append((f"Doc line {n}", text, eid, speakers, selection))
    return out


def run(sheet_path: str | None, doc_path: str | None, source_paths: Sequence[str]) -> dict[str, Any]:
    sources = load_sources(source_paths, excluded=[sheet_path, doc_path])
    sheet = json.loads(Path(sheet_path).read_text(encoding="utf-8")) if sheet_path else None
    evidence = evidence_rows(sheet) if sheet else {}
    blocks = sc.sheet_facts(sheet)["blocks"] if sheet else None
    records = {str(r[0]).strip(): str(r[1]) for tab in (sheet or {}).get("tabs", []) if tab.get("role") == "group"
               for r in tab.get("rows", []) if len(r) > 1}
    missing: list[dict[str, str]] = []
    unverified: list[dict[str, str]] = []
    checked = 0

    def judge(where: str, quote: str, case: str, source: str) -> None:
        verdict, reason = attribute(quote, case, source, records.get(case, ""))
        if verdict in {"other", "absent"}:
            missing.append({"where": where, "text": quote, "reason": reason})
        elif verdict == "unresolved":
            unverified.append({"where": where, "text": quote, "reason": reason})

    for eid, row in evidence.items():
        if row["representation"] not in {"verbatim", "normalized_verbatim"}:
            continue
        checked += 1
        source = resolve_source(row["source"], sources)
        quote = strip_outer_quotes(row["text"])
        if source is None:
            missing.append({"where": f"Evidence {eid}", "text": quote, "reason": f"source file '{row['source']}' not found"})
        else:
            judge(f"Evidence {eid}", quote, row["case"], source)

    if doc_path:
        markdown = Path(doc_path).read_text(encoding="utf-8")
        for n in unbalanced_lines(markdown):
            missing.append({"where": f"Doc line {n}", "text": "", "reason": "unbalanced quotation mark: open and close each quotation on one line"})
        for where, quote, eid, speakers, selection in doc_quotes(markdown):
            checked += 1
            if eid:
                row = evidence.get(eid)
                source = resolve_source(row["source"], sources) if row else None
                if row is None:
                    missing.append({"where": where, "text": quote, "reason": f"{eid} is not on the Evidence tab"})
                elif row["representation"] not in VERBATIM:
                    missing.append({"where": where, "text": quote, "reason": f"{eid} is {row['representation']}, not participant "
                                    "speech: describe it without quotation marks or cite a verbatim row"})
                elif any(s.upper() not in _case_ids(row["case"]) for s in speakers):
                    other = next(s for s in speakers if s.upper() not in _case_ids(row["case"]))
                    missing.append({"where": where, "text": quote, "reason": f"{eid} is {row['case']}'s quote, not {other}'s"})
                elif not found_in(quote, normalize(strip_outer_quotes(row["text"]))):
                    missing.append({"where": where, "text": quote, "reason": f"not in Evidence {eid}'s text"})
                elif source is None:
                    missing.append({"where": where, "text": quote, "reason": f"{eid}'s source file is not among the sources"})
                else:
                    judge(where, quote, row["case"], source)
            elif selection:
                case, block = selection
                if blocks is None:
                    missing.append({"where": where, "text": quote, "reason": "a quoted selection needs --sheet to be checked"})
                elif block not in blocks.get(case, {}):
                    missing.append({"where": where, "text": quote, "reason": f"{block} is not a block of {case} on the Sheet"})
                elif not found_in(quote, normalize(sc.answer_core(blocks[case][block]))):
                    missing.append({"where": where, "text": quote, "reason": f"not in {case}'s {block} cell on the Sheet"})
            elif len(quote.split()) >= 4:
                missing.append({"where": where, "text": quote, "reason": "a quotation of 4+ words needs its Evidence ID"})
            elif not any(found_in(quote, text) for text in sources.values()):
                missing.append({"where": where, "text": quote, "reason": "not in any source file"})
    return {"ok": not missing and not unverified and bool(sources), "sources": len(sources), "checked": checked,
            "missing": missing, "unverified": unverified}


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

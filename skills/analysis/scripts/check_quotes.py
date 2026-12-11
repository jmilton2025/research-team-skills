#!/usr/bin/env python3
"""Check that quoted evidence is word for word in its own source file.

  check_quotes.py --sheet SHEET.json [--doc FINDINGS.md] SOURCE_FILE [SOURCE_FILE ...]

Sources are the approved source files, listed one by one (folders are refused).

Evidence rows (Representation verbatim or normalized_verbatim) must appear in the source file
named in their Source column, inside one speaker turn (transcripts) or one cell (CSV/TSV records)
that belongs to the row's case: a turn labelled with the case key (or its participant part, P01 for
S-P01), or a generic Participant/Respondent label in a file named for the case; a CSV/TSV cell
outside an ID, moderator, observation or platform column, in the record the group tab names (its
"Source data row": the 1-based record after the header; banner lines above the header are skipped)
or, without a row number, in a record explicitly identified as the case. Contradictory case IDs
are never overridden by the row number; unrelated platform IDs do not identify a coded case. A moderator, note or observation turn, or
another participant's turn, fails. A quote the checker cannot tie to a speaker (no speaker labels, a
name it cannot map to a case key, or text running across turns) is reported as unverified, and the
check does not pass until it is resolved or reworded without quotation marks.

Every quotation in the findings Doc, in prose or tables and of any length, is checked. Its Evidence
ID and speaker credits can precede or follow it in the clause or in adjacent table cells. A quotation
with an Evidence ID must cite a verbatim row, appear whole words in order in that row's text, pass
the same speaker check, and be credited (when the clause names a Participant, before or after the
quote) to the row's case. A quoted selection on a counts-only Sheet, written
`Participant G1-P02, Q4: selected "No"`, must match the entire usable selection in that cell of an
unmoderated Sheet with no Evidence tab. Otherwise a credited quote of any length needs its ID. A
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
from typing import Any, Iterable, NamedTuple, Sequence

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
    if not parts:
        return False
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
    if exact or Path(name).suffix:
        return None
    by_stem = [p for p in sources if Path(p).stem == name]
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
                "locator": r[h.index("Locator")] if "Locator" in h else "",
                "representation": r[h.index("Representation")],
            }
    return rows


CASE_TOKEN = r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*"
P_ID = r"(?:[A-Za-z0-9]+-)*P\d{2,}"
# In prose a case credit is an identifier, not the verb in 'the participant clicked'.
CREDIT_NAME = r"(?:[A-Z][A-Za-z]*|(?=[\w-]*[\d-])" + CASE_TOKEN + r")"
SPEAKER = re.compile(rf"\b(?:(?i:participant)\s+({CREDIT_NAME})|((?i:{P_ID})))(?![\w-])")
VERBATIM = {"verbatim", "normalized_verbatim"}
NON_SPEAKER = (r"moderator|mod|interviewer|facilitator|researcher|host|observer|observation|observed|note|notes"
               r"|annotation|comment|system|task|prompt|question|platform")
GENERIC_ROLE = r"participant|respondent|interviewee|user|tester|customer|shopper"
GENERIC_PARTICIPANT = re.compile(GENERIC_ROLE, re.I)
NOT_SPEECH_LABEL = re.compile(r"\b(?:" + NON_SPEAKER + r")\b", re.I)
NOT_SPEECH_COLUMN = re.compile(r"\b(?:moderator|mod|interviewer|facilitator|researcher|observer|observed|observations?"
                               r"|notes?|annotations?|platform|system)\b", re.I)
OWNER_COLUMN = re.compile(r"(?:id|case key|(?:case|session|participant|respondent|tester|user|shopper|customer|interviewee)"
                          r"(?: ?(?:id|identifier|code|key|number))?)", re.I)
ID_TOKEN = re.compile(CASE_TOKEN)
PARTICIPANT_LIKE = re.compile(P_ID, re.I)

# Keep ordinary continuation text ('So I said: ...') while recognizing role labels in any case.
TIMESTAMP = r"(?:[\[(]?\d{1,2}:\d{2}(?::\d{2})?(?:[.,]\d+)?[\])]?\s*(?:-->\s*\S+\s*)?[-\u2013]?\s*)?"
ROLE_LABEL = r"(?i:(?:" + NON_SPEAKER + "|" + GENERIC_ROLE + r")\b[\w .'’()-]*?)"
LABELLED_LINE = re.compile(
    r"^\s*" + TIMESTAMP + r"(?:<v\s+(?P<voice>[^>]+)>|\[(?P<tag>" + ROLE_LABEL + r")\]\s*:?"
    + r"|(?P<label>(?:" + ROLE_LABEL + r"|(?i:" + P_ID + r")|(?=[^:]*[A-Za-z])[A-Z0-9][\w.'-]*"
    + r"(?:\s+[A-Z0-9][\w.'-]*){0,2})(?:\s*\([^)]*\))?)\s*:)\s*(?P<text>.*)$"
)
INLINE_NOTE = re.compile(r"\[(?P<label>(?:" + NON_SPEAKER + r")\b[^\]:]*):\s*(?P<text>[^\]]*)\]", re.I)
CUE_LINE = re.compile(r"^\s*(?:WEBVTT.*|\d+|" + TIMESTAMP + r")\s*$")


@dataclass(frozen=True)
class Turn:
    speaker: str | None  # transcript speaker label, or the CSV column header
    text: str
    owners: tuple[tuple[str, str], ...] = ()  # CSV/TSV: identity fields only (header, value)
    record_no: int = 0  # CSV/TSV: 1-based record number after the header


def _case_ids(case: str) -> set[str]:
    """S-P01 -> {S-P01, P01}: the key and its trailing parts that carry a letter."""
    parts = case.strip().upper().split("-")
    return {"-".join(parts[i:]) for i in range(len(parts)) if re.search(r"[A-Z]", "-".join(parts[i:]))}


def turns(path: str) -> tuple[Turn, ...]:
    """Speaker turns of a transcript, or one turn per cell of a CSV/TSV export."""
    raw = Path(path).read_text(encoding="utf-8-sig", errors="replace")
    suffix = Path(path).suffix.lower()
    if suffix in {".csv", ".tsv"}:
        rows = [r for r in csv.reader(io.StringIO(raw), delimiter="\t" if suffix == ".tsv" else ",") if any(c.strip() for c in r)]
        start = next((i for i, r in enumerate(rows) if sum(1 for c in r if c.strip()) >= 2), None)
        if start is None:
            return ()
        header = rows[start]
        fields = [normalize(c.replace("_", " ").replace("-", " ")).casefold() for c in header]
        owner_cols = [i for i, field in enumerate(fields) if OWNER_COLUMN.fullmatch(field)]
        out = []
        for number, row in enumerate(rows[start + 1:], 1):
            # Stripping/filtering preserves original record IDs; physical line numbers may shift.
            scoped = header[:2] == ["Case key", "Source row"]
            if scoped and len(row) > 1 and row[1].isdigit():
                number = int(row[1])
            owners = tuple((fields[i], normalize(row[i]).upper()) for i in owner_cols if i < len(row) and row[i].strip())
            for i, cell in enumerate(row[:len(header)]):
                if i not in owner_cols and not (scoped and i == 1):  # An ID is metadata, never the participant's words.
                    out.append(Turn(header[i], normalize(cell), owners, number))
        return tuple(out)
    out: list[Turn] = []
    speaker: str | None = None
    buffer: list[str] = []

    def flush() -> None:
        text = normalize(" ".join(buffer))
        if text:
            out.append(Turn(speaker, text))
        buffer.clear()

    for line in raw.splitlines():
        if CUE_LINE.match(line):
            continue
        match = LABELLED_LINE.match(line)
        if match:
            flush()
            speaker = (match.group("voice") or match.group("tag") or match.group("label")).strip()
            line = match.group("text")
        start = 0
        for note in INLINE_NOTE.finditer(line):
            buffer.append(line[start:note.start()])
            flush()
            out.append(Turn(note.group("label"), normalize(note.group("text"))))
            start = note.end()
        buffer.append(line[start:])
    flush()
    return tuple(out)


def _filename_ids(path: str) -> set[str]:
    # Ignore descriptive words, not group qualifiers: session-G2-P02 identifies G2-P02, not just P02.
    stem = re.sub(r"(?<![A-Z0-9])(?:SESSION|INTERVIEW|TRANSCRIPT|RECORDING|EXPORT|DIARY|NOTES|PARTICIPANT|RESPONDENT|TESTER)"
                  r"(?![A-Z0-9])", " ", Path(path).stem.upper())
    named = re.findall(rf"(?<![A-Z0-9]){P_ID}(?![A-Z0-9])", stem)
    return set(named or ID_TOKEN.findall(stem))


def _whose(turn: Turn, case: str, path: str, record_ref: str = "") -> tuple[str, str]:
    """('ok' | 'other' | 'unresolved', who) for one turn against the case it is credited to.
    RECORD_REF is the case's Source data row on the Sheet."""
    ids = _case_ids(case)
    if turn.record_no:
        if NOT_SPEECH_COLUMN.search((turn.speaker or "").replace("_", " ")):
            return "other", f"the '{turn.speaker}' column"
        owners = set()
        for field, value in turn.owners:
            owner = re.sub(rf"^(?:{GENERIC_ROLE})\s+(?={P_ID}$)", "", value, flags=re.I)
            owners.add(owner)
            if (field == "case key" or PARTICIPANT_LIKE.fullmatch(owner)) and owner not in ids:
                return "other", f"the record of {owner}"
        if record_ref.strip().isdigit():
            if turn.record_no == int(record_ref):
                return "ok", case
            return "other", f"source record {turn.record_no} (the Sheet puts {case} on record {record_ref.strip()})"
        if owners & ids:
            return "ok", case
        return "unresolved", "a record with no case key"
    if turn.speaker is None:
        return "unresolved", "a source line with no speaker label"
    label = re.sub(r"\([^)]*\)", "", turn.speaker).strip()
    if NOT_SPEECH_LABEL.search(turn.speaker):
        return "other", turn.speaker
    tokens = {tok.upper() for tok in ID_TOKEN.findall(label)}
    if tokens & ids:
        if case.upper() not in tokens:  # A suffix label cannot disambiguate a conflicting full file ID.
            for owner in _filename_ids(path) - ids:
                if PARTICIPANT_LIKE.fullmatch(owner) and _case_ids(owner) & tokens:
                    return "other", f"{label} in the file for {owner}"
        return "ok", turn.speaker
    if GENERIC_PARTICIPANT.fullmatch(label):
        named = _filename_ids(path)
        if any(PARTICIPANT_LIKE.fullmatch(owner) for owner in named - ids):
            return "other", f"a generic '{label}' in {Path(path).name}"
        if named & ids:
            return "ok", label
        return "unresolved", f"a generic '{label}' label in a file not named for {case}"
    if any(PARTICIPANT_LIKE.fullmatch(tok) for tok in tokens):
        return "other", label
    return "unresolved", f"speaker '{label}', which cannot be tied to a case key"


def attribute(quote: str, case: str, path: str, record_ref: str = "", *, source_turns: Sequence[Turn] | None = None) -> tuple[str, str]:
    """Resolve the turn that holds the quote: ('ok' | 'other' | 'unresolved' | 'absent', reason)."""
    if source_turns is None:
        source_turns = turns(path)
    hits = [turn for turn in source_turns if found_in(quote, turn.text)]
    if not hits:
        joined = " ".join(turn.text for turn in source_turns)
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


SELECTION_LEAD = re.compile(r"\bParticipant\s+(" + CASE_TOKEN + r")\s*,\s*([A-Z]\d+[a-z]?)\s*:\s*selected\s*$", re.I)
SELECTION_PREFIX = re.compile(r"^(?:Selected / typed response|Selected(?: response)?|Selection):\s*", re.I)
COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.S)
SENTENCE_BREAK = re.compile(r";|[.!?]\s+")
# Only unquoted pipes divide cells. A quote containing a pipe must still be audited.
QUOTE_OR_PIPE = re.compile(QUOTE_IN_TEXT.pattern + r"|(?<!\\)\|")
CLAUSE_BREAK = re.compile(r";|[.!?]\s+|(?:,\s*|\s+)\b(?:while|whereas|but|and|then)\b|,\s*(?=Participant\b)", re.I)


def _actual_selection(quote: str, cell: str) -> bool:
    cell = normalize(cell)
    option = SELECTION_PREFIX.sub("", cell, count=1)
    if sc.CELL_PREFIX_RE.match(option):  # Speech, paraphrase, observation, etc. is not a choice.
        return False
    return option not in sc.MARKERS and option.lower() not in sc.NOT_EVIDENCE and option == quote


def _table_credits(cells: list[str], columns: list[int]) -> dict[int, list[str]]:
    """Attach contiguous, standalone credit cells once, never through another quote or prose cell."""
    credits = {col: [] for col in columns}
    metadata = {}
    for i, cell in enumerate(cells):
        residue = EVIDENCE_ID.sub("", SPEAKER.sub("", cell)).strip(" \t()*_—–-:,")
        if not residue and (SPEAKER.search(cell) or EVIDENCE_ID.search(cell)):
            metadata[i] = cell
    def edge(col: int, step: int) -> int:
        while col in metadata:
            col += step
        return col

    if not columns:
        return credits
    first, last = columns[0], columns[-1]
    leading = " ".join(cells[edge(first - 1, -1) + 1:first])
    trailing = " ".join(cells[last + 1:edge(last + 1, 1)])
    for i, cell in metadata.items():
        left, right = edge(i - 1, -1), edge(i + 1, 1)
        if left in credits and right in credits:
            # A repeated group (speaker | quote | ID) keeps that same column order.
            kind = SPEAKER if SPEAKER.search(cell) else EVIDENCE_ID
            before, after = bool(kind.search(leading)), bool(kind.search(trailing))
            if before != after:
                owner = right if before else left
            else:
                owner = left if i - left < right - i else right
        else:
            owner = left if left in credits else right
        if owner in credits:
            credits[owner].append(cell)
    return credits


def _quote_clauses(cell: str, matches: list[re.Match[str]]) -> Iterable[tuple[str, re.Match[str], str]]:
    """Partition inter-quote prose: no credit or citation can be borrowed by the next quotation."""
    before = SENTENCE_BREAK.split(cell[:matches[0].start()])[-1]
    for i, match in enumerate(matches):
        after = cell[match.end():matches[i + 1].start() if i + 1 < len(matches) else len(cell)]
        next_before = ""
        if i + 1 < len(matches):
            boundary = CLAUSE_BREAK.search(after)
            if boundary:
                after, next_before = after[:boundary.start()], after[boundary.end():]
            elif EVIDENCE_ID.search(before) and EVIDENCE_ID.search(after):
                # Consecutive leading citations: (E01) "first" (E02) "second".
                next_before, after = after, ""
        else:
            after = SENTENCE_BREAK.split(after, maxsplit=1)[0]
        yield before, match, after
        before = next_before


def visible_markdown(markdown: str) -> str:
    # Keep original line numbers for diagnostics.
    return COMMENT.sub(lambda m: " " + "\n" * m.group().count("\n"), markdown)


class DocQuote(NamedTuple):
    where: str
    text: str
    evidence_id: str | tuple[str, ...] | None  # A tuple means conflicting citations for this one quote.
    speakers: tuple[str, ...]
    selection: tuple[str, str] | None


def doc_quotes(markdown: str) -> list[DocQuote]:
    """Quotations with the citations and speaker credits in their own clause or adjacent table cells."""
    out = []
    for n, line in enumerate(visible_markdown(markdown).splitlines(), 1):
        pipes = [m.start() for m in QUOTE_OR_PIPE.finditer(line) if not m.group(1)]
        cells = [line[a + 1:b] for a, b in zip([-1, *pipes], [*pipes, len(line)])]
        matches = {i: m for i, cell in enumerate(cells) if (m := list(QUOTE_IN_TEXT.finditer(cell)))}
        credits = _table_credits(cells, list(matches))
        for col, quotes in matches.items():
            for before, match, after in _quote_clauses(cells[col], quotes):
                quote = normalize(match.group(1))
                context = " ".join([before, after, *credits[col]])
                speakers = tuple(a or b for a, b in SPEAKER.findall(context))
                ids = tuple(dict.fromkeys(EVIDENCE_ID.findall(context)))
                eid = ids[0] if len(ids) == 1 else ids or None
                lead = SELECTION_LEAD.search(before)
                selection = (lead.group(1), lead.group(2)) if lead and not eid else None
                out.append(DocQuote(f"Doc line {n}", quote, eid, speakers, selection))
    return out


def run(sheet_path: str | None, doc_path: str | None, source_paths: Sequence[str]) -> dict[str, Any]:
    sheet = json.loads(Path(sheet_path).read_text(encoding="utf-8")) if sheet_path else None
    markdown = Path(doc_path).read_text(encoding="utf-8") if doc_path else None
    return audit(sheet, markdown, source_paths, excluded=[sheet_path, doc_path])


def audit(sheet, markdown, source_paths, *, excluded=()):
    sources = load_sources(source_paths, excluded=excluded)
    evidence = evidence_rows(sheet) if sheet else {}
    blocks = sc.sheet_facts(sheet)["blocks"] if sheet else None
    counts_only = sheet is not None and sheet.get("lens") == "unmoderated" and not any(
        tab.get("role") == "evidence" for tab in sheet.get("tabs", [])
    )
    records = {str(r[0]).strip(): str(r[1]) for tab in (sheet or {}).get("tabs", []) if tab.get("role") == "group"
               for r in tab.get("rows", []) if len(r) > 1}
    missing: list[dict[str, str]] = []
    unverified: list[dict[str, str]] = []
    checked = 0

    # Cache only within this audit; a later run must reread a corrected source.
    source_turns = lru_cache(maxsize=None)(turns)

    def judge(where: str, quote: str, case: str, source: str, locator: str) -> None:
        candidates = source_turns(source)
        record = records.get(case, "")
        cell = re.fullmatch(r"record ([1-9]\d*) · (.+)", locator)
        if cell and Path(source).suffix.lower() in {".csv", ".tsv"}:
            candidates = [t for t in candidates if t.record_no == int(cell[1]) and t.speaker == cell[2]]
            # Long exports can include later records for the same explicitly identified case.
            if candidates and all(any(f == "case key" and v in _case_ids(case) for f, v in t.owners) for t in candidates):
                record = cell[1]
        verdict, reason = attribute(quote, case, source, record, source_turns=candidates)
        if verdict in {"other", "absent"}:
            missing.append({"where": where, "text": quote, "reason": reason})
        elif verdict == "unresolved":
            unverified.append({"where": where, "text": quote, "reason": reason})

    for eid, row in evidence.items():
        if row["representation"] not in VERBATIM:
            continue
        checked += 1
        source = resolve_source(row["source"], sources)
        quote = strip_outer_quotes(row["text"])
        if source is None:
            missing.append({"where": f"Evidence {eid}", "text": quote, "reason": f"source file '{row['source']}' not found"})
        else:
            judge(f"Evidence {eid}", quote, row["case"], source, row["locator"])

    if markdown is not None:
        for n in unbalanced_lines(visible_markdown(markdown)):
            missing.append({"where": f"Doc line {n}", "text": "", "reason": "unbalanced quotation mark: open and close each quotation on one line"})
        for where, quote, eid, speakers, selection in doc_quotes(markdown):
            checked += 1
            if isinstance(eid, tuple):
                missing.append({"where": where, "text": quote, "reason": f"conflicting Evidence IDs for one quotation: {', '.join(eid)}"})
            elif eid:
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
                    judge(where, quote, row["case"], source, row["locator"])
            elif selection:
                case, block = selection
                if blocks is None:
                    missing.append({"where": where, "text": quote, "reason": "a quoted selection needs --sheet to be checked"})
                elif not counts_only:
                    missing.append({"where": where, "text": quote, "reason": "a credited quotation needs its Evidence ID outside a counts-only study"})
                elif any(s.upper() not in _case_ids(case) for s in speakers):
                    missing.append({"where": where, "text": quote, "reason": f"conflicting participant credits for {case}’s selection"})
                elif block not in blocks.get(case, {}):
                    missing.append({"where": where, "text": quote, "reason": f"{block} is not a block of {case} on the Sheet"})
                elif not _actual_selection(quote, blocks[case][block]):
                    missing.append({"where": where, "text": quote, "reason": f"not the exact selection in {case}'s {block} cell on the Sheet"})
            elif speakers:
                missing.append({"where": where, "text": quote, "reason": "a quotation credited to a participant needs its Evidence ID"})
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

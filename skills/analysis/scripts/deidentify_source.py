#!/usr/bin/env python3
"""Deidentify a tabular study source before anyone reads it: participants become P01, P02, P03 ...

  deidentify_source.py --sheet SPREADSHEET_ID --tab "Tab name" --out /private/folder/study-stripped.csv [--first N]
  deidentify_source.py --csv export.csv --out /private/folder/study-stripped.csv [--first N]
  options: --person-column HEADER  (the column that names the person; found automatically otherwise)
           --drop-column HEADER    (repeatable; another identifier column its headers did not reveal)
           --header-row N          (1-based row of the column headers; found automatically otherwise)
           --also-redact WORD      (repeatable; a name the first pass missed)

Run it before the source enters the conversation. It reads the source itself (a Google Sheet tab
through gws, run outside the Claude Code sandbox, or a local CSV/TSV export) and prints only a
summary: counts, the person column it chose, the kept and dropped column headers, and the row and
column of anything to check by hand, never the cell text. --out must be outside the skills repo
(the script refuses a path inside it) and its folder is created owner-only if missing.

What it does:
- Finds the column that names the person (or uses --person-column): the one filled header that looks
  like a person identifier ("Tester name", "Participant", "Respondent ID"), else the one email
  column. Headers about something else ("Recipe name", "User feedback") never count, and more than
  one candidate stops the run with their headers, so it never guesses. Groups rows by person in
  source order and gives each person a case key, P01, P02, P03 ..., by first appearance. --first N
  keeps the first N people with all of their rows.
- Drops the identifier columns it recognizes by header: names, emails, phone numbers, Slack or other
  handles, usernames, person IDs and numbers, addresses, form questions that ask for one ("What is
  your name?"), columns that hold links, and any --drop-column. A column whose header does not say
  what it holds is kept, so the summary's columns are confirmed before the stripped copy is read.
- In every kept cell, replaces each listed person's name (full name, first name, last name, in any
  case; a name that is also an everyday word, like Drew, only when capitalized) and their initials
  inside hyphenated IDs (UF-AML-Q04-01 -> UF-P01-Q04-01) with their case key, or
  [another participant] for someone outside the kept scope, and removes emails, phone numbers,
  @handles and links. A name it was never given (someone mentioned only in the text) can remain,
  which is why the stripped copy is checked and --also-redact exists.
- Writes the stripped copy (Case key, Source row, kept columns) and a private key file
  (<out>.key.json: case key -> original person, owner-only permissions) for the researcher.
  Never open the key file; the analysis uses the stripped copy only.

Source row is the 1-based record number after the header (blank rows and banner lines above the
header are skipped), the same numbering the coded Sheet's "Source data row" column uses.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
from typing import Any, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_coded_sheet import GwsError, gws, remember_id, sanitize  # noqa: E402

PERSON_HINT = re.compile(r"\b(full name|name|tester|participant|respondent|interviewee|user|employee)\b", re.I)
EMAIL_HINT = re.compile(r"\be-?mail\b", re.I)
_PERSON_NOUN = r"(?:tester|participant|respondent|interviewee|user|employee|customer|contributor|panelist|worker)"
IDENTIFIER_HEADER = re.compile(
    r"\b(?:(?:full|first|last|preferred|tester|participant|user|employee|respondent|customer|display)\s+)?name\b|"
    r"\b(e-?mail|phone|mobile|slack|handle|username|ldap|address|street|zip|postal|linkedin|manager)\b|"
    r"\b(?:employee|user|respondent|worker|participant|tester|customer|contributor|panelist|member)"
    r"[\s_-]*(?:id\b|#|number\b|no\b)|"
    r"^\W*" + _PERSON_NOUN + r"s?\W*$", re.I)
# A form question that asks for an identifier ("What is your name?") is one too, question mark and all.
YOUR_IDENTIFIER = re.compile(
    r"\byour\s+(?:(?:full|first|last|preferred|work|home|mailing)\s+)?(?:name|e-?mail(?:\s+address)?|"
    r"(?:phone|mobile|cell)\s+number|address(?!\s+book)|slack(?:\s+handle)?|username|employee\s+id)\b", re.I)
NOT_A_PERSON_FIELD = re.compile(
    r"\?|\b(recipe|product|store|item|feature|brand|file|tab|meal|dish|retailer|"
    r"ingredient|cuisine|category|task|question|screen|step|page|survey|device|app)\b", re.I)
# Columns whose values are a person's name, email or handle: their name parts are matched in any case.
NAME_SOURCE = re.compile(r"\b(name|e-?mail|slack|handle|username|ldap|linkedin)\b|^\W*" + _PERSON_NOUN + r"s?\W*$", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w:-])(?:\+\d{1,3}[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?![\w:-])")
HANDLE = re.compile(r"(?<![\w@])@[A-Za-z0-9_.-]{2,}")
URL = re.compile(r"https?://\S+|www\.\S+")
ANSWER_ID = re.compile(r"\b[A-Z]{1,5}-([A-Z]{2,4})\d?-[A-Z]?\d")
LEAD_IN = re.compile(
    r"\b(?i:my|our|their|his|her)\s+(?i:manager|boss|coworker|co-worker|colleague|teammate|wife|husband|partner|"
    r"friend|son|daughter|kid|mom|dad|mother|father|sister|brother|roommate)\s+([A-Z][a-z]+)")
# A capitalized word right after an introduction, greeting or title may be a name the person columns never listed.
# The word is never printed: the check lists only where it is.
INTRO_CUE = re.compile(
    r"(?:\b(?i:my name is|my name's|name is|call me|this is|i'm|i am)\s+|"
    r"\b(?i:hi|hey|hello|dear|thanks|thank you),?\s+|"
    r"\b(?:Mr|Mrs|Ms|Miss|Dr|Prof)\.?\s+)([A-Z][a-z]{2,})")
NOT_NAMES = {
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "January", "February", "March",
    "April", "June", "July", "August", "September", "October", "November", "December", "Instacart", "Walmart",
    "Costco", "Kroger", "Target", "Aldi", "Safeway", "Amazon", "Google", "Alexa", "Siri", "Meals", "Fine", "Good",
    "Great", "Happy", "Glad", "Sorry", "Sure", "Not", "Just", "Very", "Here", "There", "Yes", "Okay", "Please",
    "The", "That", "This", "What", "When", "Where", "Which", "Who", "How", "Why",
}
# Kept columns that may hold context the research question does not need (where, how old, employer ...).
CONTEXT_HEADER = re.compile(
    r"\b(store|retailer|city|town|state|region|neighbou?rhood|county|country|employer|company|workplace|"
    r"occupation|job|age|ages|birth|child|children|kid|kids|household|school|income|salary|ethnicity|race|"
    r"religion|health|medical|diagnos\w*|allerg\w*)\b", re.I)
COMMON_WORDS = {
    "will", "may", "mark", "bill", "grace", "hope", "joy", "june", "april", "rose", "faith", "sky",
    "summer", "art", "ray", "dawn", "chase", "guy", "pat", "sue", "rich", "frank", "max", "page",
    "lane", "hunter", "baker", "cook", "rice", "price", "young", "long", "white", "brown", "green",
}
# Names that are also everyday lowercase words: "Drew" the person is replaced, "drew" the verb stays.
WORD_NAMES = {
    "drew", "jack", "rob", "don", "penny", "sandy", "nick", "kit", "ruby", "holly", "ivy", "iris",
    "amber", "carol", "gene", "jean", "dean", "grant", "hall", "wood", "hill", "stone", "king", "bell",
    "fox", "wells", "park", "miles", "reed", "glen", "dale", "cliff", "chip", "buck", "skip", "major",
}


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def read_rows(sheet: str | None, tab: str | None, csv_path: str | None) -> list[list[str]]:
    if csv_path:
        raw = Path(csv_path).read_text(encoding="utf-8", errors="replace")
        delimiter = "\t" if csv_path.lower().endswith(".tsv") else ","
        return [list(r) for r in csv.reader(io.StringIO(raw), delimiter=delimiter)]
    remember_id(sheet)
    rng = "'" + str(tab).replace("'", "''") + "'"
    values = gws("sheets", "spreadsheets", "values", "get", params={
        "spreadsheetId": sheet, "range": rng, "valueRenderOption": "FORMATTED_VALUE"}).get("values", [])
    return [[str(c) for c in row] for row in values]


def split_header(rows: list[list[str]], header_row: int | None = None) -> tuple[list[str], list[tuple[int, list[str]]], int]:
    """Header = HEADER_ROW (1-based sheet row) if given, else the first row (in the top 20) that is at
    least half as full as the fullest one, so title blocks and group-label rows above it are skipped.
    Records are numbered 1.. after the header; blank rows are skipped. Returns the header's sheet row."""
    def count(r: list[str]) -> int:
        return sum(1 for c in r if _norm(c))
    if header_row:
        if not 1 <= header_row <= len(rows):
            raise ValueError(f"--header-row {header_row} is outside the source")
        start = header_row - 1
    else:
        top = [i for i, r in enumerate(rows) if count(r)][:20]
        widest = max((count(rows[i]) for i in top), default=0)
        start = next((i for i in top if count(rows[i]) >= 2 and count(rows[i]) * 2 >= widest), None)
        if start is None:
            raise ValueError("no header row found; pass --header-row")
    header = [_norm(h) for h in rows[start]]
    width = max(len(header), max((len(r) for r in rows[start + 1:]), default=0))
    header += [""] * (width - len(header))
    body = [r for r in rows[start + 1:] if count(r)]
    records = [(n, (r + [""] * width)[:width]) for n, r in enumerate(body, 1)]
    return header, records, start + 1


def pick_person_column(header: list[str], records: list[tuple[int, list[str]]], requested: str | None) -> int:
    """The column that names the person: --person-column, or the one filled header that looks like a
    person identifier ("Tester name", "Participant", "Respondent ID"; else an email column). A header
    about something else ("Recipe name", "User feedback") never counts. More than one candidate stops
    the run, so it never guesses which one holds the participants."""
    if requested:
        if requested not in header:
            raise ValueError(f"--person-column '{requested}' is not a column header")
        return header.index(requested)
    def filled(i: int) -> bool:
        return any(_norm(r[i]) for _, r in records)
    tiers = (
        [i for i, h in enumerate(header) if PERSON_HINT.search(h) and IDENTIFIER_HEADER.search(h)
         and not NOT_A_PERSON_FIELD.search(h) and filled(i)],
        [i for i, h in enumerate(header) if EMAIL_HINT.search(h) and not NOT_A_PERSON_FIELD.search(h) and filled(i)],
    )
    for found in tiers:
        if len(found) == 1:
            return found[0]
        if found:
            listed = ", ".join(f"'{header[i]}'" for i in found)
            raise ValueError(f"more than one column could name the person ({listed}); re-run with "
                             "--person-column set to the header of the column that names the participant")
    raise ValueError("no column names the person; pass --person-column with its header")


def git_root(path: Path) -> Path | None:
    """The git work tree that holds PATH (a folder or a file's folder), or None."""
    path = path.resolve()
    for folder in [path, *path.parents]:
        if (folder / ".git").exists():
            return folder
    return None


def name_tokens(value: str) -> list[str]:
    """Full name plus its parts; an email contributes its local part's pieces."""
    value = _norm(value)
    if EMAIL.fullmatch(value):
        value = re.sub(r"[._-]+", " ", value.split("@")[0])
    words = [w for w in re.findall(r"[A-Za-z][A-Za-z'-]+", value) if len(w) >= 3]
    tokens = [value] if len(words) > 1 else []
    tokens += words
    return tokens


def link_columns(header: list[str], records: list[tuple[int, list[str]]]) -> set[int]:
    out = set()
    for i in range(len(header)):
        cells = [_norm(r[i]) for _, r in records if _norm(r[i])]
        if cells and sum(1 for c in cells if URL.fullmatch(c) or URL.match(c)) * 2 >= len(cells):
            out.add(i)
    return out


def deidentify(rows: list[list[str]], first: int | None = None, person_column: str | None = None,
               also_redact: Sequence[str] = (), header_row: int | None = None,
               drop_columns: Sequence[str] = ()) -> dict[str, Any]:
    header, records, header_sheet_row = split_header(rows, header_row)
    pcol = pick_person_column(header, records, person_column)
    for name in drop_columns:
        if name not in header:
            raise ValueError(f"--drop-column '{name}' is not a column header")
    order: list[str] = []
    raw_person: dict[str, str] = {}
    tokens: dict[str, set[tuple[str, bool]]] = {}
    id_cols = {i for i, h in enumerate(header)
               if (IDENTIFIER_HEADER.search(h) and not NOT_A_PERSON_FIELD.search(h) and len(h.split()) <= 4)
               or YOUR_IDENTIFIER.search(h) or h in drop_columns} | {pcol}
    name_cols = {i for i in id_cols if NAME_SOURCE.search(header[i])} | {pcol}
    for _, r in records:
        person = _norm(r[pcol])
        if not person:
            continue
        key = person.lower()
        if key not in raw_person:
            order.append(key)
            raw_person[key] = person
            tokens[key] = set()
        for i in id_cols:
            tokens[key].update((tok, i in name_cols) for tok in name_tokens(r[i]))
    keep_people = order[:first] if first else order
    case_of = {key: f"P{n:02d}" for n, key in enumerate(keep_people, 1)}
    drop = id_cols | link_columns(header, records)
    kept_cols = [i for i in range(len(header)) if i not in drop]

    # Longest names first, so "Ana Lopez" is replaced before "Ana".
    replacements: list[tuple[re.Pattern[str], str]] = []
    for key in order:
        label = case_of.get(key, "[another participant]")
        for tok, any_case in sorted(tokens[key], key=lambda t: len(t[0]), reverse=True):
            single = " " not in tok
            if single and tok.lower() in COMMON_WORDS:
                continue  # a common word: only the full name is replaced
            if not single or (any_case and tok.lower() not in WORD_NAMES):
                flags = re.I  # a full name, or a name part: "ana" and "ANA" are Ana too
            elif any_case:
                tok, flags = tok[:1].upper() + tok[1:].lower(), 0  # "Drew" the person, not "drew" the verb
            else:
                flags = 0  # a word from an address or ID column: exact case only, so "main" stays
            replacements.append((re.compile(r"(?<![\w@])" + re.escape(tok) + r"(?!\w)", flags), label))
    # Initials inside answer or quote IDs (UF-AML-Q04-01): only between hyphens, so ordinary acronyms stay.
    for key in order:
        words = [w for w in re.findall(r"[A-Za-z]+", raw_person[key]) if not EMAIL.fullmatch(raw_person[key])]
        initials = "".join(w[0] for w in words).upper()
        if len(initials) >= 2:
            replacements.append((re.compile(r"(?<=-)" + re.escape(initials) + r"(?=-)"), case_of.get(key, "[another participant]")))
    for word in also_redact:
        replacements.append((re.compile(r"(?<!\w)" + re.escape(word) + r"(?!\w)", re.I), "[name removed]"))
    replacements.sort(key=lambda pr: len(pr[0].pattern), reverse=True)

    counts = {"names": 0, "emails": 0, "phones": 0, "handles": 0, "links": 0}
    check: list[dict[str, Any]] = []
    out_rows: list[list[str]] = []
    key_rows: dict[str, dict[str, Any]] = {case: {"person": raw_person[k], "source_rows": []} for k, case in case_of.items()}
    skipped_no_person = 0
    for number, r in records:
        person = _norm(r[pcol]).lower()
        if not person:
            skipped_no_person += 1
            continue
        if person not in case_of:
            continue
        case = case_of[person]
        key_rows[case]["source_rows"].append(number)
        # The ID code that repeats across this row's own answers (UF-AML-Q04-01 ...) is this person's.
        codes = [m.group(1) for i in kept_cols for m in ANSWER_ID.finditer(str(r[i]))]
        own = max(set(codes), key=codes.count) if codes else None
        own_id = re.compile(r"(?<=-)" + re.escape(own) + r"(\d?)(?=-)") if own and codes.count(own) >= 2 else None
        cells = []
        for i in kept_cols:
            text = str(r[i])
            if own_id:
                text, n = own_id.subn(lambda m: case + (f"-S{m.group(1)}" if m.group(1) else ""), text)
                counts["names"] += n
            text, n = URL.subn("[link removed]", text); counts["links"] += n
            text, n = EMAIL.subn("[email removed]", text); counts["emails"] += n
            text, n = HANDLE.subn("[handle removed]", text); counts["handles"] += n
            text, n = PHONE.subn("[phone removed]", text); counts["phones"] += n
            for pattern, label in replacements:
                text, n = pattern.subn(label, text); counts["names"] += n
            for m in LEAD_IN.finditer(text):
                if m.group(1) not in {"P", "Meals", "Instacart"}:
                    check.append({"case": case, "source_row": number, "column": header[i],
                                  "reason": "a capitalized word after a relationship word may be a name"})
            for m in INTRO_CUE.finditer(text):
                entry = {"case": case, "source_row": number, "column": header[i],
                         "reason": "a capitalized word after an introduction, greeting or title may be a name"}
                if m.group(1) not in NOT_NAMES and entry not in check:
                    check.append(entry)
            cells.append(text)
        out_rows.append([case, str(number)] + cells)
    return {
        "header": ["Case key", "Source row"] + [header[i] for i in kept_cols],
        "rows": out_rows,
        "key": key_rows,
        "summary": {
            "header_sheet_row": header_sheet_row,
            "records": len(records),
            "people_found": len(order),
            "people_kept": len(case_of),
            "rows_kept": len(out_rows),
            "rows_without_a_person": skipped_no_person,
            "case_keys": list(case_of.values()),
            "rows_per_case": {case: len(v["source_rows"]) for case, v in key_rows.items()},
            "person_column": header[pcol],
            "person_column_source": "--person-column" if person_column else "auto",
            "confirm_before_reading": ("Before opening the stripped copy, confirm that person_column is the column "
                                       "that names the participant and that dropped_columns holds every name, "
                                       "email, phone, handle, ID and address column. If not, re-run with "
                                       "--person-column HEADER and --drop-column HEADER. Then look at "
                                       "review_columns: drop any the research question does not need."),
            "dropped_columns": [header[i] for i in sorted(drop)],
            "kept_columns": [header[i] for i in kept_cols],
            "review_columns": [header[i] for i in kept_cols if CONTEXT_HEADER.search(header[i])],
            "replaced": counts,
            "check_by_hand": check,
        },
    }


def check_out_path(out: str) -> Path:
    """Refuse an --out inside the git work tree that holds this skill: the stripped copy and the key
    file hold study data and must never be committed with the skills."""
    path = Path(out).expanduser().resolve()
    here = git_root(Path(__file__).parent)
    if here is not None and git_root(path.parent) == here:
        raise ValueError("--out is inside the skills repo; write the stripped copy outside it, for example "
                         "--out \"/tmp/claude-$(id -u)/analysis/<study>-stripped.csv\"")
    return path


def write_outputs(result: dict[str, Any], out: str) -> str:
    path = check_out_path(out)
    if not path.parent.exists():
        path.parent.mkdir(parents=True, mode=0o700)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(result["header"])
        writer.writerows(result["rows"])
    key_path = path.with_name(path.name + ".key.json")
    fd = os.open(key_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(json.dumps(result["key"], ensure_ascii=False, indent=2) + "\n")
    os.chmod(key_path, 0o600)
    return key_path.name


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--sheet", help="spreadsheet ID (reads one tab through gws)")
    src.add_argument("--csv", help="local CSV or TSV export")
    parser.add_argument("--tab", help="tab name, required with --sheet")
    parser.add_argument("--out", required=True, help="stripped CSV to write")
    parser.add_argument("--first", type=int, help="keep only the first N people, in source order")
    parser.add_argument("--person-column", help="header of the column that names the person")
    parser.add_argument("--also-redact", action="append", default=[], help="extra name to remove (repeatable)")
    parser.add_argument("--drop-column", action="append", default=[],
                        help="header of another column to drop as an identifier (repeatable)")
    parser.add_argument("--header-row", type=int, help="1-based row of the column headers (found automatically otherwise)")
    args = parser.parse_args(argv)
    if args.sheet and not args.tab:
        parser.error("--tab is required with --sheet")
    try:
        check_out_path(args.out)  # before the source is read
        rows = read_rows(args.sheet, args.tab, args.csv)
        result = deidentify(rows, args.first, args.person_column, args.also_redact, args.header_row,
                            args.drop_column)
        key_file = write_outputs(result, args.out)
    except (GwsError, ValueError, OSError) as exc:
        print(json.dumps({"ok": False, "errors": [sanitize(f"{type(exc).__name__}: {exc}")]}))
        return 2
    summary = result["summary"] | {"ok": True, "wrote": Path(args.out).name, "key_file": key_file,
                                   "stripped_sha256": hashlib.sha256(Path(args.out).read_bytes()).hexdigest(),
                                   "key_file_note": "for the researcher only; the analysis never opens it"}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

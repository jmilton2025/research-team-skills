#!/usr/bin/env python3
"""Validate a coded-sheet packet against references/coded-sheet-blueprint.md.

A sheet packet is the JSON form of the coded Google Sheet: one entry per tab with
its role, exact header and rows. The check is offline (no API calls) and runs
before the Sheet is written and again after it is read back.

Commands:
  validate PACKET.json              print {ok, counts, errors}; exit 0 when ok, 1 when not
  fill-support PACKET.json [--out]  recompute every Codebook support cell from Case Coding
"""

from __future__ import annotations

import argparse
from collections import Counter
import copy
from dataclasses import dataclass, field
import json
from pathlib import Path
import re
import sys
from typing import Any, Mapping, Sequence

LENSES = ("usability", "interview", "unmoderated", "concept_test", "diary_checkin")
LENS_LANES = {
    "usability": {"Observed behavior", "Think-aloud", "Pre-task expectation", "Post-task answer", "Moderator note", "Recall / background"},
    "interview": {"Recalled behavior", "Current practice", "Observed behavior", "Opinion / attitude", "Hypothetical / future intention", "Prompted reaction"},
    "unmoderated": {"Prompted study task", "Platform-captured result", "Recall / background", "Future intention", "Think-aloud"},
    "concept_test": {"First reaction (unprompted)", "Comprehension check", "Prompted rating", "Concern / trust probe", "Preference / comparison", "Stated intent", "Recall / background"},
    "diary_checkin": {"In-the-moment entry", "Retrospective entry", "Diary entry (timing unknown)", "Check-in answer", "Researcher follow-up", "Moderator note", "Recall / background"},
}
COMMON_LANES = {"Study instructions", "Restricted", "Screener", "Wrap-up reflection", "Session metadata"}
STATUS_LABELS = {"TEST RUN", "SIMULATED DATA", "DRAFT REAL STUDY"}

ROLE_ORDER = ["start_here", "group", "question_map", "case_coding", "codebook", "decision_audit", "cohort_why", "evidence"]
ALWAYS_REQUIRED = {"start_here", "group", "question_map", "case_coding", "codebook", "decision_audit"}

START_HEADER = ["Label", "Text"]
START_REQUIRED = ["Study", "Record grain", "How to use", "Question cells", "Missingness",
                  "Restricted fields", "Separation", "Analysis eligibility", "Coding", "Last updated"]
GROUP_START = ["Case key", "Source data row", "Study disposition", "Cohort check",
               "Guide or platform version", "Start", "Completed"]
QA_END = ["QA flag", "QA reason"]
QUESTION_MAP_HEADER = ["Group", "Block", "Sheet question / task", "Evidence lane", "Source location", "Notes"]
CASE_START = ["Case key", "Group", "Source data row", "Eligibility status"]
CODEBOOK_START = ["Code", "Operational definition", "Include / exclude", "Evidence and prompting", "Decision objective"]
CODEBOOK_END = ["Action / interpretation"]
DECISION_HEADER = ["Objective", "What evidence says", "Counterexample or missing data", "Confidence / severity", "Next validation"]
COHORT_HEADER = ["Cohort / source", "Question / finding", "Result", "Applicable base", "Type", "Source locator",
                 "Evidence / interpretation", "Limit / counterexample", "Supporting case keys", "Applicable case keys"]
EVIDENCE_HEADER = ["Evidence ID", "Case key", "Source", "Locator", "Evidence text", "Origin", "Attribution",
                   "Claim status", "Representation", "Code or theme", "Love / Pain", "Where it is used", "Source check"]

DISPOSITIONS = {"Completed non-pilot", "Unfinished non-pilot", "Internal pilot • complete", "Internal pilot • unfinished"}
CODED_DISPOSITION = "Completed non-pilot"
QA_FLAGS = {"OK", "REVIEW", "EXCLUDE"}
RESTRICTED_MARKER = "[Restricted; not copied]"
MARKERS = {"[Not applicable on this route]", "[Not asked]", "[No response]", "[Not reached or unknown]", RESTRICTED_MARKER}
CODE_STANDARD = {"Yes", "Not supported by usable answer", "Not coded for this group", "Out of scope / no usable branch"}
BASE_OUT = {"Not coded for this group", "Out of scope / no usable branch"}
ORIGINS = {"observed", "spontaneous", "prompted", "annotation"}
ATTRIBUTIONS = {"certain", "probable", "uncertain"}
CLAIM_STATUSES = {"stated", "inferred"}
REPRESENTATIONS = {"verbatim", "normalized_verbatim", "paraphrase", "observed_description"}
LOVE_PAIN = {"Love", "Pain", "n/a"}

BLOCK_RE = re.compile(r"^([A-Z]\d+[a-z]?) · \S")
BLOCK_ID_RE = re.compile(r"^[A-Z]\d+[a-z]?$")
CODE_RE = re.compile(r"^[A-Z][A-Z0-9_]{2,}$")
CASE_KEY_RE = re.compile(r"^(?:[A-Za-z0-9]+(?:-[A-Za-z0-9]+)+|P\d{2,})$")  # G1-P01, or P01 from deidentify_source.py
EVIDENCE_ID_RE = re.compile(r"^E\d{2,}$")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?<![\d:])(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?![\d:])")
COUNT_RE = re.compile(r"^(\d+) of (\d+)\b")
BASE_RE = re.compile(r"^base (\d+)\b")
VALUES_RE = re.compile(r"Values:\s*(.+?)\s*$")
LOCATOR_EVIDENCE_RE = re.compile(r"\bE\d{2,}\b")
LOCATOR_BLOCK_RE = re.compile(r"\b([A-Z]\d+[a-z]?)\b")
REQUIRED_SUMMARY = ("Contradiction / competing explanation", "Evidence locator")
BLOCKS_RE = re.compile(r"Blocks:\s*([A-Za-z0-9 ,]+)")
NOT_EVIDENCE = {"n/a", "na", "none", "-", "\u2014", ""}


CELL_PREFIX_RE = re.compile(r"^(?:[A-Z][A-Za-z /()-]{0,40}:\s*)+")


def answer_core(value: Any) -> str:
    """A cell's answer without its documented prefixes ('Selected / typed response: ', 'Said: ', ...)."""
    return CELL_PREFIX_RE.sub("", _text(value)).strip()


def _usable_answer(value: Any) -> bool:
    text = _text(value)
    core = answer_core(text)
    return text not in MARKERS and core not in MARKERS and core.lower() not in NOT_EVIDENCE


def _declared_blocks(packet: Mapping[str, Any]) -> dict[str, list[str]]:
    """{code: block IDs named as 'Blocks: Q4, T1' in the Codebook's Evidence and prompting column}."""
    out: dict[str, list[str]] = {}
    for t in _by_role(packet, "codebook"):
        for row in _rows(t):
            if len(row) >= 4:
                match = BLOCKS_RE.search(_text(row[3]))
                out[_text(row[0])] = LOCATOR_BLOCK_RE.findall(match.group(1)) if match else []
    return out


def _missing_eliciting_answer(case: Mapping[str, Any], declared: Sequence[str]) -> bool:
    # A spontaneous code without declared blocks has no block-based exclusion.
    return bool(declared) and not any(_usable_answer(case["blocks"].get(b)) for b in declared)


@dataclass
class SheetResult:
    errors: list[str] = field(default_factory=list)
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "counts": self.counts, "errors": self.errors}


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _keys(cell: Any) -> list[str]:
    return [k.strip() for k in _text(cell).split(",") if k.strip() and k.strip() != "n/a"]


def _tabs(packet: Mapping[str, Any]) -> list[Mapping[str, Any]]:
    tabs = packet.get("tabs")
    return [t for t in tabs if isinstance(t, Mapping)] if isinstance(tabs, list) else []


def _by_role(packet: Mapping[str, Any], role: str) -> list[Mapping[str, Any]]:
    return [t for t in _tabs(packet) if t.get("role") == role]


def _rows(tab: Mapping[str, Any]) -> list[list[str]]:
    rows = tab.get("rows")
    return [r for r in rows if isinstance(r, list)] if isinstance(rows, list) else []


def _declared_choices(include_exclude: str) -> list[str]:
    match = VALUES_RE.search(include_exclude or "")
    return [v.strip() for v in match.group(1).split("|") if v.strip()] if match else []


def _code_choices(packet: Mapping[str, Any]) -> dict[str, list[str]]:
    return {_text(row[0]): _declared_choices(_text(row[2]))
            for t in _by_role(packet, "codebook") for row in _rows(t) if len(row) >= 3}


def _code_columns(header: Sequence[str], errors: list[str] | None = None) -> list[int]:
    if len(header) < len(CASE_START) + len(QA_END):
        return []
    middle = range(len(CASE_START), len(header) - len(QA_END))
    first = next((i for i in middle if CODE_RE.match(str(header[i]))), None)
    cols = [] if first is None else list(range(first, len(header) - len(QA_END)))
    counts = Counter(header[i] for i in cols)
    duplicates = {name for name, n in counts.items() if n > 1}
    if errors is not None:
        errors.extend(f"Case Coding: duplicate code column {name}" for name in sorted(duplicates))
    return [i for i in cols if header[i] not in duplicates]


def _support_table(packet: Mapping[str, Any], cases: Mapping[str, Mapping[str, Any]],
                   choices: Mapping[str, list[str]], errors: list[str] | None = None) -> dict[tuple[str, str], dict[str, Any]]:
    """Return {(code, group): {"base": N, "yes": n, "choices": {value: count}}} from Case Coding."""
    out: dict[tuple[str, str], dict[str, Any]] = {}
    groups = [_text(t.get("name")) for t in _by_role(packet, "group")]
    cc_tabs = _by_role(packet, "case_coding")
    if not cc_tabs:
        return out
    cc = cc_tabs[0]
    header = [str(h) for h in cc.get("header", [])]
    qa = len(header) - 2
    declared = _declared_blocks(packet)
    for ci in _code_columns(header, errors):
        code = header[ci]
        for g in groups:
            stats = {"base": 0, "yes": 0, "choices": {}}
            for row in _rows(cc):
                if len(row) != len(header) or _text(row[1]) != g or _text(row[qa]) == "EXCLUDE":
                    continue
                value = _text(row[ci])
                case = cases.get(_text(row[0]))
                if value in BASE_OUT or case is None or _missing_eliciting_answer(case, declared.get(code, [])):
                    continue
                stats["base"] += 1
                if value == "Yes":
                    stats["yes"] += 1
                if value in choices.get(code, ()):
                    stats["choices"][value] = stats["choices"].get(value, 0) + 1
            out[(code, g)] = stats
    return out


def _pii_scan(packet: Mapping[str, Any], errors: list[str]) -> None:
    def scan(where: str, cell: Any) -> None:
        text = _text(cell)
        if EMAIL_RE.search(text):
            errors.append(f"{where}: contains an email address; replace it with {RESTRICTED_MARKER}")
        if PHONE_RE.search(text):
            errors.append(f"{where}: contains a phone number; replace it with {RESTRICTED_MARKER}")

    scan("Workbook title", packet.get("title"))
    for n, t in enumerate(_tabs(packet), 1):
        scan(f"Tab {n} name", t.get("name"))
        if isinstance(t.get("header"), list):
            for cell in t["header"]:
                scan(f"Tab {n} header", cell)
        for i, row in enumerate(_rows(t), 1):
            for cell in row:
                scan(f"Tab {n} row {i}", cell)


def _check_packet_fields(packet: Mapping[str, Any], errors: list[str]) -> None:
    if packet.get("schema_version") != 1:
        errors.append("schema_version must be 1")
    if not _text(packet.get("title")):
        errors.append("title must be non-empty text")
    if packet.get("lens") not in LENSES:
        errors.append("lens must be one of: " + ", ".join(LENSES))
    if not isinstance(packet.get("groups_by_past_behavior"), bool):
        errors.append("groups_by_past_behavior must be true or false")
    labels = packet.get("status_labels", [])
    if not isinstance(labels, list) or not all(isinstance(x, str) and x in STATUS_LABELS for x in labels):
        errors.append("status_labels may contain only TEST RUN, SIMULATED DATA, or DRAFT REAL STUDY")
        labels = []
    is_test = packet.get("test_artifact")
    if not isinstance(is_test, bool):
        errors.append("test_artifact must be true or false")
    elif is_test:
        if not _text(packet.get("title")).startswith("[TEST]"):
            errors.append("test sheet title must start with [TEST]")
        if "TEST RUN" not in labels:
            errors.append("test sheets must carry the TEST RUN status label")
        if "DRAFT REAL STUDY" in labels:
            errors.append("TEST RUN and DRAFT REAL STUDY must not be combined")


def _check_tabs_shape(packet: Mapping[str, Any], errors: list[str]) -> None:
    tabs = _tabs(packet)
    if not tabs:
        errors.append("tabs must be a non-empty list")
        return
    names: set[str] = set()
    last = -1
    for t in tabs:
        name, role = _text(t.get("name")), t.get("role")
        if not name:
            errors.append("every tab needs a name")
        elif name in names:
            errors.append(f"duplicate tab name {name}")
        names.add(name)
        if role not in ROLE_ORDER:
            errors.append(f"{name}: unknown tab role {role!r}")
            continue
        index = ROLE_ORDER.index(role)
        if index < last:
            errors.append(f"{name}: tab order must follow " + " > ".join(ROLE_ORDER))
        last = max(last, index)
        header = t.get("header")
        if not isinstance(header, list) or not all(isinstance(h, str) and h.strip() for h in header):
            errors.append(f"{name}: header must be a list of non-empty text")
            continue
        rows = _rows(t)
        if not rows:
            errors.append(f"{name}: has no rows; leave the tab out instead of creating it blank")
        for i, row in enumerate(rows):
            if len(row) != len(header):
                errors.append(f"{name} row {i + 1}: has {len(row)} cells, header has {len(header)}")
            elif not all(isinstance(c, str) for c in row):
                errors.append(f"{name} row {i + 1}: every cell must be text")
    roles = [t.get("role") for t in tabs]
    for role in ROLE_ORDER:
        if role != "group" and roles.count(role) > 1:
            errors.append(f"only one {role} tab is allowed")
    required = set(ALWAYS_REQUIRED)
    if packet.get("lens") != "unmoderated":
        required.add("evidence")
    if packet.get("groups_by_past_behavior") is True:
        required.add("cohort_why")
    elif "cohort_why" in roles:
        errors.append("Cohort why is only for studies whose groups were recruited by past behavior")
    for role in ROLE_ORDER:
        if role in required and role not in roles:
            errors.append(f"missing required tab role {role}")


def _check_start_here(packet: Mapping[str, Any], groups: list[str], errors: list[str]) -> None:
    for t in _by_role(packet, "start_here"):
        if t.get("header") != START_HEADER:
            errors.append("Start here: header must be Label | Text")
            return
        labels = [_text(r[0]) for r in _rows(t) if len(r) == 2]
        for r in _rows(t):
            if len(r) == 2 and _text(r[0]) and not _text(r[1]):
                errors.append(f"Start here: {r[0]} has no text")
        positions = [labels.index(x) for x in START_REQUIRED if x in labels]
        for label in START_REQUIRED:
            if label not in labels:
                errors.append(f"Start here: missing the {label} row")
        if positions != sorted(positions):
            errors.append("Start here: required rows must follow the blueprint order")
        for g in groups:
            if f"{g} source" not in labels:
                errors.append(f"Start here: missing the '{g} source' row")
        if packet.get("test_artifact") is True:
            status = next((r[1] for r in _rows(t) if len(r) == 2 and _text(r[0]) == "Status"), "")
            if "TEST RUN" not in status:
                errors.append("Start here: test sheets need a Status row that says TEST RUN")
            elif "SIMULATED DATA" in packet.get("status_labels", []) and "SIMULATED DATA" not in status:
                errors.append("Start here: the Status row must also say SIMULATED DATA")


def _record_ref(cell: Any) -> str:
    ref = _text(cell)
    return (ref.lstrip("0") or "0") if ref.isdigit() else ref


def _check_groups(packet: Mapping[str, Any], errors: list[str]) -> dict[str, dict[str, Any]]:
    """Validate group tabs; return {case_key: {"group", "source_row", "disposition", "qa", "blocks"}}."""
    cases: dict[str, dict[str, Any]] = {}
    # A file name is one record wherever it appears; a bare row number is a record within its tab's export.
    sources_seen: dict[str, str] = {}
    restricted = {(_text(row[0]), _text(row[1])) for t in _by_role(packet, "question_map")
                  if t.get("header") == QUESTION_MAP_HEADER for row in _rows(t)
                  if len(row) == len(QUESTION_MAP_HEADER) and _text(row[3]) == "Restricted"}
    for t in _by_role(packet, "group"):
        name = _text(t.get("name"))
        header = t.get("header") if isinstance(t.get("header"), list) else []
        if header[: len(GROUP_START)] != GROUP_START:
            errors.append(f"{name}: header must start with " + " | ".join(GROUP_START))
            continue
        if header[-len(QA_END):] != QA_END:
            errors.append(f"{name}: header must end with QA flag | QA reason")
            continue
        blocks = header[len(GROUP_START): -len(QA_END)]
        if not blocks:
            errors.append(f"{name}: needs at least one block column")
        seen_ids: set[str] = set()
        block_cols: dict[str, int] = {}
        for h in blocks:
            match = BLOCK_RE.match(h)
            if not match:
                errors.append(f"{name}: block column header '{h}' must look like 'Q3 · prompt text'")
            elif match.group(1) in seen_ids:
                errors.append(f"{name}: block ID {match.group(1)} is used twice")
            else:
                seen_ids.add(match.group(1))
                block_cols[match.group(1)] = header.index(h)
        restricted_cols = {ci for block, ci in block_cols.items() if (name, block) in restricted}
        for i, row in enumerate(_rows(t)):
            if len(row) != len(header):
                continue
            where = f"{name} row {i + 1}"
            key = _text(row[0])
            if not CASE_KEY_RE.match(key) or len(key) > 16:
                errors.append(f"{where}: case key '{key}' must be a short code like P01 or G1-P01, never a name")
            elif key in cases:
                errors.append(f"{where}: duplicate case key {key}")
            disposition, qa_flag, qa_reason = _text(row[2]), _text(row[-2]), _text(row[-1])
            if disposition not in DISPOSITIONS:
                errors.append(f"{where}: Study disposition '{disposition}' is not in the list")
            if qa_flag not in QA_FLAGS:
                errors.append(f"{where}: QA flag must be OK, REVIEW or EXCLUDE")
            if qa_flag in {"REVIEW", "EXCLUDE"} and not qa_reason:
                errors.append(f"{where}: QA reason is required for {qa_flag}")
            for ci, cell in enumerate(row[:-1]):
                value = _text(cell)
                if ci in restricted_cols:
                    if cell != RESTRICTED_MARKER:
                        errors.append(f"{where}: restricted block '{header[ci]}' must hold exactly {RESTRICTED_MARKER}")
                elif not value:
                    errors.append(f"{where}: blank cell under '{header[ci]}'; use an answer or a missingness marker")
                elif value.startswith("[") and value.endswith("]") and value not in MARKERS:
                    errors.append(f"{where}: unknown missingness marker {value}")
            source_row = _text(row[1])
            if source_row and source_row not in MARKERS:
                record = f"{name}#{_record_ref(source_row)}" if source_row.isdigit() else source_row
                if record in sources_seen:
                    errors.append(f"{where}: Source data row {source_row} is used by more than one case ({sources_seen[record]}, {key}); one source record is one case")
                sources_seen.setdefault(record, key)
            if key and key not in cases:
                cases[key] = {"group": name, "source_row": source_row, "disposition": disposition, "qa": qa_flag,
                              "blocks": {b: _text(row[c]) for b, c in block_cols.items()}}
    return cases


def _check_question_map(packet: Mapping[str, Any], errors: list[str]) -> None:
    lanes = LENS_LANES.get(packet.get("lens"), set()) | COMMON_LANES
    expected = {}
    for t in _by_role(packet, "group"):
        header = t.get("header") if isinstance(t.get("header"), list) else []
        for h in header[len(GROUP_START): -len(QA_END)]:
            expected[(_text(t.get("name")), h)] = 0
    for t in _by_role(packet, "question_map"):
        if t.get("header") != QUESTION_MAP_HEADER:
            errors.append("Question map: header must be " + " | ".join(QUESTION_MAP_HEADER))
            return
        for i, row in enumerate(_rows(t)):
            if len(row) != len(QUESTION_MAP_HEADER):
                continue
            where = f"Question map row {i + 1}"
            group, block, question, lane = (_text(x) for x in row[:4])
            if (group, question) not in expected:
                errors.append(f"{where}: '{question}' is not a block column on tab '{group}'")
            else:
                expected[(group, question)] += 1
                match = BLOCK_RE.match(question)
                if match and block != match.group(1):
                    errors.append(f"{where}: Block {block} does not match the column header")
            if not BLOCK_ID_RE.match(block):
                errors.append(f"{where}: Block must be a block ID like Q3")
            if lane not in lanes:
                errors.append(f"{where}: Evidence lane '{lane}' is not a {packet.get('lens')} lane")
    for (group, question), count in expected.items():
        if count == 0:
            errors.append(f"{group}: block '{question}' has no Question map row")
        elif count > 1:
            errors.append(f"{group}: block '{question}' has {count} Question map rows")


def _check_case_coding(packet: Mapping[str, Any], cases: Mapping[str, Mapping[str, Any]],
                       errors: list[str]) -> tuple[list[str], dict[str, list[str]]]:
    """Return (code names, {code: declared choices})."""
    cc_tabs = _by_role(packet, "case_coding")
    if not cc_tabs:
        return [], {}
    cc = cc_tabs[0]
    header = [str(h) for h in cc.get("header", [])] if isinstance(cc.get("header"), list) else []
    if header[: len(CASE_START)] != CASE_START or header[-len(QA_END):] != QA_END:
        errors.append("Case Coding: header must start with " + " | ".join(CASE_START) + " and end with QA flag | QA reason")
        return [], {}
    code_cols = _code_columns(header, errors)
    if not code_cols:
        errors.append("Case Coding: needs at least one ALL_CAPS code column")
        return [], {}
    summary = header[len(CASE_START): code_cols[0]]
    for required in REQUIRED_SUMMARY:
        if required not in summary:
            errors.append(f"Case Coding: summary columns must include {required}")
    for ci in code_cols:
        if not CODE_RE.match(header[ci]):
            errors.append(f"Case Coding: '{header[ci]}' sits among the code columns but is not an ALL_CAPS code")
    codes = [header[ci] for ci in code_cols]
    choices = _code_choices(packet)
    declared = _declared_blocks(packet)
    locator_col = header.index("Evidence locator") if "Evidence locator" in header else None
    coded: set[str] = set()
    for i, row in enumerate(_rows(cc)):
        if len(row) != len(header):
            continue
        where = f"Case Coding row {i + 1}"
        key = _text(row[0])
        if key in coded:
            errors.append(f"{where}: duplicate case key {key}")
        coded.add(key)
        source = cases.get(key)
        if source is None:
            errors.append(f"{where}: case key {key} is not on any group tab")
        else:
            if source["disposition"] != CODED_DISPOSITION:
                errors.append(f"{where}: {key} is not a completed non-pilot case; keep it on the group tab only")
            if _text(row[1]) != source["group"]:
                errors.append(f"{where}: Group must be '{source['group']}'")
            if _record_ref(row[2]) != _record_ref(source["source_row"]):
                errors.append(f"{where}: Source data row differs from the group tab")
            if _text(row[-2]) != source["qa"]:
                errors.append(f"{where}: QA flag differs from the group tab ({source['qa']})")
        if not _text(row[3]):
            errors.append(f"{where}: Eligibility status is blank")
        if locator_col is not None and not _text(row[locator_col]):
            errors.append(f"{where}: Evidence locator is blank")
        for ci in code_cols:
            value = _text(row[ci])
            code = header[ci]
            allowed = CODE_STANDARD | set(choices.get(code, []))
            if value not in allowed:
                errors.append(f"{where}: {code} value '{value}' is not a standard value or a declared choice")
            elif source is not None and value not in BASE_OUT and _missing_eliciting_answer(source, declared.get(code, [])):
                errors.append(f"{where} ({key}): {code} has no usable eliciting block; use Out of scope / no usable branch")
    for key, info in cases.items():
        if info["disposition"] == CODED_DISPOSITION and key not in coded:
            errors.append(f"{key} is a completed non-pilot case but is missing from Case Coding")
    return codes, choices


def _check_codebook(packet: Mapping[str, Any], groups: list[str], codes: list[str],
                    choices: Mapping[str, list[str]], cases: Mapping[str, Mapping[str, Any]], errors: list[str]) -> None:
    for t in _by_role(packet, "codebook"):
        expected = CODEBOOK_START + [f"{g} support and base" for g in groups] + CODEBOOK_END
        if t.get("header") != expected:
            errors.append("Codebook: header must be " + " | ".join(expected))
            return
        stats = _support_table(packet, cases, choices)
        seen: set[str] = set()
        for i, row in enumerate(_rows(t)):
            if len(row) != len(expected):
                continue
            code = _text(row[0])
            where = f"Codebook row {i + 1} ({code})"
            if code in seen:
                errors.append(f"{where}: duplicate code")
            seen.add(code)
            if code not in codes:
                errors.append(f"{where}: has no Case Coding column")
                continue
            for ci in (1, 2, 3, 4, len(expected) - 1):
                if not _text(row[ci]):
                    errors.append(f"{where}: '{expected[ci]}' is blank")
            for gi, g in enumerate(groups):
                cell = _text(row[len(CODEBOOK_START) + gi])
                s = stats.get((code, g), {"base": 0, "yes": 0})
                if s["base"] == 0:
                    if not cell.startswith("n/a"):
                        errors.append(f"Codebook {code}, {g}: base is 0, support must be n/a")
                    continue
                if choices.get(code):
                    match = BASE_RE.match(cell)
                    want_tally = {c: n for c, n in s.get("choices", {}).items() if n}
                    if not match:
                        errors.append(f"Codebook {code}, {g}: choice-code support must start 'base N'")
                        continue
                    if int(match.group(1)) != s["base"]:
                        errors.append(f"Codebook {code}, {g}: {match.group(0)} but Case Coding gives base {s['base']}")
                    tally = _parse_tally(cell, choices[code])
                    if tally != want_tally:
                        shown = ", ".join(f"{c} {n}" for c, n in want_tally.items()) or "none"
                        errors.append(f"Codebook {code}, {g}: choice tally '{cell}' does not match Case Coding (base {s['base']}: {shown})")
                    continue
                match = COUNT_RE.match(cell)
                if not match:
                    errors.append(f"Codebook {code}, {g}: support must start 'n of N'")
                elif (int(match.group(1)), int(match.group(2))) != (s["yes"], s["base"]):
                    errors.append(f"Codebook {code}, {g}: support says {match.group(0)} but Case Coding gives {s['yes']} of {s['base']}")
        for code in codes:
            if code not in seen:
                errors.append(f"Case Coding column {code} has no Codebook row")


def _parse_tally(cell: str, choices: Sequence[str]) -> dict[str, int] | None:
    """'base 6: Less 3, Same 2' -> {'Less': 3, 'Same': 2}; None when the tally is malformed."""
    match = BASE_RE.match(cell)
    rest = cell[match.end():].strip() if match else ""
    if not rest:
        return {}
    if not rest.startswith(":"):
        return None
    tally: dict[str, int] = {}
    # Commas inside declared labels are literal; only a comma after the count separates items.
    labels = "|".join(re.escape(c) for c in sorted(choices, key=len, reverse=True))
    pattern = re.compile(rf"({labels})\s+(\d+)\s*(?:,|$)")
    rest = rest[1:].strip()
    while rest:
        item = pattern.match(rest)
        if not item or item[1] in tally:
            return None
        tally[item[1]] = int(item[2])
        rest = rest[item.end():].lstrip()
    return tally


def _check_decision_audit(packet: Mapping[str, Any], errors: list[str]) -> None:
    for t in _by_role(packet, "decision_audit"):
        if t.get("header") != DECISION_HEADER:
            errors.append("Decision audit: header must be " + " | ".join(DECISION_HEADER))
            return
        for i, row in enumerate(_rows(t)):
            for ci, cell in enumerate(row):
                if not _text(cell):
                    errors.append(f"Decision audit row {i + 1}: '{DECISION_HEADER[ci]}' is blank")


def _check_cohort(packet: Mapping[str, Any], cases: Mapping[str, Any], eligible: set[str],
                  groups: list[str], errors: list[str]) -> None:
    for t in _by_role(packet, "cohort_why"):
        if t.get("header") != COHORT_HEADER:
            errors.append("Cohort why: header must be " + " | ".join(COHORT_HEADER))
            return
        for i, row in enumerate(_rows(t)):
            if len(row) != len(COHORT_HEADER):
                continue
            where = f"Cohort why row {i + 1}"
            for ci in (0, 1, 2, 3, 4, 5):
                if not _text(row[ci]):
                    errors.append(f"{where}: '{COHORT_HEADER[ci]}' is blank")
            supporting, applicable = _keys(row[8]), _keys(row[9])
            for label, keys in (("Supporting", supporting), ("Applicable", applicable)):
                twice = sorted({k for k in keys if keys.count(k) > 1})
                if twice:
                    errors.append(f"{where}: {label} case keys listed twice: {', '.join(twice)}")
            for key in sorted(set(supporting) | set(applicable)):
                if key not in cases:
                    errors.append(f"{where}: unknown case key {key}")
            if not set(supporting) <= set(applicable):
                errors.append(f"{where}: every supporting case key must also be an applicable case key")
            match = COUNT_RE.match(_text(row[2]))
            if match:
                cohort = _text(row[0])
                if cohort not in groups:
                    errors.append(f"{where}: a count needs a recognized cohort; '{cohort}' is not a group tab")
                for key in sorted(set(supporting) | set(applicable)):
                    if key in cases and key not in eligible:
                        errors.append(f"{where}: {key} is not an eligible case (coded and not EXCLUDE); a count may use only eligible cases")
                    if cohort in groups and key in cases and cases[key]["group"] != cohort:
                        errors.append(f"{where}: {key} is not in cohort {cohort}")
                if (int(match.group(1)), int(match.group(2))) != (len(set(supporting)), len(set(applicable))):
                    errors.append(
                        f"{where}: Result says {match.group(0)} but lists {len(set(supporting))} distinct supporting and "
                        f"{len(set(applicable))} distinct applicable case keys"
                    )


def _check_evidence(packet: Mapping[str, Any], cases: Mapping[str, Any], codes: list[str],
                    errors: list[str]) -> dict[tuple[str, str], int]:
    """Return {(case_key, code): count of evidence rows}."""
    backing: dict[tuple[str, str], int] = {}
    # Only a named session record establishes file ownership, never a row number in a shared export.
    owners = {c["source_row"]: key for key, c in cases.items()
              if c["source_row"] and not c["source_row"].isdigit() and c["source_row"] not in MARKERS}
    by_name: dict[str, set[str]] = {}
    for ref, key in owners.items():
        by_name.setdefault(Path(ref).name, set()).add(key)
    for t in _by_role(packet, "evidence"):
        if t.get("header") != EVIDENCE_HEADER:
            errors.append("Evidence: header must be " + " | ".join(EVIDENCE_HEADER))
            return backing
        ids: dict[str, str] = {}
        for i, row in enumerate(_rows(t)):
            if len(row) != len(EVIDENCE_HEADER):
                continue
            where = f"Evidence row {i + 1}"
            eid, key = _text(row[0]), _text(row[1])
            if not EVIDENCE_ID_RE.match(eid):
                errors.append(f"{where}: Evidence ID must look like E01")
            elif eid in ids:
                errors.append(f"{where}: duplicate Evidence ID {eid}")
            ids[eid] = key
            if key not in cases:
                errors.append(f"{where}: unknown case key {key}")
            for ci in (2, 3, 4, 11, 12):
                if not _text(row[ci]):
                    errors.append(f"{where}: '{EVIDENCE_HEADER[ci]}' is blank")
            usable_text = _usable_answer(row[4])
            if _text(row[4]) in MARKERS:
                errors.append(f"{where}: Evidence text is a missingness marker, not evidence")
            elif not usable_text:
                errors.append(f"{where}: Evidence text '{_text(row[4])}' is not evidence")
            rep, origin = _text(row[8]), _text(row[5])
            source = _text(row[2])
            basename = Path(source).name
            owner = owners.get(source) or owners.get(basename)
            if owner is None and source == basename and len(by_name.get(basename, ())) == 1:
                owner = next(iter(by_name[basename]))
            if owner is not None and owner != key:
                errors.append(f"{where} ({eid}): Source '{source}' belongs to {owner}, not {key}")
            if rep in {"verbatim", "normalized_verbatim"} and origin in {"annotation", "observed"}:
                errors.append(f"{where}: a {rep} row must be participant speech (Origin spontaneous or prompted); "
                              f"an {origin} line is copied as observed_description")
            if _text(row[4])[:1] in {'"', "\u201c"} and rep in REPRESENTATIONS - {"verbatim", "normalized_verbatim"}:
                errors.append(f"{where}: quotation marks mean verbatim participant speech; {rep} text is written without them")
            checks = ((5, ORIGINS, "Origin"), (6, ATTRIBUTIONS, "Attribution"), (7, CLAIM_STATUSES, "Claim status"),
                      (8, REPRESENTATIONS, "Representation"), (10, LOVE_PAIN, "Love / Pain"))
            for ci, allowed, label in checks:
                if _text(row[ci]) not in allowed:
                    errors.append(f"{where}: {label} must be one of " + ", ".join(sorted(allowed)))
            for raw_token in re.split(r"[,;\s]+", _text(row[9])):
                token = raw_token.strip(".()[]")
                counter = token.startswith("counter:")
                code = token[len("counter:"):] if counter else token
                # A token is a code reference when it is a known code, or looks like one (has an underscore).
                if CODE_RE.match(code) and (code in codes or "_" in code):
                    if code not in codes:
                        errors.append(f"{where}: code {code} is not in Case Coding")
                    if not counter and usable_text:
                        backing[(key, code)] = backing.get((key, code), 0) + 1
        _check_evidence_locators(packet, ids, errors)
    return backing


def _check_evidence_locators(packet: Mapping[str, Any], ids: Mapping[str, str], errors: list[str]) -> None:
    for cc in _by_role(packet, "case_coding"):
        header = cc.get("header")
        if not isinstance(header, list) or "Evidence locator" not in header:
            continue
        ci = header.index("Evidence locator")
        for row in _rows(cc):
            if len(row) != len(header):
                continue
            key = _text(row[0])
            for eid in LOCATOR_EVIDENCE_RE.findall(_text(row[ci])):
                if eid not in ids:
                    errors.append(f"Case Coding {key}: Evidence locator cites unknown Evidence ID {eid}")
                elif ids[eid] != key:
                    errors.append(f"Case Coding {key}: Evidence locator {eid} belongs to {ids[eid]}, not {key}")


def _check_yes_has_evidence(packet: Mapping[str, Any], backing: Mapping[tuple[str, str], int],
                            cases: Mapping[str, Mapping[str, Any]], errors: list[str]) -> None:
    has_evidence_tab = bool(_by_role(packet, "evidence"))
    declared = _declared_blocks(packet)
    flagged: set[str] = set()
    for cc in _by_role(packet, "case_coding"):
        header = [str(h) for h in cc.get("header", [])]
        locator_col = header.index("Evidence locator") if "Evidence locator" in header else None
        code_cols = _code_columns(header)
        for row in _rows(cc):
            if len(row) != len(header):
                continue
            key = _text(row[0])
            for ci in code_cols:
                if _text(row[ci]) != "Yes":
                    continue
                if has_evidence_tab:
                    if not backing.get((key, header[ci])):
                        errors.append(f"Case Coding {key}: {header[ci]} is Yes without evidence on the Evidence tab")
                    continue
                code = header[ci]
                code_blocks = declared.get(code, [])
                if not code_blocks:
                    if code not in flagged:
                        errors.append(f"Codebook {code}: without an Evidence tab, Evidence and prompting must declare the code's Blocks (e.g. 'Blocks: Q4')")
                        flagged.add(code)
                    continue
                blocks = cases.get(key, {}).get("blocks", {})
                locator = _text(row[locator_col]) if locator_col is not None else ""
                answered = [b for b in LOCATOR_BLOCK_RE.findall(locator) if b in code_blocks and _usable_answer(blocks.get(b))]
                if not answered:
                    errors.append(
                        f"Case Coding {key}: {code} is Yes but the Evidence locator points at no usable answer "
                        f"in one of {code}'s blocks ({', '.join(code_blocks)})"
                    )


def _usable_by_group(packet: Mapping[str, Any]) -> dict[str, set[str]]:
    """Case Coding keys per group whose QA flag is not EXCLUDE (the usable cases)."""
    usable: dict[str, set[str]] = {_text(t.get("name")): set() for t in _by_role(packet, "group")}
    for cc in _by_role(packet, "case_coding"):
        header = [str(h) for h in cc.get("header", [])]
        for row in _rows(cc):
            if len(row) == len(header) and len(row) >= 4 and _text(row[-2]) != "EXCLUDE" and _text(row[1]) in usable:
                usable[_text(row[1])].add(_text(row[0]))
    return usable


def _code_values(packet: Mapping[str, Any]) -> dict[tuple[str, str], str]:
    """{(case key, code): Case Coding value}."""
    values: dict[tuple[str, str], str] = {}
    for cc in _by_role(packet, "case_coding"):
        header = [str(h) for h in cc.get("header", [])]
        code_cols = _code_columns(header)
        for row in _rows(cc):
            if len(row) == len(header):
                for ci in code_cols:
                    values[(_text(row[0]), header[ci])] = _text(row[ci])
    return values


def sheet_facts(packet: Mapping[str, Any]) -> dict[str, Any]:
    """What a findings packet may rest on: groups, usable cases, Evidence rows, support stats, choices."""
    evidence: dict[str, dict[str, Any]] = {}
    for t in _by_role(packet, "evidence"):
        if t.get("header") == EVIDENCE_HEADER:
            for row in _rows(t):
                if len(row) == len(EVIDENCE_HEADER):
                    tokens = (x.strip(".()[]") for x in re.split(r"[,;\s]+", _text(row[9])))
                    tokens = list(tokens)
                    plain = {x for x in tokens if CODE_RE.match(x)}
                    counter = {x[len("counter:"):] for x in tokens if x.startswith("counter:") and CODE_RE.match(x[len("counter:"):])}
                    evidence[_text(row[0])] = {"case": _text(row[1]), "text": _text(row[4]), "source": _text(row[2]),
                                               "locator": _text(row[3]), "codes": plain | counter, "plain": plain,
                                               "origin": _text(row[5]), "representation": _text(row[8]),
                                               "attribution": _text(row[6]), "claim_status": _text(row[7]),
                                               "usable": _usable_answer(row[4])}
    cases = _check_groups(packet, [])
    choices = _code_choices(packet)
    return {
        "groups": [_text(t.get("name")) for t in _by_role(packet, "group")],
        "usable": _usable_by_group(packet),
        "evidence": evidence,
        "support": _support_table(packet, cases, choices),
        "choices": choices,
        "case_group": {k: v["group"] for k, v in cases.items()},
        "values": _code_values(packet),
        "blocks": {k: v["blocks"] for k, v in cases.items()},
        "declared_blocks": _declared_blocks(packet),
    }


def lint_sheet(packet: Any) -> SheetResult:
    """Check draft structure only. Success does not authorize readiness or publication."""
    result = SheetResult()
    errors = result.errors
    if not isinstance(packet, Mapping):
        errors.append("packet must be a JSON object")
        return result
    _check_packet_fields(packet, errors)
    _check_tabs_shape(packet, errors)
    groups = [_text(t.get("name")) for t in _by_role(packet, "group")]
    _pii_scan(packet, errors)
    _check_start_here(packet, groups, errors)
    cases = _check_groups(packet, errors)
    _check_question_map(packet, errors)
    codes, choices = _check_case_coding(packet, cases, errors)
    _check_codebook(packet, groups, codes, choices, cases, errors)
    _check_decision_audit(packet, errors)
    eligible = set().union(*_usable_by_group(packet).values()) if groups else set()
    _check_cohort(packet, cases, eligible, groups, errors)
    backing = _check_evidence(packet, cases, codes, errors)
    _check_yes_has_evidence(packet, backing, cases, errors)
    evidence_rows = sum(len(_rows(t)) for t in _by_role(packet, "evidence"))
    cc_rows = sum(len(_rows(t)) for t in _by_role(packet, "case_coding"))
    result.counts = {
        "tabs": len(_tabs(packet)),
        "group_tabs": len(groups),
        "group_records": len(cases),
        "cases_coded": cc_rows,
        "codes": len(codes),
        "evidence_items": evidence_rows,
    }
    return result


def validate_sheet(packet: Any) -> SheetResult:
    """Operational Sheet validation: structure and independently pinned source integrity."""
    from source_contract import source_errors
    result = lint_sheet(packet)
    if result.ok:
        result.errors.extend(source_errors(packet))
    return result


def fill_support(packet: Mapping[str, Any]) -> dict[str, Any]:
    """Recompute support on a copy, excluding unusable branches; refuse ambiguous code columns."""
    out = copy.deepcopy(dict(packet))
    groups = [_text(t.get("name")) for t in _by_role(out, "group")]
    code_choices = _code_choices(out)
    errors: list[str] = []
    stats = _support_table(out, _check_groups(out, []), code_choices, errors)
    if errors:
        raise ValueError("; ".join(errors))
    for t in _by_role(out, "codebook"):
        for row in _rows(t):
            if len(row) < len(CODEBOOK_START) + len(groups) + 1:
                continue
            code = _text(row[0])
            choices = code_choices[code]
            for gi, g in enumerate(groups):
                ci = len(CODEBOOK_START) + gi
                s = stats.get((code, g), {"base": 0, "yes": 0, "choices": {}})
                if s["base"] == 0:
                    row[ci] = "n/a"
                elif choices:
                    parts = [f"{c} {s['choices'][c]}" for c in choices if s["choices"].get(c)]
                    row[ci] = f"base {s['base']}" + (": " + ", ".join(parts) if parts else "")
                else:
                    old = _text(row[ci])
                    match = COUNT_RE.match(old)
                    note = old[match.end():] if match else ""
                    row[ci] = f"{s['yes']} of {s['base']}{note}"
    return out


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Validate a coded-sheet packet or recompute its Codebook support cells.")
    sub = parser.add_subparsers(dest="command", required=True)
    validate = sub.add_parser("validate", help="check the packet against the blueprint")
    validate.add_argument("packet")
    validate.add_argument("--structure-only", action="store_true", help="lint a draft without claiming readiness")
    fill = sub.add_parser("fill-support", help="recompute Codebook support cells from Case Coding")
    fill.add_argument("packet")
    fill.add_argument("--out", help="write the updated packet here (default: print it)")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        packet = json.loads(Path(args.packet).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, ensure_ascii=False))
        return 2
    if args.command == "validate":
        result = lint_sheet(packet) if args.structure_only else validate_sheet(packet)
        print(json.dumps(result.to_dict() | {"source_verified": result.ok and not args.structure_only}, ensure_ascii=False, indent=2))
        return 0 if result.ok else 1
    try:
        updated = fill_support(packet)
    except ValueError as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, ensure_ascii=False))
        return 1
    text = json.dumps(updated, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")
        print(json.dumps(lint_sheet(updated).to_dict() | {"source_verified": False}, ensure_ascii=False, indent=2))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())

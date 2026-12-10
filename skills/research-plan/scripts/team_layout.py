#!/usr/bin/env python3
"""Build and check the research plan Google Doc in the team's research plan template design.

The design follows the team's standard research plan (gray pipe breadcrumb, dark-green serif
title, RACI with people chips, Project Plan Overview with Key Information / Project Details /
Appendix bands, a Phase x Week timeline table, and Appendix file chips). Everything it needs is
bundled here: no personal template, reference Doc, or local script is required.

  team_layout.py lint APPROVED.md --run-type real # layout failures, content-rule flags, quotes to confirm
  team_layout.py html APPROVED.md plan.html --run-type real # the import-ready HTML
  team_layout.py publish plan.html --name "Title" --folder FOLDER_ID --people people.json --run-type real [--gws PATH]
  team_layout.py verify final-doc.json APPROVED.md --people people.json --run-type real --pdf final.pdf

`publish` imports the HTML into the confirmed Drive folder, sets landscape pages, fixed column
widths and cell padding, clears stray highlight on divider lines, then replaces RACI names with
people chips (needs each person's work email in people.json; a name mapped to "" stays plain text,
with no shading, and is listed in the output) and Google file links in the Appendix with file chips.
Each chip gets the RACI line's 9pt size in the same revision-bound batch (Docs keeps a chip's size but
not a font family), Overview list items get LIST_ITEM_SPACE_PT before and after, and the body's final
empty paragraph takes no space. Last, it exports the PDF and pushes any band heading (Key Information,
Project Details, Appendix) that would end a page alone onto the next page, for at most
BAND_FIX_PASSES revision-bound passes; `verify` still judges the result. For a mock or test run it also writes the "do not cite" line into the
Doc's page footer (every page). It prints the new Doc ID and URL. `verify` re-reads the Doc and checks
the approved contents, role-specific identities, timeline bars and Appendix link types, the decision
rule under the title, and (mock/test) the page footer on every PDF page. Use the same people.json for
publish and verify; an unresolved confirmed name is not a successful verification.
"""
from __future__ import annotations

import argparse
import html as H
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from html.parser import HTMLParser
from itertools import groupby
from pathlib import Path

import page_evidence
import plan_native

OVERVIEW, TIMELINE = "# Project Plan Overview", "# Research Timeline"
BANDS = {"KEY INFORMATION": "Key Information", "PROJECT DETAILS": "Project Details", "APPENDIX": "Appendix"}
REQUIRED = ["Topic", "TL;DR Summary of findings", "Background", "Existing insights", "Objectives",
            "Key research questions", "Hypotheses", "What decisions will be made with this research?",
            "Method & approach", "What does success look like?", "Dependencies & guardrails",
            "Deliverable format", "Next steps", "Additional UXR docs", "Resources from XFN"]
APPENDIX_ROWS = ["Additional UXR docs", "Resources from XFN"]
BANNERS = ("⚠️ TEST ARTIFACT — mock inputs, not a real study. Do not use as a deliverable.",
           "⚠️ TEST RUN — real, authorized inputs, created to test the workflow. Not a stakeholder deliverable.")
RUN_BANNERS = {"mock": BANNERS[0], "test": BANNERS[1], "real": None}
# A one-line "do not cite" footer on every exported page of a mock or test plan (never a real one):
# the last line of the Markdown, the last paragraph of the HTML (and each printed page), and the
# Google Doc's page footer. It starts with neither the banner prefixes nor "TEST", on purpose.
FOOTERS = ("Demo data — do not cite. Mock inputs, not a real study.",
           "Test run — do not cite. Made to test the workflow, not a stakeholder deliverable.")
RUN_FOOTERS = {"mock": FOOTERS[0], "test": FOOTERS[1], "real": None}
FOOTER_LIKE = re.compile(r"^(?:Demo data|Test run)\b.*\bdo not cite\b", re.I)
DECISION_ROW = "What decisions will be made with this research?"
DECISION_LABEL, FALLBACK_DECISION_LABEL = plan_native.DECISION_LABELS   # "Decision rule:", "Proposed decision rule:"
# Plan-writing rules from content-rules.md (Objectives, Key research questions, Method & approach),
# flagged as FIX OR ACCEPT: the researcher may keep a deliberate exception.
MAX_OBJECTIVES = 4
VAGUE_OBJECTIVE_VERBS = ("understand", "explore")
CLOSED_QUESTION_WORDS = ("do", "does", "did", "will", "would", "can", "could", "should", "is", "are")
WONT_TELL_US = re.compile(r"^won['’]t tell us:", re.I)


def first_difference(found: str, expected: str) -> str:
    """Name the first character where a pasted line differs, e.g. an em dash turned into a comma."""
    i = next((k for k, (a, b) in enumerate(zip(found, expected)) if a != b), min(len(found), len(expected)))
    def around(text):
        return text[max(0, i - 12):i + 12]
    note = ' — its em dash "—" (U+2014) is missing; an editor or hook may have swapped it' if "—" in expected and "—" not in found else ""
    return f'character {i + 1}: found "{around(found)}", expected "{around(expected)}"{note}'


def banner_rule(mode: str) -> str:
    return (f'copy this banner exactly, right after the RACI (the dash is an em dash "—", U+2014): '
            f'{RUN_BANNERS[mode]}')


def footer_rule(mode: str) -> str:
    return (f'copy this footer exactly as the last line of the plan, as a "> " line (the dash is an em dash "—", '
            f'U+2014): {RUN_FOOTERS[mode]}')


def check_footer(lines: list[str], mode: str) -> list[str]:
    expected = RUN_FOOTERS[mode]
    marks = [line for line in lines if line in FOOTERS or FOOTER_LIKE.match(line)]
    if not expected:
        return [f"A real run has no demo-data footer; remove: {marks[0]}"] if marks else []
    body = [line for line in lines if line]
    if marks == [expected] and body and body[-1] == expected:
        return []
    if not marks:
        return [f"Missing footer for a {mode} run; {footer_rule(mode)}"]
    if len(marks) > 1:
        return [f"Duplicate footer for a {mode} run; keep one, {footer_rule(mode)}"]
    if marks[0] != expected:
        return [f"Wrong footer for a {mode} run ({first_difference(marks[0], expected)}); {footer_rule(mode)}"]
    return [f"The footer must be the last line of the plan; {footer_rule(mode)}"]


def check_banner(markdown, mode):
    """Run-type checks on the Markdown: the exact test banner after the RACI, and the exact footer."""
    expected = RUN_BANNERS[mode]
    lines = [plain(line.strip().lstrip('> ').strip()) for line in markdown.splitlines()]
    warnings = [line for line in lines if line.startswith(('⚠', 'TEST ARTIFACT', 'TEST RUN'))]
    problems = []
    if warnings != ([expected] if expected else []):
        if not expected:
            problems.append(f"A real run has no test banner; remove: {warnings[0]}")
        elif not warnings:
            problems.append(f"Missing banner for a {mode} run; {banner_rule(mode)}")
        elif len(warnings) > 1:
            problems.append(f"Duplicate banner for a {mode} run; keep one, {banner_rule(mode)}")
        else:
            problems.append(f"Wrong banner for a {mode} run ({first_difference(warnings[0], expected)}); {banner_rule(mode)}")
    elif expected:
        informed = next((i for i,l in enumerate(lines) if l.startswith('- Informed:')), -1)
        if not (informed >= 0 and OVERVIEW in lines and lines[informed+1:lines.index(OVERVIEW)] and
                [l for l in lines[informed+1:lines.index(OVERVIEW)] if l] == [expected]):
            problems.append(f"Test banner must immediately follow the RACI before Project Plan Overview; {banner_rule(mode)}")
    return problems + check_footer(lines, mode)


TIMING = re.compile(r"^(Weeks?|Days?|Months?) (\d+)(?:\s*[–-]\s*(\d+))?: (.+)$")
QUOTE = re.compile(r'"([^"]+)"|“([^”]+)”')
# Participant-facing wording written right after a "Task:" or "Probe:" label (e.g. Probe: “What did
# you expect?”) is the plan's own script text, not a source quote, so CONFIRM QUOTE skips it.
SCRIPT_LABEL = re.compile(r"(?:^|[\s(\[>-])(?:Task|Probe)(?:\s+\d+)?:\s*$", re.I)
GWS_FALLBACK = Path.home() / ".config" / "gohan" / "bin" / "gws"
PAGE_W, PAGE_H, MARGIN = 792, 612, 54          # landscape letter, 0.75in margins
OVERVIEW_COLS, TIMELINE_LABEL_COL = [150, 534], 160
GREEN, GRAY, LIGHT_GREEN, CHIP = "#003D29", "#D9D9D9", "#D9EAD3", "#E8EAED"
RACI_PT = 9                  # RACI line text size; people chips are set to the same size and font
LIST_ITEM_SPACE_PT = 10      # space before and after each list item in Overview table cells (one knob)
CELL_PAD_TOP, CELL_PAD_BOTTOM = 6, 9   # table cell padding set by layout_requests
BAND_FIX_PASSES = 3          # post-render passes that push an isolated band heading to the next page
LAYOUT_PDF = "layout-check.pdf"   # export written (and overwritten) in the private working folder
# A RACI bracket names the function only ("Design", "R&D", "Ops & Strategy"), never a team or product
# ("Product, Checkout Team").
RACI_EXTRA_WORDS = re.compile(r"[,;/]|\s[-–—]\s|\b(?:for|on|team|squad|pod)\b", re.I)
NUMBERED = re.compile(r"^\d+\.\s+")

RACI_ROLES = ("Responsible", "Accountable", "Consulted", "Informed")
ROLE = re.compile(r"^(Responsible|Accountable|Consulted|Informed):\s*(.*)$", re.S)
LIST_PREFIX = re.compile(r"^(?:-|\d+\.)\s+")
FILE_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


class LayoutError(ValueError):
    pass


def write_private(path, text: str) -> None:
    """Write a working file readable and writable by its owner only (mode 0600), also over an existing file."""
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(text)


def cells(line: str) -> list[str]:
    return [s.strip().replace(r"\|", "|") for s in re.split(r"(?<!\\)\|", line.strip()[1:-1])]


def cell_lines(value: str) -> list[str]:
    return [s.strip() for s in re.split(r"\s*<br\s*/?>\s*", value) if s.strip()]


def plain(text: str) -> str:
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    return re.sub(r"</?u>|\*\*|\*", "", text).strip()


def parse(markdown: str) -> dict:
    lines = markdown.splitlines()
    try:
        o = lines.index(OVERVIEW)
        t = lines.index(TIMELINE, o + 1)
    except ValueError as exc:
        raise LayoutError("Expected '# Project Plan Overview' then '# Research Timeline'") from exc
    pre = [s for s in lines[:o] if s.strip() and not s.lstrip().startswith("<!--")]
    title = next((s[2:].strip() for s in pre if s.startswith("# ")), "")
    crumb = next((s.strip() for s in pre if not s.startswith(("#", "-", ">", "Last updated"))), "")
    updated = next((s.strip() for s in pre if s.startswith("Last updated")), "")
    raci = [s[2:].strip() for s in pre if s.startswith("- ")]
    banner = next((plain(s.lstrip("> ").strip()) for s in pre if "⚠️" in s), None)
    rows, band = [], ""
    for s in lines[o + 1:t]:
        if not s.strip().startswith("|"):
            continue
        pair = cells(s)
        label = pair[0].strip("*").strip()
        if re.fullmatch(r":?-{3,}:?", label) or label == "Section / element":
            continue
        if label in BANDS:
            band = label
            continue
        if len(pair) != 2:
            raise LayoutError(f"Overview row needs two cells: {label}")
        rows.append({"band": band, "label": label, "lines": cell_lines(pair[1])})
    milestones, note = [], ""
    for s in lines[t + 1:]:
        if s.strip().startswith("|"):
            pair = cells(s)
            if pair[0] == "Timing" or re.fullmatch(r":?-{3,}:?", pair[0]):
                continue
            milestones.append({"label": pair[0], "text": pair[1] if len(pair) > 1 else ""})
        elif s.strip().startswith("*") and s.strip().endswith("*"):
            note = s.strip().strip("*").strip()
    footer = next((plain(s.lstrip("> ").strip()) for s in reversed(lines) if plain(s.lstrip("> ").strip()) in FOOTERS), None)
    decision, label = decision_item(rows)
    return {"crumb": crumb, "title": title, "updated": updated, "raci": raci, "banner": banner,
            "rows": rows, "milestones": milestones, "note": note, "footer": footer, "decision": decision,
            "decision_label": label,
            "decision_text": f"{label} {norm(approved_text(decision))}" if decision else None}


def decision_item(rows: list[dict]) -> tuple[str | None, str | None]:
    """The line shown under the title, always approved wording from the decision row, never new text.

    The row's 'Proposed definitions' bullet (advance / revise / retest, in the study's own terms) is
    labeled "Decision rule:"; without one, the row's first bullet is labeled "Proposed decision rule:"."""
    row = next((r for r in rows if r["label"] == DECISION_ROW), None)
    # A row left as [TBD — fill in] (nothing approved on the review page) is no decision: no line under the title.
    lines = [LIST_PREFIX.sub("", line) for line in items(row)] if row else []
    lines = [line for line in lines if not is_tbd(approved_text(line).strip())]
    rule = next((line for line in lines if plain(line).lower().startswith("proposed definitions")), None)
    if rule:
        return rule, DECISION_LABEL
    return (lines[0], FALLBACK_DECISION_LABEL) if lines else (None, None)


def items(row: dict) -> list[str]:
    return [l for l in row["lines"] if not is_subhead(l)]


def is_subhead(line: str) -> bool:
    return bool(re.fullmatch(r"(<u>)?\*\*[^*]+\*\*(</u>)?", line.strip()))


def lint(markdown: str, run_type: str | None = None) -> tuple[list[str], list[str], list[str]]:
    p = parse(markdown)
    failures, flags, quotes = check_banner(markdown, run_type) if run_type else [], [], []
    labels = [r["label"] for r in p["rows"]]
    for label in REQUIRED:
        if label not in labels:
            failures.append(f"Missing overview row: {label}")
    for label in labels:
        if labels.count(label) > 1:
            failures.append(f"Duplicate overview row: {label}")
    if not p["crumb"] or "|" not in p["crumb"]:
        failures.append("Breadcrumb must use the team format: 'Area | Topic Research Project Plan | Quarter Year'")
    if not p["title"]:
        failures.append("Missing title line ('# …')")
    roles = [plain(r).split(":")[0] for r in p["raci"]]
    if tuple(roles) != RACI_ROLES:
        failures.append("RACI must list Responsible, Accountable, Consulted, Informed in that order")
    for line in p["raci"]:
        try:
            flags.extend(raci_grouping_flags(*raci_parts(line)))
        except LayoutError as exc:
            failures.append(str(exc))
    if p["banner"] and p["banner"] not in BANNERS:
        failures.append("Unrecognized warning banner; copy one of these exactly (the dash is an em dash \"—\", U+2014): "
                        + " or ".join(BANNERS))
    if len(p["milestones"]) != 4:
        failures.append(f"Research Timeline needs 4 phases; found {len(p['milestones'])}")
    for m in p["milestones"]:
        if not m["text"].strip():
            failures.append("Each timeline phase needs an approved milestone sentence")
        if not TIMING.match(m["label"]):
            failures.append(f"Timeline label must start with its timing, e.g. 'Week 1: Setup & launch': {m['label']!r}")
    rows = {r["label"]: r for r in p["rows"]}
    if "Background" in rows:
        bg = items(rows["Background"])
        if not 3 <= len(bg) <= 6:
            flags.append(f"Background has {len(bg)} bullets; the rule is 3–6.")
        why = [b for b in bg if plain(b).lstrip("- ").lower().startswith("why now")]
        if not why:
            flags.append("Background needs a Why now bullet: '<u>Why now:</u> … <u>Strategic fit:</u> …' (use [TBD — fill in] when no source names it).")
        elif "Strategic fit" not in why[0]:
            flags.append("The Why now bullet must include Strategic fit — the priority a source names, or [TBD — fill in].")
    if "Hypotheses" in rows:
        hyps = items(rows["Hypotheses"])
        if not (len(hyps) == 1 and "No hypotheses confirmed at planning time" in hyps[0]):
            for h in hyps:
                if "(Researcher hypothesis" not in h and "(Stakeholder assumption" not in h:
                    flags.append(f"Hypothesis has no origin label: {plain(h)[:90]!r}")
    if "Objectives" in rows:
        objectives = items(rows["Objectives"])
        if len(objectives) > MAX_OBJECTIVES:
            flags.append(f"Objectives has {len(objectives)} items; at most four fit one study. Split the study or defer the weakest objective.")
        for o in objectives:
            words = plain(LIST_PREFIX.sub("", o)).split()
            lead = [w.strip(",:;.").lower() for w in words[:2]]
            vague = lead[:1] if lead[:1] and lead[0] in VAGUE_OBJECTIVE_VERBS else (
                lead if len(lead) == 2 and lead[0] == "to" and lead[1] in VAGUE_OBJECTIVE_VERBS else None)
            if vague:
                flags.append(f"Objective starts with {' '.join(words[:len(vague)])!r}; lead with an output verb (identify, evaluate, compare, "
                             f"describe, quantify or prioritize) and the decision it serves: {plain(o)[:90]!r}")
    if "Key research questions" in rows:
        for q in items(rows["Key research questions"]):
            words = plain(LIST_PREFIX.sub("", q)).split()
            if words and words[0].strip(",:;.").lower() in CLOSED_QUESTION_WORDS:
                flags.append(f"Key research question uses closed wording ({words[0]!r} invites a yes or no); reword it "
                             f"with what, how, where, when or why: {plain(q)[:90]!r}")
    if "Method & approach" in rows:
        method = [plain(LIST_PREFIX.sub("", l)) for l in items(rows["Method & approach"])]
        if not any(WONT_TELL_US.match(l) for l in method):
            flags.append("Method & approach needs a closing bullet that starts '<u>Won't tell us:</u>' and names the method's main blind spot.")
        elif not WONT_TELL_US.match(method[-1]):
            flags.append("Method & approach: the '<u>Won't tell us:</u>' line must be the closing bullet, after every method bullet.")
    for label in ("Existing insights", "Objectives", "Key research questions"):
        if label in rows and any("**" in l for l in items(rows[label])):
            flags.append(f"{label}: no bold inside this row (team template style); underline a lead-in instead.")
    for r in p["rows"]:
        if any(NUMBERED.match(l) for l in r["lines"]):
            flags.append(f"{r['label']}: use bullets ('- '), not numbers (team template style).")
    for label in APPENDIX_ROWS:
        if label in rows and not rows[label]["lines"]:
            failures.append(f"{label}: use a TBD placeholder when there are no links")
        for line in rows.get(label, {"lines": []})["lines"]:
            value = LIST_PREFIX.sub("", line)
            if not FILE_LINK.search(value) and not is_tbd(approved_text(value)):
                failures.append(f"{label}: every item must be a link or a TBD placeholder: {plain(value)[:80]!r}")
    for r in p["rows"]:
        for l in r["lines"]:
            for mt in QUOTE.finditer(l):
                q = mt.group(1) or mt.group(2)
                if SCRIPT_LABEL.search(plain(l[:mt.start()]).rstrip("_")):
                    continue                 # Task:/Probe: wording is the plan's own script, not a quote
                if len(q.split()) >= 4:
                    quotes.append(f"{r['label']}: “{q}”")
    return failures, flags, quotes


def inline(text: str) -> str:
    out = H.escape(text, quote=False)
    out = out.replace("&lt;u&gt;", "<u>").replace("&lt;/u&gt;", "</u>")
    out = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", lambda m: f'<a href="{H.escape(H.unescape(m[2]))}">{m[1]}</a>', out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    out = re.sub(r"(?<![*\w])\*(?!\s)(.+?)(?<!\s)\*(?![*\w])", r"<i>\1</i>", out)
    return out


def google_file(url: str) -> bool:
    return bool(re.match(r"https://(docs|drive)\.google\.com/", url))


def appendix_item(text: str) -> str:
    m = FILE_LINK.fullmatch(text.strip().removesuffix("."))
    if m and google_file(m[2]):
        return f'<span class="chip"><a class="lk" href="{H.escape(m[2])}">{inline(m[1])}</a></span>'
    if m:
        return f'<a class="ext" href="{H.escape(m[2])}">{inline(m[1])}</a>'
    return inline(text)


def is_tbd(text: str) -> bool:
    return bool(re.match(r"^TBD\b", text, re.I) or re.fullmatch(r"\[TBD(?:\s*[-—–:]\s*[^\[\]]+)?\]", text, re.I))


def raci_parts(line: str) -> tuple[str, list[tuple[str, str]]]:
    """A role contains comma-separated entries with optional parenthesized team labels."""
    match = ROLE.fullmatch(re.sub(r"^\*\*(\w+:)\*\*", r"\1", line).strip())
    if not match:
        raise LayoutError("Unrecognized RACI role; use a role label followed by a colon")
    entries = []
    for item in re.split(r",(?![^()]*\))", match[2]):
        entry = re.fullmatch(r"([^()]+?)(?:\s*\(([^()]*)\))?", item.strip())
        if not entry or not entry[1].strip():
            raise LayoutError(f"RACI {match[1]}: use a person or [TBD — fill in] in each entry")
        entries.append((entry[1].strip(), f" ({entry[2]})" if entry[2] is not None else ""))
    return match[1], entries


def raci_grouping_flags(role: str, entries: list[tuple[str, str]]) -> list[str]:
    """Team template RACI style: people who share a function are grouped and the function is written
    once, in brackets after the group's last name, function name only: 'A, B (Product)'."""
    flags = []
    for (a, team_a), (b, team_b) in zip(entries, entries[1:]):
        if team_a and team_a == team_b and not (is_tbd(a) or is_tbd(b)):
            flags.append(f"RACI {role}: '{team_a.strip()}' is repeated after {a} and {b}; write the function once, "
                         f"after the group's last name: '{a}, {b}{team_b}'.")
    for name, team in entries:
        words = team.strip()[1:-1].strip() if team else ""
        if words and not is_tbd(name) and (RACI_EXTRA_WORDS.search(words) or len(words.split()) > 3):
            flags.append(f"RACI {role}: the brackets after {name} hold more than a function name ({team.strip()}); "
                         "write the function only, e.g. '(Product)' or '(Design)', with no team or product names.")
    return flags


def raci_line(text: str) -> str:
    role, entries = raci_parts(text)
    def item(name, team):
        label = H.escape(name)
        if not is_tbd(name):
            label = f'<span class="chip">{label}</span>'
        return label + H.escape(team)
    return f"<b>{role}:</b> " + ", ".join(item(*entry) for entry in entries)


def cell_html(row: dict) -> str:
    out, mode = [], None
    is_appendix = row["label"] in APPENDIX_ROWS
    first = True
    for line in row["lines"]:
        if is_subhead(line):
            if mode:
                out.append(f"</{mode}>"); mode = None
            cls = "scope" if line.startswith("<u>") else ("sub" if first else "sub2")
            out.append(f'<p class="{cls}">{H.escape(plain(line))}</p>')
        else:
            m = re.match(r"^(?:-|\d+\.)\s+(.*)$", line)
            if m:
                want = "ul"   # bullets everywhere, Objectives included (team template)
                if mode != want:
                    if mode:
                        out.append(f"</{mode}>")
                    out.append(f"<{want}>"); mode = want
                out.append("<li>" + (appendix_item(m[1]) if is_appendix else inline(m[1])) + "</li>")
            else:
                if mode:
                    out.append(f"</{mode}>"); mode = None
                out.append(f"<p>{appendix_item(line) if is_appendix else inline(line)}</p>")
        first = False
    if mode:
        out.append(f"</{mode}>")
    return "".join(out)


CSS = f"""body{{font-family:'DM Sans';font-size:10pt;color:#000}}p{{margin:0}}
.crumb{{font-family:'DM Serif Display';font-size:13pt;color:#666666;margin-bottom:6pt}}
.title{{font-family:'DM Serif Display';font-size:24pt;color:{GREEN};margin-bottom:8pt}}
.updated{{font-size:9pt;margin-bottom:6pt}}.raci li{{font-size:{RACI_PT}pt}}.chip{{background-color:{CHIP}}}
h2{{font-family:'DM Serif Display';font-size:18pt;font-weight:normal;color:#000;margin-top:16pt;margin-bottom:12pt}}
table{{border-collapse:collapse}}td{{border:1px solid #000;vertical-align:top;padding:6pt;font-family:'DM Sans';font-size:10pt}}
.gh{{background:{GREEN};color:#fff;font-weight:bold}}.ph{{background:{GRAY};font-weight:bold}}.on{{background:{LIGHT_GREEN}}}
.lab{{font-weight:bold}}.band{{background:{GREEN};color:#fff;font-family:'DM Serif Display';font-size:15pt}}
.sub{{font-weight:bold}}.sub2{{font-weight:bold;margin-top:10pt}}.scope{{font-weight:bold;text-decoration:underline}}
.note{{font-style:italic;font-size:9pt;margin-top:4pt}}ul,ol{{margin:0}}a.lk{{color:#000;text-decoration:none}}
a.ext{{color:#1155CC;text-decoration:underline}}.decision{{font-size:10pt;margin-bottom:6pt}}
.demo{{font-style:italic;font-size:8pt;color:#666666;margin-top:14pt}}"""


def weeks(milestones: list[dict]) -> tuple[str, list[int], list[tuple[str, set[int], str]]]:
    unit, phases, columns = "Week", [], set()
    for k, m in enumerate(milestones, 1):
        g = TIMING.match(m["label"])
        if not g:
            raise LayoutError(f"Timeline label must start with its timing: {m['label']!r}")
        unit = g[1].rstrip("s")
        span = set(range(int(g[2]), int(g[3] or g[2]) + 1))
        if not span:
            raise LayoutError("Timeline period range must not run backwards")
        columns |= span
        phases.append((f"Phase {k}: {g[4]}", span, m["text"]))
    return unit, sorted(columns), phases


def to_html(markdown: str) -> str:
    p = parse(markdown)
    unit, cols, phases = weeks(p["milestones"])
    out = [f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>",
           f'<p class="crumb">{H.escape(p["crumb"])}</p>', f'<p class="title">{H.escape(p["title"])}</p>']
    if p["decision"]:
        out.append(f'<p class="decision"><b>{p["decision_label"]}</b> {inline(p["decision"])}</p>')
    out += [f'<p class="updated">{H.escape(p["updated"])}</p>', '<ul class="raci">']
    out += [f"<li>{raci_line(r)}</li>" for r in p["raci"]] + ["</ul>"]
    if p["banner"]:
        out.append(f'<p style="margin-top:10pt;margin-bottom:6pt"><span style="background-color:#FFF2CC;color:#7F6000;font-weight:bold">{H.escape(p["banner"])}</span></p>')
    out.append("<hr><h2>Project Plan Overview</h2><table>")
    band = ""
    main = [r for r in p["rows"] if r["band"] != "APPENDIX" and r["label"] != "Timeline"]
    for r in main:
        if r["band"] != band and r["band"]:
            band = r["band"]
            out.append(f'<tr><td class="band" colspan="2">{BANDS[band]}</td></tr>')
        out.append(f'<tr><td class="lab">{H.escape(r["label"])}</td><td>{cell_html(r)}</td></tr>')
    out.append("</table><hr><h2>Research Timeline</h2><table>")
    out.append('<tr><td class="gh">Phase</td>' + "".join(f'<td class="gh">{unit} {c}</td>' for c in cols) + "</tr>")
    for name, span, text in phases:
        first = min(span)
        out.append(f'<tr><td class="ph">{H.escape(name)}</td>' + "".join(
            f'<td class="on">{inline(text) if c == first else ""}</td>' if c in span else "<td></td>" for c in cols) + "</tr>")
    out.append("</table>")
    note = (p["note"] + " " if p["note"] else "") + "Green = target dates."
    out.append(f'<p class="note">Note: {inline(note)}</p><p style="margin-top:14pt"> </p><table>')
    out.append('<tr><td class="band" colspan="2">Appendix</td></tr>')
    for r in [r for r in p["rows"] if r["band"] == "APPENDIX"]:
        out.append(f'<tr><td class="lab">{H.escape(r["label"])}</td><td>{cell_html(r)}</td></tr>')
    out.append("</table>")
    if p["footer"]:
        # Last paragraph on screen; every printed page through the page margin box. publish moves it
        # into the Google Doc's own page footer.
        out[0] = out[0].replace("</style>", "@page{@bottom-center{content:" + json.dumps(p["footer"], ensure_ascii=False)
                                + ";font-family:'DM Sans';font-style:italic;font-size:8pt;color:#666666}}</style>")
        out.append(f'<p class="demo">{H.escape(p["footer"])}</p>')
    out.append("</body></html>")
    return "\n".join(out)


def resolve_gws(explicit: str | None) -> str:
    for c in ([explicit] if explicit is not None else [shutil.which("gws"), str(GWS_FALLBACK)]):
        if c:
            path = Path(c).expanduser().absolute()  # preserve a symlink launcher’s invocation name
            if path.is_file() and os.access(path, os.X_OK):
                return str(path)
    raise LayoutError("gws not found on PATH or at ~/.config/gohan/bin/gws; pass --gws PATH")


def gws(binary: str, *args: str, body: dict | None = None, cwd: str | None = None) -> dict:
    cmd = [binary, *args] + (["--json", json.dumps(body)] if body is not None else [])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180, cwd=cwd or os.getcwd())
    if r.returncode:
        raise LayoutError("gws failed: " + r.stderr.strip()[-400:])
    return json.loads(r.stdout[r.stdout.index("{"):]) if "{" in r.stdout else {}


def pt(m: float) -> dict:
    return {"magnitude": m, "unit": "PT"}


def layout_requests(doc: dict) -> list[dict]:
    c = doc["body"]["content"]
    reqs = [{"updateDocumentStyle": {"documentStyle": {"pageSize": {"width": pt(PAGE_W), "height": pt(PAGE_H)},
             "marginTop": pt(MARGIN), "marginBottom": pt(MARGIN), "marginLeft": pt(MARGIN), "marginRight": pt(MARGIN)},
             "fields": "pageSize,marginTop,marginBottom,marginLeft,marginRight"}}]
    usable = PAGE_W - 2 * MARGIN
    for t in [e for e in c if "table" in e]:
        n, rows = t["table"]["columns"], t["table"]["rows"]
        widths = OVERVIEW_COLS if n == 2 else [TIMELINE_LABEL_COL] + [(usable - TIMELINE_LABEL_COL) / (n - 1)] * (n - 1)
        reqs.append({"updateTableRowStyle": {"tableStartLocation": {"index": t["startIndex"]},
                     "tableRowStyle": {"preventOverflow": True}, "fields": "preventOverflow"}})
        for i, w in enumerate(widths):
            reqs.append({"updateTableColumnProperties": {"tableStartLocation": {"index": t["startIndex"]}, "columnIndices": [i],
                         "tableColumnProperties": {"widthType": "FIXED_WIDTH", "width": pt(w)}, "fields": "widthType,width"}})
        reqs.append({"updateTableCellStyle": {"tableRange": {"tableCellLocation": {"tableStartLocation": {"index": t["startIndex"]},
                     "rowIndex": 0, "columnIndex": 0}, "rowSpan": rows, "columnSpan": n},
                     "tableCellStyle": {"paddingTop": pt(6), "paddingBottom": pt(9), "paddingLeft": pt(6), "paddingRight": pt(6)},
                     "fields": "paddingTop,paddingBottom,paddingLeft,paddingRight"}})
    reqs.extend(list_spacing_requests(doc))
    reqs.extend(raci_unshade_requests(doc))
    for e in c:
        para = e.get("paragraph")
        if para and any("horizontalRule" in x for x in para["elements"]):
            reqs.append({"updateTextStyle": {"range": {"startIndex": e["startIndex"], "endIndex": e["endIndex"]},
                         "textStyle": {}, "fields": "backgroundColor"}})
    reqs.extend(plan_native.style_requests(doc))
    return reqs


def raci_paragraphs(doc: dict):
    """The four RACI role paragraphs (before the first table)."""
    for e in doc.get("body", {}).get("content", []):
        if "table" in e:
            return
        els = e.get("paragraph", {}).get("elements", [])
        if els and ROLE.fullmatch(norm(native_text(els))):
            yield e


def raci_unshade_requests(doc: dict) -> list[dict]:
    """The HTML marks each name with a light gray chip background so the import keeps its range. A name
    that becomes a chip loses it; a plain-text name ("" in people.json) must not keep it. Clear the
    background on the whole RACI line, before chips are inserted (they inherit the cleared style)."""
    return [{"updateTextStyle": {"range": {"startIndex": e["startIndex"], "endIndex": e["endIndex"] - 1},
             "textStyle": {}, "fields": "backgroundColor"}}
            for e in raci_paragraphs(doc) if "startIndex" in e and "endIndex" in e]


def overview_table(doc: dict) -> dict | None:
    """The Project Plan Overview table: the first of the Doc's tables."""
    return next((e["table"] for e in doc.get("body", {}).get("content", []) if "table" in e), None)


def overview_list_items(doc: dict):
    """Each list-item paragraph element in the Overview table's value (second) column."""
    table = overview_table(doc)
    for row in (table or {}).get("tableRows", []):
        cells_ = row.get("tableCells", [])
        for node in (cells_[1].get("content", []) if len(cells_) == 2 else []):
            if "paragraph" in node and "bullet" in node["paragraph"]:
                yield node


def list_spacing_requests(doc: dict) -> list[dict]:
    """Docs' "Add space before/after list item" for every list item in the Overview table cells."""
    return [{"updateParagraphStyle": {"range": {"startIndex": n["startIndex"], "endIndex": n["endIndex"]},
             "paragraphStyle": {"spaceAbove": pt(LIST_ITEM_SPACE_PT), "spaceBelow": pt(LIST_ITEM_SPACE_PT),
                                # Docs collapses spacing between items of one list unless this is set
                                # (the "Add space before/after list item" option in the Docs menu).
                                "spacingMode": "NEVER_COLLAPSE"},
             "fields": "spaceAbove,spaceBelow,spacingMode"}} for n in overview_list_items(doc)]


def list_spacing_problems(doc: dict, expect_lists: bool = False) -> list[str]:
    found = list(overview_list_items(doc))
    if expect_lists and not found:
        return ["Overview: the approved rows have list items, but the Doc shows none as a list"]
    bad = [n for n in found if any(
        n["paragraph"].get("paragraphStyle", {}).get(side, {}).get("magnitude") != LIST_ITEM_SPACE_PT
        for side in ("spaceAbove", "spaceBelow"))
        or n["paragraph"].get("paragraphStyle", {}).get("spacingMode") != "NEVER_COLLAPSE"]
    return [f"Overview: {len(bad)} list item(s) lack {LIST_ITEM_SPACE_PT}pt space before and after "
            "(with spacing kept between list items)"] if bad else []


def line_size(doc: dict, paragraph: dict) -> float | None:
    """The point size a paragraph's own text renders in (explicit or inherited from its named style)."""
    return next((st.get("fontSize", {}).get("magnitude") for _, st in plan_native.effective_runs(doc, paragraph)
                 if st.get("fontSize", {}).get("magnitude")), None)


def line_font(doc: dict, paragraph: dict) -> str:
    """The font family a paragraph's own text renders in (explicit or inherited from its named style)."""
    return next((st.get("weightedFontFamily", {}).get("fontFamily") for _, st in plan_native.effective_runs(doc, paragraph)
                 if st.get("weightedFontFamily", {}).get("fontFamily")), plan_native.SANS)


def chip_style_problems(doc: dict, paragraph: dict, role: str) -> list[str]:
    """Each chip is RACI_PT; its font is unset (Docs ignores a family on person chips, like the team
    template's own chips) or the line's own font. Plain text on the line carries no shading."""
    family, line_pt, problems = line_font(doc, paragraph), line_size(doc, paragraph), []
    if line_pt != RACI_PT:
        problems.append(f"RACI {role}: the line is {line_pt or 'unset'}pt; it must be {RACI_PT}pt")
    for x in paragraph.get("elements", []):
        if "person" in x:
            style = x["person"].get("textStyle", {})
            size = style.get("fontSize", {}).get("magnitude")
            font = style.get("weightedFontFamily", {}).get("fontFamily")
            if size != line_pt or font not in (None, family):
                problems.append(f"RACI {role}: a people chip is {size or 'unset'}pt {font or 'unset font'}; it must match the "
                                f"line's {line_pt or 'unset'}pt size, in the line's font ({family}) or with no font set")
                break
    for x in paragraph.get("elements", []):
        shade = x.get("textRun", {}).get("textStyle", {}).get("backgroundColor", {}).get("color")
        if shade and x["textRun"].get("content", "").strip():
            problems.append(f"RACI {role}: plain text is shaded like a chip ({plain(x['textRun']['content']).strip()!r}); "
                            "a name left as plain text has no background, like [TBD — fill in]")
            break
    return problems


def walk_runs(content: list):
    for e in content:
        if "paragraph" in e:
            for x in e["paragraph"]["elements"]:
                yield e, x
        if "tableOfContents" in e:
            yield from walk_runs(e["tableOfContents"].get("content", []))
        if "table" in e:
            for row in e["table"]["tableRows"]:
                for cell in row["tableCells"]:
                    yield from walk_runs(cell["content"])


def valid_email(value) -> bool:
    return isinstance(value, str) and bool(re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", value.strip()))


def utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def chip_requests(doc: dict, people: dict[str, str], plain_names: list[str] | None = None) -> tuple[list[dict], list[str]]:
    """Replace names only in RACI paragraphs, and Google links only in Appendix value cells.

    A name mapped to "" in people.json stays plain text (appended to plain_names). Each person chip
    gets the RACI line's size (RACI_PT) right after it is inserted; Docs ignores a font family on chips."""
    ops, missing = [], []
    content = doc["body"]["content"]
    for e in content:
        if "table" in e:
            break
        els = e.get("paragraph", {}).get("elements", [])
        if not els or any("textRun" not in x for x in els):
            continue
        words = native_text(els)
        if not ROLE.fullmatch(words.strip()):
            continue
        _, entries = raci_parts(words)
        cursor = words.index(":") + 1
        for name, team in entries:
            pos = words.index(name, cursor)
            cursor = pos + len(name)
            if team:
                cursor = words.index(")", cursor) + 1
            if is_tbd(name):
                continue
            if people.get(name) == "":
                if plain_names is not None:
                    plain_names.append(name)
                continue
            if not valid_email(people.get(name)):
                missing.append(name); continue
            start = els[0]["startIndex"] + utf16_len(words[:pos])
            style = {"updateTextStyle": {"range": {"startIndex": start, "endIndex": start + 1},
                     "textStyle": {"fontSize": pt(RACI_PT)}, "fields": "fontSize"}}
            ops.append((start, start + utf16_len(name), {"insertPerson": {"personProperties": {"email": people[name].strip()}}}, style))

    tables = [e["table"] for e in content if "table" in e]
    if len(tables) == 3:
        rows = tables[-1].get("tableRows", [])
        if rows and rows[0].get("tableCells") and _cell_text(rows[0]["tableCells"][0]) == "Appendix":
            for row in rows[1:]:
                cells_ = row.get("tableCells", [])
                if len(cells_) != 2 or _cell_text(cells_[0]) not in APPENDIX_ROWS:
                    continue
                for els in paragraphs(cells_[1]):
                    for url, group in groupby(els, key=text_link_url):
                        if not url or not google_file(url):
                            continue
                        group = list(group)
                        # A style split or linked paragraph terminator must not split chips or delete the newline.
                        length = utf16_len(native_text(group).rstrip("\n"))
                        if length:
                            start = group[0]["startIndex"]
                            ops.append((start, start + length, {"insertRichLink": {"richLinkProperties": {"uri": url}}}))
    reqs = []
    # Highest index first, so each delete/insert/style triple leaves every lower index unchanged.
    for start, end, ins, *style in sorted(ops, key=lambda o: -o[0]):
        reqs.append({"deleteContentRange": {"range": {"startIndex": start, "endIndex": end}}})
        key = next(iter(ins)); ins[key]["location"] = {"index": start}; reqs.append(ins)
        reqs.extend(style)
    return reqs, missing


class RaciPreflight(HTMLParser):
    """Read the confirmed names from our generated HTML before a Drive create is attempted."""
    def __init__(self):
        super().__init__()
        self.in_list = False
        self.parts = None
        self.names = []

    def handle_starttag(self, tag, attrs):
        if tag == "ul" and "raci" in dict(attrs).get("class", "").split():
            self.in_list = True
        elif self.in_list and tag == "li":
            self.parts = []

    def handle_data(self, data):
        if self.parts is not None:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == "li" and self.parts is not None:
            _, entries = raci_parts("".join(self.parts))
            self.names.extend(name for name, _ in entries if not is_tbd(name))
            self.parts = None
        if tag == "ul":
            self.in_list = False


def check_html_banner(markup, mode):
    # Validate visible paragraph text, not stylesheet/comments or a warning elsewhere in the file.
    class Paragraphs(HTMLParser):
        def __init__(self):
            super().__init__(); self.parts = None; self.lines = []
        def handle_starttag(self, tag, attrs):
            if tag in ("li", "p", "h2"): self.parts = []
        def handle_data(self, data):
            if self.parts is not None: self.parts.append(data)
        def handle_endtag(self, tag):
            if tag in ("li", "p", "h2") and self.parts is not None:
                self.lines.append("".join(self.parts).strip()); self.parts = None
    reader = Paragraphs(); reader.feed(markup); reader.close()
    expected, footer = RUN_BANNERS[mode], RUN_FOOTERS[mode]
    warnings = [t for t in reader.lines if t.startswith(("⚠", "TEST ARTIFACT", "TEST RUN"))]
    idx = next((i for i,t in enumerate(reader.lines) if t.startswith("Informed:")), -1)
    if warnings != ([expected] if expected else []) or (expected and (idx < 0 or reader.lines[idx+1:idx+2] != [expected] or "Project Plan Overview" not in reader.lines[idx+2:])):
        rule = banner_rule(mode) if expected else "a real run has no test banner"
        raise LayoutError(f"Missing, wrong or misplaced HTML test banner ({rule}); nothing was created")
    marks = [t for t in reader.lines if t in FOOTERS or FOOTER_LIKE.match(t)]
    if marks != ([footer] if footer else []) or (footer and reader.lines[-1:] != [footer]):
        rule = f"the last paragraph must read exactly: {footer}" if footer else "a real run has no demo-data footer"
        raise LayoutError(f"Missing, wrong or misplaced HTML footer ({rule}); nothing was created")


def footer_setup_requests(doc: dict, footer: str | None) -> list[dict]:
    """Batch 1 (with the layout): one page footer on every page, and drop the HTML's body copy."""
    if not footer:
        return []
    reqs = [{"updateDocumentStyle": {"documentStyle": {"useFirstPageHeaderFooter": False, "useEvenPageHeaderFooter": False},
             "fields": "useFirstPageHeaderFooter,useEvenPageHeaderFooter"}}]
    if not doc.get("documentStyle", {}).get("defaultFooterId"):
        reqs.append({"createFooter": {"type": "DEFAULT"}})
    content = doc.get("body", {}).get("content", [])
    last = next((e for e in reversed(content) if "paragraph" in e and norm(native_text(e["paragraph"]["elements"]))), None)
    if last and norm(native_text(last["paragraph"]["elements"])) == norm(footer):
        # Keep the paragraph mark; delete only its text. It is the last body content, so no other
        # request in this batch moves.
        reqs.append({"deleteContentRange": {"range": {"startIndex": last["startIndex"], "endIndex": last["endIndex"] - 1}}})
    return reqs


def trailing_paragraph_requests(doc: dict, footer: str | None) -> list[dict]:
    """Batch 1, after footer_setup_requests: the body's final paragraph (Docs' required empty paragraph
    after the Appendix table, or the moved footer's emptied paragraph, which kept its 8pt text and 14pt
    space above) takes no space, so a table ending at a page bottom never spills a blank last page."""
    content = doc.get("body", {}).get("content", [])
    final = content[-1] if content else None
    if not final or "paragraph" not in final:
        return []
    texts = [(e, norm(native_text(e["paragraph"]["elements"]))) for e in content if "paragraph" in e]
    moved = next((e for e, t in reversed(texts) if t), None) if footer else None
    moved = moved if moved is not None and norm(native_text(moved["paragraph"]["elements"])) == norm(footer or "") else None
    if norm(native_text(final["paragraph"]["elements"])) and final is not moved:
        return []
    start = final["startIndex"]
    if moved is not None and moved is not final:
        start -= moved["endIndex"] - 1 - moved["startIndex"]   # footer_setup_requests deleted the text before it
    rng = {"startIndex": start, "endIndex": start + 1}
    return [{"updateParagraphStyle": {"range": rng, "paragraphStyle": {"spaceAbove": pt(0), "spaceBelow": pt(0), "lineSpacing": 100},
             "fields": "spaceAbove,spaceBelow,lineSpacing"}},
            {"updateTextStyle": {"range": rng, "textStyle": {"fontSize": pt(1)}, "fields": "fontSize"}}]


def band_break_requests(doc: dict, layout: list[dict], footer: str | None) -> tuple[list[dict], list[str]]:
    """Requests that push each band heading ending a page alone onto the next page, and the bands found.

    The heading's table row stays where it is in the Doc; the row just before it gets a minimum height
    so its new bottom sits half a band-row above the page's bottom margin: the band row no longer fits
    (rows never split across pages), while the row before it still does. A band that opens its table
    (Appendix) gets that space below the paragraph before the table instead. Positions come from the
    exported PDF. Only the first isolated band is fixed per pass, since moving it shifts every later
    position; the next pass re-exports and re-checks. List spacing and cell text are never touched."""
    pages_text = [[(text, font) for _, _, _, text, font in page["spans"]] for page in layout]
    bands = [(page, text) for page, text in plan_native.heading_breaks(doc, pages_text, footer) if text in plan_native.BANDS]
    style = doc.get("documentStyle", {})
    page_h = style.get("pageSize", {}).get("height", {}).get("magnitude", PAGE_H)
    bottom = page_h - style.get("marginBottom", {}).get("magnitude", MARGIN)
    label_column = style.get("marginLeft", {}).get("magnitude", MARGIN) + OVERVIEW_COLS[0]
    content = doc.get("body", {}).get("content", [])
    reqs = []
    for page, band in bands:
        sheet = layout[page - 1]
        scale = page_h / (sheet.get("height") or page_h)
        spans = [(top * scale, left * scale, height * scale, page_evidence.fingerprint(text))
                 for top, left, height, text, _ in sheet["spans"]]
        spans = [s for s in spans if s[1] < label_column and s[3]]
        key = page_evidence.fingerprint(band)
        hits = [s for s in spans if s[3] == key]
        if not hits:
            continue
        top, _, height, _ = hits[-1]
        row_top = top - CELL_PAD_TOP - 1
        target = bottom - (height + CELL_PAD_TOP + CELL_PAD_BOTTOM + 2) / 2   # new bottom of what comes before
        for k, e in enumerate(content):
            rows = e.get("table", {}).get("tableRows", [])
            at = next((i for i, r in enumerate(rows) if r.get("tableCells") and _cell_text(r["tableCells"][0]) == band), None)
            if at is None:
                continue
            if at > 0:
                label = page_evidence.fingerprint(_cell_text(rows[at - 1]["tableCells"][0]))
                above = [s for s in spans if s[0] < top and label.startswith(s[3])]
                if above:
                    height_now = target - (above[-1][0] - CELL_PAD_TOP - 1)
                    reqs.append({"updateTableRowStyle": {"tableStartLocation": {"index": e["startIndex"]}, "rowIndices": [at - 1],
                                 "tableRowStyle": {"minRowHeight": pt(round(height_now, 1))}, "fields": "minRowHeight"}})
            elif k and "paragraph" in content[k - 1]:
                before = content[k - 1]
                now = before["paragraph"].get("paragraphStyle", {}).get("spaceBelow", {}).get("magnitude", 0)
                reqs.append({"updateParagraphStyle": {"range": {"startIndex": before["startIndex"], "endIndex": before["endIndex"]},
                             "paragraphStyle": {"spaceBelow": pt(round(now + target - row_top, 1))}, "fields": "spaceBelow"}})
            break
        if reqs:
            break
    return reqs, [band for _, band in bands]


def fix_band_breaks(binary: str, doc_id: str, fetch, batch, workdir: str, footer: str | None,
                    passes: int = BAND_FIX_PASSES) -> dict:
    """Post-render pass: export the current revision's PDF, find band headings that end a page alone,
    push them to the next page with one revision-bound batch, and re-check, for at most `passes` fixes."""
    moved: list[str] = []
    for attempt in range(passes + 1):
        d = fetch()
        gws(binary, "drive", "files", "export", "--params", json.dumps({"fileId": doc_id, "mimeType": "application/pdf"}),
            "--output", LAYOUT_PDF, cwd=workdir)
        reqs, bands = band_break_requests(d, page_evidence.read_layout(Path(workdir) / LAYOUT_PDF), footer)
        if not bands or not reqs or attempt == passes:
            return {"passes": attempt, "moved": moved, "still_isolated": bands}
        batch(reqs, d["revisionId"])
        moved += bands
    return {"passes": passes, "moved": moved, "still_isolated": []}


def footer_text_requests(doc: dict, footer: str | None) -> list[dict]:
    """Batch 3: write the exact footer line into the Doc's default page footer."""
    if not footer:
        return []
    fid = doc.get("documentStyle", {}).get("defaultFooterId")
    part = doc.get("footers", {}).get(fid) if fid else None
    if part is None:
        raise LayoutError("The Doc was created but its page footer is missing; treat it as a partial document")
    content = part.get("content", [])
    if norm(" ".join(native_text(e["paragraph"]["elements"]) for e in content if "paragraph" in e)) == norm(footer):
        return []
    start = content[0].get("startIndex", 0) if content else 0
    end = content[-1].get("endIndex", 1) if content else 1
    reqs = []
    if end - 1 > start:
        reqs.append({"deleteContentRange": {"range": {"segmentId": fid, "startIndex": start, "endIndex": end - 1}}})
    reqs.append({"insertText": {"location": {"segmentId": fid, "index": start}, "text": footer}})
    reqs.append({"updateTextStyle": {"range": {"segmentId": fid, "startIndex": start, "endIndex": start + utf16_len(footer)},
                 "textStyle": {"weightedFontFamily": {"fontFamily": "DM Sans"}, "italic": True, "fontSize": pt(8),
                               "foregroundColor": {"color": {"rgbColor": {"red": 0.4, "green": 0.4, "blue": 0.4}}}},
                 "fields": "weightedFontFamily,italic,fontSize,foregroundColor"}})
    return reqs


def publish(html_path: str, name: str, folder: str, people_path: str | None, binary: str | None, *, run_type: str) -> dict:
    people = json.loads(Path(people_path).read_text()) if people_path else {}
    source = Path(html_path).expanduser().resolve()
    if not source.is_file():
        raise LayoutError(f"HTML file not found: {source}; nothing was created")
    page_evidence.preflight()
    check_html_banner(source.read_text(encoding="utf-8"), run_type)
    binary = resolve_gws(binary)  # resolve against the caller's cwd, before changing directories
    if not isinstance(people, dict) or any(not (v == "" or valid_email(v)) for v in people.values()):
        raise LayoutError('--people must map confirmed names to work emails ("" keeps a name as plain text)')
    if people_path is not None:
        preflight = RaciPreflight()
        preflight.feed(source.read_text(encoding="utf-8")); preflight.close()
        if any(name not in people for name in preflight.names):
            raise LayoutError("RACI: --people is missing a work email for a confirmed person; nothing was created")
    # gws uploads only files in its working folder, so run it from the file's own folder: the file
    # uploaded is always the one named here, never a same-named file wherever the caller stands.
    created = gws(binary, "drive", "files", "create", "--upload", source.name, "--upload-content-type", "text/html",
                  "--params", json.dumps({"fields": "id,webViewLink"}),
                  body={"name": name, "mimeType": "application/vnd.google-apps.document", "parents": [folder]}, cwd=str(source.parent))
    doc_id = created["id"]
    def fetch():
        return gws(binary, "docs", "documents", "get", "--params", json.dumps({"documentId": doc_id}))
    def batch(reqs, rev):
        if reqs:
            gws(binary, "docs", "documents", "batchUpdate", "--params", json.dumps({"documentId": doc_id}),
                body={"requests": reqs, "writeControl": {"requiredRevisionId": rev}})
    footer = RUN_FOOTERS[run_type]
    d = fetch(); batch(layout_requests(d) + footer_setup_requests(d, footer) + trailing_paragraph_requests(d, footer), d["revisionId"])
    plain_names: list[str] = []
    d = fetch(); reqs, missing = chip_requests(d, people, plain_names); batch(reqs, d["revisionId"])
    if footer:
        d = fetch(); batch(footer_text_requests(d, footer), d["revisionId"])
    chips = sum(1 for r in reqs if "insertPerson" in r or "insertRichLink" in r)
    try:   # never fails the publish: whatever remains is left for verify to judge
        bands = fix_band_breaks(binary, doc_id, fetch, batch, str(source.parent), footer)
    except (LayoutError, ValueError, OSError, KeyError, subprocess.SubprocessError) as exc:
        bands = {"error": f"band check skipped: {exc}"}
    # names_plain_text: names people.json maps to "" (no email found); they stay plain text and are
    # listed in the final message. They never block delivery.
    return {"id": doc_id, "url": created.get("webViewLink"), "chips": chips, "names_without_email": missing,
            "names_plain_text": plain_names, "band_breaks": bands}


def norm(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def native_text(elements: list) -> str:
    # A Docs bullet/ordinal is paragraph metadata. Adjacent styled runs have no implied space.
    return "".join(x.get("textRun", {}).get("content", "") if "textRun" in x else
                   "\ufffc" if "person" in x else x.get("richLink", {}).get("richLinkProperties", {}).get("title", "")
                   for x in elements)


def paragraphs(cell: dict):
    return [e["paragraph"]["elements"] for e in cell.get("content", []) if "paragraph" in e]


def _cell_text(cell: dict) -> str:
    return norm(" ".join(native_text(els) for els in paragraphs(cell)))


def _norm_url(url: str) -> str:
    # Drive can return the same file with an /edit suffix rather than the imported share URL.
    m = re.match(r"https://(?:docs|drive)\.google\.com/(?:[^?#]*/)?d/([A-Za-z0-9_-]+)(?=[/?#]|$)", url)
    return "gdoc:" + m[1] if m else url


def text_link_url(element: dict):
    return element.get("textRun", {}).get("textStyle", {}).get("link", {}).get("url")


def destinations(els: list) -> list[tuple[str, str]]:
    links, previous = [], None
    for x in els:
        if "richLink" in x:
            links.append(("chip", _norm_url(x["richLink"]["richLinkProperties"]["uri"])))
            previous = None
        else:
            uri = text_link_url(x)
            if uri and uri != previous:
                links.append(("link", _norm_url(uri)))
            previous = uri
    return links


class VisibleText(HTMLParser):
    """Read visible text from the renderer's escaped inline markup, not Markdown syntax."""
    def __init__(self, fragment):
        super().__init__(); self.parts = []; self.feed(fragment); self.close()

    def handle_data(self, data):
        self.parts.append(data)


def approved_text(line: str) -> str:
    return "".join(VisibleText(inline(line)).parts)


def matches_content(cell: dict, lines: list[str]) -> bool:
    expected = norm(" ".join(approved_text(line) for line in lines))
    links = [_norm_url(m[2]) for line in lines for m in FILE_LINK.finditer(line)]
    actual_links = [uri for els in paragraphs(cell) for _, uri in destinations(els)]
    return _cell_text(cell) == expected and actual_links == links


def verify_raci(content, first_table, plan, people, problems, named_styles=None):
    role_entries = [raci_parts(line) for line in plan["raci"]]
    approved = dict(role_entries)
    if tuple(role for role, _ in role_entries) != RACI_ROLES:
        problems.append("RACI: approved plan must specify all four roles in order")
    roles = []
    for i, element in enumerate(content):
        els = element.get("paragraph", {}).get("elements", [])
        match = ROLE.fullmatch(norm(native_text(els))) if i < first_table else None
        if not match:
            if any("person" in x for _, x in walk_runs([element])):
                problems.append("Person chip outside the RACI role paragraphs")
            continue
        role = match[1]; roles.append(role)
        entries = approved.get(role, [])
        # A name people.json maps to "" stays plain text (no directory email); it is not a chip.
        plain_text = {name for name, _ in entries if people is not None and people.get(name) == ""}
        expected_text = ", ".join((name if is_tbd(name) or name in plain_text else "\ufffc") + team for name, team in entries)
        chips = [x["person"].get("personProperties", {}) for x in els if "person" in x]
        names = [name for name, _ in entries if not is_tbd(name) and name not in plain_text]
        problems.extend(chip_style_problems({"namedStyles": named_styles or {}}, element["paragraph"], role))
        if people is None:
            wanted = [norm(name).casefold() for name in names]
            got = [norm(chip.get("name", "")).casefold() for chip in chips]
        else:
            if any(not valid_email(people.get(name)) for name in names):
                problems.append(f"RACI {role}: --people needs a work email for every confirmed person")
            wanted = [str(people.get(name, "")).strip().casefold() for name in names]
            got = [chip.get("email", "").strip().casefold() for chip in chips]
        if norm(match[2]) != norm(expected_text) or got != wanted:
            problems.append(f"RACI {role}: people chips, teams or TBD entries differ from the approved role")
    if tuple(roles) != RACI_ROLES:
        problems.append("RACI must have exactly one paragraph for each role, in order")


def verify_overview(table, plan, problems):
    expected, band = [], ""
    for r in plan["rows"]:
        if r["band"] == "APPENDIX" or r["label"] == "Timeline":
            continue
        if r["band"] and r["band"] != band:
            band = r["band"]; expected.append((BANDS[band], None))
        expected.append((r["label"], [LIST_PREFIX.sub("", line) for line in r["lines"]]))
    rows = [row.get("tableCells", []) for row in table.get("tableRows", [])]
    if [_cell_text(c[0]) if c else None for c in rows] != [label for label, _ in expected]:
        problems.append("Overview rows or bands differ from the approved plan")
    for (label, lines), cells_ in zip(expected, rows):
        if lines is None and any(not matches_content(cell, []) for cell in cells_[1:]):
            problems.append(f"Overview ({label}): unexpected content in section band")
        elif lines is not None and (len(cells_) != 2 or not matches_content(cells_[1], lines)):
            problems.append(f"Overview ({label}): contents or links differ from the approved plan")


def verify_timeline(table, plan, problems):
    unit, cols, phases = weeks(plan["milestones"])
    rows = [r.get("tableCells", []) for r in table.get("tableRows", [])]
    if not rows or [_cell_text(c) for c in rows[0]] != ["Phase"] + [f"{unit} {c}" for c in cols]:
        problems.append("Timeline header differs from the approved plan")
    if len(rows) != len(phases) + 1:
        problems.append("Timeline phase count differs from the approved plan")
    target = [int(LIGHT_GREEN[i:i+2], 16) / 255 for i in (1, 3, 5)]
    for k, ((name, span, sentence), cells_) in enumerate(zip(phases, rows[1:]), 1):
        if not sentence.strip():
            problems.append(f"Timeline row {k}: missing approved milestone sentence")
        if len(cells_) != len(cols) + 1 or _cell_text(cells_[0]) != norm(name):
            problems.append(f"Timeline row {k}: phase label or period count differs")
            continue
        for col, cell in zip(cols, cells_[1:]):
            rgb = cell.get("tableCellStyle", {}).get("backgroundColor", {}).get("color", {}).get("rgbColor")
            fill = target if col in span else [1, 1, 1]
            correct_fill = (rgb is None and col not in span) or (rgb is not None and all(
                abs(rgb.get(channel, 0) - value) <= 2 / 255 for channel, value in zip(("red", "green", "blue"), fill)))
            words = [sentence] if col == min(span) else []
            if not correct_fill or not matches_content(cell, words):
                problems.append(f"Timeline row {k}, {unit} {col}: milestone contents or bar color differs")


def verify_appendix(table, plan, problems):
    expected = [r for r in plan["rows"] if r["band"] == "APPENDIX"]
    rows = [r.get("tableCells", []) for r in table.get("tableRows", [])]
    if (not rows or not rows[0] or _cell_text(rows[0][0]) != "Appendix" or
        [_cell_text(c[0]) if c else None for c in rows[1:]] != [r["label"] for r in expected]):
        problems.append("Appendix rows don't match the approved plan")
    for row, cells_ in zip(expected, rows[1:]):
        label = row["label"]
        expected_items = [LIST_PREFIX.sub("", line) for line in row["lines"]]
        actual = [els for els in paragraphs(cells_[-1]) if norm(native_text(els)) or destinations(els)] if len(cells_) == 2 else []
        if not expected_items or len(actual) != len(expected_items):
            problems.append(f"Appendix {label}: item count differs")
        for line, els in zip(expected_items, actual):
            links = destinations(els)
            # Preserve descriptions around anchors. A native file chip uses Drive's title,
            # not necessarily the original anchor label, so compare its file identity in place.
            if FILE_LINK.fullmatch(line.removesuffix(".")):
                line = line.removesuffix(".")  # standalone link punctuation is not rendered
            expected_links = [("chip" if google_file(m[2]) else "link", _norm_url(m[2])) for m in FILE_LINK.finditer(line)]
            if expected_links:
                marked = FILE_LINK.sub(lambda m: "\ufffc" if google_file(m[2]) else m[0], line)
                actual_text = "".join("\ufffc" if "richLink" in x else native_text([x]) for x in els)
                external_labels = [norm(approved_text(m[1])) for m in FILE_LINK.finditer(line) if not google_file(m[2])]
                linked_text = [norm(native_text(list(g))) for u, g in groupby(els, key=text_link_url) if u]
                ok = (links == expected_links and external_labels == linked_text
                      and norm(actual_text) == norm(approved_text(marked)))
            else:
                words = norm(approved_text(line))
                ok = is_tbd(words) and not links and norm(native_text(els)) == words
            if not ok:
                problems.append(f"Appendix {label}: item is not clickable as the approved link/chip, or its TBD text differs")


def verify_content(doc: dict, markdown: str, people: dict[str, str] | None = None) -> list[str]:
    """Compare the native document with the approved content and identities, not just its labels."""
    plan = parse(markdown); problems = []
    if people is not None and not isinstance(people, dict):
        return ["RACI --people must map each confirmed name to a work email"]
    if round(doc.get("documentStyle", {}).get("pageSize", {}).get("width", {}).get("magnitude", 0)) != PAGE_W:
        problems.append("Pages are not landscape letter")
    content = doc.get("body", {}).get("content", [])
    tables = [(i, e["table"]) for i, e in enumerate(content) if "table" in e]
    if len(tables) != 3:
        return problems + [f"Expected 3 tables (overview, timeline, appendix); found {len(tables)}"]
    verify_raci(content, tables[0][0], plan, people, problems, doc.get("namedStyles"))
    for segment in ("headers", "footers", "footnotes"):
        if any("person" in run for part in doc.get(segment, {}).values() for _, run in walk_runs(part.get("content", []))):
            problems.append(f"Person chip outside the RACI ({segment})")
    verify_overview(tables[0][1], plan, problems)
    problems.extend(list_spacing_problems(doc, expect_lists=any(
        LIST_PREFIX.match(line) for r in plan["rows"] if r["band"] != "APPENDIX" and r["label"] != "Timeline" for line in r["lines"])))
    verify_timeline(tables[1][1], plan, problems)
    verify_appendix(tables[2][1], plan, problems)
    return problems


def verify(doc, markdown, people, *, run_type, pdf):
    """Final verification requires rendered evidence; verify_content alone is not delivery."""
    if not doc.get("revisionId"):
        raise LayoutError("Missing native revision")
    return (check_banner(markdown, run_type) + verify_content(doc, markdown, people)
            + plan_native.check(doc, parse(markdown), RUN_BANNERS[run_type], page_evidence.read_pages(pdf),
                                footer=RUN_FOOTERS[run_type]))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("lint"); s.add_argument("plan")
    s = sub.add_parser("html"); s.add_argument("plan"); s.add_argument("out")
    s = sub.add_parser("publish"); s.add_argument("html"); s.add_argument("--name", required=True)
    s.add_argument("--folder", required=True); s.add_argument("--people"); s.add_argument("--gws")
    s = sub.add_parser("verify"); s.add_argument("doc_json"); s.add_argument("plan"); s.add_argument("--people")
    s.add_argument("--pdf", required=True, help="Fresh native PDF export of this exact revision")
    for cmd in ("lint", "html", "publish", "verify"):
        sub.choices[cmd].add_argument("--run-type", choices=RUN_BANNERS, required=True)
    sub.add_parser("preflight", help="Check local export inspection tools before Doc creation")
    a = ap.parse_args()
    try:
        if a.cmd == "preflight":
            page_evidence.preflight(); print("Local page tools available (not authorization or Drive preflight)"); return 0
        if a.cmd == "lint":
            failures, flags, quotes = lint(Path(a.plan).read_text(), a.run_type)
            for f in failures: print("FAIL:", f)
            for f in flags: print("FIX OR ACCEPT:", f)
            for q in quotes: print("CONFIRM QUOTE:", q, "— keep the quote marks only if this is word for word in the cited source")
            print(f"lint: {len(failures)} layout failure(s), {len(flags)} to fix or accept, {len(quotes)} quote(s) to confirm" if failures or flags or quotes else "PASS")
            return 1 if failures else 0
        if a.cmd == "html":
            errors = check_banner(Path(a.plan).read_text(), a.run_type)
            if errors: raise LayoutError("; ".join(errors))
            write_private(a.out, to_html(Path(a.plan).read_text()))
            print(f"PASS: team-template HTML written -> {a.out}"); return 0
        if a.cmd == "publish":
            result = publish(a.html, a.name, a.folder, a.people, a.gws, run_type=a.run_type)
            print(json.dumps(result)); return 0
        people = json.loads(Path(a.people).read_text()) if a.people else None
        doc, md = json.loads(Path(a.doc_json).read_text()), Path(a.plan).read_text()
        problems = verify(doc, md, people, run_type=a.run_type, pdf=a.pdf)
        for pr in problems: print("FAIL:", pr)
        print("PASS: native content, semantic styles and PDF page checks; inspect every page before handoff" if not problems else f"verify: {len(problems)} problem(s)")
        return 1 if problems else 0
    except (ValueError, OSError, KeyError, subprocess.SubprocessError) as e:
        print(f"FAIL: {e}", file=sys.stderr); return 1


if __name__ == "__main__":
    sys.exit(main())

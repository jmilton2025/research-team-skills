#!/usr/bin/env python3
"""Build the step-by-step review page from a draft plan, then apply the researcher's pasted review.

  review_page.py build DRAFT.md review.html [--choices choices.json]
  review_page.py apply DRAFT.md review.txt APPROVED.md [--choices choices.json]

The page shows one short step at a time. Every bullet is a small checkbox that starts unchecked:
the researcher checks what to keep. Each checkable bullet has an "Edit wording" control to reword
it in place (a Timeline phase also lets the reviewer reword its "Week N: Name" label; `apply`
rejects a label that doesn't start with its timing). The page keeps picks and edits in the browser's
local storage for this exact draft, so a reload loses nothing; "Clear saved picks" removes them.
Every group of checkable items has "Select all" and "Clear all" controls; their picks are saved the
same way. Topic and the decision row are on the page like every other row, so nothing is approved
off the page; `apply` prints the decision rule that will sit under the Doc's title.
"(Recommended)" appears only on method, sample and timeline choices. Each block has
its own "Comment for Claude to edit" box. `apply` keeps only checked items, uses the edited
wording for a kept item (an edit on an unchecked item never brings it back), applies choices and
RACI fields, and prints every rewording, rule conflict, non-recommended choice and comment, so
Claude can fold them into the plan and list the meaningful ones in its final message (there is no
separate approval step after the page). Kept numbered items become bullets, and bold is removed from
rows that never carry it (Existing insights, Objectives, Key research questions). Both commands
write their file owner-only (mode 0600). Use the same choices file for both commands. No plugin,
server, or third-party package.
"""
from __future__ import annotations

import argparse
import hashlib
import html as H
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from team_layout import (OVERVIEW, REQUIRED, TIMELINE, TIMING, LayoutError, cell_lines, cells, inline, is_subhead,  # noqa: E402
                         parse, plain, write_private)

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "section-review.html"
BEGIN, END = "-----BEGIN REVIEW-----", "-----END REVIEW-----"
SECTIONS = ["Background & Context", "Research Methodology", "Outputs"]
PAGE_LABEL = {"Existing insights": "Prior insights", "Deliverable format": "Deliverable format"}
# (section, rows shown on that screen); choices attach to the row named in their "row" field
SCREENS = [
    (0, ["Topic", "Background", "Existing insights", "Hypotheses"]),
    (1, ["Objectives", "Key research questions", "What decisions will be made with this research?"]),
    (1, ["Method & approach"]),
    (1, ["Sample & evaluators", "Stimuli & protocol", "Measures & analysis", "Data sources & coverage",
         "Recruitment & incentives", "Platforms & tools"]),
    (2, ["Dependencies & guardrails", "Deliverable format", "What does success look like?", "Next steps"]),
    (2, ["Timeline", "Additional UXR docs", "Resources from XFN", "RACI"]),
]
FINDINGS_LABEL = "TL;DR Summary of findings"
DECISION_ROW = "What decisions will be made with this research?"
# Topic and the decision row used to be approved in a separate step after the page. They are now on
# the page; their protection is that they are required (left out -> [TBD — fill in], flagged), the
# blocks say so, and `apply` prints the exact decision rule the Doc will show under the title.
REQUIRED_HINT = {"Topic": "(required: check it to keep it; left out, it becomes [TBD — fill in])",
                 DECISION_ROW: "(required: the decision rule under the Doc title comes from this row)"}
# Rows that never carry bold (team template style): the page shows them plain and `apply` drops it.
NO_BOLD_ROWS = {"Existing insights", "Objectives", "Key research questions"}
NUMBER = re.compile(r"^\d+\.\s+")   # a numbered item; kept items become "- " bullets
STANDARD_FINDINGS = "*To be filled out at the end of the study.*"
PLACEHOLDER = "[TBD — fill in]"
NO_HYPOTHESES = "*No hypotheses confirmed at planning time.*"
MARKER = re.compile(r"^(?:-|\d+\.)\s+")  # a bullet or number in front of a cell line
# JSON inside a <script> block: escape the characters that could end the block or the string.
BS = chr(92)
SCRIPT_ESCAPES = {"<": BS + "u003c", ">": BS + "u003e", "&": BS + "u0026", "\u2028": BS + "u2028", "\u2029": BS + "u2029"}


class ReviewError(ValueError):
    pass


def read_choices(path):
    return read_choices_list(json.loads(Path(path).read_text(encoding="utf-8")) if path else [])


def read_choices_list(choices):
    if not isinstance(choices, list):
        raise ReviewError("Choices must be a list")
    ids = set()
    for c in choices:
        if not isinstance(c, dict) or not all(isinstance(c.get(k), str) and c[k].strip() for k in ("id", "question")):
            raise ReviewError("Each choice needs an id and question")
        opts = c.get("options")
        if c["id"] in ids or not isinstance(opts, list) or not 1 <= len(opts) <= 4:
            raise ReviewError("Use unique choice IDs and one to four options per choice")
        ids.add(c["id"])
        if sum(1 for o in opts if o.get("recommended")) != 1:
            raise ReviewError(f"Choice {c['id']} needs exactly one recommended option")
        if len({o.get("label") for o in opts}) != len(opts) or not all(isinstance(o.get("label"), str) and o["label"].strip() for o in opts):
            raise ReviewError("Each option needs a unique label")
        c.setdefault("row", (c.get("affects") or ["Method & approach"])[0])
    return choices


def digest(text, choices):
    text = "section-review:on-page-topic:v4\0" + text  # invalidate pastes from earlier page layouts
    if choices:
        text += "\0" + json.dumps(choices, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def row_blocks(row: dict) -> list[dict]:
    """Split a row into blocks: one per sub-head group (Background) or one for the whole row.

    Each block keeps the positions of its items in the original cell, so a review is applied by
    position, never by matching text (two identical bullets stay two separate choices)."""
    label, lines = row["label"], row["lines"]
    groups = [{"h": PAGE_LABEL.get(label, label), "lines": [], "pos": []}]
    for pos, line in enumerate(lines):
        if label == "Background" and is_subhead(line):
            groups.append({"h": plain(line), "lines": [], "pos": [], "head_pos": pos})
        else:
            groups[-1]["lines"].append(line)
            groups[-1]["pos"].append(pos)
    for group in groups:
        if "head_pos" in group and not group["lines"]:
            # An orphan heading is itself selectable; never attach it to the next group's approval.
            pos = group.pop("head_pos")
            group["lines"].append(lines[pos])
            group["pos"].append(pos)
    return [g for g in groups if g["lines"]] or groups


def item_source(line: str, label: str | None = None) -> str:
    """The wording the researcher sees in the Edit wording box: the cell line without its bullet or
    number (and without bold in rows that never carry it)."""
    text = MARKER.sub("", line)
    return text.replace("**", "") if label in NO_BOLD_ROWS else text


def item_html(line: str, label: str | None = None) -> str:
    return inline(item_source(line, label))


def as_bullet(line: str, label: str | None = None) -> str:
    """A kept line in the approved plan: numbers become bullets; bold goes in rows that never carry it."""
    line = NUMBER.sub("- ", line)
    return line.replace("**", "") if label in NO_BOLD_ROWS else line


def edits_of(bid: str, answer: dict, count: int, key: str = "edits") -> dict[int, str]:
    raw = answer.get(key) or {}
    kind = "label" if key == "labels" else "wording"
    if not isinstance(raw, dict):
        raise ReviewError(f"The {kind} edits for {bid} are not readable; reopen the current page and copy the review again")
    edits = {}
    for key, value in raw.items():
        if not (isinstance(key, str) and key.isdigit() and int(key) < count) or not isinstance(value, str):
            raise ReviewError(f"A {kind} edit in {bid} names an item outside the draft; reopen the current page and copy again")
        edits[int(key)] = value
    return edits


def reworded(original: str, edit: str | None) -> str | None:
    """The edited wording for one item, kept on one line, or None when the edit is blank or changes nothing."""
    if edit is None:
        return None
    text = MARKER.sub("", " ".join(re.sub(r"(?i)<br\s*/?>", " ", edit).split()))
    return text if text and text != " ".join(original.split()) else None


def raci_fields(p: dict) -> list[tuple[str, str]]:
    return [(plain(r).split(":")[0], re.sub(r"^\*\*[^*]+:\*\*\s*", "", r).strip()) for r in p["raci"]]


def screens(text: str, choices: list) -> tuple[dict, dict]:
    p = parse(text)
    rows = {r["label"]: r for r in p["rows"]}
    seen = set()
    for r in p["rows"]:
        key = r["label"].casefold()
        if key in seen:
            raise ReviewError(f"Duplicate overview row: {r['label']} — combine or rename it before review")
        seen.add(key)
    # Compare the Markdown cell itself: plain()/cell_lines() discard formatting or empty breaks.
    source = text.splitlines()
    start = source.index(OVERVIEW) + 1
    standard = False
    for line in source[start:source.index(TIMELINE, start)]:
        if not line.strip().startswith("|"):
            continue
        if not line.rstrip().endswith("|"):
            raise ReviewError("Overview table rows must end with | before review")
        pair = cells(line)
        if pair[0].strip("*").strip() == FINDINGS_LABEL:
            standard = pair[1:] == [STANDARD_FINDINGS]
    configured = {label for _, labels in SCREENS for label in labels}
    extra = [label for label in rows if label not in configured and not (label == FINDINGS_LABEL and standard)]
    steps, index = [], {}
    for step, (section, labels) in enumerate(SCREENS):
        if step == len(SCREENS) - 2:  # other overview rows, on the Outputs screen before Timeline & team
            labels = [*labels, *extra]
        blocks = []
        for label in labels:
            for c in [c for c in choices if c["row"] == label]:
                bid = "choice:" + c["id"]
                blocks.append({"id": bid, "h": c["question"], "hint": "(pick one; Recommended is used if you skip)", "type": "choice",
                               "groups": [["", [[o["label"], o.get("detail", ""), 1 if o.get("recommended") else 0] for o in c["options"]]]]})
                index[bid] = {"kind": "choice", "choice": c}
            if label == "RACI":
                original = dict(raci_fields(p))
                initial = {k: ("" if v == PLACEHOLDER else v) for k, v in original.items()}
                blocks.append({"id": "raci", "h": "Team (RACI)", "hint": "(fill in or correct)", "type": "fields",
                               "fields": [[k, v] for k, v in initial.items()]})
                index["raci"] = {"kind": "raci", "initial": initial, "original": original}
            if label == "Timeline":
                lines = [m["label"] + ": " + m["text"] for m in p["milestones"]]
                # The third item value is the phase's "Week N: Name" label, editable next to its milestone.
                blocks.append({"id": "timeline", "h": "Timeline", "type": "check",
                               "items": [[H.escape(m["label"]) + ": " + inline(m["text"]), m["text"], m["label"]] for m in p["milestones"]]})
                index["timeline"] = {"kind": "timeline", "lines": lines, "labels": [m["label"] for m in p["milestones"]],
                                     "texts": [m["text"] for m in p["milestones"]]}
            if label not in rows:
                continue
            for k, g in enumerate(row_blocks(rows[label])):
                bid = f"row:{label}:{k}"
                heading = "Who to recruit" if label == "Sample & evaluators" and any(c["row"] == label for c in choices) else g["h"]
                block = {"id": bid, "h": heading, "type": "check", "items": [[item_html(l, label), item_source(l, label)] for l in g["lines"]]}
                if label in REQUIRED_HINT:
                    block["hint"] = REQUIRED_HINT[label]
                blocks.append(block)
                index[bid] = {"kind": "row", "label": label, "group": k, "lines": g["lines"], "pos": g["pos"], "head_pos": g.get("head_pos")}
        if blocks:
            steps.append({"s": section, "blocks": blocks})
    steps.append({"s": 3, "finish": 1})
    return {"title": p["title"], "subtitle": p["crumb"] + (" · " + p["updated"] if p["updated"] else ""),
            "sections": SECTIONS, "steps": steps}, index


def script_json(data) -> str:
    out = json.dumps(data, ensure_ascii=False)
    for ch, esc in SCRIPT_ESCAPES.items():
        out = out.replace(ch, esc)
    return out


def build(text, choices, output):
    data, _ = screens(text, choices)
    data.update(digest=digest(text, choices), begin=BEGIN, end=END)
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("__DATA__", script_json(data)).replace("__TITLE__", H.escape(data["title"]))
    write_private(output, page)
    print(f"PASS: review page written -> {output}")


def read_review(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    if lines.count(BEGIN) != 1 or lines.count(END) != 1 or lines.index(END) <= lines.index(BEGIN):
        raise ReviewError("Missing review boundary; press Copy my review again and paste the whole text")
    result = json.loads("\n".join(lines[lines.index(BEGIN) + 1:lines.index(END)]))
    if not isinstance(result, dict) or result.get("version") != 3 or not isinstance(result.get("review"), dict):
        raise ReviewError("This is not a completed review from the current page; reopen it and copy again")
    return result


def checked(answer: dict) -> set[int]:
    return {int(k) for k, v in (answer.get("checks") or {}).items() if v is True}


def apply(text, choices, review_path, output):
    review = read_review(review_path)
    if review.get("digest") != digest(text, choices):
        raise ReviewError("This review is from a different draft or choices file; reopen the current review page")
    data, index = screens(text, choices)
    screen_ids = [i for i, st in enumerate(data["steps"]) if not st.get("finish")]
    visited = review.get("visited")
    if not isinstance(visited, list) or set(screen_ids) - {v for v in visited if isinstance(v, int)}:
        missing = sorted(set(screen_ids) - set(visited or []))
        raise ReviewError(f"Screens {[m + 1 for m in missing]} were not reviewed; open them on the page, then copy the review again")
    answers = review["review"]
    unknown = set(answers) - set(index)
    if unknown:
        raise ReviewError(f"Review names parts outside the draft: {sorted(unknown)}")
    if set(index) - set(answers):
        raise ReviewError("Missing review blocks; reopen the current page and copy the whole review")
    keep_pos: dict[str, set[int]] = {}
    rewrite: dict[tuple[str, int], str] = {}   # (row label, position in the cell) -> edited line
    timeline_rewrite: dict[int, str] = {}      # milestone number -> edited milestone text
    label_rewrite: dict[int, str] = {}         # milestone number -> edited "Week N: Name" label
    notes, choice_lines, comments = [], [], []
    for bid, info in index.items():
        a = answers.get(bid, {})
        if a.get("comment", "").strip():
            comments.append(f"COMMENT: {bid.split(':')[1] if ':' in bid else bid}: {a['comment'].strip()}")
        if info["kind"] == "row":
            picks = checked(a)
            edits = edits_of(bid, a, len(info["lines"]))
            keep = keep_pos.setdefault(info["label"], set())
            for i, (line, pos) in enumerate(zip(info["lines"], info["pos"])):
                new = reworded(item_source(line, info["label"]), edits.get(i))
                if i in picks:
                    keep.add(pos)
                    if info["head_pos"] is not None:
                        keep.add(info["head_pos"])
                    if new is not None:
                        marker = MARKER.match(line)
                        rewrite[(info["label"], pos)] = ("- " if marker else "") + new
                        notes.append(f"REWORDED: {info['label']}: {plain(new)} (was: {plain(item_source(line))[:90]})")
                else:
                    edited = " — edited but not checked, so left out" if new is not None else ""
                    notes.append(f"LEFT OUT: {info['label']}: {plain(line)[:90]}{edited}")
        elif info["kind"] == "choice":
            c = info["choice"]; picks = a.get("picks") or {}
            pick = c["options"][int(picks["0"])] if "0" in picks else next(o for o in c["options"] if o.get("recommended"))
            if pick.get("recommended"):
                choice_lines.append(f"CHOICE: {c['id']} = {pick['label']} (Recommended)")
            else:
                choice_lines.append(f"REDRAFT: {c['id']} = {pick['label']} (not Recommended) — redraft: {', '.join(c.get('affects') or [c['row']])}")
        elif info["kind"] == "timeline":
            picks = checked(a)
            edits = edits_of(bid, a, len(info["lines"]))
            if len(picks) != len(info["lines"]):
                notes.append("RULE: Timeline needs all 4 phases; keep them or tell Claude what to change")
            labels = edits_of(bid, a, len(info["lines"]), key="labels")
            for i, old in enumerate(info["texts"]):
                new = reworded(old, edits.get(i))
                if new is not None and i in picks:   # an edit on an unchecked phase is ignored
                    timeline_rewrite[i] = new
                    notes.append(f"REWORDED: Timeline: {info['labels'][i]}: {plain(new)} (was: {plain(old)[:90]})")
                label = reworded(info["labels"][i], labels.get(i))
                if label is not None and i in picks:
                    timing = TIMING.match(label)
                    if not timing or (timing[3] and int(timing[3]) < int(timing[2])):
                        raise ReviewError(f"Timeline phase {i + 1} label {label!r} must start with its timing, like "
                                          "'Week 2: Review results' (or 'Weeks 2–3: Synthesis', 'Day 1: Setup', 'Month 1: Launch'); "
                                          "fix it on the review page and copy the review again")
                    label_rewrite[i] = label
                    notes.append(f"REWORDED: Timeline label: {label} (was: {info['labels'][i]})")
    lines = text.splitlines()
    start = lines.index(OVERVIEW) + 1
    for i in range(start, lines.index(TIMELINE, start)):
        if not lines[i].strip().startswith("|"):
            continue
        pair = cells(lines[i])
        label = pair[0].strip("*").strip()
        if label not in keep_pos:
            continue
        original = cell_lines(pair[1])
        new = [rewrite.get((label, pos), as_bullet(item, label)) for pos, item in enumerate(original) if pos in keep_pos[label]]
        if not new:
            if label == "Hypotheses":
                lines[i] = f"| **{label}** | {NO_HYPOTHESES} |"
                notes.append("RULE: Hypotheses — nothing kept; the row now says no hypotheses are confirmed")
            elif label in REQUIRED:
                lines[i] = f"| **{label}** | {PLACEHOLDER} |"
                notes.append(f"RULE: {label} is required but nothing was kept; it is now {PLACEHOLDER}, which stays as a rule line; list it in the final message")
            else:
                notes.append(f"REMOVED ROW: {label}")
                lines[i] = None
            continue
        escaped_label = label.replace("|", r"\|")
        lines[i] = f"| **{escaped_label}** | " + "<br>".join(new).replace("|", r"\|") + " |"
    lines = [l for l in lines if l is not None]
    milestone = -1
    for i in range(lines.index(TIMELINE) + 1, len(lines)):
        if not lines[i].strip().startswith("|"):
            continue
        pair = cells(lines[i])
        if pair[0] == "Timing" or re.fullmatch(r":?-{3,}:?", pair[0]):
            continue
        milestone += 1
        if milestone in timeline_rewrite or milestone in label_rewrite:
            row = (label_rewrite.get(milestone, pair[0]), timeline_rewrite.get(milestone, pair[1] if len(pair) > 1 else ""))
            lines[i] = "| " + " | ".join(c.replace("|", r"\|") for c in row) + " |"
    raci = index.get("raci")
    fields = answers.get("raci", {}).get("fields") or {}
    if raci:
        for i, line in enumerate(lines):
            m = re.match(r"^- \*\*(Responsible|Accountable|Consulted|Informed):\*\*", line)
            if not m or m[1] not in fields:
                continue
            given = str(fields[m[1]]).strip()
            if given == raci["initial"].get(m[1], "").strip():
                continue                      # untouched: keep the original line exactly
            lines[i] = f"- **{m[1]}:** {given or PLACEHOLDER}"
            notes.append(f"EDITED: RACI {m[1]}")
    write_private(output, "\n".join(lines).rstrip("\n") + "\n")
    try:
        from team_layout import lint
        approved = output.read_text()
        failures, flags, _ = lint(approved)
        notes += [f"RULE: {f}" for f in failures + flags]
        decision = parse(approved)["decision_text"]
        notes.append(f"DECISION RULE (under the Doc title): {decision}" if decision else
                     "RULE: the decision row has no approved item, so the Doc has no decision rule under its title")
    except LayoutError as e:
        notes.append(f"RULE: {e}")
    for line in (choice_lines + notes + comments) or ["NO CHANGES: approved as drafted"]:
        print(line)
    print(f"PASS: approved plan written -> {output}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    for name in ("build", "apply"):
        s = sub.add_parser(name)
        s.add_argument("draft", type=Path)
        if name == "apply":
            s.add_argument("review")
        s.add_argument("out", type=Path)
        s.add_argument("--choices")
    a = ap.parse_args()
    try:
        text = a.draft.read_text(encoding="utf-8")
        choices = read_choices(a.choices)
        if a.command == "build":
            build(text, choices, a.out)
        else:
            apply(text, choices, a.review, a.out)
    except (ValueError, OSError, KeyError, IndexError) as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

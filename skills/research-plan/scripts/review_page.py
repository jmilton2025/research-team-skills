#!/usr/bin/env python3
"""Build the step-by-step review page from a draft plan, then apply the researcher's pasted review.

  review_page.py build DRAFT.md review.html [--choices choices.json]
  review_page.py apply DRAFT.md review.txt APPROVED.md [--choices choices.json]

The page shows one short step at a time. Every bullet is a small checkbox that starts unchecked:
the researcher checks what to keep. "(Recommended)" appears only on method, sample and timeline
choices. Each block has its own "Comment for Claude to edit" box. `apply` keeps only checked
items, applies choices and RACI fields, and prints every rule conflict, non-recommended choice
and comment, so Claude can show one short "Here are the corrections" list before building the Doc.
Use the same choices file for both commands. No plugin, server, or third-party package.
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
from team_layout import LayoutError, cell_lines, cells, inline, is_subhead, parse, plain  # noqa: E402

TEMPLATE = Path(__file__).resolve().parents[1] / "assets" / "section-review.html"
BEGIN, END = "-----BEGIN REVIEW-----", "-----END REVIEW-----"
SECTIONS = ["Background & Context", "Research Methodology", "Outputs"]
PAGE_LABEL = {"Existing insights": "Prior insights", "Deliverable format": "Deliverable format"}
# (section, rows shown on that screen); choices attach to the row named in their "row" field
SCREENS = [
    (0, ["Background", "Existing insights", "Hypotheses"]),
    (1, ["Objectives", "Key research questions"]),
    (1, ["Method & approach"]),
    (1, ["Sample & evaluators", "Stimuli & protocol", "Measures & analysis", "Data sources & coverage",
         "Recruitment & incentives", "Platforms & tools"]),
    (2, ["Dependencies & guardrails", "Deliverable format", "What does success look like?", "Next steps"]),
    (2, ["Timeline", "Additional UXR docs", "Resources from XFN", "RACI"]),
]
# Rows the researcher asked to keep off the page. apply() reports them as NOT ON PAGE so they are
# approved in the corrections step, never silently.
OFF_PAGE_EXEMPT = {"TL;DR Summary of findings"}
PLACEHOLDER = "[TBD — fill in]"
from team_layout import REQUIRED as LAYOUT_REQUIRED  # noqa: E402
REQUIRED = set(LAYOUT_REQUIRED) - {"TL;DR Summary of findings"}   # one definition, shared with lint
NO_HYPOTHESES = "*No hypotheses confirmed at planning time.*"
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
    if choices:
        text += "\0" + json.dumps(choices, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def row_blocks(row: dict) -> list[dict]:
    """Split a row into blocks: one per sub-head group (Background) or one for the whole row.

    Each block keeps the positions of its items in the original cell, so a review is applied by
    position, never by matching text (two identical bullets stay two separate choices)."""
    groups, current = [], {"h": PAGE_LABEL.get(row["label"], row["label"]), "lines": [], "pos": []}
    for pos, line in enumerate(row["lines"]):
        if is_subhead(line) and row["label"] == "Background":
            if current["lines"]:
                groups.append(current)
            current = {"h": plain(line), "lines": [], "pos": []}
        elif not is_subhead(line):
            current["lines"].append(line); current["pos"].append(pos)
    if current["lines"]:
        groups.append(current)
    return groups


def item_html(line: str) -> str:
    return inline(re.sub(r"^(?:-|\d+\.)\s+", "", line))


def raci_fields(p: dict) -> list[tuple[str, str]]:
    return [(plain(r).split(":")[0], re.sub(r"^\*\*[^*]+:\*\*\s*", "", r).strip()) for r in p["raci"]]


def screens(text: str, choices: list) -> tuple[dict, dict]:
    p = parse(text)
    rows = {r["label"]: r for r in p["rows"]}
    steps, index = [], {}
    for section, labels in SCREENS:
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
                continue
            if label == "Timeline":
                lines = [m["label"] + ": " + m["text"] for m in p["milestones"]]
                blocks.append({"id": "timeline", "h": "Timeline", "type": "check",
                               "items": [[H.escape(m["label"]) + ": " + inline(m["text"])] for m in p["milestones"]]})
                index["timeline"] = {"kind": "timeline", "lines": lines}
                continue
            if label not in rows:
                continue
            for k, g in enumerate(row_blocks(rows[label])):
                bid = f"row:{label}:{k}"
                heading = "Who to recruit" if label == "Sample & evaluators" and any(c["row"] == label for c in choices) else g["h"]
                blocks.append({"id": bid, "h": heading, "type": "check", "items": [[item_html(l)] for l in g["lines"]]})
                index[bid] = {"kind": "row", "label": label, "group": k, "lines": g["lines"], "pos": g["pos"]}
        if blocks:
            steps.append({"s": section, "blocks": blocks})
    steps.append({"s": 3, "finish": 1})
    on_page = {lab for _, labels in SCREENS for lab in labels}
    off_page = [r["label"] for r in p["rows"] if r["label"] not in on_page and r["label"] not in OFF_PAGE_EXEMPT]
    return {"title": p["title"], "subtitle": p["crumb"] + (" · " + p["updated"] if p["updated"] else ""),
            "sections": SECTIONS, "steps": steps, "off_page": off_page}, index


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
    output.write_text(page, encoding="utf-8")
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
    p = parse(text)
    keep_pos: dict[str, set[int]] = {}
    notes, choice_lines, comments = [], [], []
    for bid, info in index.items():
        a = answers.get(bid, {})
        if a.get("comment", "").strip():
            comments.append(f"COMMENT: {bid.split(':')[1] if ':' in bid else bid}: {a['comment'].strip()}")
        if info["kind"] == "row":
            picks = checked(a)
            keep = keep_pos.setdefault(info["label"], set())
            for i, (line, pos) in enumerate(zip(info["lines"], info["pos"])):
                if i in picks:
                    keep.add(pos)
                else:
                    notes.append(f"LEFT OUT: {info['label']}: {plain(line)[:90]}")
        elif info["kind"] == "choice":
            c = info["choice"]; picks = a.get("picks") or {}
            pick = c["options"][int(picks["0"])] if "0" in picks else next(o for o in c["options"] if o.get("recommended"))
            if pick.get("recommended"):
                choice_lines.append(f"CHOICE: {c['id']} = {pick['label']} (Recommended)")
            else:
                choice_lines.append(f"REDRAFT: {c['id']} = {pick['label']} (not Recommended) — redraft: {', '.join(c.get('affects') or [c['row']])}")
        elif info["kind"] == "timeline":
            if len(checked(a)) != len(info["lines"]):
                notes.append("RULE: Timeline needs all 4 phases; keep them or tell Claude what to change")
    for label in data["off_page"]:
        notes.append(f"NOT ON PAGE: {label} — show it in the corrections step for approval")
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        pair = cells(line)
        label = pair[0].strip("*").strip()
        if label not in keep_pos:
            continue
        original = cell_lines(pair[1])
        rows_by_label = {r["label"]: r for r in p["rows"]}
        groups = row_blocks(rows_by_label[label])
        kept_items = keep_pos[label]
        new = []
        for pos, l in enumerate(original):
            if is_subhead(l):
                # keep a sub-head only when its own group kept at least one item
                group = next((g for g in groups if g["pos"] and g["pos"][0] > pos), None)
                if label != "Background" or (group and kept_items & set(group["pos"])):
                    new.append(l)
            elif pos in kept_items:
                new.append(l)
        if not [x for x in new if not is_subhead(x)]:
            if label == "Hypotheses":
                lines[i] = f"| **{label}** | {NO_HYPOTHESES} |"
                notes.append("RULE: Hypotheses — nothing kept; the row now says no hypotheses are confirmed")
            elif label in REQUIRED:
                lines[i] = f"| **{label}** | {PLACEHOLDER} |"
                notes.append(f"RULE: {label} is required but nothing was kept; it is now {PLACEHOLDER} — resolve it in the corrections step")
            else:
                notes.append(f"REMOVED ROW: {label}")
                lines[i] = None
            continue
        lines[i] = f"| **{label}** | " + "<br>".join(new) + " |"
    lines = [l for l in lines if l is not None]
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
    output.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
    try:
        from team_layout import lint
        failures, flags, _ = lint(output.read_text())
        notes += [f"RULE: {f}" for f in failures + flags]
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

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
    (2, ["Dependencies & guardrails", "Deliverable format"]),
    (2, ["Timeline", "RACI"]),
]
REQUIRED = {"Background", "Objectives", "Key research questions", "Method & approach", "Dependencies & guardrails",
            "Deliverable format"}


class ReviewError(ValueError):
    pass


def read_choices(path):
    choices = json.loads(Path(path).read_text(encoding="utf-8")) if path else []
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
    """Split a row into blocks: one per sub-head group (Background) or one for the whole row."""
    groups, current = [], {"h": PAGE_LABEL.get(row["label"], row["label"]), "lines": []}
    for line in row["lines"]:
        if is_subhead(line) and row["label"] == "Background":
            if current["lines"]:
                groups.append(current)
            current = {"h": plain(line), "lines": []}
        elif not is_subhead(line):
            current["lines"].append(line)
    if current["lines"]:
        groups.append(current)
    return groups


def item_html(line: str) -> str:
    return inline(re.sub(r"^(?:-|\d+\.)\s+", "", line))


def screens(text: str, choices: list) -> tuple[dict, list]:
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
                fields = [[plain(r).split(":")[0], re.sub(r"^\*\*[^*]+:\*\*\s*", "", r).strip()] for r in p["raci"]]
                blocks.append({"id": "raci", "h": "Team (RACI)", "hint": "(fill in or correct)", "type": "fields",
                               "fields": [[k, "" if "TBD" in v else v] for k, v in fields]})
                index["raci"] = {"kind": "raci"}
                continue
            if label == "Timeline":
                if any(c["row"] == "Timeline" for c in choices):
                    continue
                bid = "timeline"
                blocks.append({"id": bid, "h": "Timeline", "type": "check",
                               "items": [[H.escape(m["label"]) + ": " + inline(m["text"])] for m in p["milestones"]]})
                index[bid] = {"kind": "timeline"}
                continue
            if label not in rows:
                continue
            for k, g in enumerate(row_blocks(rows[label])):
                bid = f"row:{label}:{k}"
                blocks.append({"id": bid, "h": g["h"] if label != "Sample & evaluators" or not any(c["row"] == label for c in choices) else "Who to recruit",
                               "type": "check", "items": [[item_html(l)] for l in g["lines"]]})
                index[bid] = {"kind": "row", "label": label, "group": k, "lines": g["lines"]}
        if blocks:
            steps.append({"s": section, "blocks": blocks})
    steps.append({"s": 3, "finish": 1})
    return {"title": p["title"], "subtitle": p["crumb"] + (" · " + p["updated"] if p["updated"] else ""),
            "sections": SECTIONS, "steps": steps}, index


def build(text, choices, output):
    data, _ = screens(text, choices)
    data.update(digest=digest(text, choices), begin=BEGIN, end=END)
    page = TEMPLATE.read_text(encoding="utf-8")
    page = page.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", r"<")).replace("__TITLE__", H.escape(data["title"]))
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


def apply(text, choices, review_path, output):
    review = read_review(review_path)
    if review.get("digest") != digest(text, choices):
        raise ReviewError("This review is from a different draft or choices file; reopen the current review page")
    _, index = screens(text, choices)
    answers = review["review"]
    unknown = set(answers) - set(index)
    if unknown:
        raise ReviewError(f"Review names parts outside the draft: {sorted(unknown)}")
    p = parse(text)
    kept: dict[str, list[list[str]]] = {}
    notes, choice_lines, comments = [], [], []
    for bid, info in index.items():
        a = answers.get(bid, {})
        if a.get("comment", "").strip():
            comments.append(f"COMMENT: {bid.split(':')[1] if ':' in bid else bid}: {a['comment'].strip()}")
        if info["kind"] == "row":
            checks = {int(k) for k, v in (a.get("checks") or {}).items() if v}
            keep = [l for i, l in enumerate(info["lines"]) if i in checks]
            dropped = [l for i, l in enumerate(info["lines"]) if i not in checks]
            kept.setdefault(info["label"], []).append(keep)
            for l in dropped:
                notes.append(f"LEFT OUT: {info['label']}: {plain(l)[:90]}")
        elif info["kind"] == "choice":
            c = info["choice"]; picks = a.get("picks") or {}
            pick = c["options"][int(picks["0"])] if "0" in picks else next(o for o in c["options"] if o.get("recommended"))
            if pick.get("recommended"):
                choice_lines.append(f"CHOICE: {c['id']} = {pick['label']} (Recommended)")
            else:
                choice_lines.append(f"REDRAFT: {c['id']} = {pick['label']} (not Recommended) — redraft: {', '.join(c.get('affects') or [c['row']])}")
        elif info["kind"] == "timeline":
            checks = {int(k) for k, v in (a.get("checks") or {}).items() if v}
            if len(checks) != len(p["milestones"]):
                notes.append("RULE: Timeline needs all 4 phases; keep them or tell Claude what to change")
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not line.strip().startswith("|"):
            continue
        pair = cells(line)
        label = pair[0].strip("*").strip()
        if label not in kept:
            continue
        original = cell_lines(pair[1])
        groups = kept[label]
        new, g, seen_items = [], 0, False
        for l in original:
            if is_subhead(l):
                if label == "Background":
                    if seen_items:
                        g += 1
                    if g < len(groups) and groups[g]:
                        new.append(l)
                    seen_items = False
                else:
                    new.append(l)
            else:
                seen_items = True
                if l in (groups[g] if g < len(groups) else []):
                    new.append(l)
        if not [x for x in new if not is_subhead(x)]:
            if label in REQUIRED:
                notes.append(f"RULE: {label} is required but nothing was kept; the draft stays until the researcher says otherwise")
                continue
            notes.append(f"REMOVED ROW: {label}")
            lines[i] = ""
            continue
        lines[i] = f"| **{label}** | " + "<br>".join(new) + " |"
    raci = answers.get("raci", {}).get("fields") or {}
    for i, line in enumerate(lines):
        m = re.match(r"^- \*\*(Responsible|Accountable|Consulted|Informed):\*\*", line)
        if m and m[1] in raci:
            value = raci[m[1]].strip() or "[TBD — fill in]"
            lines[i] = f"- **{m[1]}:** {value}"
    out = "\n".join(l for l in lines if l != "" or True)
    out = re.sub(r"\n(?=\n\| )", "\n", out)
    output.write_text(out.rstrip("\n") + "\n", encoding="utf-8")
    try:
        from team_layout import lint
        failures, flags, _ = lint(output.read_text())
        notes += [f"RULE: {f}" for f in failures + flags]
    except LayoutError as e:
        notes.append(f"RULE: {e}")
    for line in choice_lines + notes + comments or ["NO CHANGES: approved as drafted"]:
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

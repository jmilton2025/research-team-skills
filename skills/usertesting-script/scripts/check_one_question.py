#!/usr/bin/python3
"""One-question-per-prompt check for participant scripts (rule 28, added 2026-11-18).

Flags any participant prompt that asks 2+ questions at once, e.g.
"Think about your last visit without a meal order. What were you looking for? What did you do next?"
On 11-18 a four-agent review packed several questions into single prompts and she had to
say "you should ask one question at a time" (also 11-17, rule 26 check 5).

Input: a Google Doc JSON (documents.get with includeTabsContent) or a .md/.txt export.
Skips internal tabs/sections (Maze setup, programmer notes, RACI, Study at a glance).
Exit 0 = pass, 1 = compound prompts found (listed), 2 = bad input.

Usage: /usr/bin/python3 check_one_question.py <doc.json|script.md> [--max 1]
"""
import json
import re
import sys

INTERNAL = re.compile(r"maze setup|not participant|programmer|setup notes|internal|raci|study at a glance|appendix", re.I)
QMARK = re.compile(r"\?")
# Builder/routing notes that must never reach the participant's screen (added 2026-11-20:
# "(Set skip in builder.)" and a "skip ahead" promise with no skip rule shipped in the
# Group 1 Maze test on 11-19; every persona walk flagged it).
BUILDER_NOTE = re.compile(r"\bin (the )?builder\b|set skip|skip logic|skip ahead|jump to block|"
                          r"\(programmer|\bTODO\b|placeholder|\[internal", re.I)


def paragraphs_from_doc(d):
    tabs = d.get("tabs") or [{"documentTab": {"body": d.get("body", {})}, "tabProperties": {"title": d.get("title", "")}}]
    stack = list(tabs)
    while stack:
        t = stack.pop(0)
        title = (t.get("tabProperties") or {}).get("title", "")
        stack[0:0] = t.get("childTabs") or []
        if INTERNAL.search(title):
            continue
        for el in ((t.get("documentTab") or {}).get("body") or {}).get("content", []):
            p = el.get("paragraph")
            if not p:
                continue  # tables (RACI, glance) skipped on purpose
            text = "".join((r.get("textRun") or {}).get("content", "") for r in p.get("elements", []))
            style = (p.get("paragraphStyle") or {}).get("namedStyleType", "")
            yield title, style, text.strip()


def paragraphs_from_text(s):
    for line in s.splitlines():
        line = re.sub(r"^\d+(-\d+)?\t", "", line).strip()
        yield "", "HEADING" if line.startswith("#") else "", line


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    path = sys.argv[1]
    limit = int(sys.argv[sys.argv.index("--max") + 1]) if "--max" in sys.argv else 1
    raw = open(path, encoding="utf-8").read()
    try:
        paras = list(paragraphs_from_doc(json.loads(raw)))
    except ValueError:
        paras = list(paragraphs_from_text(raw))
    skip_section = False
    bad, notes, total = [], [], 0
    for tab, style, text in paras:
        if style.startswith("HEADING") or style == "TITLE":
            skip_section = bool(INTERNAL.search(text))
            continue
        if skip_section or not text:
            continue
        if BUILDER_NOTE.search(text):
            notes.append((tab, text))
        n = len(QMARK.findall(text))
        if n:
            total += 1
        if n > limit:
            bad.append((tab, n, text))
    for tab, n, text in bad:
        print(f"COMPOUND ({n} questions) [{tab}] {text[:160]}")
    for tab, text in notes:
        print(f"BUILDER NOTE on participant screen [{tab}] {text[:160]}")
    print(f"{'FAIL' if bad else 'PASS'}: {len(bad)} of {total} question prompts ask more than {limit} question(s)")
    print(f"{'FAIL' if notes else 'PASS'}: {len(notes)} builder/routing note(s) in participant copy")
    return 1 if bad or notes else 0


if __name__ == "__main__":
    sys.exit(main())

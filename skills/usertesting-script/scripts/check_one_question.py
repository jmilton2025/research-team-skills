#!/usr/bin/python3
"""One-question-per-prompt check for participant scripts (rule 28, added 2026-11-18;
rebuilt 2026-12-04 after the Remix multi-agent check).

Flags any participant prompt that asks 2+ things at once, e.g.
"Think about your last visit without a meal order. What were you looking for? What did you do next?"
On 11-18 a four-agent review packed several questions into single prompts and she had to
say "you should ask one question at a time" (also 11-17, rule 26 check 5).

How it counts (2026-12-04):
- Markdown with Q headers ("### Question Q7 ..." or "### Q7"): each Q block is one unit, so
  totals reconcile to the script's cards. Two asks on separate lines of one card fail.
- An "ask" is a question mark, an imperative ask sentence (Tell / Show / Describe / Name /
  Walk / List / Explain / Share ...), or a reason joined onto another ask ("... and why",
  ", and how ..."). "and what" alone is NOT a join: "the difference between what you wanted
  and what you got?" is one question.
- Lines outside Q blocks (intro and context cards) are still checked one paragraph at a time.
- This is a linter. PASS means no flagged card among the ones it read; a person still checks
  each card has one intent.

Input: a Google Doc JSON (documents.get with includeTabsContent) or a .md/.txt export.
Skips internal tabs/sections (Maze setup, programmer notes, RACI, Study at a glance) and,
inside a card, the type label, the spoken trailer, programmer lines (">") and answer options.
Exit 0 = pass, 1 = compound prompts or builder notes found (listed), 2 = bad input.

Usage: /usr/bin/python3 check_one_question.py <doc.json|script.md> [--max 1]
"""
import json
import re
import sys

INTERNAL = re.compile(r"maze setup|not participant|programmer|programming|setup notes|internal|raci|study at a glance|appendix", re.I)
QMARK = re.compile(r"\?")
Q_HEADER = re.compile(r"^#{0,6}\s*(question\s+)?q\d+\b", re.I)
ASK_VERB = re.compile(r"^(please\s+)?(tell|show|describe|name|walk|list|explain|share|rate|rank|pick|choose)\b", re.I)
JOINED = re.compile(r"(,\s*and\s+how\b|\band\s+why\b|\band\s+how\s+come\b)", re.I)
SKIP_IN_CARD = re.compile(r"^(>|[-*]\s|\d+[.)]\s|\*\*[^*]+:\*\*\s*$|please give a (verbal|written) response|please (select|choose|drag))", re.I)
# Builder/routing notes that must never reach the participant's screen (added 2026-11-20:
# "(Set skip in builder.)" and a "skip ahead" promise with no skip rule shipped in the
# Group 1 Maze test on 11-19; every persona walk flagged it). An unconfirmed CTA placeholder
# or any [TBD ...] is flagged on purpose: the script is not participant-ready until it is filled (Rule 15).
BUILDER_NOTE = re.compile(r"\bin (the )?builder\b|set skip|skip logic|skip ahead|jump to block|"
                          r"\(programmer|\bTODO\b|placeholder|\[internal|\[TBD", re.I)
SENTENCE = re.compile(r"(?<=[.?!])\s+")
# Ownership lines (RACI) in the script header are for the team, not participants.
RACI_LINE = re.compile(r"^[-*]\s*\*\*(responsible|accountable|consulted|informed):", re.I)


def asks_in(text):
    n = len(QMARK.findall(text))
    for sentence in SENTENCE.split(text):
        s = sentence.strip()
        if s and ASK_VERB.match(s) and "?" not in s:
            n += 1
        if JOINED.search(s):
            n += 1
    return n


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
            if text.strip().startswith("#"):
                style = "HEADING"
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
    card = None  # (tab, header, [lines]) while inside a Q block
    cards, loose, notes = [], [], []
    for tab, style, text in paras:
        if style.startswith("HEADING") or style == "TITLE":
            if card:
                cards.append(card)
                card = None
            skip_section = bool(INTERNAL.search(text))
            if not skip_section and Q_HEADER.match(text):
                card = (tab, text.lstrip("#").strip(), [])
            continue
        if skip_section or not text or RACI_LINE.match(text):
            continue
        if BUILDER_NOTE.search(text):
            notes.append((tab, text))
        if card is not None:
            if not SKIP_IN_CARD.match(text):
                card[2].append(text)
        else:
            loose.append((tab, text))
    if card:
        cards.append(card)
    bad = []
    for tab, header, lines in cards:
        n = asks_in(" ".join(lines))
        if n > limit:
            bad.append((tab, n, f"{header}: {' / '.join(lines)}"))
    loose_checked = 0
    for tab, text in loose:
        if "?" in text or ASK_VERB.match(text):
            loose_checked += 1
            n = asks_in(text)
            if n > limit:
                bad.append((tab, n, text))
    for tab, n, text in bad:
        print(f"COMPOUND ({n} asks) [{tab}] {text[:200]}")
    for tab, text in notes:
        print(f"BUILDER NOTE on participant screen [{tab}] {text[:160]}")
    unit = f"{len(cards)} Q cards" + (f" + {loose_checked} other prompts" if loose_checked else "") if cards else f"{loose_checked} prompts"
    print(f"{'FAIL' if bad else 'PASS'}: {len(bad)} of {unit} ask more than {limit} thing(s) (linter: a person still checks one intent per card)")
    print(f"{'FAIL' if notes else 'PASS'}: {len(notes)} builder/routing note(s) in participant copy")
    return 1 if bad or notes else 0


if __name__ == "__main__":
    sys.exit(main())

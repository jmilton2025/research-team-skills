#!/usr/bin/env python3
"""Check one intent per numbered participant prompt in native Docs or programming text.

Each Q card is one unit even across rich-text runs or paragraph breaks. Inspect
numbered paragraphs inside native task rows (not the researcher/notes bands),
nested tables and child tabs. Count question marks, imperative asks, and common
joined follow-ups. This linter cannot establish that every card has one intent.

Usage: python3 check_one_question.py reader.json|program.md --expected N
N comes from the approved plan. Without it, loose plain-text prompts can also
be reviewed, but zero inspected prompts never pass. Exit 0 clean, 1 findings,
2 bad input. Use release_script.py for a full native handoff.
"""
import argparse
import json
import re
import sys
from pathlib import Path

INTERNAL = re.compile(r"maze setup|not participant|programmer|programming|setup notes|internal|raci|study at a glance|appendix", re.I)
QMARK = re.compile(r"\?")
Q_HEADER = re.compile(r"^#{0,6}\s*(?:question\s+)?(q\d+)\b", re.I)
ASK_VERB = re.compile(r"^(please\s+)?(tell|show|describe|name|walk|list|explain|share|rate|rank|pick|choose)\b", re.I)
JOINED = re.compile(r"(,\s*and\s+how\b|\band\s+why\b|\band\s+how\s+come\b|\band\s+(?:explain|describe|tell|list|name|show)\b|\band\s+(?:what|where|when|how)\s+(?:did|do|does|would|will|could)\b)", re.I)
SKIP_IN_CARD = re.compile(r"^(>|[-*]\s|\d+[.)]\s|\*\*[^*]+:\*\*\s*$|please (?:give a (?:verbal|written) response|select one option|select all that apply|drag the items into your preferred order)\.?$)", re.I)
# Builder/routing notes that must never reach the participant's screen (added 2026-11-20:
# "(Set skip in builder.)" and a "skip ahead" promise with no skip rule shipped in the
# Group 1 Maze test on 11-19; every persona walk flagged it). An unconfirmed CTA placeholder
# or any [TBD ...] is flagged on purpose: the script is not participant-ready until it is filled (Rule 15).
BUILDER_NOTE = re.compile(r"\bin (the )?builder\b|set skip|skip logic|skip ahead|jump to block|"
                          r"\(programmer|\bTODO\b|placeholder|\[internal|\[TBD", re.I)
SENTENCE = re.compile(r"(?<=[.?!])\s+|\n+")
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


TYPE = re.compile(r'(verbal response|spoken response|single choice|multiple choice|multi.select|drag.to.rank):?', re.I)


def para(p):
    text = ''.join(e.get('textRun', {}).get('content', '') for e in p.get('elements', [])).strip()
    style = p.get('paragraphStyle', {}).get('namedStyleType', '')
    if p.get('bullet') or p.get('paragraphStyle', {}).get('bullet'):
        style = 'OPTION'
    return style, text


def native_groups(doc):
    """A group is a sequence of paragraphs in one row, or contiguous body prose.

    A template task cell can contain several numbered cards. Preserve paragraphs
    and join rich-text runs, not cells/rows/tabs into one flat string. Band and
    heading state is local to its container; a nested table owns its own state.
    """
    def content(elements, where, in_row=False):
        lines, skip = [], False
        for el in elements:
            if 'paragraph' in el:
                style, text = para(el['paragraph'])
                if style.startswith('HEADING') or style == 'TITLE' or text.startswith('#'):
                    skip = bool(INTERNAL.search(text)) and not Q_HEADER.match(text)
                if not skip:
                    lines.append((style, text))
            elif 'table' in el and not skip:
                nested = list(rows(el['table'], where))
                # A layout table inside a numbered cell can contain the rest
                # of that same prompt. Don't lint its asks as unrelated prose.
                if in_row and any(Q_HEADER.match(t) for _, t in lines) and not any(
                        Q_HEADER.match(t) for _, group in nested for _, t in group):
                    lines.extend(line for _, group in nested for line in group)
                else:
                    yield where, lines
                    lines = []
                    yield from nested
        yield where, lines

    def rows(table, where):
        band = None
        for i, row in enumerate(table.get('tableRows', []), 1):
            cells = [c.get('content', []) for c in row.get('tableCells', [])]
            if not cells:
                continue
            labels = [para(e['paragraph'])[1] for e in cells[0] if 'paragraph' in e]
            label = ' '.join(filter(None, labels)).casefold()
            rest = [e for cell in cells[1:] for e in cell]
            if (label in ('script', 'key information') or (not Q_HEADER.match(label) and INTERNAL.search(label))) and not any(
                    'table' in e or ('paragraph' in e and para(e['paragraph'])[1]) for e in rest):
                band = label
                continue
            if band not in (None, 'script'):
                continue
            # In a banded team table col 1 is the task name, not a prompt.
            elements = rest if band == 'script' and rest and not Q_HEADER.match(label) else [e for cell in cells for e in cell]
            yield from content(elements, f'{where}/row {i}', in_row=True)

    def tabs(items, path):
        for i, tab in enumerate(items, 1):
            title = tab.get('tabProperties', {}).get('title', '')
            where = f'{path}/{i}:{title}'
            if not INTERNAL.search(title):
                yield from content(tab.get('documentTab', {}).get('body', {}).get('content', []), where)
            yield from tabs(tab.get('childTabs', []), where)

    if doc.get('tabs'):
        yield from tabs(doc['tabs'], '')
    else:
        # The document title is not a tab/section classification.
        yield from content(doc.get('body', {}).get('content', []), 'body')


def text_groups(raw):
    lines = [re.sub(r'^\d+(-\d+)?\t', '', line).strip() for line in raw.splitlines()]
    yield 'text', [('HEADING' if line.startswith('#') else '', line) for line in lines]


def inspect(groups, expected=None, limit=1):
    cards, loose, errors = [], [], []
    for location, paragraphs in groups:
        card, skip = None, False
        for style, text in paragraphs:
            if re.match(r'^Q[1-4]\s+\d{4}\s*(?:·|$)', text):  # reader Doc context line, not a card
                continue
            m = Q_HEADER.match(text)
            heading = style.startswith('HEADING') or style == 'TITLE' or text.startswith('#')
            if heading:
                skip = bool(INTERNAL.search(text)) and not m
                card = None
            if skip or not text or RACI_LINE.match(text) or style == 'OPTION':
                continue
            if m:
                card = []
                cards.append((location, m[1].upper(), card))
                if heading and location == 'text':  # Markdown heading is the platform tag, not the prompt
                    continue
                text = text[m.end():].lstrip(' .:—–-\t')
            elif heading:
                continue
            if BUILDER_NOTE.search(text):
                errors.append(f'BUILDER NOTE [{location}]: {text[:140]}')
            if not text or TYPE.fullmatch(text):
                continue
            if card is not None:
                if not SKIP_IN_CARD.match(text):
                    card.append(text)
            elif '?' in text or ASK_VERB.match(text):
                loose.append((location, '', [text]))

    bad = 0
    for location, label, lines in cards + loose:
        if not lines:
            errors.append(f'EMPTY {label} [{location}]: no participant copy inspected')
        n = sum(asks_in(line) for line in lines)
        if n > limit:
            bad += 1
            errors.append(f'COMPOUND ({n} asks) [{location}] {label}: {" / ".join(lines)[:160]}')
    if not cards and not loose:
        errors.append('No participant prompts inspected')
    if expected is not None and len(cards) != expected:
        errors.append(f'Inspected {len(cards)} numbered cards; expected {expected} from the plan')
    if expected is not None and len(cards) == expected:
        numbers = [int(label[1:]) for _, label, _ in cards]
        by_tab = {}
        for location, label, _ in cards:
            by_tab.setdefault(location.split('/row ')[0], []).append(int(label[1:]))
        def flat(ns):
            return ns == list(range(1, len(ns) + 1))
        if not flat(numbers) and not all(flat(ns) for ns in by_tab.values()):
            errors.append('Numbered cards are duplicated, missing, or out of order')
    unit = f'{len(cards)} Q cards' if cards or expected is not None else f'{len(loose)} prompts'
    return errors, f'{bad} of {unit} ask more than {limit} thing(s)' + (f'; also checked {len(loose)} unnumbered prompts' if cards and loose else '')


def positive(value):
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError('must be at least 1')
    return n


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', type=Path)
    parser.add_argument('--expected', type=positive)
    parser.add_argument('--max', type=positive, default=1)
    args = parser.parse_args()
    try:
        raw = args.path.read_text(encoding='utf-8')
        if args.path.suffix.lower() == '.json' or raw.lstrip().startswith('{'):
            doc = json.loads(raw)
            if not isinstance(doc, dict) or not ('body' in doc or 'tabs' in doc):
                raise ValueError('expected a Docs documents.get response')
            if args.expected is None:
                raise ValueError('native Docs require --expected N from the approved plan')
            groups = native_groups(doc)
        else:
            groups = text_groups(raw)
        errors, summary = inspect(groups, args.expected, args.max)
    except (OSError, ValueError, AttributeError, TypeError) as exc:
        parser.exit(2, f'Input error: {exc}\n')
    for error in errors:
        print(error)
    print(('FAIL' if errors else 'PASS') + ': ' + summary + ' (a person still checks intent)')
    return int(bool(errors))


if __name__ == '__main__':
    sys.exit(main())

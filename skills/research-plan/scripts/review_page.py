#!/usr/bin/env python3
"""Build a standalone section review, then apply the completed review to its exact draft.

  review_page.py build DRAFT.md review.html [--choices choices.json]
  review_page.py apply DRAFT.md review.txt APPROVED.md [--choices choices.json]

Use the same choices file for both commands. No plugin, server, or third-party package.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parents[1] / 'assets' / 'section-review.html'
TIMELINE, OVERVIEW = '# Research Timeline', '# Project Plan Overview'
BEGIN, END = '-----BEGIN REVIEW-----', '-----END REVIEW-----'
BANDS = ('KEY INFORMATION', 'PROJECT DETAILS', 'DELIVERABLES & NEXT STEPS', 'APPENDIX')
SECTIONS = [
    ('s1', 'Section 1 — Context & Foundation', 'Review the background and its sources.'),
    ('s2', 'Section 2 — Research Design', 'Choose the objectives and review the design.'),
    ('s3', 'Section 3 — Outputs', 'Confirm deliverables, next steps and resources.'),
]
CORE = {
    'Topic': 's1', 'Background': 's1', 'Existing insights': 's1', 'Hypotheses': 's1',
    'Objectives': 's2', 'Key research questions': 's2', 'What decisions will be made with this research?': 's2',
    'Method & approach': 's2', 'What does success look like?': 's3', 'Dependencies & guardrails': 's3',
    'Deliverables': 's3', 'Timeline': 's3', 'Next steps': 's3', 'Additional UXR documents': 's3',
    'Resources from XFN': 's3',
}


class ReviewError(ValueError):
    pass


def cells(line):
    return [s.strip().replace(r'\|', '|') for s in re.split(r'(?<!\\)\|', line.strip()[1:-1])]


def cell_text(value):
    return re.sub(r'\s*<br\s*/?>\s*', '\n', value).strip()


def encode_cell(text):
    return '<br>'.join(s.rstrip() for s in text.splitlines() if s.strip()).replace('|', r'\|')


def read_draft(text):
    lines = text.splitlines()
    try:
        t = lines.index(TIMELINE)
        o = lines.index(OVERVIEW, t + 1)
    except ValueError as exc:
        raise ReviewError('Expected Research Timeline and Project Plan Overview headings in that order') from exc
    pre = lines[:t]
    banner = next((s for s in pre if re.match(r'^\s*(?:>\s*)?⚠️', s)), None)
    comments = [s for s in pre if s.lstrip().startswith('<!--')]
    opening = '\n'.join(s for s in pre if s != banner and s not in comments).strip('\n')
    title = next((s[2:] for s in opening.splitlines() if s.startswith('# ')), 'Research plan')
    milestones = []
    for s in lines[t+1:o]:
        if s.strip().startswith('|'):
            pair = cells(s)
            if pair[0] == 'Timing' or re.fullmatch(r':?-{3,}:?', pair[0]):
                continue
            if len(pair) != 2:
                raise ReviewError('Expected two timeline columns')
            milestones.append(' | '.join(pair))
        elif s.strip().startswith('*'):
            milestones.append(s.strip())
    blocks = []
    band, indices = '', {}
    for i in range(o+1, len(lines)):
        if not lines[i].strip().startswith('|'):
            continue
        pair = cells(lines[i])
        label = pair[0].strip('*').strip()
        if label in BANDS:
            band = label
        elif label not in ('Section / element', 'TL;DR summary of findings') and not re.fullmatch(r':?-{3,}:?', label):
            if len(pair) != 2 or label in indices:
                raise ReviewError(f'Invalid or duplicate overview row: {label}')
            indices[label] = i
            blocks.append(dict(key='row:' + label, label=label, text=cell_text(pair[1]), removable=label not in CORE,
                               section=CORE.get(label, 's2' if band == 'PROJECT DETAILS' else 's3')))
    if not {'Objectives', 'Background'} <= indices.keys():
        raise ReviewError('Expected Background and Objectives in the overview')
    # Review context before logistics. This changes presentation order, not the Doc template.
    order = ['Background', 'Existing insights', 'Hypotheses', 'Topic', 'Objectives']
    blocks.sort(key=lambda b: order.index(b['label']) if b['label'] in order else len(order))
    blocks.extend([dict(key='opening', label='Title, date & RACI', section='s1', text=opening, removable=False),
                   dict(key='timeline', label='Leadership timeline', section='s3', text='\n'.join(milestones), removable=False)])
    return dict(lines=lines, t=t, o=o, blocks=blocks, indices=indices, banner=banner, comments=comments, title=title)


def read_choices(path):
    choices = json.loads(Path(path).read_text(encoding='utf-8')) if path else []
    if not isinstance(choices, list):
        raise ReviewError('Choices must be a list')
    ids = set()
    for c in choices:
        if not isinstance(c, dict) or not all(isinstance(c.get(k), str) and c[k].strip() for k in ('id', 'question')):
            raise ReviewError('Each choice needs an id and question')
        opts = c.get('options')
        if c['id'] in ids or not isinstance(opts, list) or not 1 <= len(opts) <= 4:
            raise ReviewError('Use unique choice IDs and one to four options per choice')
        ids.add(c['id'])
        if not all(isinstance(x, dict) and isinstance(x.get('label'), str) and x['label'].strip() for x in opts):
            raise ReviewError('Each option needs a label')
        if len({x['label'] for x in opts}) != len(opts):
            raise ReviewError('Choice labels must be unique within a decision')
        if not isinstance(c.get('affects', []), list) or not all(isinstance(x, str) for x in c.get('affects', [])):
            raise ReviewError('Choice affects must be a list of row labels')
    return choices


def digest(text, choices):
    if choices:
        text += '\0' + json.dumps(choices, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def build(text, plan, choices, output):
    data = dict(version=2, digest=digest(text, choices), title=plan['title'], banner=plan['banner'], blocks=plan['blocks'],
                choices=choices, sections=SECTIONS, begin=BEGIN, end=END)
    substitutions = {'__DATA__': json.dumps(data, ensure_ascii=False).replace('<', r'\u003c'),
                     '__TITLE__': html.escape(plan['title'])}
    page = re.sub(r'__DATA__|__TITLE__', lambda m: substitutions[m[0]], TEMPLATE.read_text(encoding='utf-8'))
    output.write_text(page, encoding='utf-8')
    print(f'PASS: standalone review page written -> {output}')


def read_review(path):
    lines = Path(path).read_text(encoding='utf-8').splitlines()
    if lines.count(BEGIN) != 1 or lines.count(END) != 1 or lines.index(END) <= lines.index(BEGIN):
        raise ReviewError('Missing review boundary; press Copy my review again')
    result = json.loads('\n'.join(lines[lines.index(BEGIN)+1:lines.index(END)]))
    if not isinstance(result, dict):
        raise ReviewError('Expected a completed review')
    return result


def validate(review, text, plan, choices):
    if review.get('digest') != digest(text, choices):
        raise ReviewError('This review is from a different draft or choices file; reopen the current review')
    if review.get('version') != 2 or review.get('unreviewed') != []:
        raise ReviewError('A completed section review is required; rebuild older pages and approve every section')
    sections = review.get('approvedSections')
    expected = {s[0] for s in SECTIONS}
    if not isinstance(sections, list) or not all(isinstance(s, str) for s in sections) or len(sections) != len(expected) or set(sections) != expected:
        raise ReviewError('Approve each section before applying the review')
    selected = review.get('choices')
    possible = {c['id']: {o['label'] for o in c['options']} for c in choices}
    if not isinstance(selected, dict) or selected.keys() != possible.keys() or any(not isinstance(v, str) or v not in possible[k] for k,v in selected.items()):
        raise ReviewError('Missing or unknown decision; rebuild with the same choices file')
    keys = {b['key']: b for b in plan['blocks']}
    rows = review.get('rows')
    if not isinstance(rows, dict) or not rows.keys() <= keys.keys():
        raise ReviewError('Review names a part outside the draft')
    for key, r in rows.items():
        if not isinstance(r, dict) or not isinstance(r.get('comment',''), str) or r.get('status') not in (None,'keep','edit','remove'):
            raise ReviewError(f'Invalid review entry: {key}')
        if r.get('status') == 'remove' and not keys[key]['removable']:
            raise ReviewError(f'{key} is a required row and cannot be removed')
        if 'text' in r and r.get('status') != 'edit':
            raise ReviewError(f'Unapplied edit for {key}; use the current page to export again')
        if r.get('status') == 'edit':
            if not isinstance(r.get('text'),str) or not r['text'].strip():
                raise ReviewError(f'Edited {key} is empty')
            if key == 'row:Objectives' and not all(re.fullmatch(r'\s*[-•]\s+\S.*', x) for x in r['text'].splitlines()):
                raise ReviewError('Keep at least one nonempty objective, one bullet per line')
    return rows


def apply(text, plan, choices, review_path, output):
    review = read_review(review_path)
    rows = validate(review, text, plan, choices)
    lines = list(plan['lines'])
    drop = set()
    messages = []
    for label, i in plan['indices'].items():
        item = rows.get('row:' + label, {})
        if item.get('status') == 'remove':
            drop.add(i)
            messages.append(f'REMOVED: {label}')
        if item.get('status') == 'edit':
            lines[i] = f'| **{label}** | {encode_cell(item["text"])} |'
            messages.append(f'EDITED: {label}')
    lines = [line for i,line in enumerate(lines) if i not in drop]
    t, o = plan['t'], plan['o']
    if rows.get('timeline', {}).get('status') == 'edit':
        body = []
        note = next((s.strip() for s in lines[t+1:o] if s.strip().startswith('*')), '')
        for line in rows['timeline']['text'].splitlines():
            if not line.strip():
                continue
            if line.startswith('*') and ' | ' not in line:
                note = line
                continue
            if ' | ' not in line:
                raise ReviewError('Timeline needs a timing label and milestone separated by |')
            timing, milestone = line.split(' | ', 1)
            body.append(f'| {encode_cell(timing)} | {encode_cell(milestone)} |')
        lines[t:o] = [TIMELINE, '', '| Timing | Leadership milestone |', '|---|---|', *body, '', *([note,''] if note else []), '---', '']
        messages.append('EDITED: Leadership milestones')
    if rows.get('opening', {}).get('status') == 'edit':
        opening = rows['opening']['text'].strip().splitlines()
        if plan['banner']:
            last = max((i + 1 for i, s in enumerate(opening) if s.startswith('- **')), default=len(opening))
            opening[last:last] = ['', plan['banner']]
        lines[:t] = plan['comments'] + ([''] if plan['comments'] else []) + opening + ['']
        messages.append('EDITED: Title, date & RACI')
    output.write_text('\n'.join(lines).rstrip('\n') + '\n', encoding='utf-8')
    for message in messages or ['NO CHANGES: approved as drafted']:
        print(message)
    for key, value in review['choices'].items():
        print(f'CHOICE: {key} = {value}')
    for b in plan['blocks']:
        comment = rows.get(b['key'], {}).get('comment')
        if comment:
            print(f'COMMENT: {b["label"]}: {comment}')
    print(f'PASS: approved plan written -> {output}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('build', 'apply'):
        p = sub.add_parser(name)
        p.add_argument('draft', type=Path)
        if name == 'apply':
            p.add_argument('review')
        p.add_argument('out', type=Path)
        p.add_argument('--choices')
    args = parser.parse_args()
    try:
        text = args.draft.read_text(encoding='utf-8')
        plan = read_draft(text)
        choices = read_choices(args.choices)
        if args.command == 'build':
            build(text, plan, choices, args.out)
        else:
            apply(text, plan, choices, args.review, args.out)
    except (ValueError, OSError) as e:
        print(f'FAIL: {e}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())

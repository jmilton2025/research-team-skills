#!/usr/bin/env python3
"""Guide-only print preparation and read-only handoff gate. Never creates or edits a Doc."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import subprocess
import sys

import page_evidence
import script_doc_layout as template


def validate_guide(spec):
    template.validate_spec(spec)
    if spec.get('kind') != 'guide' or template.band_names(spec) != ['Key Information','Script','Notes for the Moderator']:
        raise ValueError('Expected the single three-band moderator guide template')
    for name, labels in [('key_information', ['Goal','Research questions','Hypotheses','Background','Format','Participants','Length','Session flow']),
                         ('programmer_notes', ['Pre-session checklist','Post-session debrief'])]:
        if [label for label, _ in spec[name]] != labels:
            raise ValueError(f'Guide {name} row order must be: {", ".join(labels)}')


def check_guide_pages(pages, spec):
    evidence = page_evidence.PageEvidence(pages)
    items = [(kind, text) for kind, text, _ in template.top_paragraphs(spec) if kind != 'placeholder']
    for row in template.table_rows(spec):
        for cell in row['cells']:
            items.extend((kind, text) for kind, text, _ in cell)
    check_items(evidence, items)
    return evidence.problems


def check_items(evidence, items):
    pending = None
    for kind, text in items:
        where = evidence.locate(text, f'{kind} {text[:44]}')
        if not where:
            continue
        if pending and pending[0] != where[0]:
            evidence.problems.append(f'Page {pending[0]}: isolated heading {pending[1]}')
        pending = (where[1], text) if kind in ('heading', 'band', 'type', 'label') else None
    if pending:
        evidence.problems.append(f'Page {pending[0]}: isolated final heading {pending[1]}')


def plain_pages(pages, doc, spec):
    """No template claim on this path. Read back and match the actual native paragraphs."""
    evidence = page_evidence.PageEvidence(pages)
    labels = {t for row in template.table_rows(spec) for cell in row['cells'] for k,t,_ in cell
              if k in ('type','band','label')}
    def items(nodes):
        for node in nodes:
            if p := node.get('paragraph'):
                text = template.para_text(p).strip()
                if text:
                    named = p.get('paragraphStyle',{}).get('namedStyleType','')
                    yield ('heading' if named.startswith('HEADING_') or text in labels else 'body'), text
            if 'table' in node:
                for row in node['table']['tableRows']:
                    for cell in row['tableCells']:
                        yield from items(cell['content'])
    expected = list(items(template.body(doc)))
    if not expected:
        evidence.problems.append('No native paragraphs to verify')
    check_items(evidence, expected)
    return evidence.problems


def pagination_batch(doc, spec):
    """Formatting only, plus redundant empty paragraphs after the table. Bind to this fetch."""
    problems = template.verify(doc, spec)
    if problems:
        raise ValueError('Template readback failed before pagination: ' + '; '.join(problems))
    rev = doc.get('revisionId')
    if not rev:
        raise ValueError('Missing revision; cannot plan pagination')
    table = template.tables(doc)[0]
    requests = []
    def keep(node):
        if not node['paragraph'].get('paragraphStyle',{}).get('keepWithNext'):
            start = node['startIndex']
            requests.append({'updateParagraphStyle': {'range': {'startIndex': start,'endIndex': start+1},
                             'paragraphStyle': {'keepWithNext': True}, 'fields': 'keepWithNext'}})
    nodes = template.body(doc)
    for node in nodes[:nodes.index(table)]:
        if 'paragraph' in node and template.para_text(node['paragraph']).strip() == template.STYLE['top']['heading']['text']:
            keep(node)
    for row, expected in zip(table['table']['tableRows'], template.table_rows(spec)):
        for cell, plan in zip(row['tableCells'], expected['cells']):
            for node, (kind, _, _) in zip(cell['content'], plan):
                if kind in ('type','band'):
                    keep(node)
    tail = nodes[nodes.index(table)+1:]
    # Never touch the required final newline, nontext objects, or any study content.
    if len(tail) > 1 and all([e.get('textRun',{}).get('content') for e in n.get('paragraph',{}).get('elements',[])] == ['\n'] for n in tail):
        requests.append({'deleteContentRange': {'range': {'startIndex': tail[0]['startIndex'], 'endIndex': tail[-1]['startIndex']}}})
    return {'writeControl': {'requiredRevisionId': rev}, 'requests': requests}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('preflight')
    sub.add_parser('validate').add_argument('--spec', required=True, type=Path)
    for cmd in ('plan-pagination', 'verify'):
        p = sub.add_parser(cmd)
        p.add_argument('--doc', required=True, type=Path); p.add_argument('--spec', required=True, type=Path)
        if cmd == 'verify':
            p.add_argument('--pdf', required=True, type=Path)
            p.add_argument('--plain', action='store_true', help='Disclosed plain-native fallback; no template claim')
    a = ap.parse_args(argv)
    try:
        if a.cmd == 'preflight':
            page_evidence.preflight(); print('Local page tools available (not authorization or Drive preflight)'); return 0
        spec = json.loads(a.spec.read_text(encoding='utf-8'))
        validate_guide(spec)
        if a.cmd == 'validate':
            print('Guide spec matches the native table contract (not delivery)'); return 0
        doc = json.loads(a.doc.read_text(encoding='utf-8'))
        if not doc.get('revisionId'): raise ValueError('Missing native revision')
        if 'tabs' in doc and (len(doc['tabs']) != 1 or doc['tabs'][0].get('childTabs')):
            raise ValueError('Expected one guide tab; ambiguous layout/export')
        if a.cmd == 'plan-pagination':
            print(json.dumps(pagination_batch(doc, spec))); return 0
        pages = page_evidence.read_pages(a.pdf)
        problems = plain_pages(pages, doc, spec) if a.plain else template.verify(doc, spec) + check_guide_pages(pages, spec)
        if problems: raise ValueError('\n'.join(dict.fromkeys(problems)))
        print('PASS: '+('plain-native pages (no template claim)' if a.plain else 'guide template and PDF pages')+'; inspect every page before handoff')
        return 0
    except (ValueError, OSError, KeyError, IndexError, subprocess.SubprocessError) as exc:
        print(f'FAIL: {exc}', file=sys.stderr); return 1


if __name__ == '__main__':
    sys.exit(main())

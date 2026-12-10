#!/usr/bin/env python3
"""Read-only UserTesting release gate after the shared layout builder.

Read the actual native Doc (or a saved documents.get response) and the separate
programmer copy. The question budget comes from the approved plan. Never write
or rebuild a Doc to rerun verification.
"""
import argparse
import json
from pathlib import Path

import check_one_question as prompt
import script_doc_layout as layout


def tab_by_id(tabs, target):
    for tab in tabs:
        if tab.get('tabProperties', {}).get('tabId') == target:
            return tab['documentTab']
        child = tab_by_id(tab.get('childTabs', []), target)
        if child is not None:
            return child
    return None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument('--doc-id', help='authorized native read, including child tabs')
    inputs.add_argument('--doc', type=Path, help='offline documents.get JSON, includeTabsContent=true')
    parser.add_argument('--spec', required=True, type=Path)
    parser.add_argument('--program', required=True, type=Path)
    parser.add_argument('--expected', required=True, type=prompt.positive)
    parser.add_argument('--tab-id', help='group tab owning this spec and programming copy')
    parser.add_argument('--total-expected', type=prompt.positive, help='all groups combined, required with --tab-id')
    args = parser.parse_args(argv)
    if bool(args.tab_id) != bool(args.total_expected):
        parser.error('provide both --tab-id and --total-expected for a multi-group script')
    try:
        spec = json.loads(args.spec.read_text(encoding='utf-8'))
        layout.validate_spec(spec)
        slots = sum('n' in q for item in spec['script'] for group in item.get('groups', []) for q in group['questions'])
        errors, summary = prompt.inspect(prompt.text_groups(args.program.read_text(encoding='utf-8')), args.expected)
        print('Programmer copy:', summary)
        if slots != args.expected:
            errors.append(f'Spec has {slots} slots, expected {args.expected}')
        if args.doc_id:
            doc = layout._call(['docs', 'documents', 'get', '--params', json.dumps({
                'documentId': args.doc_id, 'includeTabsContent': True})])
        else:
            doc = json.loads(args.doc.read_text(encoding='utf-8'))
        findings, summary = prompt.inspect(prompt.native_groups(doc), args.total_expected or args.expected)
        print('Reader Doc (all participant tabs):', summary)
        errors.extend(findings)
        if args.tab_id:
            doc = tab_by_id(doc.get('tabs', []), args.tab_id)
            if doc is None:
                raise ValueError('group tab not found in full native readback')
            findings, summary = prompt.inspect(prompt.native_groups(doc), args.expected)
            print('Group tab:', summary)
            errors.extend(findings)
        errors.extend(layout.verify(doc, spec))
        for error in errors:
            print('FAIL:', error)
        if not errors:
            print(f'PASS: reader layout and both copies checked against {args.expected} approved slots')
        return int(bool(errors))
    except (ValueError, OSError, KeyError, IndexError, TypeError, AttributeError) as exc:
        parser.exit(2, f'Cannot verify script: {exc}\n')


if __name__ == '__main__':
    raise SystemExit(main())

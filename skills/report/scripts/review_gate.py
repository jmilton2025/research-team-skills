"""Check the revision and provenance of two local pre-delivery review receipts.

Metadata is evidence of recorded checks, not authentication or sharing permission.
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def check(draft, author, receipts, now=None):
    problems = []
    roles, reviewers = set(), set()
    author = author.strip().casefold()
    if not author:
        problems.append('supply the actual draft author ID')
    if len(receipts) != 2:
        problems.append('two independent reviewer receipts required')
    data = draft.read_bytes()
    if not data.strip():
        problems.append('empty draft')
    target = hashlib.sha256(data).hexdigest()
    for path in receipts:
        note = json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(note, dict):
            problems.append('invalid receipt'); continue
        role = note.get('role'); reviewer = note.get('reviewer')
        if not isinstance(reviewer, str) or not reviewer.strip():
            problems.append('missing reviewer ID'); continue
        identity = reviewer.strip().casefold()
        if identity in reviewers or identity == author:
            problems.append('reviewer must be distinct from the other reviewer and author')
        if role not in ('evidence', 'stakeholder') or role in roles:
            problems.append('need one evidence and one stakeholder review')
        else:
            roles.add(role)
        reviewers.add(identity)
        if note.get('draft_sha256') != target:
            problems.append('stale or missing draft fingerprint')
        if note.get('verdict') != 'ready' or note.get('open_must_fixes') != [] or note.get('unverified_claims') != []:
            problems.append('a review is incomplete, an evidence claim is unsupported, or a must-fix is open')
        if not isinstance(note.get('checked'), str) or not note['checked'].strip():
            problems.append('missing reviewer observation')
        try:
            when = datetime.fromisoformat(str(note.get('reviewed_at','')).replace('Z', '+00:00'))
            if when.utcoffset() is None or when > (now or datetime.now(timezone.utc)):
                raise ValueError
        except (ValueError, OverflowError):
            problems.append('record the actual past or present review time, with timezone')
    return problems


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('draft', type=Path); ap.add_argument('--author', required=True)
    ap.add_argument('--review', type=Path, action='append', default=[])
    args = ap.parse_args()
    try:
        errors = check(args.draft, args.author, args.review)
    except (ValueError, TypeError, OSError) as exc:
        errors = [f'could not check review evidence: {type(exc).__name__}']
    print(json.dumps({'ready_for_requested_delivery': not errors, 'problems': errors}))
    return int(bool(errors))

if __name__ == '__main__':
    raise SystemExit(main())

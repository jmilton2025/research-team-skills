#!/usr/bin/env python3
"""Bind Sheet source-bearing cells to an independently pinned, local deidentified intake.

freeze SCOPE.json --out LOCK creates a new private lock and prints its SHA-256.
Validators never freeze inputs or take a source, digest or assertion from the packet.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys

import sheet_contract as sc


class SourceError(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise SourceError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate key in source scope')
        result[key] = value
    return result


def digest(data):
    return hashlib.sha256(data).hexdigest()


def approved_bytes(spec, base, suffixes, freezing):
    path = (base / spec['file']).resolve(strict=True)
    require(path.suffix.lower() in suffixes and Path(spec['file']).suffix.lower() in suffixes
            and path.is_file(), 'source must be an explicitly scoped deidentified file of the supported type')
    data = path.read_bytes()
    if freezing:
        spec.update(file=str(path))
    require(digest(data) == spec['sha256'], 'source bytes differ from intake; restore the approved snapshot')
    return path.name, data.decode('utf-8-sig')


def norm(text):
    return ' '.join(text.split())


class SourceIndex:
    def __init__(self):
        self.outcomes = {}
        self.paths = set()
        self.blocks = {}    # group -> set of block IDs (includes restricted and missing blocks)
        self.rows = {}      # (group, case) -> original source record ID
        self.cells = {}     # (group, case, block) -> source text or typed missingness
        self.passages = {}  # (case, source name, exact locator) -> (cell key, source text)

    def row(self, group, case, record):
        require(isinstance(case, str) and sc.CASE_KEY_RE.fullmatch(case), 'invalid deidentified case key in source')
        require((group, case) not in self.rows, 'ambiguous source case; capture the intended record grain before coding')
        self.rows[group, case] = record

    def cell(self, key, value, source, locator):
        require(key not in self.cells, 'duplicate source cell mapping')
        value = norm(value) or '[No response]'
        self.cells[key] = value
        if value not in sc.MARKERS:
            address = (key[1], source, locator)
            require(address not in self.passages, 'ambiguous source locator')
            self.passages[address] = key, value


def csv_group(index, group, spec, base, freezing):
    name, text = approved_bytes(spec, base, {'.csv', '.tsv'}, freezing)
    index.paths.add(str((base / spec['file']).resolve()))
    reader = csv.reader(io.StringIO(text, newline=''), delimiter='\t' if name.lower().endswith('.tsv') else ',', strict=True)
    header = next(reader, [])
    require(header[:2] == ['Case key', 'Source row'] and len(header) == len(set(header)) and all(header),
            'expected unique deidentified CSV headers beginning Case key, Source row')
    blocks = spec['blocks']; index.blocks[group] = set(blocks)
    fields = [v for v in blocks.values() if v != sc.RESTRICTED_MARKER]
    excluded = set(spec.get('excluded_columns', []))
    slot = spec.get('block_column')  # long-form: one observation per case / scheduled block
    mapped = set(fields) | ({slot} if slot else set())
    require((slot or len(fields) == len(set(fields))) and not mapped.intersection(excluded)
            and slot not in fields and mapped | excluded == set(header[2:]),
            'source columns must be uniquely mapped or explicitly excluded')
    columns = {b: header.index(v) for b, v in blocks.items() if v != sc.RESTRICTED_MARKER}
    audited = {(ref, block): marker for ref, markers in spec.get('blank_markers', {}).items()
               for block, marker in markers.items()}
    outcomes = {(ref, b): label for ref, labels in spec.get('outcome_labels', {}).items() for b, label in labels.items()}
    slot_index = header.index(slot) if slot else None
    records = set(); cases = set()
    for row in reader:
        require(len(row) == len(header), 'ragged source row: missing fields are not empty cells')
        case, ref = spec.get('case_prefix', '') + row[0], row[1]
        require(re.fullmatch(r'[1-9]\d*', ref) and ref not in records, 'invalid or duplicate Source row')
        records.add(ref)
        if not slot or case not in cases:
            index.row(group, case, ref)
        cases.add(case)
        present = [row[slot_index]] if slot else blocks
        for block in present:
            require(block in blocks, 'source entry is outside the authorized block schedule')
            field = blocks[block]
            value = row[columns[block]] if block in columns else sc.RESTRICTED_MARKER
            if (ref, block) in audited:
                marker = audited.pop((ref, block))
                require(not norm(value) and marker in sc.MARKERS, 'missingness override requires an actual empty source cell')
                value = marker
            if (ref, block) in outcomes:
                label = outcomes.pop((ref, block))
                require(label in {'Completed', 'Completed with help', 'Not completed'} and norm(value)
                        and norm(value) not in sc.MARKERS, 'outcome label needs a nonempty source observation')
                index.outcomes[group, case, block] = label
            index.cell((group, case, block), value, name, f'record {ref} · {field}')
    require(records and not audited and not outcomes, 'empty source or unresolved blank-cell locator')
    if slot:
        for case in cases:
            for block in blocks:
                key = group, case, block
                if key not in index.cells:
                    index.cell(key, sc.RESTRICTED_MARKER if block not in columns else '[No response]', name, '')


def text_group(index, group, spec, base, freezing):
    # The intake guide assigns actual (1-based, inclusive) lines to blocks, not analyst-written answers.
    for session in spec['sessions']:
        name, text = approved_bytes(session, base, {'.txt', '.md', '.vtt', '.srt'}, freezing)
        index.paths.add(str((base / session['file']).resolve()))
        case, blocks = session['case'], session['blocks']; lines = text.splitlines()
        index.row(group, case, name)
        require(index.blocks.setdefault(group, set(blocks)) == set(blocks), 'inconsistent guide blocks across sessions')
        used = set()
        for block, span in blocks.items():
            key = group, case, block
            if isinstance(span, str) and span in sc.MARKERS:
                index.cell(key, span, name, ''); continue
            require(isinstance(span, list) and len(span) == 2 and all(type(i) is int for i in span),
                    'session block needs an inclusive source line range or audited missingness marker')
            start, end = span
            require(1 <= start <= end <= len(lines) and not used.intersection(range(start, end+1)), 'invalid or overlapping source lines')
            used.update(range(start, end+1))
            loc = f'line {start}' if start == end else f'lines {start}-{end}'
            index.cell(key, '\n'.join(lines[start-1:end]), name, loc)
            if start != end:
                for i in range(start, end+1):
                    if norm(lines[i-1]) and norm(lines[i-1]) not in sc.MARKERS:
                        index.passages[case, name, f'line {i}'] = key, norm(lines[i-1])


def source_index(spec, base, freezing=False):
    index = SourceIndex()
    require(isinstance(spec, dict) and set(spec) == {'groups'} and isinstance(spec['groups'], dict) and spec['groups'],
            'expected an external intake scope, not a Sheet or findings packet')
    for group, group_spec in spec['groups'].items():
        if 'sessions' in group_spec:
            text_group(index, group, group_spec, base, freezing)
        else:
            csv_group(index, group, group_spec, base, freezing)
        require(index.blocks.get(group) and all(sc.BLOCK_ID_RE.fullmatch(b) for b in index.blocks[group]), 'invalid intake block IDs')
    return index


def load_intake():
    path = os.environ.get('ANALYSIS_SOURCE_LOCK'); pin = os.environ.get('ANALYSIS_SOURCE_PIN', '')
    require(path and re.fullmatch('[0-9a-f]{64}', pin), 'set ANALYSIS_SOURCE_LOCK and the independently retained ANALYSIS_SOURCE_PIN from intake')
    lock = Path(path).resolve(strict=True)
    require(not lock.name.lower().endswith('.key.json'), 'a private key is never an analysis input')
    data = lock.read_bytes()
    require(digest(data) == pin, 'source lock does not match the independent intake pin')
    return source_index(json.loads(data, object_pairs_hook=unique), lock.parent)


# Only presentation wrappers may differ; an outcome classification also needs its own intake binding.
PREFIX = re.compile(r'^(?:Observed|Said|Said during task|Said after task|Said at check-in|Entry|Selected / typed response|Voice transcript|Outcome): ')
CITATION = re.compile(r' \((E\d{2,})\)$')


def reconcile(sheet, index):
    errors = []
    evidence = {}
    for t in sc._by_role(sheet, 'evidence'):
        for i, row in enumerate(t['rows'], 1):
            eid, case, source, locator, text = row[:5]
            located = index.passages.get((case, source, locator))
            excerpt = norm(text)
            if row[8] in {'verbatim', 'normalized_verbatim'} and (excerpt[:1], excerpt[-1:]) in {('"','"'), ('“','”')}:
                excerpt = excerpt[1:-1].strip()
            if not located or not excerpt or not re.search(r'(?<!\w)' + re.escape(excerpt) + r'(?!\w)', located[1]):
                errors.append(f'Evidence row {i}: text or locator does not match the authorized case and source cell')
            else:
                evidence[eid] = located[0]
    seen = set(); groups = set()
    for t in sc._by_role(sheet, 'group'):
        group = t['name']; groups.add(group)
        blocks = [h.split(' · ', 1)[0] for h in t['header'][len(sc.GROUP_START):-len(sc.QA_END)]]
        if set(blocks) != index.blocks.get(group):
            errors.append('group block coverage differs from authorized scope'); continue
        for i, row in enumerate(t['rows'], 1):
            key = group, row[0]; seen.add(key)
            if index.rows.get(key) != row[1]:
                errors.append(f'group row {i}: case or source record differs from intake'); continue
            for j, block in enumerate(blocks, len(sc.GROUP_START)):
                cell = (*key, block); expected = index.cells[cell]; shown = norm(row[j]); ok = shown == expected
                if not ok and expected not in sc.MARKERS:
                    cite = CITATION.search(shown)
                    core = shown[:cite.start()] if cite else shown
                    outcome = index.outcomes.get(cell)
                    matches = core == expected or PREFIX.sub('', core, count=1) == expected
                    if outcome and core == f'Outcome: {outcome}; Observed: {expected}':
                        matches = True
                    ok = matches and (not cite or evidence.get(cite[1]) == cell)
                if not ok:
                    errors.append(f'group row {i}, block {block}: does not match the authorized source cell or missingness')
    if groups != set(index.blocks) or seen != set(index.rows):
        errors.append('group or case coverage differs from authorized source rows')
    return errors


def source_errors(sheet):
    try:
        return reconcile(sheet, load_intake())
    except SourceError as e:
        return [str(e)]
    except (OSError, UnicodeError, csv.Error, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return ['invalid or inaccessible deidentified intake; check the private scope, files and locators']


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('command', choices=['freeze']); p.add_argument('scope'); p.add_argument('--out', required=True)
    a = p.parse_args()
    try:
        scope = Path(a.scope).resolve(strict=True)
        require(not scope.name.lower().endswith('.key.json'), 'never open a private key')
        spec = json.loads(scope.read_bytes(), object_pairs_hook=unique)
        source_index(spec, scope.parent, freezing=True)
        data = json.dumps(spec, ensure_ascii=False, sort_keys=True).encode()
        with os.fdopen(os.open(a.out, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as f:
            f.write(data)
        print(digest(data)); return 0
    except (OSError, ValueError, csv.Error, KeyError, TypeError, AttributeError, IndexError):
        print('Cannot freeze intake: check scoped deidentified files, unique mappings and a new lock filename.', file=sys.stderr); return 1


if __name__ == '__main__':
    raise SystemExit(main())

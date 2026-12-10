"""Semantic styles and page acceptance for the native team-plan template."""
from __future__ import annotations

import re

from page_evidence import PageEvidence, fingerprint

SERIF, SANS = 'DM Serif Display', 'DM Sans'
HEADINGS = ('Project Plan Overview', 'Research Timeline')
# The line under the title: "Decision rule:" when it copies the decision row's Proposed definitions
# bullet, "Proposed decision rule:" when it falls back to the row's first bullet.
DECISION_LABELS = ('Decision rule:', 'Proposed decision rule:')
BANDS = ('Key Information', 'Project Details', 'Appendix')


def visible(p):
    def text(e):
        if 'person' in e:
            props = e['person']['personProperties']
            return props.get('name') or props.get('email', '')
        if 'richLink' in e:
            return e['richLink']['richLinkProperties'].get('title', '')
        return e.get('textRun', {}).get('content', '')
    return ''.join(map(text, p['elements'])).strip()


def paragraphs(doc):
    """(element, font, semantic role, row identity) in native reading order."""
    top = 0
    for el in doc['body']['content']:
        if 'paragraph' in el and (text := visible(el['paragraph'])):
            role = 'heading' if text in HEADINGS else 'title' if top < 2 else 'top'
            yield el, SERIF if role != 'top' else SANS, role, None
            top += 1
        elif 'table' in el:
            for i, row in enumerate(el['table']['tableRows']):
                cells = row['tableCells']
                label = ' '.join(visible(n['paragraph']) for n in cells[0]['content'] if 'paragraph' in n).strip()
                for j, cell in enumerate(cells):
                    band = j == 0 and label in BANDS
                    role = 'band' if band else 'label' if j == 0 or (i == 0 and label == 'Phase') else 'body'
                    for n in cell['content']:
                        if 'paragraph' in n and visible(n['paragraph']):
                            yield n, SERIF if band else SANS, role, (id(row), label)


def effective_runs(doc, p):
    styles = {s['namedStyleType']: s.get('textStyle', {}) for s in doc.get('namedStyles', {}).get('styles', [])}
    base = {**styles.get('NORMAL_TEXT', {}), **styles.get(p.get('paragraphStyle', {}).get('namedStyleType'), {})}
    for e in p['elements']:
        tr = e.get('textRun', {})
        if tr.get('content', '').strip():
            yield e, {**base, **tr.get('textStyle', {})}


def style_requests(doc):
    for el, family, role, _ in paragraphs(doc):
        p = el['paragraph']
        if role in ('heading', 'band'):
            style = {'keepWithNext': True}
            if visible(p) == 'Research Timeline':
                style['pageBreakBefore'] = True
            start = el['startIndex']
            yield {'updateParagraphStyle': {'range': {'startIndex': start, 'endIndex': start+1},
                   'paragraphStyle': style, 'fields': ','.join(style)}}
        for e, st in effective_runs(doc, p):
            if st.get('weightedFontFamily', {}).get('fontFamily') == family:
                continue
            start = e['startIndex']
            size = len(e['textRun']['content'].rstrip('\n').encode('utf-16-le'))//2
            # Docs applying a new family can reset bold. Include the inherited or explicit weight
            # and bold in the same field mask; leave links, italics, chips and newlines alone.
            font = {**st.get('weightedFontFamily', {}), 'fontFamily': family}
            yield {'updateTextStyle': {'range': {'startIndex': start, 'endIndex': start+size},
                   'textStyle': {'weightedFontFamily': font, 'bold': bool(st.get('bold'))},
                   'fields': 'weightedFontFamily,bold'}}


def footer_text(doc, footer_id):
    part = doc.get('footers', {}).get(footer_id) if footer_id else None
    if part is None:
        return None
    return ' '.join(visible(n['paragraph']) for n in part.get('content', []) if 'paragraph' in n).strip()


def footer_problems(doc, footer):
    """Every page footer the Doc uses reads exactly `footer`, and the body holds no copy of it
    (an import leftover); a real run (None) has no demo footer anywhere."""
    style = doc.get('documentStyle', {})
    body = [' '.join(visible(el['paragraph']).split()) for el, *_ in paragraphs(doc)] if 'body' in doc else []
    copies = [t for t in body if (t == footer if footer else re.match(r'(Demo data|Test run)\b.*\bdo not cite\b', t, re.I))]
    if copies:
        return [f'The footer text is also in the Doc body (an import leftover); delete it there so it appears only '
                f'in the page footer: {copies[0]}']
    if not footer:
        return ['A real run must not carry the demo-data footer'] if any(
            'do not cite' in (footer_text(doc, fid) or '').lower() for fid in doc.get('footers', {})) else []
    used = [style.get('defaultFooterId')]
    used += [style.get('firstPageFooterId')] if style.get('useFirstPageHeaderFooter') else []
    used += [style.get('evenPageFooterId')] if style.get('useEvenPageHeaderFooter') else []
    if any(' '.join((footer_text(doc, fid) or '').split()) != footer for fid in used):
        return [f'Every page footer must read exactly: {footer}']
    return []


def strip_footer(pages, footer):
    """Require the footer on every rendered page, then cut it out (with a page number right after
    it) wherever it falls inside the page's text spans, so it can't mask a blank page."""
    key, kept, problems = fingerprint(footer), [], []
    for n, spans in enumerate(pages, 1):
        keys = [fingerprint(t) for t, _ in spans]
        bounds = [0]
        for k in keys:
            bounds.append(bounds[-1] + len(k))
        joined = ''.join(keys)
        start = joined.rfind(key)
        if start < 0:
            problems.append(f'Page {n}: missing the footer "{footer}"')
            kept.append(spans)
            continue
        end = start + len(key)
        number = re.match(r'\d{1,4}', joined[end:])
        if number and (end + number.end() == len(joined) or end + number.end() in bounds):
            end += number.end()                  # "…not a real study. 2": the page number goes too
        out = []
        for (text, font), k, lo in zip(spans, keys, bounds):
            hi = lo + len(k)
            if hi <= start or lo >= end:
                out.append((text, font))
            elif rest := k[:max(0, start - lo)] + k[max(0, end - lo):]:
                out.append((rest, font))         # keep body text that shares the footer's span
        kept.append(out)
    return kept, problems


def heading_breaks(doc, pages, footer=None):
    """(page, text) for each heading or band whose next paragraph starts on a later page: the same
    reading-order locate that `check` reports as "isolated heading", so publish can repair it first."""
    if footer:
        pages, _ = strip_footer(pages, footer)
    evidence, found, prev = PageEvidence(pages), [], None
    for el, family, role, row in paragraphs(doc):
        p = el['paragraph']; txt = visible(p)
        chip = any('person' in e or 'richLink' in e for e in p['elements'])
        where = evidence.locate(txt, row[1] if row else role, None if chip else family)
        if not where:
            continue
        first, last = where
        if prev and prev[0] != first:
            found.append(prev)
        prev = (last, txt) if role in ('heading', 'band') else None
    return found


def check(doc, plan, expected_banner, pages, footer=None):
    footer_errors = footer_problems(doc, footer)
    if footer:
        pages, page_errors = strip_footer(pages, footer)
        footer_errors += page_errors
    evidence = PageEvidence(pages)
    errors = evidence.problems
    errors += footer_errors
    nodes = list(paragraphs(doc))
    top = [visible(el['paragraph']) for el, _, _, row in nodes if row is None]
    if top[:2] != [plan['crumb'], plan['title']] or any(top.count(h) != 1 for h in HEADINGS):
        errors.append('Missing or incorrect native breadcrumb, title or section heading')
    decision = plan.get('decision_text')
    if decision and (len(top) < 3 or ' '.join(top[2].split()) != decision
                     or sum(t.startswith(DECISION_LABELS) for t in top) != 1):
        errors.append(f'The decision rule must appear once, right under the title, reading: {decision}')
    elif not decision and any(t.startswith(DECISION_LABELS) for t in top):
        errors.append('The approved decision row has no decision (it is [TBD — fill in]), so no decision rule goes under the title')
    warnings = [visible(el['paragraph']) for el, *_ in nodes if visible(el['paragraph']).startswith(('⚠', 'TEST ARTIFACT', 'TEST RUN'))]
    informed = next((i for i,t in enumerate(top) if t.startswith('Informed:')), -1)
    if warnings != ([expected_banner] if expected_banner else []) or (expected_banner and top[informed+1:informed+2] != [expected_banner]):
        rule = f'expected right after the RACI: {expected_banner}' if expected_banner else 'a real run has none'
        errors.append(f'Wrong, missing, duplicated or misplaced native test banner ({rule})')
    prev_heading = None
    row_starts = {}
    for el, family, role, row in nodes:
        p = el['paragraph']; txt = visible(p)
        # Native readback is authoritative for semantic runs; an overall PDF font inventory isn't.
        remaining = len(txt.partition(':')[0])+1 if role == 'top' and txt.startswith(('Responsible:', 'Accountable:', 'Consulted:', 'Informed:')) else 0
        for e, st in effective_runs(doc, p):
            if st.get('weightedFontFamily', {}).get('fontFamily') != family:
                errors.append(f'Native {role} font must be {family}'); break
            if (role == 'label' or remaining > 0 or txt == expected_banner) and not st.get('bold'):
                errors.append(f'Native {role} missing required bold emphasis'); break
            remaining -= len(e['textRun']['content'])
        # Chip labels are drawn by Google, not in an author-controlled font.
        chip = any('person' in e or 'richLink' in e for e in p['elements'])
        where = evidence.locate(txt, row[1] if row else role, None if chip else family)
        if not where:
            continue
        first, last = where
        if prev_heading and prev_heading[0] != first:
            errors.append(f'Page {prev_heading[0]}: isolated heading {prev_heading[1]}')
        prev_heading = (last, txt) if role in ('heading','band') else None
        if txt == expected_banner and (first, last) != (1,1):
            errors.append('Test banner must render on page 1')
        if row and row_starts.setdefault(row, first) != last:
            errors.append(f'Page {row_starts[row]}–{last}: split row {row[1]}')
    return list(dict.fromkeys(errors))

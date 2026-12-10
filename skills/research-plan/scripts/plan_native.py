"""Semantic styles and page acceptance for the native team-plan template."""
from __future__ import annotations

from page_evidence import PageEvidence

SERIF, SANS = 'DM Serif Display', 'DM Sans'
HEADINGS = ('Project Plan Overview', 'Research Timeline')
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


def check(doc, plan, expected_banner, pages):
    evidence = PageEvidence(pages)
    errors = evidence.problems
    nodes = list(paragraphs(doc))
    top = [visible(el['paragraph']) for el, _, _, row in nodes if row is None]
    if top[:2] != [plan['crumb'], plan['title']] or any(top.count(h) != 1 for h in HEADINGS):
        errors.append('Missing or incorrect native breadcrumb, title or section heading')
    warnings = [visible(el['paragraph']) for el, *_ in nodes if visible(el['paragraph']).startswith(('⚠', 'TEST ARTIFACT', 'TEST RUN'))]
    informed = next((i for i,t in enumerate(top) if t.startswith('Informed:')), -1)
    if warnings != ([expected_banner] if expected_banner else []) or (expected_banner and top[informed+1:informed+2] != [expected_banner]):
        errors.append('Wrong, missing, duplicated or misplaced native test banner')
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

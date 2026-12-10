"""Read-only Poppler page evidence. Vendored in each independently installable skill."""
from __future__ import annotations

from bisect import bisect_right
from pathlib import Path
import shutil
import subprocess
import unicodedata
import xml.etree.ElementTree as ET


def preflight():
    for name in ('pdftohtml', 'pdftoppm'):
        if not shutil.which(name):
            raise ValueError(f'Missing {name}; install Poppler and put its tools on PATH before creating a Doc')
        subprocess.run([name, '-v'], check=True, capture_output=True, timeout=15)


def fingerprint(text):
    # Native PDF exports insert soft wraps, list glyphs, zero-width marks and ligatures.
    # Exact wording, punctuation, chips and links are independently checked in the native Doc.
    return ''.join(c for c in unicodedata.normalize('NFKC', text) if c.isalnum())


def read_pages(pdf):
    return [[(text, font) for _, _, _, text, font in page['spans']] for page in read_layout(pdf)]


def read_layout(pdf):
    """Each page's height and its text spans as (top, left, height, text, font), in reading order.
    Coordinates are the PDF's own points at zoom 1, top-left origin."""
    path = Path(pdf).resolve(strict=True)
    result = subprocess.run(['pdftohtml', '-xml', '-i', '-stdout', '-zoom', '1', '-nomerge', str(path)],
                            capture_output=True, check=True, timeout=90)
    try:
        root = ET.fromstring(result.stdout)
    except ET.ParseError as exc:
        raise ValueError('Unreadable PDF page evidence') from exc
    fonts, pages = {}, []
    for n, p in enumerate(root.findall('page'), 1):
        if int(p.attrib['number']) != n:
            raise ValueError('Incomplete page evidence')
        fonts.update((f.attrib['id'], f.attrib['family'].split('+')[-1]) for f in p.findall('fontspec'))
        spans = [(int(s.get('top', 0)), int(s.get('left', 0)), int(s.get('height', 0)), ''.join(s.itertext()),
                  fonts.get(s.get('font'), '')) for s in p.findall('text')]
        pages.append({'height': float(p.attrib.get('height', 0)) or None, 'spans': line_order(spans)})
    if not pages:
        raise ValueError('No pages in the native PDF export')
    return pages


def line_order(spans, tolerance=2):
    """Put fragments that share one printed line in left-to-right order.

    Poppler can emit a fragment out of stream order on the same line (a Google
    people chip prints after the rest of its line). Only consecutive fragments on
    the same baseline are reordered, so table cells and columns are never mixed.
    """
    ordered, run = [], []
    for span in spans:
        if run and abs(span[0] - run[0][0]) > tolerance:
            ordered.extend(sorted(run, key=lambda s: s[1]))
            run = []
        run.append(span)
    ordered.extend(sorted(run, key=lambda s: s[1]))
    return ordered


class PageEvidence:
    """Locate each native paragraph in order; never search backwards for a repeated heading."""
    def __init__(self, pages):
        self.problems, self.ends, self.fonts, self.font_ends = [], [], [], []
        chunks, end = [], 0
        if not pages:
            self.problems.append('No page evidence')
        for n, spans in enumerate(pages, 1):
            start = end
            for text, font in spans:
                key = fingerprint(text)
                if key:
                    chunks.append(key); end += len(key)
                    self.fonts.append(font); self.font_ends.append(end)
            if start == end:
                self.problems.append(f'Page {n}: blank or has no readable text')
            self.ends.append(end)
        self.text = ''.join(chunks)
        self.cursor = 0

    def locate(self, text, role, font=None):
        key = fingerprint(text)
        if not key:
            return None
        i = self.text.find(key, self.cursor)
        if i < 0:
            self.problems.append(f'{role}: text absent or out of order in the PDF')
            return None
        self.cursor = end = i + len(key)
        first, last = bisect_right(self.ends, i) + 1, bisect_right(self.ends, end - 1) + 1
        if font:
            observed = self.fonts[bisect_right(self.font_ends, i):bisect_right(self.font_ends, end-1)+1]
            if any(not f.replace(' ', '').startswith(font.replace(' ', '')) for f in observed):
                self.problems.append(f'Page {first}: {role} did not render in {font}')
        return first, last

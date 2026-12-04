#!/usr/bin/env python3
"""Shared files, including their tests, must not embed workstation or study identifiers."""
import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
RULES = {
    "personal home path": r"(?:/(?:Users|home)/[\w.-]+/|[A-Za-z]:\\Users\\[\w.-]+\\|~/(?:Documents|Desktop|Downloads)/)",
    "literal mailbox": r"\b[\w.+%-]+@[\w.-]+\.[A-Za-z]{2,}\b",
    "literal study URL": r"https?://(?:[\w-]+\.)*maze\.co/(?:[\w-]+/)*[\w-]{6,}",
    "literal document ID": r"docs\.google\.com/(?:document|presentation|spreadsheets)/d/[\w-]{12,}",
}


class SharedPackageTest(unittest.TestCase):
    def test_shared_sources_and_their_tests(self):
        files = [p for p in SKILL.rglob('*') if p.suffix in {'.md', '.js', '.cjs', '.py'}]
        sibling = SKILL.parent / 'report' / 'SKILL.md'
        if sibling.is_file():
            files.append(sibling)
        rules = dict(RULES)
        # In the repository, enforce the README-only publisher credit without embedding it in the installed skill.
        root = SKILL.parent.parent
        if (root / 'install.sh').is_file() and (root / 'README.md').is_file():
            publisher = re.search(r'^Published by \*\*\[([^\]]+)\]', (root / 'README.md').read_text(), re.M)
            if publisher:
                rules['publisher identifier'] = r'\b' + re.escape(publisher[1].split()[0]) + r'\b'
        for path in files:
            text = path.read_text(encoding='utf-8')
            for label, pattern in rules.items():
                with self.subTest(file=path.relative_to(SKILL.parent), rule=label):
                    # Report only the rule and relative file, never the private match.
                    self.assertFalse(bool(re.search(pattern, text, re.I)))

    def test_rules_reject_synthetic_identifiers(self):
        fixtures = [
            '/'.join(('', 'home', 'example', 'sample')),
            '@'.join(('fixture', 'example.invalid')),
            'https://t.maze.co/' + 'sample-study',
            'docs.google.com/document/d/' + 'fixture-document',
        ]
        for rule, fixture in zip(RULES.values(), fixtures):
            self.assertRegex(fixture, rule)


if __name__ == '__main__':
    unittest.main()

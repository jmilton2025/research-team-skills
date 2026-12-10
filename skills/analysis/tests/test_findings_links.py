"""The approved source links must still be hyperlinks in the delivered Doc."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import test_google_builders as helpers

renderer = helpers.renderer


class FindingsLinkTests(unittest.TestCase):
    sheet = 'https://docs.google.com/spreadsheets/d/test/edit'
    plan = 'https://example.test/plan?tab=one&view=all'
    md = '**Links** — [Coded Sheet] · [Research plan](' + plan + ') · [Unavailable transcript]'

    def test_preview_renders_available_links_not_placeholders(self):
        html = renderer.markdown_to_html(self.md, self.sheet)
        self.assertIn('href="https://example.test/plan?tab=one&amp;view=all">Research plan</a>', html)
        self.assertIn('[Unavailable transcript]', html)
        self.assertNotIn('](https://', html)

    def test_readback_checks_the_actual_url_on_split_runs(self):
        def returned(url):
            def run(text, target=None):
                style = {'link': {'url': target}} if target else {}
                return {'textRun': {'content': text, 'textStyle': style}}

            runs = [run('Links — '), run('Coded Sheet', self.sheet), run(' · '),
                    run('Research ', url), run('plan', url), run(' · [Unavailable transcript]\n')]
            return {'title': 'Findings', 'body': {'content': [{'paragraph': {'elements': runs}}]}}

        for url in (self.plan, None, self.sheet):
            with self.subTest(url=url):
                self.assertEqual(renderer.verify(returned(url), 'Findings', self.md, self.sheet)['ok'], url == self.plan)

    def test_sheet_placeholder_only_in_comment_cannot_trigger_upload(self):
        with TemporaryDirectory() as tmp, patch.object(renderer, 'claim_or_create') as claim:
            md = Path(tmp) / 'findings.md'
            md.write_text('<!-- [Coded Sheet] -->\n**Links** — [Not available]')
            result = renderer.create(str(md), 'Findings', 'folder', self.sheet, str(Path(tmp) / 'links.json'))
            self.assertFalse(result['ok'])
            claim.assert_not_called()

if __name__ == '__main__':
    unittest.main()

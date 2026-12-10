const { test } = require('node:test');
const assert = require('node:assert/strict');
const { checkLinks } = require('../scripts/check_links.cjs');
const expected = { 'Order 1': 'https://example.invalid/one', 'Order 2': 'https://example.invalid/two' };
function notes(bad = '') {
  const elements = (label, url) =>
    [label.slice(0, 3), label.slice(3)].map((content) => ({
      textRun: { content, textStyle: { link: { url } } },
    }));
  const content = Object.entries(expected).map(([label, url]) => ({
    paragraph: {
      elements:
        bad === 'literal'
          ? [{ textRun: { content: `[[Draft] ${label}](${url})` } }]
          : elements(
              label,
              bad === 'swap'
                ? url === expected['Order 1']
                  ? expected['Order 2']
                  : expected['Order 1']
                : url,
            ),
    },
  }));
  return {
    tabs: [
      {
        documentTab: { body: { content: [] } },
        childTabs: [
          {
            documentTab: {
              body: { content: [{ table: { tableRows: [{ tableCells: [{ content }] }] } }] },
            },
          },
        ],
      },
    ],
  };
}
test('linked text → exact target in native nested readback (not a visible URL or the right set in the wrong order)', () => {
  for (const state of ['literal', 'swap', '', ''])
    assert.equal(checkLinks(notes(state), expected).length === 0, !state);
});

test('phone handoff blocks a panning researcher export; compact links pass', (t) => {
  const fs = require('node:fs'),
    path = require('node:path');
  const { spawnSync } = require('node:child_process');
  const dir = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'handoff-'));
  t.after(() => fs.rmSync(dir, { recursive: true, force: true }));
  const receipt = path.join(dir, 'expected.json'),
    exportFile = path.join(dir, 'notes.html');
  fs.writeFileSync(receipt, JSON.stringify(expected));
  const list = Object.entries(expected)
    .map(([label, url]) => `<p><a href="${url}">${label}</a></p>`)
    .join('');
  for (const [css, code] of [
    ['body{min-width:480px}', 1],
    ['', 0],
    ['', 0],
  ]) {
    fs.writeFileSync(
      exportFile,
      `<meta name="viewport" content="width=device-width"><style>${css}</style>${list}`,
    );
    const r = spawnSync(
      process.execPath,
      [path.join(__dirname, '../scripts/check_links.cjs'), '--phone', exportFile, receipt],
      { encoding: 'utf8' },
    );
    assert.equal(r.status, code, r.stdout + r.stderr);
    assert.match(r.stdout + r.stderr, code ? /one-column alternative/ : /PASS/);
  }
});

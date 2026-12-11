const { test } = require('node:test');
const assert = require('node:assert/strict');
const { mkdtempSync, writeFileSync, rmSync } = require('node:fs');
const path = require('node:path');
const { tmpdir } = require('node:os');
const { spawnSync } = require('node:child_process');
test('read current button against every copy; one stale use amid correct ones still blocks', (t) => {
  const dir = mkdtempSync(path.join(tmpdir(), 'kit-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const put = (n, v) => writeFileSync(path.join(dir, n), typeof v === 'string' ? v : JSON.stringify(v));
  const fields = {
    plan: { file: 'plan.md', uses: 1 },
    reader: { file: 'reader.json', uses: 2 },
    program: { file: 'program.md', uses: 2 },
    handoff: { file: 'shared.json', uses: 1 },
  };
  put('check.json', {
    html: 'panel.html',
    selector: 'button',
    previous: ['Open drawer'],
    references: fields,
  });
  put('panel.html', '<button>View <b>drawer</b></button>');
  put('plan.md', 'Control: “View drawer”.');
  put('shared.json', { cta: 'View drawer' });
  put('reader.json', {
    body: {
      content: [
        {
          paragraph: {
            elements: [
              { textRun: { content: 'Tap “View ' } },
              { textRun: { content: 'drawer”. What should “View drawer” do?' } },
            ],
          },
        },
      ],
    },
  });
  for (const [copy, code] of [
    ['“Open drawer” then “View drawer”', 1],
    ['“View drawer now” then “View drawer”', 1],
    ['View drawer', 1],
    ['“View drawer” / “View drawer”', 0],
    ['“View drawer” / “View drawer”', 0],
  ]) {
    put('program.md', copy);
    const r = spawnSync(
      process.execPath,
      [path.join(__dirname, '../scripts/check_references.cjs'), path.join(dir, 'check.json')],
      { encoding: 'utf8' },
    );
    assert.equal(r.status, code, r.stdout + r.stderr);
    assert.match(r.stdout + r.stderr, code ? /program/ : /PASS/);
  }
});

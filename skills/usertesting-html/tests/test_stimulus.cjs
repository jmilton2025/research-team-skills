const { test } = require('node:test');
const assert = require('node:assert/strict');
const { mkdtempSync, writeFileSync, rmSync } = require('node:fs');
const { tmpdir } = require('node:os');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const cli = path.join(__dirname, '../scripts/check_stimulus.cjs');
const assets = path.join(__dirname, '../assets');
const page = (second = false, css = '', caption = 'Image 2') =>
  `<style>html{background:#f3f4f6}figcaption{color:#485262}${css}</style><main>${(second ? ['beta', 'alpha'] : ['alpha', 'beta']).map((name, i) => `<figure><section>${name}</section><figcaption>${i ? caption : 'Image 1'}</figcaption></figure>`).join('')}</main>`;
function run(...args) {
  const r = spawnSync(process.execPath, [cli, ...args], { encoding: 'utf8' });
  return { code: r.status, log: r.stdout + r.stderr };
}
test('both rendered orders: inherited background, phone-only override, neutral captions, missing images, repeat', (t) => {
  const dir = mkdtempSync(path.join(tmpdir(), 'stimuli-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const a = path.join(dir, 'first.html'),
    b = path.join(dir, 'second.html');
  writeFileSync(a, page());
  const audit = () => run('--labels', '2', '--mirrored', a, b);
  for (const [html, code, reason] of [
    [page(true, '@media(max-width:393px){figcaption{color:#6b7280}}'), 1, /4\.393/],
    [page(true, '', 'Image 2 — preferred design'), 1, /neutral/i],
    [page(false), 1, /mirror/i],
    [page(true).replace('<figcaption>Image 2</figcaption>', ''), 1, /count/i],
    [page(true), 0, /PASS/],
    [page(true), 0, /PASS/],
  ]) {
    writeFileSync(b, html);
    const r = audit();
    assert.match(r.log, reason);
    assert.equal(r.code, code, r.log);
  }
});
test('shipped templates hide internal chrome and fit the small viewport', () => {
  for (const name of ['single-row-card', 'dual-phone', 'two-cart']) {
    const r = run(
      '--labels',
      name === 'single-row-card' ? '0' : '2',
      '--descriptor',
      'Recipe',
      '--descriptor',
      'Cart',
      path.join(assets, `${name}-template.html`),
    );
    assert.equal(r.code, 0, r.log);
  }
});

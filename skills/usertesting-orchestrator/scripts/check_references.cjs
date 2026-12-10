#!/usr/bin/env node
// Run for every quoted control after a revision. The independent counts come
// from the approved uses, never a grep of the revised output.
const fs = require('node:fs');
const path = require('node:path');
const { withBrowser, withPage } = require('../../usertesting-html/scripts/offline_page.cjs');
const { paragraphs } = require('../../usertesting-html/scripts/check_links.cjs');
const read = (file) => fs.readFileSync(file, 'utf8');
function strings(value) {
  if (typeof value === 'string') return [value];
  return value && typeof value === 'object' ? Object.values(value).flatMap(strings) : [];
}
function copy(file) {
  if (path.extname(file) !== '.json') return read(file);
  const data = JSON.parse(read(file));
  if (data.body || data.tabs)
    return Array.from(paragraphs(data), (els) =>
      els.map((el) => el.textRun?.content || '').join(''),
    ).join('\n');
  return strings(data).join('\n'); // working spec or structured handoff; omit keys and raw formatting
}
// Compare whole labels, not substrings of a different, longer UI label.
function exactUses(text, label) {
  const delimiters = [
    ['“', '”'],
    ['‘', '’'],
    ['"', '"'],
    ["'", "'"],
    ['`', '`'],
  ];
  return (
    text.split(/\r?\n/).filter((line) => line.trim() === label).length +
    delimiters.reduce((n, [left, right]) => n + text.split(left + label + right).length - 1, 0)
  );
}
async function main(file) {
  const { html, selector, previous = [], references } = JSON.parse(read(file));
  const resolve = (name) => path.resolve(path.dirname(file), name);
  if (
    !html ||
    !selector ||
    !Array.isArray(previous) ||
    previous.some((s) => typeof s !== 'string' || !s.trim())
  )
    throw Error('missing HTML, control selector, or invalid previous label list');
  for (const role of ['plan', 'reader', 'program', 'handoff']) {
    const ref = references?.[role];
    if (!ref?.file || !Number.isInteger(ref.uses) || ref.uses < 0)
      throw Error(`missing ${role} file or approved usage count`);
  }
  if (!Object.values(references).some((ref) => ref.uses > 0)) throw Error('no mapped uses to check');
  const current = await withBrowser((browser) =>
    withPage(browser, resolve(html), 393, async (page) => {
      const button = page.locator(selector);
      if ((await button.count()) !== 1 || !(await button.isVisible()))
        throw Error('expected exactly one visible control');
      const label = (await button.innerText()).trim().replace(/\s+/g, ' ');
      const named = page
        .getByRole('button', { name: label, exact: true })
        .or(page.getByRole('link', { name: label, exact: true }));
      if (!label || (await button.and(named).count()) !== 1)
        throw Error('control needs matching visible and accessible name');
      return label;
    }),
  );
  let failed = previous.includes(current);
  if (failed) console.error('FAIL: control still shows a retired label');
  for (const [role, ref] of Object.entries(references)) {
    const text = copy(resolve(ref.file));
    const uses = exactUses(text, current);
    const stale = previous.filter((s) => text.includes(s) && !current.includes(s));
    // A retired label can be a prefix of its replacement. Remove exact current
    // uses before searching so an old standalone occurrence still fails.
    const remaining = text.split(current).join('\u0000');
    const retired = stale.length > 0 || previous.some((s) => remaining.includes(s));
    if (uses !== ref.uses || retired) {
      failed = true;
      console.error(
        `FAIL: ${role}: ${uses}/${ref.uses} current references${retired ? '; stale label present' : ''}`,
      );
    } else console.log(`${role}: ${uses}/${ref.uses} current references`);
  }
  if (!failed) console.log('PASS: referenced control matches all four copies');
  return Number(failed);
}
main(process.argv[2])
  .then((n) => {
    process.exitCode = n;
  })
  .catch((e) => {
    console.error(e.message);
    process.exitCode = 2;
  });

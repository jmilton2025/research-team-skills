#!/usr/bin/env node
// Readback, not a link crawler. Match the exact display label AND its actual
// target; rendered Markdown syntax or a bare URL is not a component link.
const { readFileSync } = require('node:fs');
const { withBrowser, withPage } = require('./offline_page.cjs');
const json = (file) => JSON.parse(readFileSync(file, 'utf8'));
function* paragraphs(doc) {
  function* content(els) {
    for (const el of els) {
      if (el.paragraph) yield el.paragraph.elements || [];
      for (const row of el.table?.tableRows || [])
        for (const cell of row.tableCells) yield* content(cell.content);
    }
  }
  function* tabs(items) {
    for (const tab of items) {
      yield* content(tab.documentTab?.body?.content || []);
      yield* tabs(tab.childTabs || []);
    }
  }
  if (doc.tabs?.length) yield* tabs(doc.tabs);
  else yield* content(doc.body.content);
}
function nativeLinks(doc) {
  const links = [];
  for (const runs of paragraphs(doc)) {
    let last;
    for (const el of runs) {
      const run = el.textRun,
        url = run?.textStyle?.link?.url;
      if (!url) {
        last = null;
        continue;
      }
      if (!last || last.url !== url) {
        last = { url, text: '' };
        links.push(last);
      }
      last.text += run.content;
    }
  }
  return links;
}
function compare(links, expected) {
  const entries = Object.entries(expected);
  if (
    !entries.length ||
    entries.some(([text, url]) => !text.trim() || typeof url !== 'string' || !url.startsWith('https://'))
  )
    throw Error('expected nonempty {"display label":"https://…"} from verified component receipts');
  return entries.flatMap(([text, url]) => {
    const matched = links.filter((link) => link.text.trim() === text);
    return matched.length && matched.every((link) => link.url === url)
      ? []
      : [`missing or stale native link: ${text}`];
  });
}
const checkLinks = (doc, expected) => compare(nativeLinks(doc), expected);
async function main(argv) {
  const phone = argv[0] === '--phone';
  const [file, receipt, ...extra] = phone ? argv.slice(1) : argv;
  if (!receipt || extra.length)
    throw Error('usage: check_links.cjs [--phone] notes.json|notes.html expected-links.json');
  const expected = json(receipt);
  const html = /\.html?$/i.test(file);
  if (phone && !html) throw Error('--phone requires a rendered HTML export, not native JSON');
  const errors = html
    ? await withBrowser(async (browser) => {
        const failures = [];
        for (const width of phone ? [320, 393] : [393]) {
          await withPage(browser, file, width, async (page) => {
            const links = await page.locator('a[href]:visible').evaluateAll((els) =>
              els.map((el) => ({
                text: el.innerText,
                url: el.getAttribute('href'),
              })),
            );
            failures.push(...compare(links, expected));
            const contentWidth = await page.evaluate(() => document.documentElement.scrollWidth);
            if (phone && contentWidth > width)
              failures.push(
                `researcher handoff is ${contentWidth}px wide at ${width}px; provide a one-column alternative`,
              );
          });
        }
        return failures;
      })
    : checkLinks(json(file), expected);
  if (errors.length) for (const error of errors) console.error('FAIL:', error);
  else console.log(`PASS: ${Object.keys(expected).length} labeled component destinations verified`);
  return Number(!!errors.length);
}
if (require.main === module)
  main(process.argv.slice(2))
    .then((n) => {
      process.exitCode = n;
    })
    .catch((e) => {
      console.error(e.message);
      process.exitCode = 2;
    });
module.exports = { paragraphs, checkLinks };

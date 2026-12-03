#!/usr/bin/env node
// Developer acceptance test only. Run with Node, Playwright and Chrome; the skill needs none of them.
// SKILL_DIR tests a different installation. REVIEW_TEST_OUT sets the parent of the evidence directory.
// PW_CHANNEL (default chrome) or PW_EXECUTABLE_PATH selects the browser; PYTHON selects Python 3.
'use strict';
const assert = require('node:assert/strict');
const { execFileSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { pathToFileURL } = require('node:url');
const { chromium } = require('playwright');

const skill = path.resolve(process.env.SKILL_DIR || path.join(__dirname, '..'));
const fixture = path.join(__dirname, 'fixtures', 'leadership-plan.md');
const sourceUrl = 'https://evidence.invalid/synthetic-background';
const sourceName = 'Synthetic background memo';
const objectives = [
  '**Locate the pause.** Identify where a reviewer stops.',
  '**Understand the pause.** Ask why a reviewer stops.',
  '**Time the pause.** Measure how long a reviewer stops.',
];
const rewrite = '**Explain the decision.** Compare what helped reviewers continue.';
const comment = 'Keep this distinction in the interview guide.';
const row = (label, cell) => `| **${label}** | ${cell} |`;
const objectiveRow = items => row('Objectives', items.map(item => `- ${item}`).join('<br>'));
function fixtureRow(text, label) {
  const matches = text.split('\n').filter(line => line.startsWith(`| **${label}** |`));
  assert.equal(matches.length, 1, `Expected exactly one fixture row: ${label}`);
  return matches[0];
}
const original = fs.readFileSync(fixture, 'utf8');
const draft = original.replace(fixtureRow(original, 'Objectives'), objectiveRow(objectives))
  .replace(fixtureRow(original, 'Background'), row('Background',
    `- **Why now** — This synthetic draft needs review. [${sourceName}](${sourceUrl})<br>- **Current state** — Three alternatives are under consideration.<br>- **Evidence gap** — The alternatives have not been evaluated.`));
const outParent = path.resolve(process.env.REVIEW_TEST_OUT || os.tmpdir());
fs.mkdirSync(outParent, { recursive: true });
const out = fs.mkdtempSync(path.join(outParent, 'section-review-'));
const file = name => path.join(out, name);
const draftFile = file('draft.md');
const htmlFile = file('review.html');
// Do not use the researcher's browser profile, clipboard, or Python bytecode cache. Keep all
// browser temp/profile/download files beside the synthetic evidence, including on failure.
const privateHome = file('home');
const tmp = file('tmp');
fs.mkdirSync(privateHome); fs.mkdirSync(tmp);
Object.assign(process.env, { TMPDIR: tmp, TMP: tmp, TEMP: tmp });
const childEnv = { ...process.env, HOME: privateHome, XDG_CONFIG_HOME: file('config'), XDG_CACHE_HOME: file('cache'), XDG_DATA_HOME: file('data') };
function python(...args) {
  return execFileSync(process.env.PYTHON || 'python3', ['-B', path.join(skill, 'scripts', 'review_page.py'), ...args], { encoding: 'utf8', env: childEnv });
}
const sections = ['Section 1 — Context & Foundation', 'Section 2 — Research Design', 'Section 3 — Outputs'];
const [contextTitle, designTitle] = sections;
const button = (scope, name) => scope.getByRole('button', { name, exact: true });
const textbox = (scope, name) => scope.getByRole('textbox', { name, exact: true });
const article = (page, name) => page.getByRole('article', { name, exact: true });
const keep = (card, n) => card.getByRole('checkbox', { name: `Keep objective ${n}`, exact: true });
const wording = (card, n) => textbox(card, `Objective ${n} text`);
const copy = page => button(page, 'Copy my review');
const advance = page => button(page, 'Approve & continue').click();
async function currentSection(page) {
  const visible = (await page.getByRole('heading', { level: 2 }).allTextContents()).filter(title => title !== 'Finish your review');
  assert.equal(visible.length, 1, `Expected one visible review section; got ${JSON.stringify(visible)}`);
  return visible[0];
}
async function checkObjectives(card, texts, checked) {
  assert.equal(await card.getByRole('checkbox').count(), 3);
  for (const [i, text] of texts.entries()) {
    assert.equal(await keep(card, i + 1).isChecked(), checked.includes(i + 1), `Selection of objective ${i + 1}`);
    assert.equal(await wording(card, i + 1).inputValue(), text, `Wording of objective ${i + 1}`);
  }
}

async function scenario(browser, mode) {
  const context = await browser.newContext({ offline: true, serviceWorkers: 'block' });
  const page = await context.newPage();
  page.setDefaultTimeout(5000);
  let checkingLink = false, interceptedLinks = 0;
  const errors = [], unexpectedRequests = [];
  page.on('pageerror', e => errors.push(e.message));
  // Even the explicit source click uses a stub document; no request leaves the browser.
  await context.route(/^https?:\/\//i, async route => {
    if (checkingLink && route.request().isNavigationRequest() && route.request().url() === sourceUrl) {
      interceptedLinks++;
      return route.fulfill({ contentType: 'text/html', body: '<h1>Synthetic source opened</h1>' });
    }
    unexpectedRequests.push(route.request().url());
    return route.abort();
  });
  // Exercise both normal export and the visible manual-copy fallback without using the system clipboard.
  await context.addInitScript(blocked => Object.defineProperty(navigator, 'clipboard', { value: {
    writeText: async text => { if (blocked) throw new Error('No clipboard permission'); window.testClipboard = text; },
  } }), mode === 'rewrite');
  try {
    await page.goto(pathToFileURL(htmlFile).href);
    assert.equal(await currentSection(page), contextTitle);
    assert.equal(await page.getByRole('heading', { level: 3 }).first().textContent(), 'Background');
    const link = article(page, 'Background').getByRole('link', { name: sourceName, exact: true });
    assert.equal(await link.getAttribute('href'), sourceUrl);
    if (mode === 'unchanged') {
      checkingLink = true;
      const [source] = await Promise.all([page.waitForEvent('popup'), link.click()]);
      await source.getByRole('heading', { name: 'Synthetic source opened' }).waitFor();
      assert.equal(source.url(), sourceUrl);
      await source.close(); checkingLink = false;
      assert.equal(interceptedLinks, 1);
    }
    const seen = new Set();
    const offered = [];
    const card = article(page, 'Objectives');
    for (let step = 0; step < sections.length; step++) {
      const section = await currentSection(page);
      assert(!seen.has(section), `Section repeated before completion: ${section}`);
      seen.add(section);
      offered.push(...await page.getByRole('article').getByRole('heading', { level: 3 }).allTextContents());
      assert(await copy(page).isDisabled(), `Export available before approving ${section}`);
      if (section === designTitle) {
        await checkObjectives(card, objectives, [1, 2, 3]);
        if (mode === 'first-two') {
          await keep(card, 3).uncheck(); // No typing and no row-by-row approval required.
        } else if (mode === 'rewrite') {
          for (const n of [1, 2, 3]) await keep(card, n).uncheck();
          await button(card, 'Approve').click();
          assert.match(await card.getByRole('alert').innerText(), /at least one objective/i);
          await advance(page);
          assert.equal(await currentSection(page), designTitle, 'Empty objectives advanced to another section');
          assert(await copy(page).isDisabled());
          await keep(card, 1).check(); await keep(card, 2).check();
          await wording(card, 2).fill(rewrite);
          await textbox(card, 'Comment on Objectives').fill(comment);
          await button(article(page, 'Measures & analysis'), 'Remove').click();
          await button(card, 'Approve').click(); // Historical regression: row approval reset selection and text.
          await checkObjectives(card, [objectives[0], rewrite, objectives[2]], [1, 2]);
        }
      }
      await advance(page);
      if (section === designTitle && mode === 'rewrite') {
        const next = await currentSection(page);
        assert.notEqual(next, designTitle);
        await page.reload();
        assert.equal(await currentSection(page), next, 'Reload lost the active section');
        await button(page, 'Back').click();
        assert.equal(await currentSection(page), designTitle);
        await checkObjectives(card, [objectives[0], rewrite, objectives[2]], [1, 2]);
        assert.equal(await textbox(card, 'Comment on Objectives').inputValue(), comment);
        assert(await button(article(page, 'Measures & analysis'), 'Restore').isVisible());
        await advance(page);
        assert.equal(await currentSection(page), next);
      }
    }
    assert.deepEqual(seen, new Set(sections));
    const fixtureRows = [...draft.matchAll(/^\| \*\*(.*?)\*\* \| (.+?) \|$/gm)]
      .map(match => match[1]).filter(label => label !== 'TL;DR summary of findings');
    assert.deepEqual(offered.sort(), [...fixtureRows, 'Title, date & RACI', 'Leadership timeline'].sort(),
      'Each reviewable fixture row must have appeared exactly once');
    await page.reload();
    assert(await copy(page).isEnabled(), 'All sections approved but export unavailable after reload');
    await copy(page).click();
    let exported;
    if (mode === 'rewrite') {
      const fallback = page.getByRole('textbox', { name: /Copy the selected review/ });
      await fallback.waitFor(); exported = await fallback.inputValue();
    } else {
      await page.waitForFunction(() => typeof window.testClipboard === 'string');
      exported = await page.evaluate(() => window.testClipboard);
    }
    const reviewFile = file(`${mode}-review.txt`), approvedFile = file(`${mode}-approved.md`);
    fs.writeFileSync(reviewFile, exported);
    const summary = python('apply', draftFile, reviewFile, approvedFile);
    let expected = draft;
    if (mode !== 'unchanged') expected = expected.replace(objectiveRow(objectives),
      objectiveRow([objectives[0], mode === 'rewrite' ? rewrite : objectives[1]]));
    if (mode === 'rewrite') {
      expected = expected.replace(fixtureRow(draft, 'Measures & analysis') + '\n', '');
      assert(summary.includes(`COMMENT: Objectives: ${comment}`), 'Apply did not report the comment');
    }
    assert.equal(fs.readFileSync(approvedFile, 'utf8'), expected, 'Applied plan differs from the exact approved content');
    assert.deepEqual(errors, [], 'Browser script errors');
    assert.deepEqual(unexpectedRequests, [], 'Standalone UI attempted external network traffic');
    console.log(`PASS ${mode}: all ${seen.size} sections approved, exact applied Markdown`);
  } finally { await context.close(); }
}

(async function main() {
  console.log(`Synthetic evidence: ${out}`);
  fs.writeFileSync(draftFile, draft);
  python('build', draftFile, htmlFile);
  const target = process.env.PW_EXECUTABLE_PATH ? { executablePath: process.env.PW_EXECUTABLE_PATH } : { channel: process.env.PW_CHANNEL || 'chrome' };
  const browser = await chromium.launch({ ...target, headless: true, env: childEnv, downloadsPath: tmp });
  try { for (const mode of ['unchanged', 'first-two', 'rewrite']) await scenario(browser, mode); }
  finally { await browser.close(); }
})().catch(error => { console.error(error); process.exitCode = 1; });

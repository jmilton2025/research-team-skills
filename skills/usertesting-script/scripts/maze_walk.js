// Walk a Maze PREVIEW link headless, beginning to end, with no browser approvals.
// Usage: echo "<maze-preview-url>" | node maze_walk.js <out.md> [persona-picks]
//   The link is read from standard input (or the MAZE_PREVIEW_URL environment variable), never from
//   the command line, because Maze preview links can carry access tokens. It is never written to the report.
//   persona-picks = comma list of option indexes to choose per multiple-choice block, e.g. "0,1,2"
//   (cycles if shorter than the number of choice blocks; default "0" = always the first option).
// Safety: before its first click, check, or keystroke the walker confirms the link is on a Maze host
//   AND the loaded page says it is a preview. Anything else (a live study link, another site) exits 3
//   without interacting, so it can never submit answers to a real study.
// Output: every block's full participant-facing text + options, in order, and a last line
//   "WALKED <n> of <m> blocks" (m = blocks in the Maze outline). Exit 2 if n < m.
// Needs Node and Playwright (`npm install playwright`, then `npx playwright install chromium`).
let chromium;
try { ({ chromium } = require('playwright')); }
catch (e) { console.error('Playwright is not installed. Run: npm install playwright && npx playwright install chromium'); process.exit(1); }
const fs = require('fs');

const [out, picksArg] = process.argv.slice(2);
const stdinUrl = (() => { try { return fs.readFileSync(0, 'utf8').split('\n')[0].trim(); } catch (e) { return ''; } })();
const url = (process.env.MAZE_PREVIEW_URL || stdinUrl || '').trim();
if (!url || !out || /^https?:/i.test(out)) {
  console.error('usage: echo "<maze-preview-url>" | node maze_walk.js <out.md> [picks]   (the link comes from standard input)');
  process.exit(1);
}
const picks = (picksArg || '0').split(',').map(Number);
const STEP_TIMEOUT_MS = 8000, MAX_STEPS = 60;
const PREVIEW_TEXT = /this is a preview|preview of your study|preview mode|you'?re previewing/i;
const mazeHost = (() => { try { const h = new URL(url).hostname; return h === 'maze.co' || h.endsWith('.maze.co'); } catch (e) { return false; } })();
if (!mazeHost) { console.error('Not a Maze link; stopping before any interaction.'); process.exit(3); }

(async () => {
  const browser = await chromium.launch({ headless: true, args: [
    '--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream',
    '--auto-select-desktop-capture-source=Entire screen', '--auto-accept-this-tab-capture'] });
  const ctx = await browser.newContext({ viewport: { width: 1400, height: 1000 }, permissions: ['microphone', 'camera'] });
  const page = await ctx.newPage();
  page.setDefaultTimeout(STEP_TIMEOUT_MS);
  await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 30000 });
  await page.waitForTimeout(5000);
  const firstText = await page.evaluate(() => document.body.innerText).catch(() => '');
  if (!PREVIEW_TEXT.test(firstText)) {
    console.error('This page does not say it is a Maze preview; stopping before any click so no answers reach a live study.');
    await browser.close(); process.exit(3);
  }

  // Outline from the left rail: alternating "title / block type" lines before the welcome text.
  const body = await page.evaluate(() => document.body.innerText);
  const types = ['Welcome Screen', 'Context Screen', 'Multiple Choice', 'Open Question', 'Website Test',
    'Opinion Scale', 'Yes/No', 'Card Sorting', 'Prototype Test', 'Thank You Screen', 'Simple Input', 'Legal Screen'];
  const lines = body.split('\n').map(s => s.trim()).filter(Boolean);
  const outline = [];
  for (let i = 1; i < lines.length; i++) if (types.includes(lines[i])) outline.push({ title: lines[i - 1], type: lines[i] });
  const md = ['# Maze walk (preview link omitted)', `Walked ${new Date().toISOString()} · picks ${picks.join(',')}`, '',
    `## Outline (${outline.length} blocks)`, ...outline.map((b, i) => `${i + 1}. ${b.title} _(${b.type})_`), '', '## Walk'];

  // Start screen.
  const cb = page.locator('input[type=checkbox]');
  if (await cb.count()) await cb.first().check({ force: true }).catch(() => {});
  await page.getByRole('button', { name: /get started/i }).last().click().catch(() => {});
  await page.waitForTimeout(2500);

  const panelText = () => page.evaluate(() => {
    const btn = [...document.querySelectorAll('button')].find(b => /continue|next|finish|done|submit|open instructions/i.test(b.innerText));
    let el = btn;
    while (el && el.parentElement && !(el.querySelector('h1,h2,h3') && el.innerText.length > 40)) el = el.parentElement;
    return (el || document.querySelector('main') || document.body).innerText.trim();
  });

  let seen = new Set(), walked = 0, choiceN = 0, last = '', same = 0;
  for (let step = 0; step < MAX_STEPS; step++) {
    const text = await panelText().catch(() => '');
    const head = text.split('\n')[0] || '';
    if (text === last) { if (++same >= 3) { md.push(`\n⚠️ Stuck on "${head}" after 3 tries`); break; } }
    else { same = 0; last = text; }
    if (head && !seen.has(head)) { seen.add(head); walked++; md.push('', `### ${walked}. ${head}`, '```', text, '```'); }
    if (/thank you/i.test(head)) break;

    // Answer whatever is on screen, then move on.
    const radios = page.locator('[role=radio], input[type=radio], [role=checkbox]:not([aria-label*="condition"])');
    const nR = await radios.count().catch(() => 0);
    if (nR) { const k = Math.min(picks[choiceN++ % picks.length], nR - 1); await radios.nth(k).click({ force: true }).catch(() => {}); md.push(`→ picked option ${k + 1} of ${nR}`); }
    const ta = page.locator('textarea, input[type=text]');
    if (await ta.count().catch(() => 0)) await ta.first().fill('Walk-through test answer.').catch(() => {});
    // Website/prototype task: "Open instructions" opens a pop-up window; record it, end the task there, return.
    const oi = page.getByRole('button', { name: /open instructions/i });
    if (await oi.count().catch(() => 0)) {
      const [pop] = await Promise.all([ctx.waitForEvent('page', { timeout: STEP_TIMEOUT_MS }).catch(() => null), oi.last().click().catch(() => {})]);
      if (pop) {
        await pop.waitForTimeout(2500);
        md.push('Task window:', '```', (await pop.evaluate(() => document.body.innerText).catch(() => '')).trim(), '```');
        for (let k = 0; k < 6 && !pop.isClosed(); k++) {
          const b = pop.getByRole('button', { name: /i'?m done|done|end task|give up|finish|complete|stop|yes|continue|confirm/i });
          if (!(await b.count().catch(() => 0))) break;
          await b.first().click().catch(() => {}); await page.waitForTimeout(1500);
        }
        if (!pop.isClosed()) await pop.close().catch(() => {});
      }
      await page.waitForTimeout(2000);
      continue;
    }
    const go = page.getByRole('button', { name: /^(continue|next|submit|finish|done|i'?m done|skip|give up|end task|start( mission| task)?)$/i });
    if (await go.count().catch(() => 0)) await go.last().click().catch(() => {});
    await page.waitForTimeout(1800);
  }
  // Rail pass: blocks the linear walk couldn't reach (website-task pop-ups don't run headless) are opened
  // from the left block list, so every participant-facing screen is still read in full.
  const cards = page.locator('[data-e2e="block-card"]');
  const nC = await cards.count().catch(() => 0);
  for (let i = 0; i < nC; i++) {
    await cards.nth(i).click({ force: true }).catch(() => {});
    await page.waitForTimeout(1200);
    const text = await panelText().catch(() => '');
    const head = text.split('\n')[0] || '';
    if (head && !seen.has(head) && !/preview of your study/i.test(head)) {
      seen.add(head); walked++; md.push('', `### ${walked}. ${head} _(via block list, block ${i + 1})_`, '```', text, '```');
    }
  }
  const target = outline.filter(b => b.type !== 'Welcome Screen').length;
  md.push('', `WALKED ${walked} of ${target} blocks`);
  fs.writeFileSync(out, md.join('\n'));
  console.log(`WALKED ${walked} of ${target} blocks → ${out}`);
  await browser.close();
  process.exit(walked >= target ? 0 : 2);
})().catch(e => { console.error('ERR', e.message); process.exit(1); });

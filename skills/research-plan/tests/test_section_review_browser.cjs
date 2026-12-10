#!/usr/bin/env node
// Developer acceptance test only. Run with Node, Playwright and Chrome; the skill needs none of them.
// It builds the step-by-step review page from the synthetic fixture, clicks through it in a real
// browser, copies the review, and checks the Markdown that the actual `apply` command writes. It keeps
// objective 1, keeps objective 2 with new wording typed in place, and rejects objective 3 (even with an
// edit on it): APPROVED.md must hold exactly objective 1 and the edited objective 2. It also reloads the
// page mid-review (picks and edits must survive), rewords a Timeline "Week N" label, checks that a saved
// review older than 14 days is dropped, that copying the finished review removes its saved state, that
// another draft never restores this draft's picks, and that "Clear saved picks" resets. Since the
// 2026-12-10 flow change it also checks that Topic and the decision row are approved on the page,
// that every checkable group has Select all / Clear all (saved across a reload), that Key research
// questions show no bold (only the heading is bold), that nothing is numbered, and that a kept
// numbered objective comes back as a bullet.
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
const fixtureSource = path.join(__dirname, 'fixtures', 'team-plan.md');
const py = process.env.PYTHON || 'python3';
const work = fs.mkdtempSync(path.join(os.tmpdir(), 'review-v3-'));
const fixture = path.join(work, 'draft.md');
fs.writeFileSync(fixture, fs.readFileSync(fixtureSource, 'utf8').replace(
  '*To be filled out at the end of the study.*', '**Keep synthetic finding**<br>**Drop synthetic finding**').replace(
  'This decides the design to ship. |', 'This decides the design to ship.<br>3. Synthetic objective three to reject. This decides nothing. |').replace(
  '- How do customers find the shortcut', '- **Q1:** How do customers find the shortcut'));   // bold the page must not show
const OBJECTIVE_2 = 'Identify which design gets customers through the task fastest. This decides the design to ship.';
const EDITED = 'Find the design customers finish fastest (edited in place). This decides the design to ship.';
const page = path.join(work, 'review.html');
execFileSync(py, [path.join(skill, 'scripts', 'review_page.py'), 'build', fixture, page]);

(async () => {
  const browser = await chromium.launch(process.env.PW_EXECUTABLE_PATH ? { executablePath: process.env.PW_EXECUTABLE_PATH } : { channel: process.env.PW_CHANNEL || 'chrome' });
  const context = await browser.newContext({ offline: true });
  const tab = await context.newPage();
  await tab.goto(pathToFileURL(page).href);
  const blockNamed = (name) => tab.locator('section.block').filter({ has: tab.locator('h2', { hasText: new RegExp('^' + name) }) });
  assert.equal(await tab.locator('section.block h2').first().innerText().then(t => t.split('(')[0].trim()), 'Topic');
  assert.equal(await tab.locator('input[type=checkbox]:checked').count(), 0, 'Every checkbox starts unchecked');
  assert.equal(await tab.locator('ol').count(), 0, 'Nothing on the page is a numbered list');
  for (const t of await tab.locator('nav.sections button').allInnerTexts()) assert.doesNotMatch(t, /^\d/, 'Section labels are not numbered');
  assert.equal(await tab.locator('section.block').count(), await tab.getByRole('button', { name: /^Select all in / }).count(),
    'Every checkable group on this screen has Select all');
  await blockNamed('Topic').getByRole('button', { name: 'Select all in Topic' }).click();   // Topic is approved on the page
  assert.equal(await blockNamed('Topic').locator('input[type=checkbox]:checked').count(), 1);
  await blockNamed('Topic').getByRole('button', { name: 'Clear all in Topic' }).click();
  assert.equal(await blockNamed('Topic').locator('input[type=checkbox]:checked').count(), 0, 'Clear all unchecks the group');
  await blockNamed('Business context').locator('input[type=checkbox]').first().check();
  const savedKeys = () => tab.evaluate(() => Object.keys(localStorage).filter(k => k.startsWith('research-plan-review:')));
  assert.equal((await savedKeys()).length, 1, 'The pick is saved for this draft');
  await tab.evaluate(() => {                                                  // age this draft's own saved review
    const key = Object.keys(localStorage).find(k => k.startsWith('research-plan-review:'));
    const v = JSON.parse(localStorage.getItem(key)); v.saved -= 15 * 864e5; localStorage.setItem(key, JSON.stringify(v));
  });
  await tab.reload();
  assert.equal(await tab.locator('input[type=checkbox]:checked').count(), 0, 'A saved review older than 14 days is dropped');
  await blockNamed('Business context').locator('input[type=checkbox]').first().check();   // keep "What the feature is"
  await blockNamed('Business context').locator('textarea').first().fill('Tighten this line.');
  await blockNamed('Topic').getByRole('button', { name: 'Select all in Topic' }).click();
  await tab.reload();                                                         // a Select all pick is saved like any pick
  assert.equal(await blockNamed('Topic').locator('input[type=checkbox]').isChecked(), true, 'Select all survives a reload');
  await tab.locator('#next').click();                                         // Objectives & questions
  const objectives = () => tab.locator('section.block').filter({ has: tab.locator('h2', { hasText: /^Objectives/ }) }).locator('.item');
  assert.equal(await objectives().count(), 3);
  assert.equal(await tab.locator('section.block textarea').count(), 3, 'Edit boxes open only on request');
  const krq = blockNamed('Key research questions');
  assert.equal(await krq.locator('.item b, .item strong').count(), 0, 'Key research questions carry no bold');
  assert.match(await krq.locator('.item').first().innerText(), /^Q1: How do customers find/);
  for (const w of await krq.locator('.item label span').evaluateAll(els => els.map(e => +getComputedStyle(e).fontWeight)))
    assert.ok(w < 600, 'Key research question text is not bold');
  assert.ok(+(await krq.locator('h2').evaluate(e => getComputedStyle(e).fontWeight)) >= 600, 'Only the heading is bold');
  assert.equal(await objectives().locator('b, strong').count(), 0, 'Objectives carry no bold either');
  const decision = blockNamed('What decisions will be made');                // the decision row is approved on the page
  assert.equal(await decision.locator('.item').count(), 2);
  await decision.getByRole('button', { name: /^Select all in What decisions/ }).click();
  assert.equal(await decision.locator('input[type=checkbox]:checked').count(), 2);
  await objectives().nth(0).locator('input[type=checkbox]').check();          // keep objective 1 as written
  await objectives().nth(1).locator('input[type=checkbox]').check();          // keep objective 2 ...
  await objectives().nth(1).getByRole('button', { name: 'Edit wording' }).click();
  assert.equal(await objectives().nth(1).locator('textarea').inputValue(), OBJECTIVE_2);
  await objectives().nth(1).locator('textarea').fill(EDITED);                 // ... with new wording
  await objectives().nth(2).getByRole('button', { name: 'Edit wording' }).click();
  await objectives().nth(2).locator('textarea').fill('Rejected synthetic rewording.'); // objective 3 stays unchecked
  await tab.locator('#next').click();
  await tab.locator('#back').click();                                         // edits survive like picks do
  assert.equal(await objectives().nth(1).locator('textarea').inputValue(), EDITED);
  assert.equal(await objectives().nth(1).locator('input[type=checkbox]').isChecked(), true);
  assert.equal(await objectives().nth(2).locator('input[type=checkbox]').isChecked(), false);
  await tab.reload();                                                         // a full reload keeps everything
  assert.equal(await objectives().count(), 3, 'The reload reopens the same screen');
  assert.equal(await objectives().nth(0).locator('input[type=checkbox]').isChecked(), true);
  assert.equal(await objectives().nth(1).locator('input[type=checkbox]').isChecked(), true);
  assert.equal(await objectives().nth(1).locator('textarea').inputValue(), EDITED);
  assert.equal(await objectives().nth(2).locator('input[type=checkbox]').isChecked(), false);
  assert.equal(await objectives().nth(2).locator('textarea').inputValue(), 'Rejected synthetic rewording.');
  for (let i = 0; i < 3; i++) await tab.locator('#next').click();
  const keepFinding = tab.getByRole('checkbox', { name: 'Keep synthetic finding' });
  assert.equal(await keepFinding.isChecked(), false);
  await keepFinding.check();
  assert.equal(await tab.getByRole('checkbox', { name: 'Drop synthetic finding' }).isChecked(), false);
  await tab.locator('#next').click();                                         // Timeline, Appendix & team
  const phases = () => tab.locator('section.block').filter({ has: tab.locator('h2', { hasText: /^Timeline/ }) }).locator('.item');
  assert.equal(await phases().count(), 4);
  for (let i = 0; i < 4; i++) await phases().nth(i).locator('input[type=checkbox]').check();
  await blockNamed('Additional UXR docs').getByRole('button', { name: 'Select all in Additional UXR docs' }).click();
  await blockNamed('Resources from XFN').getByRole('button', { name: 'Select all in Resources from XFN' }).click();
  await blockNamed('Resources from XFN').getByRole('button', { name: 'Clear all in Resources from XFN' }).click();
  await phases().nth(1).getByRole('button', { name: 'Edit wording' }).click();
  const label = () => phases().nth(1).locator('input.lw');
  assert.equal(await label().inputValue(), 'Week 2: Review results');       // the Week label is editable
  await label().fill('Wk 2 sessions');
  assert.match(await phases().nth(1).locator('.lwarn').innerText(), /Keep the timing first/);
  await label().fill('Week 2: Watch sessions');
  assert.equal(await phases().nth(1).locator('.lwarn').innerText(), '');
  await tab.reload();                                                         // label edits survive a reload too
  assert.equal(await phases().count(), 4, 'The reload reopens the Timeline screen');
  assert.equal(await label().inputValue(), 'Week 2: Watch sessions');
  assert.equal(await phases().nth(3).locator('input[type=checkbox]').isChecked(), true);
  assert.equal(await blockNamed('Additional UXR docs').locator('input[type=checkbox]:checked').count(), 2, 'Select all is saved');
  assert.equal(await blockNamed('Resources from XFN').locator('input[type=checkbox]:checked').count(), 0, 'Clear all is saved');
  await tab.locator('#next').click();
  await tab.locator('#next').click();                                         // Copy my review
  const text = await tab.locator('#out').innerText();
  assert.deepEqual(await savedKeys(), [], 'Copying the finished review removes its saved state');
  fs.writeFileSync(path.join(work, 'review.txt'), text);
  const out = execFileSync(py, [path.join(skill, 'scripts', 'review_page.py'), 'apply', fixture, path.join(work, 'review.txt'), path.join(work, 'APPROVED.md')]).toString();
  const approved = fs.readFileSync(path.join(work, 'APPROVED.md'), 'utf8');
  assert.match(approved, /What the feature is/);
  assert.match(approved, /Keep synthetic finding/);
  assert.doesNotMatch(approved, /Drop synthetic finding/);
  assert.doesNotMatch(approved.split('# Research Timeline')[0], /Participants missed an icon-only control/);
  assert.match(out, /COMMENT: Background: Tighten this line\./);
  const objectivesRow = approved.split('\n').find(l => l.startsWith('| **Objectives** |'));
  assert.equal(objectivesRow, '| **Objectives** | - Establish whether customers notice the shortcut. This decides its label.<br>- ' + EDITED + ' |');
  assert.ok(approved.includes('| **Topic** | Customers struggle to finish the example task;'), 'Topic approved on the page');
  assert.ok(approved.includes('| **Additional UXR docs** | - [Example study](https://docs.google.com/document/d/example-study)<br>- *TBD - test script* |'));
  assert.ok(approved.includes('| **Resources from XFN** | [TBD — fill in] |'), 'A cleared required row becomes the placeholder');
  assert.doesNotMatch(out, /NOT ON PAGE/);
  assert.ok(out.includes('DECISION RULE (under the Doc title): Decision rule: Proposed definitions'), out);
  assert.doesNotMatch(approved, /Synthetic objective three|Rejected synthetic rewording|Identify which design gets customers/);
  assert.ok(out.includes('REWORDED: Objectives: ' + EDITED + ' (was: Identify which design'), out);
  assert.ok(out.includes('LEFT OUT: Objectives: 3. Synthetic objective three to reject. This decides nothing. — edited but not checked, so left out'), out);
  assert.ok(approved.includes('| Week 2: Watch sessions | Watch every session and record task success. |'), approved);
  assert.doesNotMatch(approved, /Week 2: Review results/);
  assert.ok(out.includes('REWORDED: Timeline label: Week 2: Watch sessions (was: Week 2: Review results)'), out);
  assert.doesNotMatch(out, /Timeline needs all 4 phases/);

  // A different draft has a different digest, so it never restores this draft's saved picks.
  const otherDraft = path.join(work, 'other.md'), otherPage = path.join(work, 'other.html');
  fs.writeFileSync(otherDraft, fs.readFileSync(fixture, 'utf8').replace('Example Feature Usability', 'Other Feature Usability'));
  execFileSync(py, [path.join(skill, 'scripts', 'review_page.py'), 'build', otherDraft, otherPage]);
  const other = await context.newPage();
  await other.goto(pathToFileURL(otherPage).href);
  assert.equal(await other.locator('input[type=checkbox]:checked').count(), 0, 'Another draft starts clean');
  assert.equal(await other.locator('section.block h2').first().innerText().then(t => t.split('(')[0].trim()), 'Topic');
  await other.close();

  // "Clear saved picks" removes this draft's saved state, and the page starts over.
  tab.once('dialog', dialog => dialog.accept());
  await Promise.all([tab.waitForEvent('load'), tab.locator('#reset').click()]);
  assert.equal(await tab.locator('section.block h2').first().innerText().then(t => t.split('(')[0].trim()), 'Topic');
  assert.equal(await tab.locator('input[type=checkbox]:checked').count(), 0, 'Cleared picks stay cleared after the reload');
  const saved = await tab.evaluate(() => Object.keys(localStorage).filter(k => k.startsWith('research-plan-review:'))
    .map(k => JSON.parse(localStorage.getItem(k))));
  assert.equal(saved.length, 2, 'One saved state per draft');
  const kept = saved.flatMap(s => Object.values(s.st).flatMap(b => Object.values(b.checks)).filter(Boolean));
  assert.equal(kept.length, 0, 'No saved pick from before the reset is left for either draft');
  await browser.close();
  console.log('PASS: step-by-step review page round trip in a real browser');
})().catch(e => { console.error(e); process.exit(1); });

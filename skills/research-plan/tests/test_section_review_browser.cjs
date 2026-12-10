#!/usr/bin/env node
// Developer acceptance test only. Run with Node, Playwright and Chrome; the skill needs none of them.
// It builds the step-by-step review page from the synthetic fixture, clicks through it in a real
// browser, copies the review, and checks the Markdown that the actual `apply` command writes. It keeps
// objective 1, keeps objective 2 with new wording typed in place, and rejects objective 3 (even with an
// edit on it): APPROVED.md must hold exactly objective 1 and the edited objective 2.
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
  'This decides the design to ship. |', 'This decides the design to ship.<br>3. Synthetic objective three to reject. This decides nothing. |'));
const OBJECTIVE_2 = 'Identify which design gets customers through the task fastest. This decides the design to ship.';
const EDITED = 'Find the design customers finish fastest (edited in place). This decides the design to ship.';
const page = path.join(work, 'review.html');
execFileSync(py, [path.join(skill, 'scripts', 'review_page.py'), 'build', fixture, page]);

(async () => {
  const browser = await chromium.launch(process.env.PW_EXECUTABLE_PATH ? { executablePath: process.env.PW_EXECUTABLE_PATH } : { channel: process.env.PW_CHANNEL || 'chrome' });
  const tab = await browser.newPage({ offline: true });
  await tab.goto(pathToFileURL(page).href);
  assert.equal(await tab.locator('section.block h2').first().innerText().then(t => t.split('(')[0].trim()), 'Business context');
  assert.equal(await tab.locator('input[type=checkbox]:checked').count(), 0, 'Every checkbox starts unchecked');
  await tab.locator('input[type=checkbox]').first().check();                 // keep "What the feature is"
  await tab.locator('textarea').first().fill('Tighten this line.');
  await tab.locator('#next').click();                                         // Objectives & questions
  const objectives = () => tab.locator('section.block').filter({ has: tab.locator('h2', { hasText: /^Objectives/ }) }).locator('.item');
  assert.equal(await objectives().count(), 3);
  assert.equal(await tab.locator('section.block textarea').count(), 2, 'Edit boxes open only on request');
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
  for (let i = 0; i < 3; i++) await tab.locator('#next').click();
  const keepFinding = tab.getByRole('checkbox', { name: 'Keep synthetic finding' });
  assert.equal(await keepFinding.isChecked(), false);
  await keepFinding.check();
  assert.equal(await tab.getByRole('checkbox', { name: 'Drop synthetic finding' }).isChecked(), false);
  await tab.locator('#next').click();
  await tab.locator('#next').click();
  await tab.locator('#next').click();                                         // Copy my review
  const text = await tab.locator('#out').innerText();
  fs.writeFileSync(path.join(work, 'review.txt'), text);
  const out = execFileSync(py, [path.join(skill, 'scripts', 'review_page.py'), 'apply', fixture, path.join(work, 'review.txt'), path.join(work, 'APPROVED.md')]).toString();
  const approved = fs.readFileSync(path.join(work, 'APPROVED.md'), 'utf8');
  assert.match(approved, /What the feature is/);
  assert.match(approved, /Keep synthetic finding/);
  assert.doesNotMatch(approved, /Drop synthetic finding/);
  assert.doesNotMatch(approved.split('# Research Timeline')[0], /Participants missed an icon-only control/);
  assert.match(out, /COMMENT: Background: Tighten this line\./);
  const objectivesRow = approved.split('\n').find(l => l.startsWith('| **Objectives** |'));
  assert.equal(objectivesRow, '| **Objectives** | 1. Establish whether customers notice the shortcut. This decides its label.<br>2. ' + EDITED + ' |');
  assert.doesNotMatch(approved, /Synthetic objective three|Rejected synthetic rewording|Identify which design gets customers/);
  assert.ok(out.includes('REWORDED: Objectives: ' + EDITED + ' (was: Identify which design'), out);
  assert.ok(out.includes('LEFT OUT: Objectives: 3. Synthetic objective three to reject. This decides nothing. — edited but not checked, so left out'), out);
  await browser.close();
  console.log('PASS: step-by-step review page round trip in a real browser');
})().catch(e => { console.error(e); process.exit(1); });

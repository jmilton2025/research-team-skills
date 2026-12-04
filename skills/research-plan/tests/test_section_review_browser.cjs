#!/usr/bin/env node
// Developer acceptance test only. Run with Node, Playwright and Chrome; the skill needs none of them.
// It builds the step-by-step review page from the synthetic fixture, clicks through it in a real
// browser, copies the review, and checks the Markdown that the actual `apply` command writes.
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
  '*To be filled out at the end of the study.*', '**Keep synthetic finding**<br>**Drop synthetic finding**'));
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
  for (let i = 0; i < 4; i++) await tab.locator('#next').click();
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
  await browser.close();
  console.log('PASS: step-by-step review page round trip in a real browser');
})().catch(e => { console.error(e); process.exit(1); });

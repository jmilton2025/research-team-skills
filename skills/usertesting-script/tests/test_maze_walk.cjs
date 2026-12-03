#!/usr/bin/env node
// Finding 8: the Maze walker must refuse anything but a verified Maze preview before its first
// interaction, read the link from protected input, and keep the link out of its report.
// Uses a fake Playwright module, so no browser, network, or live study is touched.
'use strict';
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const script = path.join(__dirname, '..', 'scripts', 'maze_walk.js');
const fakeRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'fake-pw-'));
const fakeDir = path.join(fakeRoot, 'node_modules', 'playwright');
fs.mkdirSync(fakeDir, { recursive: true });
fs.writeFileSync(path.join(fakeDir, 'index.js'), `
const fs=require('fs');const log=process.env.FAKE_LOG;const body=process.env.FAKE_BODY||'';
const rec=a=>fs.appendFileSync(log,a+'\\n');
const loc=()=>({count:async()=>1,first(){return this},last(){return this},nth(){return this},
  check:async()=>rec('check'),click:async()=>rec('click'),fill:async()=>rec('fill')});
const page={setDefaultTimeout(){},goto:async u=>rec('goto'),waitForTimeout:async()=>{},
  evaluate:async()=>body,locator:loc,getByRole:loc,url:()=>process.env.FAKE_URL||''};
module.exports={chromium:{launch:async()=>({newContext:async()=>({newPage:async()=>page,waitForEvent:async()=>null}),close:async()=>{}})}};
`);

function run(url, body) {
  const log = path.join(fakeRoot, `log-${Math.random()}.txt`); fs.writeFileSync(log, '');
  const out = path.join(fakeRoot, `out-${Math.random()}.md`);
  const r = spawnSync(process.execPath, [script, out], { input: url + '\n',
    env: { ...process.env, NODE_PATH: path.join(fakeRoot, 'node_modules'), FAKE_LOG: log, FAKE_BODY: body, FAKE_URL: url } });
  return { code: r.status, actions: fs.readFileSync(log, 'utf8').split('\n').filter(Boolean), report: fs.existsSync(out) ? fs.readFileSync(out, 'utf8') : '', err: String(r.stderr) };
}

// 1. Not a Maze host: stop before navigating or clicking anything.
let r = run('https://example.com/survey?token=secret', 'Welcome');
assert.equal(r.code, 3, r.err);
assert.deepEqual(r.actions.filter(a => a !== 'goto'), [], 'no interaction on a non-Maze link');

// 2. Maze host but the page isn't a preview: navigate only, never click, check or type.
r = run('https://t.maze.co/123456?guerilla=true', 'Welcome to our study\nGet started');
assert.equal(r.code, 3, r.err);
assert.deepEqual(r.actions.filter(a => a !== 'goto'), [], 'no interaction on a live study');

// 3. Verified preview: the walk may run, and the report never contains the link.
r = run('https://t.maze.co/123456?preview=secret-token', 'This is a preview of your study\nThank you');
assert.notEqual(r.code, 3, r.err);
assert.doesNotMatch(r.report, /secret-token|t\.maze\.co\/123456/);
console.log('PASS: maze walker refuses non-preview links and keeps the link out of the report');

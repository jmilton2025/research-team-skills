#!/usr/bin/env node
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const { randomUUID } = require('node:crypto');

// Preload this fixture in the CLI child. No package resolution trick or installed browser.
// Ordinary network/Playwright dependencies must not accidentally become a test fallback.
if (require.main !== module) {
  const Module = require('node:module');
  const load = Module._load;
  Module._load = function (id, ...args) {
    if (/^(?:playwright|puppeteer|undici|(?:node:)?(?:https?|net|tls|child_process)$)/.test(id)) {
      throw new Error('Unexpected network or browser dependency');
    }
    return load.call(this, id, ...args);
  };
  const record = (event) => fs.appendFileSync(process.env.ACTION_LOG, JSON.stringify(event) + '\n');
  const read = fs.readFileSync;
  fs.readFileSync = function (file, ...args) {
    if (file === 0) record('read-stdin');
    return read.call(this, file, ...args);
  };
  globalThis.fetch = async (url, options) => {
    const target = new URL(url);
    record({ requestMatches: target.href === process.env.EXPECTED_URL, method: options.method,
      redirect: options.redirect, credentials: options.credentials });
    if (process.env.SCENARIO === 'throw') throw new Error(`Unable to reach ${target.href}`);
    const status = Number(process.env.STATUS);
    return { get url() { record('read-response-url'); return process.env.LOADED_URL; },
      status, ok: status >= 200 && status < 300,
      get body() { record('read-body'); throw new Error('Participant content is never evidence'); } };
  };
} else {
  const cli = path.join(__dirname, '../scripts/maze_walk.js');
  const dir = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'maze-test-'));
  const marker = randomUUID();
  const maze = `https://t.maze.co/${marker}?token=${marker}#${marker}`;
  const foreign = `https://example.invalid/${marker}`;
  const request = { requestMatches: true, method: 'HEAD', redirect: 'manual', credentials: 'omit' };
  let count = 0;
  function run({ input = maze, loaded = maze, status = 200, scenario = '', stdin = false, extra = [], asArg = false, existing = false, expectedCode }) {
    const out = path.join(dir, `report-${++count}.md`), log = `${out}.log`;
    if (existing) fs.writeFileSync(out, 'previous result');
    const env = { ACTION_LOG: log, EXPECTED_URL: input, LOADED_URL: loaded, STATUS: String(status), SCENARIO: scenario };
    if (!stdin) env.MAZE_PREVIEW_URL = input;
    const r = spawnSync(process.execPath, ['--require', __filename, cli, asArg ? maze : out, ...extra], {
      env, input: stdin ? input + '\n' : 'unused input', encoding: 'utf8', timeout: 5000 });
    assert.ifError(r.error);
    const report = fs.existsSync(out) ? fs.readFileSync(out, 'utf8') : '';
    for (const output of [r.stdout, r.stderr, report]) {
      assert.ok(!output.includes(marker) && !output.includes('t.maze.co') && !output.includes('example.invalid'), 'URL leaked');
    }
    assert.equal(r.status, expectedCode, r.stderr);
    if (expectedCode === 0) {
      assert.match(report, /origin checked/i);
      assert.match(report, /not walked/i);
      assert.match(report, /manual/i);
      assert.equal(fs.statSync(out).mode & 0o077, 0);
    } else if (existing) assert.equal(report, 'previous result');
    else assert.ok(!fs.existsSync(out), 'failure must not create a success report');
    return fs.existsSync(log) ? fs.readFileSync(log, 'utf8').trim().split('\n').map(JSON.parse) : [];
  }
  try {
    assert.deepEqual(run({ expectedCode: 0 }), [request, 'read-response-url']);
    assert.deepEqual(run({ stdin: true, expectedCode: 0 }), ['read-stdin', request, 'read-response-url']);
    for (const input of [foreign, maze.replace('https:', 'http:'), maze.replace('.co/', '.co:9000/'),
      maze.replace('t.maze', 'user@' + 't.maze'), '', 'not a URL']) {
      assert.deepEqual(run({ input, expectedCode: input === '' ? 1 : 3 }), []);
    }
    for (const loaded of ['', foreign, maze.replace('https:', 'http:'), maze.replace('t.maze', 'other.maze')]) {
      assert.deepEqual(run({ loaded, expectedCode: 3 }), [request, 'read-response-url']);
    }
    for (const status of [302, 401, 405]) {
      const actions = run({ status, expectedCode: 3 });
      assert.deepEqual(actions.filter(a => typeof a === 'object'), [request]);
      assert.ok(!actions.includes('read-body'));
    }
    assert.deepEqual(run({ scenario: 'throw', expectedCode: 1 }), [request]);
    assert.deepEqual(run({ extra: [maze], expectedCode: 1 }), []);
    assert.deepEqual(run({ asArg: true, expectedCode: 1 }), []);
    assert.deepEqual(run({ existing: true, expectedCode: 1 }), [request, 'read-response-url']);
    console.log(`PASS: ${count} isolated Maze CLI cases; only expected read-only actions observed`);
  } finally { fs.rmSync(dir, { recursive: true, force: true }); }
}

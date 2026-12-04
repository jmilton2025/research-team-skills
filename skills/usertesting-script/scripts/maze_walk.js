'use strict';
// Historical filename; this is a metadata-only check, never a browser or a study walk.
// Use only with permission to contact the supplied Maze URL. See SKILL.md §28.
const fs = require('node:fs');

function allowedOrigin(raw) {
  try {
    const u = new URL(raw);
    if (u.protocol === 'https:' && !u.port && !u.username && !u.password &&
        (u.hostname === 'maze.co' || u.hostname.endsWith('.maze.co'))) return u.origin;
  } catch { /* Invalid URLs are private input; do not log parser diagnostics. */ }
  return null;
}

function fail(code, message) { console.error(message); return code; }

async function main() {
  const args = process.argv.slice(2);
  if (args.length !== 1 || !args[0] || /^[\w+.-]+:|^\/\//.test(args[0])) {
    return fail(1, 'Usage: node maze_walk.js <new-local-report.md> (supply the link via protected input only).');
  }
  const raw = (process.env.MAZE_PREVIEW_URL ?? (process.stdin.isTTY ? '' : fs.readFileSync(0, 'utf8'))).trim();
  if (!raw) return fail(1, 'Supply the link via a protected pipe or MAZE_PREVIEW_URL.');
  const origin = allowedOrigin(raw);
  if (!origin) return fail(3, 'Stopped: expected an HTTPS Maze URL without credentials or a custom port.');

  // HEAD only. No browser, page scripts, cookies, redirects, retries, or fallback GET.
  const result = await fetch(raw, { method: 'HEAD', redirect: 'manual', credentials: 'omit',
    signal: AbortSignal.timeout(10000) });
  if (allowedOrigin(result.url) !== origin || !result.ok) {
    return fail(3, 'Origin or response check failed. No walk performed; use manual review.');
  }

  const report = '# Maze link check — not walked\n\nHTTPS Maze response origin checked. '
    + 'Preview status is unknown. No blocks were inspected and no answers were sent.\n\n'
    + 'Manual review: confirm preview mode in the study builder before testing, or review a redacted block export offline.\n';
  fs.writeFileSync(args[0], report, { flag: 'wx', mode: 0o600 });
  console.log('Link check only; not walked. Manual review required.');
  return 0;
}

// Transport and filesystem errors can contain full URLs or private paths. Never echo them.
main().then(code => { process.exitCode = code; }, () => {
  process.exitCode = fail(1, 'Link check or private report write failed. No walk performed.');
});

#!/usr/bin/env node
// Required participant-export check. No platform requests or screenshots.
const { parseArgs } = require('node:util');
const { basename } = require('node:path');
const { withBrowser, withPage } = require('./offline_page.cjs');

// Runs in the rendered document. Solid opaque sRGB surfaces only. Refuse to
// guess if a painted backdrop or alpha would require a pixel-level inspection.
function inspect({ counts, descriptors }) {
  const failures = [],
    labels = [],
    panels = [];
  const shown = (el) => el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true });
  if (document.documentElement.scrollWidth > innerWidth) failures.push('horizontal panning');
  if (
    Array.from(
      document.querySelectorAll('.internal-ref-banner,.researcher-only,.conditional-banner'),
    ).some(shown)
  )
    failures.push('visible researcher-only chrome');
  if (!document.body.innerText.trim()) failures.push('empty stimulus');
  function rgb(value) {
    const m = /^rgb\((\d+), (\d+), (\d+)\)$/.exec(value);
    if (!m) throw Error('unsupported/transparent color: measure rendered pixels');
    return m.slice(1).map(Number);
  }
  function lum(value) {
    const [r, g, b] = rgb(value)
      .map((v) => v / 255)
      .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  }
  function contrast(el) {
    let bg;
    for (let p = el; p; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (
        s.opacity !== '1' ||
        s.filter !== 'none' ||
        s.mixBlendMode !== 'normal' ||
        (!bg && s.backgroundImage !== 'none')
      )
        throw Error('composited backdrop: measure rendered pixels');
      if (!bg && s.backgroundColor !== 'rgba(0, 0, 0, 0)') bg = s.backgroundColor;
    }
    const a = lum(getComputedStyle(el).color),
      b = lum(bg || 'rgb(255, 255, 255)');
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
  }
  const expected = counts.flatMap((n) => Array.from({ length: n }, (_, i) => `Image ${i + 1}`));
  const captions = Array.from(document.querySelectorAll('.phone-label,figcaption,[data-image-label]'));
  if (captions.length !== expected.length)
    failures.push(`image label count ${captions.length}; expected ${expected.length}`);
  for (const [i, el] of captions.entries()) {
    const label = el.innerText.trim().replace(/\s+/g, ' '),
      rect = el.getBoundingClientRect();
    const allowed = [expected[i], ...descriptors.map((d) => `${expected[i]} ${d}`)].filter(Boolean);
    if (
      !allowed.some((s) => s.toLowerCase() === label.toLowerCase()) ||
      (el.hasAttribute('aria-label') &&
        el.getAttribute('aria-label').toLowerCase() !== label.toLowerCase())
    )
      failures.push(`label ${i + 1} not the neutral position label`);
    if (
      !shown(el) ||
      el.closest('[aria-hidden="true"], [inert]') ||
      rect.width <= 0 ||
      rect.left < 0 ||
      rect.right > innerWidth + 1
    )
      failures.push(`label ${i + 1} hidden or off-screen horizontally`);
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT),
      values = [];
    while (walker.nextNode()) {
      const text = walker.currentNode;
      if (!text.textContent.trim() || !shown(text.parentElement)) continue;
      try {
        values.push(contrast(text.parentElement));
      } catch (e) {
        failures.push(`label ${i + 1}: ${e.message}`);
      }
    }
    if (!values.length) failures.push(`label ${i + 1} has no measurable text`);
    else {
      const min = Math.min(...values);
      labels.push(`${label}: ${min.toFixed(3)}:1`);
      if (min < 4.5) failures.push(`label ${i + 1} contrast ${min.toFixed(3)}:1 < 4.5:1`);
    }
    const group = el.closest('figure,.phone-col,[data-panel]');
    const panel = group?.querySelector('.phone,.screen,section,[data-panel-content]');
    panels.push(
      panel
        ? [
            panel.innerText.trim(),
            ...Array.from(panel.querySelectorAll('img'), (img) => [img.getAttribute('src'), img.alt]),
          ]
        : null,
    );
  }
  return { failures, labels, panels };
}
async function main() {
  const { values, positionals: files } = parseArgs({
    allowPositionals: true,
    options: {
      labels: { type: 'string' },
      mirrored: { type: 'boolean' },
      descriptor: { type: 'string', multiple: true },
    },
  });
  if (!/^(0|[1-9]\d*(,[1-9]\d*)*)$/.test(values.labels) || files.length !== (values.mirrored ? 2 : 1))
    throw Error(
      'usage: --labels 0|2[,2...] [--descriptor neutral-noun] [--mirrored] first.html [reverse.html]',
    );
  const counts = values.labels.split(',').map(Number),
    descriptors = values.descriptor || [];
  if (values.mirrored && counts.some((n) => n !== 2)) throw Error('mirrored orders require pairs');
  let failed = false;
  await withBrowser(async (browser) => {
    for (const width of [320, 393, 1280]) {
      const orders = [];
      for (const file of files) {
        const { failures, labels, panels } = await withPage(browser, file, width, (page) =>
          page.evaluate(inspect, { counts, descriptors }),
        );
        orders.push(panels);
        console.log(`${basename(file)} @ ${width}px: ${labels.join('; ') || 'no numbered images'}`);
        for (const f of failures) {
          failed = true;
          console.error(`FAIL: ${f}`);
        }
      }
      if (values.mirrored) {
        const [a, b] = orders;
        const key = JSON.stringify;
        for (let i = 0; i < counts.length * 2; i += 2) {
          if (
            !a[i] ||
            !a[i + 1] ||
            key(a[i]) === key(a[i + 1]) ||
            key(a[i]) !== key(b[i + 1]) ||
            key(a[i + 1]) !== key(b[i])
          ) {
            failed = true;
            console.error(`FAIL: pair ${i / 2 + 1} not demonstrably mirrored at ${width}px`);
          }
        }
      }
    }
  });
  if (!failed)
    console.log('PASS: participant render checks (still review meaning and interaction manually)');
  return Number(failed);
}
if (require.main === module)
  main()
    .then((code) => {
      process.exitCode = code;
    })
    .catch((e) => {
      console.error(e.message);
      process.exitCode = 2;
    });

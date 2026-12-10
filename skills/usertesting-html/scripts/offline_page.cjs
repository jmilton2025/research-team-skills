// Render self-contained local HTML. Never navigate to a study, Drive URL or participant preview.
const { readFileSync } = require('node:fs');
async function withBrowser(work) {
  const { chromium } = require('playwright');
  const browser = await chromium.launch({ channel: 'chromium' });
  try {
    return await work(browser);
  } finally {
    await browser.close();
  }
}
async function withPage(browser, file, width, work) {
  const context = await browser.newContext({
    viewport: { width, height: 852 },
    offline: true,
    serviceWorkers: 'block',
    javaScriptEnabled: false,
  });
  try {
    await context.route('**/*', (route) => route.abort());
    const page = await context.newPage();
    await page.setContent(readFileSync(file, 'utf8'));
    return await work(page);
  } finally {
    await context.close();
  }
}
module.exports = { withBrowser, withPage };

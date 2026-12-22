// Opens every app in a phone-sized browser and checks that it runs the way Mini Reader runs it:
// no errors, no internet, nothing to tap under the Close button, and still working with storage switched off.
// Run with: npm run smoke [-- name ...]
const fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
const { chromium } = require('playwright');
const apps = path.join(__dirname, '..', 'apps');
const only = process.argv.slice(2).map(n => n.replace(/\.html$/, ''));
// Named apps are tested even before they're in the catalog.
const plus = JSON.parse(fs.readFileSync(path.join(apps, 'plus.json'), 'utf8')).map(a => `color/${a.file}`);
const files = only.length ? only.map(n => fs.existsSync(path.join(apps, `${n}.html`)) ? `${n}.html` : `color/${n}.html`)
  : JSON.parse(fs.readFileSync(path.join(apps, 'catalog.json'), 'utf8')).map(a => a.file).concat(plus);
const TOP = 120; // Mini Reader's Close button sits here.

// Makes localStorage throw, as it does when storage is switched off.
const noStorage = () => Object.defineProperty(window, 'localStorage', { get() { throw new DOMException('Storage is off', 'SecurityError'); } });

async function run(browser, file, storage) {
  const context = await browser.newContext({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });
  const page = await context.newPage(), problems = [];
  if (!storage) await page.addInitScript(noStorage);
  page.on('pageerror', e => problems.push(`error: ${e.message}`));
  page.on('console', m => m.type() === 'error' && problems.push(`console: ${m.text()}`));
  await page.route('**/*', r => {
    if (r.request().url().startsWith('file:')) return r.continue();
    problems.push(`tried to load ${r.request().url()}`); return r.abort();
  });
  await page.goto(pathToFileURL(path.join(apps, file)).href);
  await page.waitForTimeout(300);
  const blocked = await page.evaluate(top => [...document.querySelectorAll('button,a,input,select,textarea,[onclick]')]
    .filter(e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width && r.height && r.top < top && s.visibility !== 'hidden'; })
    .map(e => `<${e.tagName.toLowerCase()}>${(e.textContent || e.value || '').trim().slice(0, 20)}`), TOP);
  if (blocked.length) problems.push(`something to tap in the top ${TOP}px: ${blocked.join(', ')}`);
  // Tap the middle and let it run, which starts most games.
  await page.mouse.click(195, 500); await page.waitForTimeout(400);
  await page.mouse.click(195, 600); await page.waitForTimeout(400);
  await context.close();
  return problems.map(p => `${storage ? '' : '(storage off) '}${p}`);
}

(async () => {
  const browser = await chromium.launch(), failed = [];
  const queue = [...files];
  await Promise.all(Array.from({ length: 4 }, async () => {
    for (let f; (f = queue.shift());) {
      // An app that hangs fails instead of stalling the whole run.
      const limit = (p) => Promise.race([p, new Promise(r => setTimeout(() => r(['hung for 20 seconds']), 20000))]);
      const problems = [...await limit(run(browser, f, true)), ...await limit(run(browser, f, false))];
      const unique = [...new Set(problems)];
      if (unique.length) failed.push(`${f}:\n    ${unique.join('\n    ')}`);
    }
  }));
  await browser.close();
  console.log(`${files.length - failed.length} of ${files.length} apps passed.`);
  if (failed.length) { console.error(failed.sort().join('\n')); process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });

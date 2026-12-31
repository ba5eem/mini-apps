// Takes the phone screenshot the library shows for each app, at apps/previews/<name>.jpg.
// Run with: npm run previews            (only apps with no preview yet)
//           npm run previews -- snake   (these apps, even if they have one)
const fs = require('fs'), path = require('path'), { pathToFileURL } = require('url');
const { chromium } = require('playwright');
const apps = path.join(__dirname, '..', 'apps'), out = path.join(apps, 'previews');
const named = process.argv.slice(2).map(n => n.replace(/\.html$/, ''));
const ids = named.length ? named : JSON.parse(fs.readFileSync(path.join(apps, 'catalog.json'), 'utf8'))
  .concat(JSON.parse(fs.readFileSync(path.join(apps, 'plus.json'), 'utf8')))
  .map(a => path.basename(a.file, '.html')).filter(id => !fs.existsSync(path.join(out, `${id}.jpg`)));

(async () => {
  if (!ids.length) return console.log('Every app has a preview. Name apps to take theirs again.');
  const browser = await chromium.launch();
  // The same size as the existing previews.
  const context = await browser.newContext({ viewport: { width: 360, height: 779 }, hasTouch: true, isMobile: true });
  await context.route('**/*', r => r.request().url().startsWith('file:') ? r.continue() : r.abort());
  for (const id of ids) {
    const page = await context.newPage();
    // The Plus games are in apps/color/.
    const file = [`${id}.html`, `color/${id}.html`].map(f => path.join(apps, f)).find(f => fs.existsSync(f));
    await page.goto(pathToFileURL(file).href);
    await page.waitForTimeout(600);
    await page.screenshot({ path: path.join(out, `${id}.jpg`), type: 'jpeg', quality: 80 });
    await page.close();
    console.log(`apps/previews/${id}.jpg`);
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });

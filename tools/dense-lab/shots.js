// Screenshots of the built /color/ page with each dense code open and in the middle of a laptop-sized window.
const { chromium } = require('playwright');
(async () => {
  const browser = await chromium.launch(), page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  await page.goto('file://' + require('path').join(__dirname, '../../site/color/index.html'));
  const count = await page.evaluate(() => document.querySelectorAll('details[name=dense]').length);
  for (let i = 0; i < count; i++) {
    const box = await page.evaluate(async i => {
      const all = document.querySelectorAll('details[name=dense]'), d = all[i]; all.forEach(x => x.open = false); d.open = true;
      const img = d.querySelector('img'); img.loading = 'eager'; if (!img.complete) await new Promise(r => { img.onload = r; });
      img.scrollIntoView({ block: 'center' }); await new Promise(r => setTimeout(r, 300));
      const r = img.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height, open: [...all].filter(x => x.open).length, rendering: getComputedStyle(img).imageRendering };
    }, i);
    await page.screenshot({ path: `${process.argv[2] || '.'}/d${i + 1}.png` }); console.log('D' + (i + 1), JSON.stringify(box));
  }
  await browser.close();
})();

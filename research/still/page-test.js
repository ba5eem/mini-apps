// Checks that a browser draws every screen pixel of every code in show.html exactly.  node page-test.js
const { chromium } = require('playwright'), { execFileSync } = require('child_process'), path = require('path'), fs = require('fs'), os = require('os');
(async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'still-')), browser = await chromium.launch();
  let bad = 0;
  for (const scale of [1, 2]) {
    const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: scale }), errors = [];
    page.on('pageerror', e => errors.push(String(e)));
    await page.goto('file://' + path.join(__dirname, 'show.html'));
    const names = await page.$$eval('#sizes button', b => b.map(x => x.textContent));
    await page.click('#sizes button');
    for (let i = 0; i < names.length; i++) {
      await page.waitForFunction(i => document.getElementById('caption').textContent.startsWith('size ' + CODES[i].rung + ' '), i);
      const box = await page.$eval('#picture', c => { const b = c.getBoundingClientRect(); return { x: b.x, y: b.y, width: b.width, height: b.height }; });
      const shot = path.join(dir, `${scale}-${i}.png`);
      await page.screenshot({ path: shot, clip: box });
      const say = execFileSync('python3', ['-c', `
import sys; sys.path.insert(0, ${JSON.stringify(__dirname)})
import numpy as np, cellcode, shoot
from PIL import Image
r = sorted(cellcode.RUNGS, key=lambda r: cellcode.layout(r).nbytes)[${i}]
want = np.kron(cellcode.make(r, shoot.data_for(r, 1)), np.ones((${scale}, ${scale}, 1), np.uint8))
got = np.asarray(Image.open(${JSON.stringify(shot)}).convert('RGB'))
print(got.shape == want.shape and int((got != want).sum()))`]).toString().trim();
      console.log(`${scale}x  ${names[i]}: ${say === '0' ? 'every screen pixel right' : 'WRONG ' + say}`);
      if (say !== '0') bad++;
      await page.keyboard.press('ArrowRight');
    }
    if (errors.length) { console.log(errors); bad++; }
    if (scale === 1) { await page.keyboard.press('Escape'); await page.screenshot({ path: path.join(dir, 'page.png') }); console.log(path.join(dir, 'page.png')); }
  }
  await browser.close();
  process.exit(bad ? 1 : 0);
})();

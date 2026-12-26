// Checks that a browser draws every screen pixel of every code in show.html exactly.  node page-test.js
const { chromium } = require('playwright'), { execFileSync } = require('child_process'), path = require('path'), fs = require('fs'), os = require('os');
(async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'still-')), browser = await chromium.launch();
  let bad = 0;
  for (const scale of [1, 2, 3]) {                       // 3: a phone, 390 page pixels wide
    const page = await browser.newPage({ viewport: scale === 3 ? { width: 390, height: 664 } : { width: 1280, height: 720 }, deviceScaleFactor: scale }), errors = [];
    page.on('pageerror', e => errors.push(String(e)));
    await page.goto('file://' + path.join(__dirname, 'show.html'));
    const codes = await page.$$eval('.sizes button', b => b.map(x => ({ i: +x.dataset.i, text: x.textContent, off: x.disabled, rung: CODES[+x.dataset.i].rung, folder: CODES[+x.dataset.i].folder, side: CODES[+x.dataset.i].side })));
    if (codes.some((c, i) => c.i !== i)) { console.log('the buttons are not in the order of the codes'); bad++; }
    console.log(`${scale}x  cannot be drawn here: ${codes.filter(c => c.off).map(c => c.text).join(', ') || 'none'}`);
    await page.click('.sizes button');
    for (const c of codes.filter(c => !c.off)) {
      const i = c.i;
      await page.waitForFunction(i => document.getElementById('caption').textContent.startsWith('size ' + CODES[i].rung + ' '), i);
      const box = await page.$eval('#picture', c => { const b = c.getBoundingClientRect(); return { x: b.x, y: b.y, width: b.width, height: b.height }; });
      if (scale === 3 && i === 0) await page.screenshot({ path: path.join(dir, 'phone.png') });
      const shot = path.join(dir, `${scale}-${i}.png`);
      await page.screenshot({ path: shot, clip: box });
      const say = execFileSync('python3', ['-c', `
import sys; sys.path.insert(0, ${JSON.stringify(path.join(__dirname, c.folder))})
import numpy as np, cellcode
from PIL import Image
r, k = ${JSON.stringify(c.rung)}, ${375 * scale / c.side}
data = np.random.default_rng([1, 77]).integers(0, 256, cellcode.layout(r).nbytes, dtype=np.uint8).tobytes()
want = np.kron(cellcode.make(r, data), np.ones((k, k, 1), np.uint8))
got = np.asarray(Image.open(${JSON.stringify(shot)}).convert('RGB'))
print(got.shape == want.shape and int((got != want).sum()))`]).toString().trim();
      console.log(`${scale}x  ${c.folder} ${c.text}: ${say === '0' ? 'every screen pixel right' : 'WRONG ' + say}`);
      if (say !== '0') bad++;
      await page.keyboard.press('ArrowRight');
    }
    if (errors.length) { console.log(errors); bad++; }
    if (scale !== 2) { await page.keyboard.press('Escape'); await page.screenshot({ path: path.join(dir, `page${scale}.png`) }); console.log(path.join(dir, `page${scale}.png`)); }
  }
  await browser.close();
  process.exit(bad ? 1 : 0);
})();

// What ../../show.html really draws for p100 at each display scale: takes a picture of the screen's own pixels in a browser and compares it with the code.  MEASURED in a browser without a real screen.
//   NODE_PATH=<where playwright is> node page.js > page.txt
const { chromium } = require('playwright'), path = require('path'), fs = require('fs')
const file = 'file://' + path.resolve(__dirname, '../../show.html')
;(async () => {
  const b = await chromium.launch(), S = process.env.S || '.'
  for (const [r, w, h, what] of [[1, 1920, 950, '1080p at 100%'], [1.25, 1536, 730, '1080p at 125%'], [1.5, 2560, 1300, '4K at 150%'], [2, 1920, 950, '4K at 200%'], [1.75, 2194, 1100, '4K at 175%']])
    for (const odd of [0, 1]) {
      const c = await b.newContext({ viewport: { width: w - odd, height: h - odd }, deviceScaleFactor: r }), p = await c.newPage()
      await p.goto(file); const warn = await p.textContent('#notes'); await p.click('#near button'); await p.waitForTimeout(800)
      const box = await p.evaluate(() => { const q = document.getElementById('picture').getBoundingClientRect(); return [q.left, q.top, q.width] })
      const name = `${S}/show-${r}-${odd}.png`; await p.screenshot({ path: name })
      console.log(JSON.stringify({ what, r, window: [w - odd, h - odd], box, name, warn })); await c.close()
    }
  const p = await b.newPage(); await p.goto(file)
  const png = await p.evaluate(() => CODES[0].png); fs.writeFileSync(`${S}/show-code.png`, Buffer.from(png.split(',')[1], 'base64')); await b.close()
})()

// The test page (../show.html) as a browser draws it with the blue button's picture open, on a tablet, a laptop and a phone.
//   node shots.js FOLDER        writes tablet.png, laptop.png, phone.png and where the picture is (shots.json)
const { chromium } = require('playwright'), path = require('path'), fs = require('fs');
(async () => {
  const out = process.argv[2], browser = await chromium.launch(), places = {};
  for (const [name, width, height, scale] of [['tablet', 820, 1106, 2], ['laptop', 1440, 789, 2], ['phone', 390, 664, 3]]) {
    const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: scale });
    await page.goto('file://' + path.join(__dirname, '..', 'show.html'));
    await page.click('#near button');
    await page.waitForFunction(() => document.getElementById('caption').textContent.startsWith('size p100 '));
    places[name] = await page.$eval('#picture', (c, scale) => { const b = c.getBoundingClientRect(); return { x: b.x * scale, y: b.y * scale, side: b.width * scale, scale }; }, scale);
    await page.screenshot({ path: path.join(out, name + '.png') });
  }
  fs.writeFileSync(path.join(out, 'shots.json'), JSON.stringify(places));
  await browser.close();
})();

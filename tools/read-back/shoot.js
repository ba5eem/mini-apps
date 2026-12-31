// Step 1 of 3 (see run.sh). Plays the built sender page, photographs each frame, for an independent reader (zxing) to read.
const { chromium } = require('playwright'), fs = require('fs'), zlib = require('zlib'), crypto = require('crypto');
const out = require('path').resolve(process.argv[2]) + '/', built = require('path').join(__dirname, '../../site/send/index.html');
const r = (() => { let s = 99; return () => (s = s + 0x6D2B79F5 | 0, ((s ^ s >>> 15) * (1 | s) >>> 0) / 4294967296); })();
const noise = Buffer.alloc(20000); for (let i = 0; i < noise.length; i++) noise[i] = r() * 256;
const data = Buffer.concat([noise, Buffer.from('Air-gapped transfer, by light alone. '.repeat(900))]);
fs.writeFileSync(out + 'file.bin', data);
// Frames a second, codes in a frame, frames to photograph.
const SET = { careful: [6, 3, 40], normal: [10, 12, 12], fast: [15, 18, 9], plain: [15, 2, 16] };
(async () => {
  const b = await chromium.launch(), meta = {};
  for (const dpr of [1, 2]) for (const id of Object.keys(SET)) {
    const c = await b.newContext({ viewport: { width: 1400, height: 900 }, deviceScaleFactor: dpr }), p = await c.newPage();
    await p.clock.install({ time: new Date('2026-12-22T12:00:00') });
    await p.goto('file://' + built); await p.clock.pauseAt(new Date('2026-12-22T12:00:01'));
    await p.setInputFiles('#pick', { name: 'notes for the trip.txt', mimeType: 'text/plain', buffer: data });
    while (!(await p.evaluate(() => !document.getElementById('facts').hidden))) await new Promise(d => setTimeout(d, 20));
    const facts = await p.evaluate(() => ['f-name', 'f-size', 'f-send', 'f-sha'].map(i => document.getElementById(i).textContent));
    await p.check(`input[value=${id}]`); await p.click('#start'); await p.clock.runFor(250);
    const [fps, , frames] = SET[id], shots = [];
    let last = -1;
    for (let i = 0; shots.length < frames && i < 2000; i++) {
      const f = Number(await p.getAttribute('#code', 'data-frame'));
      if (f !== last) { last = f; const name = `${id}-${dpr}-${f}.png`; await p.screenshot({ path: out + name }); shots.push(name); }
      await p.clock.runFor(16);
    }
    const box = await p.evaluate(() => { const q = document.getElementById('code').getBoundingClientRect(); return [q.left, q.top, q.width, q.height].map(v => Math.round(v * devicePixelRatio)); });
    meta[`${id}-${dpr}`] = { shots, box, facts };
    await c.close();
  }
  meta.sha = crypto.createHash('sha256').update(data).digest('hex'); meta.size = data.length;
  fs.writeFileSync(out + 'meta.json', JSON.stringify(meta));
  await b.close();
  console.log('shot', Object.values(meta).filter(m => m.shots).reduce((n, m) => n + m.shots.length, 0), 'frames;', JSON.stringify(meta['careful-1'].facts));
})();

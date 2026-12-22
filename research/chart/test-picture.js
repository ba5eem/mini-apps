// Checks that the page draws the test picture exactly: every screen pixel of a real browser's screenshot must be
// the colour pattern.js says, at several numbers of screen pixels to a page pixel, for both shapes and all four
// sizes of cell. Also checks the corner marks against the qrcode package. Needs Playwright (already used by npm test).
//
//     node research/chart/test-picture.js
const fs = require('fs'), path = require('path'), zlib = require('zlib'), { pathToFileURL } = require('url');
const C = require('./pattern.js'), QR = require('qrcode');
let failed = 0;
const check = (ok, what) => { if (!ok) { failed++; console.log('FAIL  ' + what); } return ok; };

// A PNG to rows of red, green, blue. Enough of the format for a screenshot: 8 bits, no interlacing.
function pixels(png) {
  let at = 8, width, height, channels, idat = [];
  while (at < png.length) {
    const size = png.readUInt32BE(at), type = png.toString('latin1', at + 4, at + 8), data = png.subarray(at + 8, at + 8 + size);
    if (type === 'IHDR') { width = data.readUInt32BE(0); height = data.readUInt32BE(4); channels = { 2: 3, 6: 4 }[data[9]]; if (data[8] !== 8 || !channels || data[12]) throw new Error('Unexpected kind of PNG.'); }
    if (type === 'IDAT') idat.push(data);
    at += size + 12;
  }
  const raw = zlib.inflateSync(Buffer.concat(idat)), stride = width * channels, out = Buffer.alloc(width * height * 3);
  let before = Buffer.alloc(stride);
  for (let y = 0; y < height; y++) {
    const filter = raw[y * (stride + 1)], row = Buffer.from(raw.subarray(y * (stride + 1) + 1, (y + 1) * (stride + 1)));
    for (let i = 0; i < stride; i++) {
      const a = i >= channels ? row[i - channels] : 0, b = before[i], c = i >= channels ? before[i - channels] : 0;
      const p = a + b - c, pa = Math.abs(p - a), pb = Math.abs(p - b), pc = Math.abs(p - c);
      row[i] = row[i] + [0, a, b, a + b >> 1, pa <= pb && pa <= pc ? a : pb <= pc ? b : c][filter] & 255;
    }
    for (let x = 0; x < width; x++) row.copy(out, (y * width + x) * 3, x * channels, x * channels + 3);
    before = row;
  }
  return { width, height, rgb: out };
}

(async () => {
  // 1. The corner marks are real QR codes: the same squares the qrcode package makes.
  let different = 0, texts = 0;
  for (let i = 0; i < 400; i++) {
    let text = '';
    for (let j = 0, n = 1 + i * 7 % 38; j < n; j++) text += '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:'[(i * 31 + j * 17 + i * j) % 45];
    if (i < 8) text = C.label(i % 2 ? 1125 : 375, i % 2 ? 2001 : 375, ['TL', 'TR', 'BL', 'BR'][i % 4], { ratio: 1 + i / 4, cell: 1 + i % 3, screen: [1470 + i, 956], flags: i });
    const ours = C.qr(text), theirs = QR.create([{ data: text, mode: 'alphanumeric' }], { version: 2, errorCorrectionLevel: 'M', maskPattern: 0 }).modules.data;
    texts++; if (ours.some((v, k) => v !== (theirs[k] ? 1 : 0))) different++;
    if (i < 8) check(JSON.stringify(C.read(text)) === JSON.stringify({ version: C.VERSION, W: i % 2 ? 1125 : 375, H: i % 2 ? 2001 : 375, corner: ['TL', 'TR', 'BL', 'BR'][i % 4], ratio: 1 + i / 4, cell: 1 + i % 3, screen: [1470 + i, 956], flags: i }), `corner text reads back: ${text}`);
  }
  check(different === 0, `corner marks match the qrcode package (${different} of ${texts} differ)`);
  console.log(`corner marks: ${texts} texts, ${different} different from the qrcode package`);

  // 2. chart.html is what its sources build.
  const built = fs.readFileSync(path.join(__dirname, 'chart.src.html'), 'utf8').replace('/*PATTERN*/', () => fs.readFileSync(path.join(__dirname, 'pattern.js'), 'utf8').trim());
  check(fs.readFileSync(path.join(__dirname, 'chart.html'), 'utf8') === built, 'chart.html is up to date (run build.js)');

  // 3. A real browser draws exactly the cells pattern.js describes.
  const { chromium } = require('playwright'), browser = await chromium.launch(), url = pathToFileURL(path.join(__dirname, 'chart.html')).href;
  const SAID = { page: 'one cell to a page pixel', screen: 'one cell to a screen pixel', page2: 'cells of 2 page pixels', page3: 'cells of 3 page pixels' };
  const tries = [];
  for (const ratio of [1, 2, 3, 1.25, 1.5, 1.75, 2.625, 2.75]) for (const cells of ['page', 'screen']) for (const shape of ['square', 'tall']) tries.push({ ratio, cells, shape });
  for (const ratio of [1, 2, 3, 1.25, 1.5]) for (const cells of ['page2', 'page3']) for (const shape of ['square', 'tall']) tries.push({ ratio, cells, shape });
  for (const { ratio, cells, shape } of tries) {
    // The window is made big enough for the picture, as a real screen has to be before it is photographed.
    const want = C.size(ratio, cells, shape === 'tall'), across = Math.ceil(want.W * want.cell / ratio), down = Math.ceil(want.H * want.cell / ratio);
    const context = await browser.newContext({ deviceScaleFactor: ratio, viewport: { width: Math.max(1300, across + 200), height: Math.max(1000, down + 200) } }), page = await context.newPage(), errors = [];
    page.on('pageerror', e => errors.push(String(e))); page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await page.goto(`${url}?shape=${shape}&cells=${cells}&show=1&full=0`);
    const at = await page.evaluate(() => window.bitzyPicture), shot = pixels(await page.screenshot()), name = `${shape}, ${SAID[cells]}, ${ratio} screen pixels to a page pixel`;
    const pic = C.render(want.W, want.H, at.plan.about);
    check(errors.length === 0, `${name}: no errors on the page (${errors[0]})`);
    check(at.plan.W === want.W && at.plan.H === want.H && at.plan.cell === want.cell && at.plan.about.ratio === ratio, `${name}: the page chose ${want.W} x ${want.H} cells of ${want.cell}`);
    check(Math.abs(at.x - Math.round(at.x)) < 0.05 && Math.abs(at.y - Math.round(at.y)) < 0.05, `${name}: the picture starts on a whole screen pixel (${at.x}, ${at.y})`);
    check(at.w === want.W * want.cell && at.h === want.H * want.cell && at.x + at.w <= shot.width && at.y + at.h <= shot.height, `${name}: the picture is ${at.w} x ${at.h} screen pixels and fits the screenshot`);
    let wrong = 0, first = '';
    const x0 = Math.round(at.x), y0 = Math.round(at.y);
    for (let y = 0; y < at.h; y++) for (let x = 0; x < at.w; x++) {
      const s = ((y0 + y) * shot.width + x0 + x) * 3, t = (Math.floor(y / want.cell) * want.W + Math.floor(x / want.cell)) * 3;
      if (shot.rgb[s] !== pic.rgb[t] || shot.rgb[s + 1] !== pic.rgb[t + 1] || shot.rgb[s + 2] !== pic.rgb[t + 2]) { if (!wrong++) first = `at ${x},${y}: ${[...shot.rgb.subarray(s, s + 3)]} should be ${[...pic.rgb.subarray(t, t + 3)]}`; }
    }
    check(wrong === 0, `${name}: every screen pixel matches (${wrong} wrong, first ${first})`);
    // A ring of white around the picture: nothing else is drawn against it.
    let ring = 0;
    for (let x = x0 - 2; x < x0 + at.w + 2; x++) for (const y of [y0 - 1, y0 - 2, y0 + at.h, y0 + at.h + 1]) if (x >= 0 && y >= 0 && x < shot.width && y < shot.height && shot.rgb[(y * shot.width + x) * 3] !== 255) ring++;
    check(ring === 0, `${name}: white all round the picture`);
    console.log(`${wrong || ring || errors.length ? 'FAIL' : 'ok  '}  ${name}: ${at.w} x ${at.h} screen pixels${want.exact ? '' : ' (not the size asked for, and the page says so)'}`);
    // The page says so when 375 page pixels cannot be drawn exactly, and Esc leaves the picture.
    await page.keyboard.press('Escape');
    const state = await page.evaluate(() => ({ photo: document.body.classList.contains('photo'), notes: document.getElementById('notes').textContent, squares: [...document.querySelectorAll('#greys canvas')].map(c => { const b = c.getBoundingClientRect(); return [b.left * devicePixelRatio, b.top * devicePixelRatio, b.width * devicePixelRatio]; }) }));
    check(!state.photo, `${name}: Esc goes back`);
    check(want.exact === !/not a whole number/.test(state.notes), `${name}: warns only when the picture cannot be exact`);
    check(state.squares.length === 4 && state.squares.every(sq => sq.every(v => Math.abs(v - Math.round(v)) < 0.05) && Math.abs(sq[2] - 96) < 12), `${name}: the four grey squares sit on whole screen pixels (${state.squares[1]})`);
    await context.close();
  }
  await browser.close();
  console.log(failed ? `\n${failed} check${failed > 1 ? 's' : ''} failed.` : '\nThe page draws the test picture exactly.');
  process.exit(failed ? 1 : 0);
})();

// Checks the Lux codes on the colour codes page: the pictures in site/ are up to date, and the reader that the iPhone app has (here
// compiled for Node, tools/lux/lux.wasm) gets every byte back from them, small QR code and all. Run with: npm run lux-test
//
// It sees perfect pictures, as in a screenshot. What a camera does to them is not tested here.
const fs = require('fs'), path = require('path'), { lux, markerText, TYPE, LUX_LIMIT } = require('./lux'), { arcade, bigArcade } = require('./arcade'), { LIMIT } = require('./pack');
const root = path.join(__dirname, '..'), problems = [];
const check = (ok, what) => { if (!ok) problems.push(what); };

// The picture as a screenshot has it: `scale` pixels to each of its own, on a white page.
function screenshot(code, scale, margin = 40) {
  const width = (code.side + margin * 2) * scale, height = (code.height + margin * 2) * scale, out = new Uint8Array(width * height * 4).fill(255);
  for (let y = 0; y < code.height * scale; y++) for (let x = 0; x < code.side * scale; x++) {
    const from = ((y / scale | 0) * code.side + (x / scale | 0)) * 4;
    out.set(code.sheet.subarray(from, from + 4), ((y + margin * scale) * width + x + margin * scale) * 4);
  }
  return { pixels: out, width, height };
}

(async () => {
  const { StillReader, ADDED } = await import('./lux/reader.js'), { unpackPayload } = await import('./lux/payload.js');
  const reader = await StillReader.create(fs.readFileSync(path.join(__dirname, 'lux/lux.wasm')));
  const read = shot => {
    reader.reset();
    if (reader.addRgba(shot.pixels, shot.width, shot.height) !== ADDED || !reader.solve()) return null;
    return unpackPayload(reader.payload(), () => { throw new Error('a nano app is not squeezed twice'); });
  };
  const big = bigArcade();
  check(fs.readFileSync(path.join(root, 'apps/lux/big-arcade.html'), 'utf8').trim() === big, 'apps/lux/big-arcade.html is out of date (run npm run build)');
  for (const [name, page] of [['arcade', arcade()], ['big-arcade', big]]) {
    const code = await lux(page, name);
    check(code.png.equals(fs.readFileSync(path.join(root, `site/color/lux-${name}.png`))), `site/color/lux-${name}.png is out of date (run npm run build)`);
    const file = read(screenshot(code, 3));
    check(file && Buffer.from(file.content).equals(code.bytes), `${name} doesn't come back whole from its Lux code`);
    check(file && file.mime === TYPE && file.name === name, `${name} comes back with another name or type`);
    // The reader knows the small QR code by this start (LuxCode.swift), and a dense code's marker is not mistaken for it.
    check(/^miniapp:\*LUX[0-9A-F]{4}$/.test(code.marker) && code.marker === markerText(code.bytes), `${name} has a marker the reader would not know`);
    console.log(`Lux code ${name}: ${code.bytes.length} of ${LUX_LIMIT} bytes, read back.`);
  }
  check(!require('./dense').markerText(Buffer.from('x')).includes('LUX'), 'a dense code has the marker of a Lux code');
  check(LUX_LIMIT > LIMIT * 11, 'a Lux code holds less than the page says');
  await lux('<!DOCTYPE html>' + require('crypto').randomBytes(36000).toString('base64'), 'too big').then(() => check(false, 'a page that is too big made a Lux code'), () => {});
  if (problems.length) { console.error(`${problems.length} problem(s):\n- ${problems.join('\n- ')}`); process.exit(1); }
})().catch(e => { console.error(e); process.exit(1); });

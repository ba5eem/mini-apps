// A Lux code: one still picture of 380 x 380 pixels, each pixel a colour of its own. It is not built from QR codes.
// It holds a nano app of up to LUX_LIMIT packed bytes, eleven times what fits in an ordinary code. An experiment, and for screens only:
// one pixel of the picture has to be one pixel of the page, so it can't be printed, shrunk or saved as a JPEG.
//
//   node tools/lux.js apps/beam/arcade.html arcade-lux.png
//
// The format and its tests are in https://github.com/ba5eem/100kb (still/FORMAT.md); tools/lux/ is a copy of its maker, and reader/Lux of its
// reader. LuxCode.swift in the reader has the same TYPE and marker, so change them together.
const fs = require('fs'), path = require('path'), zlib = require('zlib'), QR = require('qrcode'), { packBeam, read } = require('./pack');
// A Lux picture comes in six sizes of content, all 380 pixels wide. A real iPhone has read size 4 (and not size 0, the only other one tried),
// so nothing bigger is made here. Size 5 holds half and is easier.
const BIGGEST = 4, SIDE = 380, TYPE = 'application/x-bitzy';
// The small QR code under the picture: the reader's ordinary camera only notices QR codes. It is drawn MARK pixels to a square.
const MARK_START = 'miniapp:*LUX', MARK = 4, GAP = 16;

const crc16 = bytes => { let c = 0xFFFF; for (const b of bytes) { c ^= b << 8; for (let i = 0; i < 8; i++) c = c & 0x8000 ? (c << 1 ^ 0x1021) & 0xFFFF : c << 1; } return c; };
const markerText = bytes => MARK_START + crc16(bytes).toString(16).toUpperCase().padStart(4, '0');
const encoder = () => Promise.all([import('./lux/payload.js'), import('./lux/lux.js'), import('./lux/png.js')]);

// The code for a page: `rgba` is the picture alone, SIDE x SIDE. `sheet`, and `png` with it, has the small QR code under it.
exports.lux = async (html, name) => {
  const [{ packPayload }, { drawPicture, CLASSES }, { encodePng }] = await encoder();
  const bytes = Buffer.from(read(packBeam(html).slice('miniapp:'.length)));
  const packed = packPayload({ content: new Uint8Array(bytes), name, mime: TYPE });
  if (!packed.fits || packed.classIndex < BIGGEST) throw new Error(`${name} takes ${packed.needed} bytes and a Lux code holds ${CLASSES[BIGGEST].bytes}.`);
  const rgba = drawPicture(packed.classIndex, packed.payload);
  const mark = QR.create(markerText(bytes), { errorCorrectionLevel: 'M' }).modules, wide = mark.size * MARK, left = (SIDE - wide) / 2;
  const height = SIDE + GAP + wide, sheet = new Uint8Array(SIDE * height * 4).fill(255);
  sheet.set(rgba);
  for (let y = 0; y < wide; y++) for (let x = 0; x < wide; x++) if (mark.get(y / MARK | 0, x / MARK | 0)) sheet.fill(0, ((SIDE + GAP + y) * SIDE + left + x) * 4, ((SIDE + GAP + y) * SIDE + left + x) * 4 + 3);
  const png = Buffer.from(encodePng(sheet, SIDE, height, rows => zlib.deflateSync(rows, { level: 9 })));
  return { bytes, rgba, sheet, png, side: SIDE, height, size: packed.classIndex, needed: packed.needed, holds: CLASSES[packed.classIndex].bytes, marker: markerText(bytes) };
};
exports.markerText = markerText;
exports.TYPE = TYPE;
// The most packed bytes, with the longest name a picture carries: what is around them is a header, the name, the type and a fingerprint.
exports.LUX_LIMIT = 34200 - 44 - 100 - TYPE.length;

if (require.main === module) {
  const [page, out] = process.argv.slice(2);
  if (!page || !/\.png$/i.test(out || '')) { console.error('Usage: node tools/lux.js <page.html> <out.png>'); process.exit(1); }
  exports.lux(fs.readFileSync(page, 'utf8'), path.basename(page, '.html')).then(code => {
    fs.writeFileSync(out, code.png);
    console.log(`${out}: ${code.bytes.length} of ${exports.LUX_LIMIT} bytes used, size ${code.size}`);
  }).catch(e => { console.error(e.message); process.exit(1); });
}

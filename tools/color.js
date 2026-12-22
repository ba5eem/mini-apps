// A colour code is three ordinary QR codes printed on top of each other in cyan, magenta and yellow.
// A camera sees cyan ink only in its red light, magenta only in green and yellow only in blue, so each
// colour of light shows one of the three codes, and an ordinary QR reader can read each in turn.
// The same square of paper then holds three times as much.
//
// The packed text from tools/pack.js is cut in three. The magenta code starts `miniapp:3/`, and is the one
// an ordinary black-and-white reader sees, because green light is most of what makes a colour look bright.
// The cyan code starts `1/` and the yellow one `2/`. The reader joins them in reader/MiniReader/ColorCode.swift.
const QR = require('qrcode'), zlib = require('zlib');
const PREFIX = 'miniapp:', STARTS = [PREFIX + '3/', '1/', '2/'];
// The ink each code is printed in, and the colour of light it is read in.
exports.INKS = [{ name: 'magenta', light: 'green', rgb: [255, 0, 255] }, { name: 'cyan', light: 'red', rgb: [0, 255, 255] }, { name: 'yellow', light: 'blue', rgb: [255, 255, 0] }];

// The three codes for a packed app, all the same size: the smallest that holds its biggest third.
// `move` takes that many characters from the first code and shares them between the other two. The reader joins
// the three whatever the split, but an iPhone could not read some codes until they were split another way.
exports.layers = (text, move = 0) => {
  if (!text.startsWith(PREFIX)) throw new Error('Not a packed app.');
  const body = text.slice(PREFIX.length);
  // The first code's longer start costs it about ten characters of room.
  const first = Math.max(0, Math.ceil(body.length / 3) - 10 - move), second = first + Math.ceil((body.length - first) / 2);
  const texts = [body.slice(0, first), body.slice(first, second), body.slice(second)].map((part, i) => STARTS[i] + part);
  for (let version = 1; version <= 40; version++) {
    try {
      const codes = texts.map(t => QR.create(t, { errorCorrectionLevel: 'L', version }).modules);
      return { texts, version, n: codes[0].size, codes: codes.map(c => c.data) };
    } catch (e) { if (version === 40) throw new Error('Too big for a colour code.'); }
  }
};
// What the reader does with the three texts it reads, in any order.
exports.join = texts => {
  const parts = STARTS.map(start => texts.find(t => t.startsWith(start)));
  if (parts.includes(undefined)) throw new Error('A layer of the colour code is missing.');
  return PREFIX + parts.map((part, i) => part.slice(STARTS[i].length)).join('');
};

// A PNG picture of the code, `scale` pixels to a square with `margin` white squares around it.
// With `only` (0, 1 or 2) it shows one of the three codes alone, in its ink.
const crcs = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ n >>> 1 : n >>> 1; return n >>> 0; });
const chunk = (type, data) => {
  const body = Buffer.concat([Buffer.from(type), data]), out = Buffer.alloc(body.length + 8);
  let c = 0xFFFFFFFF; for (const b of body) c = crcs[(c ^ b) & 255] ^ c >>> 8;
  out.writeUInt32BE(data.length); body.copy(out, 4); out.writeUInt32BE((c ^ 0xFFFFFFFF) >>> 0, body.length + 4);
  return out;
};
// The picture is ordinary sRGB. Marking it as Display P3, so that a wide-colour screen shows purer colours,
// was tried on 21 December 2026 and made it worse: an iPhone that read the sRGB picture could not read that one.
exports.png = ({ n, codes }, { scale = 1, margin = 0, only } = {}) => {
  const side = (n + margin * 2) * scale, rows = Buffer.alloc(side * (side * 3 + 1), 255);
  for (let y = 0; y < side; y++) {
    rows[y * (side * 3 + 1)] = 0; // no filter on this row
    const my = (y / scale | 0) - margin;
    for (let x = 0; x < side; x++) {
      const mx = (x / scale | 0) - margin;
      if (mx < 0 || my < 0 || mx >= n || my >= n) continue;
      // Each ink takes away one colour of light: cyan red, magenta green, yellow blue.
      const dark = codes.map((c, i) => (only === undefined || only === i) && c[my * n + mx]), at = y * (side * 3 + 1) + 1 + x * 3;
      if (dark[1]) rows[at] = 0;
      if (dark[0]) rows[at + 1] = 0;
      if (dark[2]) rows[at + 2] = 0;
    }
  }
  return pngOf(side, side, rows);
};
// A PNG from rows of red, green and blue bytes, each row starting with a zero.
const pngOf = (w, h, rows) => {
  const head = Buffer.alloc(13); head.writeUInt32BE(w); head.writeUInt32BE(h, 4); head.set([8, 2, 0, 0, 0], 8);
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', head), chunk('IDAT', zlib.deflateSync(rows, { level: 9 })), chunk('IEND', Buffer.alloc(0))]);
};
exports.pngOf = pngOf;

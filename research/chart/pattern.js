// The test picture, as numbers: what colour every cell is, and why.
//
// A test picture is W x H cells. It is mostly noise made on purpose: every cell shows a known level of red, green
// and blue, picked by a fixed recipe, so that a script given a photo of the picture can work out how much of it
// the camera could tell apart. Nothing here knows about screens or cameras. The page (chart.html) draws these
// cells as exact screen pixels, and the checker (check.py) asks this file what each cell should have been.
//
// The same file runs in the page and in Node, so the picture on the screen and the answer sheet cannot disagree.
// It has no dependencies. Changing anything that changes a cell means a new VERSION, because photos of the old
// picture must still be checked against the old answers.
//
//     node pattern.js truth 375 375 out.bin      the answer sheet for check.py
//     node pattern.js png 375 375 out.png        the picture as a PNG, one pixel to a cell
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.BitzyChart = factory();
})(typeof self !== 'undefined' ? self : this, function () {
  'use strict';
  // Version 1 (seven kinds of cell in tiles of 32, without the three "as dense codes") was never photographed.
  // The noise is in tiles of TILE cells, each tile one kind of cell. Small tiles, so that every kind is spread
  // over the whole picture: a photo is never equally good everywhere, and with ten kinds in tiles of 32 a kind
  // had only 13 tiles, and where they happened to sit moved its result by a tenth of a bit (research/log.md, E18).
  const VERSION = 2, BASE = 375, SMALL = 250, TILE = 16, SEED = 0x42697a79;   // "Bizy"

  // What a patch of noise tests: M levels of each colour of light. The levels are spaced in one of three ways:
  //   steps 'light', curve 1     evenly in light;
  //   steps 'light', curve 1.6   closer together at the dark end, where a camera's noise is smaller;
  //   steps 'screen'             evenly in the number a page writes, 0 to 255, which is what the dense codes of
  //                              tools/dense.js do. In light that crowds the dark end most of all, close to a
  //                              curve of 2.2.
  const KINDS = [
    { name: '8 colours', M: 2, curve: 1 },
    { name: '64 colours', M: 4, curve: 1 },
    { name: '64 colours, dark-weighted', M: 4, curve: 1.6 },
    { name: '64 colours, as dense codes', M: 4, curve: 2.2, steps: 'screen' },
    { name: '512 colours', M: 8, curve: 1 },
    { name: '512 colours, dark-weighted', M: 8, curve: 1.6 },
    { name: '512 colours, as dense codes', M: 8, curve: 2.2, steps: 'screen' },
    { name: '4,096 colours', M: 16, curve: 1 },
    { name: '4,096 colours, dark-weighted', M: 16, curve: 1.6 },
    { name: '4,096 colours, as dense codes', M: 16, curve: 2.2, steps: 'screen' },
  ];
  // Light (0 to 1) to the number a web page writes (0 to 255), by the sRGB rule every browser uses, and back.
  const encode = light => Math.round(255 * (light <= 0.0031308 ? 12.92 * light : 1.055 * Math.pow(light, 1 / 2.4) - 0.055));
  const decode = number => { const v = number / 255; return v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); };
  for (const k of KINDS) {
    if (k.steps === 'screen') {
      k.code = Array.from({ length: k.M }, (_, i) => Math.round(255 * i / (k.M - 1)));
      k.light = k.code.map(decode);
    } else {
      k.steps = 'light';
      k.light = Array.from({ length: k.M }, (_, i) => Math.pow(i / (k.M - 1), k.curve));
      k.code = k.light.map(encode);
    }
  }

  // A fixed scramble of a cell's place into a number that looks random. Not a secret: only repeatable.
  const mix = h => { h ^= h >>> 16; h = Math.imul(h, 0x7feb352d); h ^= h >>> 15; h = Math.imul(h, 0x846ca68b); h ^= h >>> 16; return h >>> 0; };
  const pick = (x, y, c) => mix(mix(mix(x ^ SEED) + Math.imul(y, 0x9e3779b1) | 0) + c + 1 | 0);

  // ---- The four corner marks: small ordinary QR codes (version 2, level M), so any QR reader finds them. ----
  // Each says which picture this is, which corner it is, and what the screen said about itself.
  const ALNUM = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:', QN = 25;
  const EXP = new Uint8Array(512), LOG = new Uint8Array(256);
  for (let i = 0, v = 1; i < 255; i++) { EXP[i] = v; LOG[v] = i; v <<= 1; if (v & 256) v ^= 0x11d; }
  for (let i = 255; i < 512; i++) EXP[i] = EXP[i - 255];
  function qr(text) {
    if (text.length > 38 || [...text].some(ch => ALNUM.indexOf(ch) < 0)) throw new Error('Corner text must be 38 characters or fewer from: ' + ALNUM);
    const bits = [];
    const put = (value, n) => { for (let i = n - 1; i >= 0; i--) bits.push(value >>> i & 1); };
    put(2, 4); put(text.length, 9);
    for (let i = 0; i + 1 < text.length; i += 2) put(ALNUM.indexOf(text[i]) * 45 + ALNUM.indexOf(text[i + 1]), 11);
    if (text.length % 2) put(ALNUM.indexOf(text[text.length - 1]), 6);
    put(0, Math.min(4, 28 * 8 - bits.length));
    while (bits.length % 8) bits.push(0);
    const data = [];
    for (let i = 0; i < bits.length; i += 8) data.push(parseInt(bits.slice(i, i + 8).join(''), 2));
    for (let pad = 0xec; data.length < 28; pad ^= 0xec ^ 0x11) data.push(pad);
    // Sixteen Reed-Solomon check bytes.
    const times = (p, q) => p && q ? EXP[LOG[p] + LOG[q]] : 0;
    let gen = [1];
    for (let i = 0; i < 16; i++) { const next = new Array(gen.length + 1).fill(0); gen.forEach((g, j) => { next[j] ^= g; next[j + 1] ^= times(g, EXP[i]); }); gen = next; }
    const check = new Array(16).fill(0);
    for (const byte of data) {
      const lead = byte ^ check.shift(); check.push(0);
      for (let j = 0; j < 16; j++) check[j] ^= times(gen[j + 1], lead);
    }
    const words = data.concat(check), dark = new Uint8Array(QN * QN), fixed = new Uint8Array(QN * QN);
    const set = (row, col, on) => { dark[row * QN + col] = on ? 1 : 0; fixed[row * QN + col] = 1; };
    for (let i = 0; i < QN; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0); }
    for (const [cy, cx] of [[3, 3], [3, QN - 4], [QN - 4, 3]]) for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) {
      const y = cy + dy, x = cx + dx, d = Math.max(Math.abs(dx), Math.abs(dy));
      if (y >= 0 && y < QN && x >= 0 && x < QN) set(y, x, d !== 2 && d !== 4);
    }
    for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) set(18 + dy, 18 + dx, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
    // Format: level M, mask 0. Fifteen bits, written twice.
    let rem = 0; for (let i = 0; i < 10; i++) rem = rem << 1 ^ (rem >>> 9) * 0x537;
    const format = (0 << 10 | rem) ^ 0x5412, bit = i => format >>> i & 1;
    for (let i = 0; i <= 5; i++) set(i, 8, bit(i));
    set(7, 8, bit(6)); set(8, 8, bit(7)); set(8, 7, bit(8));
    for (let i = 9; i < 15; i++) set(8, 14 - i, bit(i));
    for (let i = 0; i < 8; i++) set(8, QN - 1 - i, bit(i));
    for (let i = 8; i < 15; i++) set(QN - 15 + i, 8, bit(i));
    set(QN - 8, 8, 1);
    // The data snakes up and down in pairs of columns from the bottom right.
    let at = 0;
    for (let right = QN - 1; right >= 1; right -= 2) {
      if (right === 6) right = 5;
      for (let v = 0; v < QN; v++) for (let j = 0; j < 2; j++) {
        const col = right - j, row = (right + 1 & 2) === 0 ? QN - 1 - v : v;
        if (fixed[row * QN + col]) continue;
        const on = at < words.length * 8 ? words[at >>> 3] >>> 7 - (at & 7) & 1 : 0;
        at++;
        dark[row * QN + col] = on ^ ((row + col) % 2 === 0 ? 1 : 0);
      }
    }
    return dark;
  }

  // What the page knows about the screen, said in the corner marks. All optional.
  //   ratio: screen pixels to a page pixel.  cell: screen pixels to the side of a cell.
  //   screen: [width, height] the screen reports.  flags: 1 wide colour, 2 high dynamic range, 4 the cells are exact.
  const label = (W, H, corner, { ratio = 1, cell = 1, screen = [0, 0], flags = 0 } = {}) =>
    `BZ${VERSION} ${W}X${H} ${corner} D${Math.round(ratio * 1000)} S${cell} ${screen[0]}X${screen[1]} F${flags}`;
  const read = text => {
    const m = /^BZ(\d+) (\d+)X(\d+) (TL|TR|BL|BR) D(\d+) S(\d+) (\d+)X(\d+) F(\d+)$/.exec(text);
    return m && { version: +m[1], W: +m[2], H: +m[3], corner: m[4], ratio: m[5] / 1000, cell: +m[6], screen: [+m[7], +m[8]], flags: +m[9] };
  };

  // Where everything is. u is the size the marks are built from: one cell, or more when cells are very small.
  function layout(W, H) {
    if (!(W >= SMALL && H >= W)) throw new Error('A test picture is at least 250 cells wide and at least as tall as wide.');
    const u = Math.max(1, Math.floor(W / BASE)), frame = 4 * u, mark = QN * 2 * u, quiet = 6 * u, corner = frame + mark + quiet;
    const marks = { TL: [frame, frame], TR: [W - frame - mark, frame], BL: [frame, H - frame - mark], BR: [W - frame - mark, H - frame - mark] };
    // The strip of plain patches along the bottom, between the two lower corner marks.
    const strip = { x: corner, y: H - frame - 30 * u, w: W - 2 * corner, h: 30 * u }, slot = Math.floor(strip.w / 16), third = Math.floor(strip.w / 24);
    const patches = [];
    for (let i = 0; i < 16; i++) patches.push({ name: `grey ${i}`, x: strip.x + i * slot, y: strip.y, w: slot, h: 10 * u, rgb: Array(3).fill(encode(i / 15)), light: [i / 15, i / 15, i / 15] });
    for (let c = 0; c < 3; c++) for (let i = 0; i < 8; i++) {
      const light = [0, 0, 0]; light[c] = (i + 1) / 8;
      patches.push({ name: `${'red green blue'.split(' ')[c]} ${i + 1}`, x: strip.x + (c * 8 + i) * third, y: strip.y + 10 * u, w: third, h: 10 * u, rgb: light.map(encode), light });
    }
    'black red green blue cyan magenta yellow white'.split(' ').forEach((name, i) => {
      const light = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1], [0, 1, 1], [1, 0, 1], [1, 1, 0], [1, 1, 1]][i];
      patches.push({ name, x: strip.x + i * slot, y: strip.y + 20 * u, w: slot, h: 10 * u, rgb: light.map(v => v * 255), light });
    });
    // Stripes and checks one cell wide: the finest thing the picture can show.
    'columns rows checks blocks'.split(' ').forEach((lines, i) => patches.push({ name: lines, lines, x: strip.x + (8 + 2 * i) * slot, y: strip.y + 20 * u, w: 2 * slot, h: 10 * u }));
    return { version: VERSION, W, H, u, frame, mark, module: 2 * u, quiet, tile: TILE, marks, strip, patches, kinds: KINDS.map(({ name, M, curve, steps, light, code }) => ({ name, M, curve, steps, light, code })) };
  }

  // The whole picture. rgb: what to draw. kind: which test a cell belongs to (255: none). level: which level of
  // red, green and blue it shows. scored: whether check.py counts it (every neighbour two cells away is the same test).
  function render(W, H, about) {
    const L = layout(W, H), n = W * H, rgb = new Uint8Array(n * 3).fill(255), kind = new Uint8Array(n).fill(255), level = new Uint8Array(n * 3), scored = new Uint8Array(n);
    const { frame, mark, quiet, strip } = L, corner = frame + mark + quiet;
    for (let y = frame; y < H - frame; y++) for (let x = frame; x < W - frame; x++) {
      if ((x < corner || x >= W - corner) && (y < corner || y >= H - corner)) continue;
      if (y >= strip.y && x >= strip.x && x < strip.x + strip.w) continue;
      const k = (Math.floor((x - frame) / TILE) + 3 * Math.floor((y - frame) / TILE)) % KINDS.length, i = y * W + x;
      kind[i] = k;
      for (let c = 0; c < 3; c++) { const s = pick(x, y, c) >>> 12 & KINDS[k].M - 1; level[i * 3 + c] = s; rgb[i * 3 + c] = KINDS[k].code[s]; }
    }
    for (let y = 2; y < H - 2; y++) for (let x = 2; x < W - 2; x++) {
      const k = kind[y * W + x];
      if (k === 255) continue;
      let same = 1;
      for (let dy = -2; dy <= 2 && same; dy++) for (let dx = -2; dx <= 2; dx++) if (kind[(y + dy) * W + x + dx] !== k) { same = 0; break; }
      scored[y * W + x] = same;
    }
    for (const p of L.patches) for (let y = p.y; y < p.y + p.h; y++) for (let x = p.x; x < p.x + p.w; x++) {
      const dx = x - p.x, dy = y - p.y;
      const on = p.lines === 'columns' ? dx % 2 : p.lines === 'rows' ? dy % 2 : p.lines === 'checks' ? (dx + dy) % 2 : p.lines === 'blocks' ? ((dx >> 1) + (dy >> 1)) % 2 : -1;
      for (let c = 0; c < 3; c++) rgb[(y * W + x) * 3 + c] = on < 0 ? p.rgb[c] : on * 255;
    }
    const texts = {};
    for (const [name, [mx, my]] of Object.entries(L.marks)) {
      const dark = qr(texts[name] = label(W, H, name, about));
      for (let y = 0; y < mark; y++) for (let x = 0; x < mark; x++) if (dark[Math.floor(y / L.module) * QN + Math.floor(x / L.module)]) rgb.fill(0, ((my + y) * W + mx + x) * 3, ((my + y) * W + mx + x) * 3 + 3);
    }
    return Object.assign(L, { rgb, kind, level, scored, texts });
  }

  // The size of picture a screen needs. `per` is 'page' (one cell to a page pixel, 375 across), 'screen' (one
  // cell to a real screen pixel, so more cells in the same 375 page pixels), 'page2' (375 cells, each 2 page
  // pixels wide) or 'page3' (250 cells, each 3 page pixels wide). The last two are both 750 page pixels across,
  // which a laptop's screen can still show whole.
  // Returns cells across, cells down, screen pixels to the side of a cell and page pixels to the side of a cell.
  function size(ratio, per, tall) {
    const k = per === 'screen' ? 0 : +String(per).slice(4) || 1;
    const cell = k ? Math.max(1, Math.round(k * ratio)) : 1, W = k === 3 ? SMALL : k ? BASE : Math.max(BASE, Math.round(BASE * ratio));
    return { W, H: tall ? Math.round(W * 667 / BASE) : W, cell, page: k || 1 / ratio, exact: !k || Math.abs(k * ratio - cell) < 1e-6 };
  }

  return { VERSION, BASE, SMALL, TILE, KINDS, encode, decode, pick, qr, QN, label, read, layout, render, size };
});

if (typeof module === 'object' && module.exports && require.main === module) {
  const C = module.exports, fs = require('fs'), [what, w, h, out, ...rest] = process.argv.slice(2), W = +w, H = +h;
  if (what === 'truth') {
    // The answer sheet: a line of JSON, then rgb, kind, level and scored as raw bytes, in that order.
    const about = rest.length ? JSON.parse(rest[0]) : undefined, { rgb, kind, level, scored, ...head } = C.render(W, H, about);
    fs.writeFileSync(out, Buffer.concat([Buffer.from(JSON.stringify(head) + '\n'), Buffer.from(rgb), Buffer.from(kind), Buffer.from(level), Buffer.from(scored)]));
  } else if (what === 'png') {
    const zlib = require('zlib'), { rgb } = C.render(W, H), rows = Buffer.alloc(H * (W * 3 + 1));
    for (let y = 0; y < H; y++) Buffer.from(rgb.buffer, y * W * 3, W * 3).copy(rows, y * (W * 3 + 1) + 1);
    const crcs = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ n >>> 1 : n >>> 1; return n >>> 0; });
    const chunk = (type, data) => {
      const body = Buffer.concat([Buffer.from(type), data]), piece = Buffer.alloc(body.length + 8);
      let c = 0xFFFFFFFF; for (const b of body) c = crcs[(c ^ b) & 255] ^ c >>> 8;
      piece.writeUInt32BE(data.length); body.copy(piece, 4); piece.writeUInt32BE((c ^ 0xFFFFFFFF) >>> 0, body.length + 4);
      return piece;
    };
    const head = Buffer.alloc(13); head.writeUInt32BE(W); head.writeUInt32BE(H, 4); head.set([8, 2, 0, 0, 0], 8);
    fs.writeFileSync(out, Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', head), chunk('IDAT', zlib.deflateSync(rows, { level: 9 })), chunk('IEND', Buffer.alloc(0))]));
  } else {
    console.error('node pattern.js truth W H out.bin [about]   or   node pattern.js png W H out.png');
    process.exit(1);
  }
}

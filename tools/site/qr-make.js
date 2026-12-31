// A small QR code maker for the sender page (send.html), which has to make its codes in the browser and may
// load nothing. It makes only the kind of code a moving code's packet needs: a first part in bytes (the
// "miniapp" of the address), then text in the 45 characters a QR code stores tightly, at the lowest error
// correction, with one fixed mask. A packet looks random, which is all a mask is chosen for, and not having to
// try all eight makes each code much quicker.
//
// The build's own codes come from the qrcode package. tools/send-test.js makes the same packets both ways, at
// every size that can hold one (25 squares to 177), and they must match square for square. For other text
// the package may split the two parts in a different place, and it writes a long run of digits in a tighter
// way that this maker doesn't have. Such a code still reads as the same text, but the squares differ. So use
// this for packets only.
(function (root) {
  'use strict';
  // For each version at error correction L: check bytes in each block, and how many blocks.
  const CHECKS = [7, 10, 15, 20, 26, 18, 20, 24, 30, 18, 20, 24, 26, 30, 22, 24, 28, 30, 28, 28, 28, 28, 30, 30, 26, 28, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30, 30];
  const BLOCKS = [1, 1, 1, 1, 1, 2, 2, 2, 2, 4, 4, 4, 4, 4, 6, 6, 6, 6, 7, 8, 8, 9, 9, 10, 12, 12, 12, 13, 14, 15, 16, 17, 18, 19, 19, 20, 21, 22, 24, 25];
  const TIGHT = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:';
  // Mask 0: every square where row + column is even is turned over.
  const MASK = 0;

  // The arithmetic the check bytes are worked out in.
  const EXP = new Uint8Array(510), LOG = new Uint8Array(256);
  for (let i = 0, x = 1; i < 255; i++) { EXP[i] = EXP[i + 255] = x; LOG[x] = i; x <<= 1; if (x & 256) x ^= 0x11D; }
  const times = (a, b) => a && b ? EXP[LOG[a] + LOG[b]] : 0;
  const divisor = degree => {
    const g = new Uint8Array(degree);
    g[degree - 1] = 1;
    for (let i = 0, r = 1; i < degree; i++, r = times(r, 2)) for (let j = 0; j < degree; j++) { g[j] = times(g[j], r); if (j + 1 < degree) g[j] ^= g[j + 1]; }
    return g;
  };
  const checks = (data, from, length, g) => {
    const out = new Uint8Array(g.length), last = g.length - 1;
    for (let i = 0; i < length; i++) {
      const f = data[from + i] ^ out[0];
      out.copyWithin(0, 1); out[last] = 0;
      if (f) for (let j = 0; j <= last; j++) out[j] ^= times(g[j], f);
    }
    return out;
  };

  // Everything about one version that doesn't depend on what the code says: the squares that are always
  // the same, and the order the rest are filled in.
  const plans = {};
  const plan = version => {
    if (plans[version]) return plans[version];
    if (!(version >= 1 && version <= 40)) throw new Error('No such size of QR code.');
    const n = version * 4 + 17, fixed = new Uint8Array(n * n), base = new Uint8Array(n * n);
    const set = (x, y, dark) => { base[y * n + x] = dark ? 1 : 0; fixed[y * n + x] = 1; };
    for (let i = 0; i < n; i++) { set(6, i, i % 2 === 0); set(i, 6, i % 2 === 0); }
    for (const [cx, cy] of [[3, 3], [n - 4, 3], [3, n - 4]]) for (let dy = -4; dy <= 4; dy++) for (let dx = -4; dx <= 4; dx++) {
      const x = cx + dx, y = cy + dy, d = Math.max(Math.abs(dx), Math.abs(dy));
      if (x >= 0 && x < n && y >= 0 && y < n) set(x, y, d !== 2 && d !== 4);
    }
    // The small squares that help a reader keep its place in a big code.
    const marks = [];
    if (version > 1) {
      const count = Math.floor(version / 7) + 2, step = version === 32 ? 26 : Math.ceil((version * 4 + 4) / (count * 2 - 2)) * 2;
      for (let at = n - 7; marks.length < count - 1; at -= step) marks.unshift(at);
      marks.unshift(6);
    }
    marks.forEach((cy, i) => marks.forEach((cx, j) => {
      const last = marks.length - 1;
      if (i === 0 && j === 0 || i === 0 && j === last || i === last && j === 0) return;
      for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) set(cx + dx, cy + dy, Math.max(Math.abs(dx), Math.abs(dy)) !== 1);
    }));
    // Which error correction and which mask, written twice.
    let rem = 1 << 3 | MASK;
    for (let i = 0; i < 10; i++) rem = rem << 1 ^ (rem >>> 9) * 0x537;
    const format = ((1 << 3 | MASK) << 10 | rem) ^ 0x5412, bit = i => format >>> i & 1;
    for (let i = 0; i <= 5; i++) set(8, i, bit(i));
    set(8, 7, bit(6)); set(8, 8, bit(7)); set(7, 8, bit(8));
    for (let i = 9; i < 15; i++) set(14 - i, 8, bit(i));
    for (let i = 0; i < 8; i++) set(n - 1 - i, 8, bit(i));
    for (let i = 8; i < 15; i++) set(8, n - 15 + i, bit(i));
    set(8, n - 8, 1);
    // The version, written twice, in the bigger codes.
    if (version >= 7) {
      let r = version;
      for (let i = 0; i < 12; i++) r = r << 1 ^ (r >>> 11) * 0x1F25;
      const bits = version << 12 | r;
      for (let i = 0; i < 18; i++) { const a = n - 11 + i % 3, b = Math.floor(i / 3); set(a, b, bits >>> i & 1); set(b, a, bits >>> i & 1); }
    }
    // The rest are filled two columns at a time from the right, going up, then down, then up.
    const order = [];
    for (let right = n - 1; right >= 1; right -= 2) {
      if (right === 6) right = 5;
      for (let v = 0; v < n; v++) for (let j = 0; j < 2; j++) {
        const x = right - j, y = (right + 1 & 2) === 0 ? n - 1 - v : v;
        if (!fixed[y * n + x]) order.push(y * n + x);
      }
    }
    const flip = Uint8Array.from(order, at => ((at % n) + Math.floor(at / n)) % 2 === 0 ? 1 : 0);
    const total = order.length >> 3, blocks = BLOCKS[version - 1], each = CHECKS[version - 1];
    return plans[version] = { n, base, order: Int32Array.from(order), flip, total, blocks, each, room: total - blocks * each, g: divisor(each) };
  };

  // Where the tight part starts: the first place from which every character is one of the 45.
  const split = text => { let at = text.length; while (at > 0 && TIGHT.indexOf(text[at - 1]) >= 0) at--; return at; };
  // How many bits the text takes in a code of this version.
  const bitsFor = (text, version) => {
    const at = split(text), tight = text.length - at;
    return (at ? 4 + (version < 10 ? 8 : 16) + at * 8 : 0) + (tight ? 4 + (version < 10 ? 9 : version < 27 ? 11 : 13) + (tight >> 1) * 11 + (tight & 1) * 6 : 0);
  };
  const fits = (text, version) => bitsFor(text, version) <= plan(version).room * 8;

  // The code for this text: how many squares across, and one byte for each square, 1 for dark, row by row.
  const make = (text, version) => {
    const p = plan(version), at = split(text);
    if (!fits(text, version)) throw new Error('Too much for this size of code.');
    const data = new Uint8Array(p.room);
    let used = 0;
    const put = (value, bits) => { for (let i = bits - 1; i >= 0; i--, used++) if (value >>> i & 1) data[used >> 3] |= 128 >> (used & 7); };
    if (at) {
      put(4, 4); put(at, version < 10 ? 8 : 16);
      for (let i = 0; i < at; i++) { const c = text.charCodeAt(i); if (c > 127) throw new Error('Plain letters only.'); put(c, 8); }
    }
    if (at < text.length) {
      put(2, 4); put(text.length - at, version < 10 ? 9 : version < 27 ? 11 : 13);
      for (let i = at; i + 1 < text.length; i += 2) put(TIGHT.indexOf(text[i]) * 45 + TIGHT.indexOf(text[i + 1]), 11);
      if (text.length - at & 1) put(TIGHT.indexOf(text[text.length - 1]), 6);
    }
    // An end mark, then filler up to the code's size.
    used = Math.min(p.room * 8, used + 4) + 7 & ~7;
    for (let i = used >> 3, pad = 0xEC; i < p.room; i++, pad ^= 0xFD) data[i] = pad;
    // Cut into blocks, each with its check bytes, and dealt out a byte from each block in turn.
    const short = p.blocks - p.total % p.blocks, size = Math.floor(p.total / p.blocks) - p.each, words = new Uint8Array(p.total), ends = [];
    for (let b = 0, from = 0; b < p.blocks; b++) { const length = size + (b < short ? 0 : 1); ends.push({ from, length, checks: checks(data, from, length, p.g) }); from += length; }
    let w = 0;
    for (let i = 0; i <= size; i++) for (const b of ends) if (i < b.length) words[w++] = data[b.from + i];
    for (let i = 0; i < p.each; i++) for (const b of ends) words[w++] = b.checks[i];
    const out = p.base.slice(), { order, flip } = p;
    for (let k = 0; k < order.length; k++) out[order[k]] = (k >> 3 < w ? words[k >> 3] >> (7 - (k & 7)) & 1 : 0) ^ flip[k];
    return { n: p.n, data: out };
  };

  const api = { make, fits, MASK };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.QRMake = api;
})(this);

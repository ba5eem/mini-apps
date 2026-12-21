// A nested code is one black-and-white picture holding two things. An experiment, simulated only.
//
// From far away, or to any ordinary QR reader, it is a normal QR code: the small app's `miniapp:` text from
// tools/pack.js. Nothing about that outer code is changed except how its squares are filled in.
//
// From close up, each square of the outer code (outside the finder, alignment, timing, format and version
// patterns) is cut into k x k cells. The middle of the square stays its own colour, because that is where a QR
// reader looks. Of the other cells, exactly `w` are flipped to the opposite colour, and WHICH ones are flipped
// is the data. Every square flips the same number, so every dark square is equally dark and every light one
// equally light: the outer code keeps a steady contrast of 1 - 2w/k^2, and the inner reader needs no brightness
// threshold, it only asks "which w cells of this square stand out most".
//
// The inner bytes have their own Reed-Solomon correction and a CRC-32, so a bad read is refused, not returned.
//
//   node tools/nest.js make <outer.html> <inner file> <out.png> [k keep w parity]
//   node tools/nest.js read <code.png>
//   node tools/nest.js serve        (used by tools/nest-sim.py: one JSON request per line on stdin)
//
// The format is written out in full at the bottom of this file, for porting the reader to Swift.
const QR = require('qrcode');

// ---------------------------------------------------------------------------------------------------------
// Reed-Solomon over GF(256), the same field a QR code uses (x^8+x^4+x^3+x^2+1, roots a^0 .. a^(P-1)).
const EXP = new Uint8Array(512), LOG = new Uint8Array(256);
{ let x = 1; for (let i = 0; i < 255; i++) { EXP[i] = x; LOG[x] = i; x <<= 1; if (x & 256) x ^= 0x11d; } for (let i = 255; i < 512; i++) EXP[i] = EXP[i - 255]; }
const mul = (a, b) => a && b ? EXP[LOG[a] + LOG[b]] : 0;
const inv = a => EXP[255 - LOG[a]];
const gens = {};
const rsParity = (data, P) => {
  let g = gens[P];
  if (!g) { g = [1]; for (let i = 0; i < P; i++) { const ng = new Array(g.length + 1).fill(0); for (let j = 0; j < g.length; j++) { ng[j] ^= g[j]; ng[j + 1] ^= mul(g[j], EXP[i]); } g = ng; } gens[P] = g; }
  const rem = new Uint8Array(P);
  for (const d of data) { const f = d ^ rem[0]; rem.copyWithin(0, 1); rem[P - 1] = 0; if (f) for (let j = 0; j < P; j++) rem[j] ^= mul(g[j + 1], f); }
  return rem;
};
// Corrects a block (data then P parity bytes) in place. `erased` lists positions known to be doubtful.
// Returns how many bytes it changed, or -1 if the block cannot be mended.
const rsFix = (c, P, erased = []) => {
  const n = c.length, S = new Uint8Array(P);
  let clean = true;
  for (let j = 0; j < P; j++) { let s = 0; for (let i = 0; i < n; i++) s = mul(s, EXP[j]) ^ c[i]; S[j] = s; if (s) clean = false; }
  if (clean) return 0;
  if (erased.length > P) return -1;
  // The erasure locator, then Berlekamp-Massey started from it finds the rest.
  let sigma = [1];
  for (const pos of erased) { const X = EXP[n - 1 - pos], next = new Array(sigma.length + 1).fill(0); for (let i = 0; i < sigma.length; i++) { next[i] ^= sigma[i]; next[i + 1] ^= mul(sigma[i], X); } sigma = next; }
  const E = erased.length;
  let B = sigma.slice(), L = E, m = 1, b = 1;
  for (let r = E; r < P; r++) {
    let d = 0; for (let i = 0; i < sigma.length && i <= r; i++) d ^= mul(sigma[i], S[r - i]);
    if (!d) { m++; continue; }
    const T = sigma.slice(), coef = mul(d, inv(b));
    while (sigma.length < B.length + m) sigma.push(0);
    for (let i = 0; i < B.length; i++) sigma[i + m] ^= mul(coef, B[i]);
    if (2 * L <= r + E) { L = r + 1 - L + E; B = T; b = d; m = 1; } else m++;
  }
  while (sigma.length && !sigma[sigma.length - 1]) sigma.pop();
  const deg = sigma.length - 1;
  if (deg < 1 || 2 * (deg - E) + E > P) return -1;
  const omega = new Uint8Array(P);
  for (let i = 0; i < P; i++) { let v = 0; for (let j = 0; j <= i && j < sigma.length; j++) v ^= mul(sigma[j], S[i - j]); omega[i] = v; }
  const fixes = [];
  for (let p = 0; p < n; p++) {
    const Xi = EXP[(255 - p) % 255];
    let s = 0; for (let i = deg; i >= 0; i--) s = mul(s, Xi) ^ sigma[i];
    if (s) continue;
    let o = 0; for (let i = P - 1; i >= 0; i--) o = mul(o, Xi) ^ omega[i];
    let dv = 0; for (let i = (deg - 1) | 1; i >= 1; i -= 2) dv = mul(dv, mul(Xi, Xi)) ^ (sigma[i] || 0);
    if (!dv) return -1;
    fixes.push([n - 1 - p, mul(EXP[p], mul(o, inv(dv)))]);
  }
  if (fixes.length !== deg) return -1;
  let changed = 0;
  for (const [i, e] of fixes) { if (e) changed++; c[i] ^= e; }
  for (let j = 0; j < P; j++) { let s = 0; for (let i = 0; i < n; i++) s = mul(s, EXP[j]) ^ c[i]; if (s) return -1; }
  return changed;
};

const crcTable = Array.from({ length: 256 }, (_, n) => { for (let k = 0; k < 8; k++) n = n & 1 ? 0xEDB88320 ^ n >>> 1 : n >>> 1; return n >>> 0; });
const crc32 = bytes => { let c = 0xFFFFFFFF; for (const b of bytes) c = crcTable[(c ^ b) & 255] ^ c >>> 8; return (c ^ 0xFFFFFFFF) >>> 0; };

// ---------------------------------------------------------------------------------------------------------
// Which squares of a QR code belong to its fixed patterns. Those are left alone. 1 = fixed, 0 = carries data.
const alignmentCoords = version => {
  if (version === 1) return [];
  const n = 17 + 4 * version, count = (version / 7 | 0) + 2, step = Math.floor((version * 8 + count * 3 + 5) / (count * 4 - 4)) * 2, out = [6];
  for (let p = n - 7; out.length < count; p -= step) out.splice(1, 0, p);
  return out;
};
// The centres of the alignment patterns, as [column, row].
const alignmentCentres = version => {
  const c = alignmentCoords(version), last = c.length - 1, out = [];
  c.forEach((y, j) => c.forEach((x, i) => { if (!((i === 0 && j === 0) || (i === last && j === 0) || (i === 0 && j === last))) out.push([x, y]); }));
  return out;
};
const functionMap = version => {
  const n = 17 + 4 * version, f = new Uint8Array(n * n);
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    if ((x < 9 && y < 9) || (x >= n - 8 && y < 9) || (x < 9 && y >= n - 8) || x === 6 || y === 6) f[y * n + x] = 1;
    if (version >= 7 && ((x < 6 && y >= n - 11 && y < n - 8) || (y < 6 && x >= n - 11 && x < n - 8))) f[y * n + x] = 1;
  }
  for (const [ax, ay] of alignmentCentres(version)) for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) f[(ay + dy) * n + ax + dx] = 1;
  return f;
};

// ---------------------------------------------------------------------------------------------------------
// A way of filling squares: k cells across, a fixed middle of keep x keep cells, w cells flipped.
const modes = {};
const modeOf = (k, keep, w) => {
  const key = k + '/' + keep + '/' + w;
  if (modes[key]) return modes[key];
  if ((k - keep) % 2 || keep < 0 || keep >= k) throw new Error('The fixed middle must be centred: k and keep both odd or both even.');
  const lo = (k - keep) / 2, hi = lo + keep, cells = [];
  for (let j = 0; j < k; j++) for (let i = 0; i < k; i++) if (!(i >= lo && i < hi && j >= lo && j < hi)) cells.push([i, j]);
  const m = cells.length;
  if (w < 1 || w * 2 >= m) throw new Error('Too many cells flipped.');
  // Every way of choosing w of the m cells, as sorted lists of cell numbers in dictionary order.
  const sets = [], go = (from, chosen) => { if (chosen.length === w) { sets.push(chosen.slice()); return; } for (let i = from; i <= m - (w - chosen.length); i++) { chosen.push(i); go(i + 1, chosen); chosen.pop(); } };
  go(0, []);
  const bits = Math.floor(Math.log2(sets.length));
  const rank = new Map(sets.map((s, i) => [s.join(','), i]));
  return modes[key] = { k, keep, w, cells, m, sets, bits, rank, contrast: 1 - 2 * w / (k * k) };
};

// How the inner bytes are laid out: T bytes of stream in B Reed-Solomon blocks, each with P parity bytes.
const layout = (T, P) => {
  const B = Math.ceil(T / 255), base = Math.floor(T / B), extra = T % B;
  const lens = Array.from({ length: B }, (_, i) => base + (i < extra ? 1 : 0));
  return { B, lens, room: T - B * P - 8 };
};
// The same scramble every time, so that padding does not print as a visible pattern.
const scramble = bytes => { let x = 0x4E455354; for (let i = 0; i < bytes.length; i++) { x ^= x << 13; x >>>= 0; x ^= x >>> 17; x ^= x << 5; x >>>= 0; bytes[i] ^= x & 255; } return bytes; };
const MAGIC = 0x4E;
const toStream = (inner, T, P) => {
  const { B, lens, room } = layout(T, P);
  if (lens[lens.length - 1] <= P + 8 || room < 0) throw new Error('This code has no room for an inner payload at this setting.');
  if (inner.length > room) throw new Error(`Inner payload too big: ${inner.length} bytes, the room is ${room}.`);
  const frame = new Uint8Array(T - B * P);
  frame[0] = MAGIC; frame[1] = inner.length >> 16; frame[2] = inner.length >> 8 & 255; frame[3] = inner.length & 255;
  frame.set(inner, 4);
  const c = crc32(frame.subarray(0, 4 + inner.length));
  frame.set([c >>> 24, c >>> 16 & 255, c >>> 8 & 255, c & 255], 4 + inner.length);
  const blocks = []; let at = 0;
  for (const len of lens) { const data = frame.subarray(at, at + len - P); at += len - P; const block = new Uint8Array(len); block.set(data); block.set(rsParity(data, P), len - P); blocks.push(block); }
  const out = new Uint8Array(T); let o = 0;
  for (let c2 = 0; c2 < lens[0]; c2++) for (let i = 0; i < B; i++) if (c2 < lens[i]) out[o++] = blocks[i][c2];
  return scramble(out);
};
// The reverse. `doubt`, if given, is a number per stream byte: higher is less sure.
const fromStream = (stream, T, P, doubt) => {
  const { B, lens, room } = layout(T, P);
  if (lens[lens.length - 1] <= P + 8 || room < 0) return { bytes: null, why: 'no room at this setting' };
  const s = scramble(Uint8Array.from(stream)), blocks = lens.map(len => new Uint8Array(len)), doubts = lens.map(len => new Float32Array(len));
  let o = 0;
  for (let c = 0; c < lens[0]; c++) for (let i = 0; i < B; i++) if (c < lens[i]) { if (doubt) doubts[i][c] = doubt[o]; blocks[i][c] = s[o++]; }
  let fixed = 0, worst = 0;
  for (let i = 0; i < B; i++) {
    let r = rsFix(blocks[i], P);
    if (r < 0 && doubt) {
      // Second try: call the P/2 least sure bytes erasures, which lets the block survive more damage.
      const order = Array.from(doubts[i].keys()).sort((a, b) => doubts[i][b] - doubts[i][a]);
      for (const share of [P >> 1, (P * 3) >> 2]) { const copy = blocks[i].slice(); r = rsFix(copy, P, order.slice(0, share)); if (r >= 0) { blocks[i].set(copy); break; } }
    }
    if (r < 0) return { bytes: null, why: `block ${i + 1} of ${B} is beyond repair` };
    fixed += r; worst = Math.max(worst, r);
  }
  const frame = new Uint8Array(T - B * P); let at = 0;
  blocks.forEach((b, i) => { frame.set(b.subarray(0, lens[i] - P), at); at += lens[i] - P; });
  const len = frame[1] << 16 | frame[2] << 8 | frame[3];
  if (frame[0] !== MAGIC || len > room) return { bytes: null, why: 'not an inner payload' };
  const c = crc32(frame.subarray(0, 4 + len)), got = (frame[4 + len] << 24 | frame[5 + len] << 16 | frame[6 + len] << 8 | frame[7 + len]) >>> 0;
  if (c !== got) return { bytes: null, why: 'check failed' };
  return { bytes: Buffer.from(frame.subarray(4, 4 + len)), fixed, worst, blocks: B };
};

// How many inner bytes fit in an outer code of this version.
const dataSquares = version => { const f = functionMap(version); let c = 0; for (const v of f) if (!v) c++; return c; };
const capacity = (version, { k = 3, keep = k % 2 ? 1 : 2, w = 1, parity = 32 } = {}) => {
  const mode = modeOf(k, keep, w), N = dataSquares(version), T = Math.floor(N * mode.bits / 8);
  return { squares: N, bitsPerSquare: mode.bits, stream: T, room: Math.max(0, layout(T, parity).room), contrast: mode.contrast };
};

// ---------------------------------------------------------------------------------------------------------
// Makes a nested code. Returns the cells (1 = dark), n*k across.
const encode = (outerText, inner, { k = 3, keep = k % 2 ? 1 : 2, w = 1, parity = 32, level = 'L' } = {}) => {
  const qr = QR.create(outerText, { errorCorrectionLevel: level }), n = qr.modules.size, version = qr.version, dark = qr.modules.data;
  const mode = modeOf(k, keep, w), fixed = functionMap(version), N = dataSquares(version), T = Math.floor(N * mode.bits / 8);
  const stream = toStream(inner || new Uint8Array(0), T, parity), side = n * k, cells = new Uint8Array(side * side);
  for (let y = 0; y < side; y++) for (let x = 0; x < side; x++) cells[y * side + x] = dark[(y / k | 0) * n + (x / k | 0)];
  let t = 0;
  for (let my = 0; my < n; my++) for (let mx = 0; mx < n; mx++) {
    if (fixed[my * n + mx]) continue;
    let v = 0;
    for (let i = 0; i < mode.bits; i++) { const bit = t * mode.bits + i, byte = bit >> 3; v = v << 1 | (byte < T ? stream[byte] >> (7 - (bit & 7)) & 1 : 0); }
    for (const c of mode.sets[v]) { const [i, j] = mode.cells[c]; cells[(my * k + j) * side + mx * k + i] ^= 1; }
    t++;
  }
  return { n, k, keep, w, parity, version, side, cells, outer: Uint8Array.from(dark), room: layout(T, parity).room, stream: T, bitsPerSquare: mode.bits, squares: N };
};
// A PNG of it: `scale` pixels to a cell, `margin` white outer squares around it.
const png = ({ side, k, cells }, { scale = 2, margin = 4 } = {}) => {
  const pad = margin * k * scale, size = side * scale + pad * 2, rows = Buffer.alloc(size * (size * 3 + 1), 255);
  for (let y = 0; y < size; y++) {
    rows[y * (size * 3 + 1)] = 0;
    const cy = Math.floor((y - pad) / scale);
    if (cy < 0 || cy >= side) continue;
    for (let x = pad; x < size - pad; x++) if (cells[cy * side + ((x - pad) / scale | 0)]) rows.fill(0, y * (size * 3 + 1) + 1 + x * 3, y * (size * 3 + 1) + 4 + x * 3);
  }
  return require('./color.js').pngOf(size, size, rows);
};

// ---------------------------------------------------------------------------------------------------------
// Reading a photo. A picture here is { data, width, height } with one grey number per pixel, 0 black to 255 white.
const at = (img, x, y) => {
  const w = img.width, h = img.height;
  x = x < 0 ? 0 : x > w - 1.001 ? w - 1.001 : x; y = y < 0 ? 0 : y > h - 1.001 ? h - 1.001 : y;
  const x0 = x | 0, y0 = y | 0, fx = x - x0, fy = y - y0, d = img.data, i = y0 * w + x0;
  return (d[i] * (1 - fx) + d[i + 1] * fx) * (1 - fy) + (d[i + w] * (1 - fx) + d[i + w + 1] * fx) * fy;
};
const shrink = (img, f) => {
  if (f === 1) return img;
  const w = img.width / f | 0, h = img.height / f | 0, out = new Float32Array(w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let s = 0; for (let j = 0; j < f; j++) for (let i = 0; i < f; i++) s += img.data[(y * f + j) * img.width + x * f + i]; out[y * w + x] = s / (f * f); }
  return { data: out, width: w, height: h };
};
// Dark where a pixel is darker than its surroundings.
const binarize = img => {
  const { width: w, height: h, data } = img, I = new Float64Array((w + 1) * (h + 1)), out = new Uint8Array(w * h), r = Math.max(12, Math.round(Math.max(w, h) / 16));
  for (let y = 0; y < h; y++) { let row = 0; for (let x = 0; x < w; x++) { row += data[y * w + x]; I[(y + 1) * (w + 1) + x + 1] = I[y * (w + 1) + x + 1] + row; } }
  for (let y = 0; y < h; y++) {
    const y0 = Math.max(0, y - r), y1 = Math.min(h, y + r + 1);
    for (let x = 0; x < w; x++) {
      const x0 = Math.max(0, x - r), x1 = Math.min(w, x + r + 1);
      const mean = (I[y1 * (w + 1) + x1] - I[y0 * (w + 1) + x1] - I[y1 * (w + 1) + x0] + I[y0 * (w + 1) + x0]) / ((y1 - y0) * (x1 - x0));
      out[y * w + x] = data[y * w + x] < mean * 0.88 ? 1 : 0;
    }
  }
  return out;
};

// The three corner squares of a QR code: runs of dark, light, dark, light, dark in the proportion 1:1:3:1:1.
const ratio = (c, slack = 0.55) => {
  const total = c[0] + c[1] + c[2] + c[3] + c[4];
  if (total < 7) return 0;
  const ms = total / 7, v = ms * slack;
  return Math.abs(c[0] - ms) < v && Math.abs(c[1] - ms) < v && Math.abs(c[2] - 3 * ms) < 3 * v && Math.abs(c[3] - ms) < v && Math.abs(c[4] - ms) < v ? total : 0;
};
const cross = (bin, w, h, cx, cy, dx, dy, expect) => {
  const c = [0, 0, 0, 0, 0], get = (x, y) => x >= 0 && y >= 0 && x < w && y < h ? bin[y * w + x] : -1;
  let x = cx, y = cy;
  if (get(x, y) !== 1) return null;
  while (get(x, y) === 1) { c[2]++; x -= dx; y -= dy; }
  while (get(x, y) === 0 && c[1] <= expect) { c[1]++; x -= dx; y -= dy; }
  while (get(x, y) === 1 && c[0] <= expect) { c[0]++; x -= dx; y -= dy; }
  x = cx + dx; y = cy + dy;
  while (get(x, y) === 1) { c[2]++; x += dx; y += dy; }
  while (get(x, y) === 0 && c[3] <= expect) { c[3]++; x += dx; y += dy; }
  while (get(x, y) === 1 && c[4] <= expect) { c[4]++; x += dx; y += dy; }
  const total = ratio(c);
  if (!total || Math.abs(total - expect) * 5 > expect * 3) return null;
  const end = (dx ? x : y);
  return { centre: end - c[4] - c[3] - c[2] / 2 - 0.5, total };
};
const finders = (bin, w, h) => {
  const found = [];
  for (let y = 0; y < h; y++) {
    const starts = [], lens = []; let x = 0;
    while (x < w) { const v = bin[y * w + x], s = x; while (x < w && bin[y * w + x] === v) x++; if (v || starts.length) { starts.push(s); lens.push(x - s); } }
    // Runs alternate dark, light, dark ... starting with a dark one.
    for (let i = 0; i + 4 < starts.length; i += 2) {
      const total = ratio([lens[i], lens[i + 1], lens[i + 2], lens[i + 3], lens[i + 4]]);
      if (!total) continue;
      const cx = Math.round(starts[i + 2] + lens[i + 2] / 2 - 0.5);
      const v = cross(bin, w, h, cx, y, 0, 1, total); if (!v) continue;
      const hh = cross(bin, w, h, cx, Math.round(v.centre), 1, 0, total); if (!hh) continue;
      const ms = (hh.total + v.total) / 14, px = hh.centre, py = v.centre;
      const same = found.find(f => Math.abs(f.x - px) < f.ms * 1.5 && Math.abs(f.y - py) < f.ms * 1.5);
      if (same) { same.x = (same.x * same.count + px) / (same.count + 1); same.y = (same.y * same.count + py) / (same.count + 1); same.ms = (same.ms * same.count + ms) / (same.count + 1); same.count++; }
      else found.push({ x: px, y: py, ms, count: 1 });
    }
  }
  // A real corner square is crossed by many rows (about three squares' worth); a chance look-alike by one or two.
  found.sort((a, b) => b.count - a.count);
  const good = found.filter(f => f.count >= 2 && f.count >= found[Math.min(2, found.length - 1)].count * 0.4).slice(0, 10);
  let best = null;
  for (let a = 0; a < good.length; a++) for (let b = a + 1; b < good.length; b++) for (let c = b + 1; c < good.length; c++) {
    const p = [good[a], good[b], good[c]], d = (i, j) => Math.hypot(p[i].x - p[j].x, p[i].y - p[j].y);
    const sides = [[d(1, 2), 0], [d(0, 2), 1], [d(0, 1), 2]].sort((s, t) => s[0] - t[0]);
    const ms = p.map(q => q.ms), mean = (ms[0] + ms[1] + ms[2]) / 3;
    const cost = (sides[1][0] - sides[0][0]) / sides[0][0] + Math.abs(sides[2][0] - Math.hypot(sides[0][0], sides[1][0])) / sides[2][0] + (Math.max(...ms) - Math.min(...ms)) / mean;
    if (sides[0][0] < mean * 10) continue;
    if (!best || cost < best.cost) {
      const tl = p[sides[2][1]], others = p.filter(q => q !== tl);
      const z = (others[0].x - tl.x) * (others[1].y - tl.y) - (others[0].y - tl.y) * (others[1].x - tl.x);
      best = { cost, tl, tr: z > 0 ? others[0] : others[1], bl: z > 0 ? others[1] : others[0], ms: mean };
    }
  }
  return best && best.cost < 0.6 ? best : null;
};

// A map from square coordinates (0..n across, 0..n down, corners of squares on whole numbers) to pixels.
// Fitted to pairs [u, v, x, y] by least squares; a straight-edged (affine) map when `flat`, else a perspective one.
const solve = (A, b) => {
  const n = b.length;
  for (let i = 0; i < n; i++) {
    let p = i; for (let r = i + 1; r < n; r++) if (Math.abs(A[r][i]) > Math.abs(A[p][i])) p = r;
    if (Math.abs(A[p][i]) < 1e-12) return null;
    [A[i], A[p]] = [A[p], A[i]]; [b[i], b[p]] = [b[p], b[i]];
    for (let r = i + 1; r < n; r++) { const f = A[r][i] / A[i][i]; if (!f) continue; for (let c = i; c < n; c++) A[r][c] -= f * A[i][c]; b[r] -= f * b[i]; }
  }
  const x = new Array(n);
  for (let i = n - 1; i >= 0; i--) { let s = b[i]; for (let c = i + 1; c < n; c++) s -= A[i][c] * x[c]; x[i] = s / A[i][i]; }
  return x;
};
const fit = (pairs, n, flat) => {
  let mx = 0, my = 0; for (const p of pairs) { mx += p[2]; my += p[3]; } mx /= pairs.length; my /= pairs.length;
  let s = 0; for (const p of pairs) s += Math.hypot(p[2] - mx, p[3] - my); s = s / pairs.length || 1;
  const size = flat ? 6 : 8, A = Array.from({ length: size }, () => new Array(size).fill(0)), b = new Array(size).fill(0);
  const add = (row, value) => { for (let i = 0; i < size; i++) { if (!row[i]) continue; for (let j = 0; j < size; j++) A[i][j] += row[i] * row[j]; b[i] += row[i] * value; } };
  for (const [U, V, X, Y] of pairs) {
    const u = U / n, v = V / n, x = (X - mx) / s, y = (Y - my) / s;
    if (flat) { add([u, v, 1, 0, 0, 0], x); add([0, 0, 0, u, v, 1], y); }
    else { add([u, v, 1, 0, 0, 0, -u * x, -v * x], x); add([0, 0, 0, u, v, 1, -u * y, -v * y], y); }
  }
  const h = solve(A, b); if (!h) return null;
  const g = flat ? 0 : h[6], k = flat ? 0 : h[7];
  // Returned as nine numbers: x = (a u + b v + c) / (g u + h v + 1), y likewise, with u and v in squares.
  return [h[0] * s / n + mx * g / n, h[1] * s / n + mx * k / n, h[2] * s + mx, h[3] * s / n + my * g / n, h[4] * s / n + my * k / n, h[5] * s + my, g / n, k / n, 1];
};
const project = (H, u, v) => { const d = H[6] * u + H[7] * v + 1; return [(H[0] * u + H[1] * v + H[2]) / d, (H[3] * u + H[4] * v + H[5]) / d]; };

// Finds the centre of a dark blob with a light ring round it (the middle of a finder or alignment pattern) to a
// fraction of a pixel: the centre of mass of its darkness, inside a window `half` squares either way.
const centroid = (img, H, u, v, half) => {
  for (let round = 0; round < 4; round++) {
    let hi = -1e9, lo = 1e9; const vals = [], steps = 12;
    for (let j = -steps; j <= steps; j++) for (let i = -steps; i <= steps; i++) { const [x, y] = project(H, u + i * half / steps, v + j * half / steps), g = at(img, x, y); vals.push(g); if (g > hi) hi = g; if (g < lo) lo = g; }
    if (hi - lo < 8) return null;
    const cut = hi - (hi - lo) * 0.15; let sw = 0, su = 0, sv = 0, q = 0;
    for (let j = -steps; j <= steps; j++) for (let i = -steps; i <= steps; i++) { const wgt = Math.max(0, cut - vals[q++]); sw += wgt; su += wgt * i; sv += wgt * j; }
    if (!sw) return null;
    u += su / sw * half / steps; v += sv / sw * half / steps;
  }
  return [u, v];
};
// Looks for an alignment pattern near where the map says it should be. Returns its centre in square coordinates
// of the CURRENT map (which is then corrected), or null.
const alignmentTemplate = []; for (let j = -2; j <= 2; j++) for (let i = -2; i <= 2; i++) for (const dj of [-0.25, 0.25]) for (const di of [-0.25, 0.25]) alignmentTemplate.push([i + di, j + dj, Math.max(Math.abs(i), Math.abs(j)) === 1 ? 1 : 0]);
const findAlignment = (img, H, u, v, ru, rv, contrast) => {
  let best = -1e9, bu = 0, bv = 0;
  for (let b = -rv; b <= rv; b += 0.25) for (let a = -ru; a <= ru; a += 0.25) {
    let light = 0, dark = 0;
    for (const [i, j, isLight] of alignmentTemplate) { const [x, y] = project(H, u + a + i, v + b + j), g = at(img, x, y); if (isLight) light += g; else dark += g; }
    const score = (light / 32 - dark / 68) / (light / 32 + 1);
    if (score > best) { best = score; bu = u + a; bv = v + b; }
  }
  if (best < 0.4) return null;
  const c = centroid(img, H, bu, bv, 0.9);
  return c && centroid(img, H, c[0], c[1], 1.25);
};

// Finds the outer code in a photo: its version and the map from squares to pixels.
const locate = (img, shrinkBy) => {
  const small = shrink(img, shrinkBy), f = finders(binarize(small), small.width, small.height);
  if (!f) return null;
  const up = p => [(p.x + 0.5) * shrinkBy - 0.5, (p.y + 0.5) * shrinkBy - 0.5], tl = up(f.tl), tr = up(f.tr), bl = up(f.bl), ms = f.ms * shrinkBy;
  const guess = ((Math.hypot(tr[0] - tl[0], tr[1] - tl[1]) + Math.hypot(bl[0] - tl[0], bl[1] - tl[1])) / 2 / ms + 7 - 17) / 4;
  const tries = []; for (let v = Math.max(1, Math.round(guess) - 2); v <= Math.min(40, Math.round(guess) + 2); v++) tries.push(v);
  tries.sort((a, b) => Math.abs(a - guess) - Math.abs(b - guess));
  let best = null;
  for (const version of tries) {
    const n = 17 + 4 * version;
    let pairs = [[3.5, 3.5, ...tl], [n - 3.5, 3.5, ...tr], [3.5, n - 3.5, ...bl]], H = fit(pairs, n, true);
    if (!H) continue;
    // Sharpen the three corner centres.
    pairs = pairs.map(p => { const c = centroid(img, H, p[0], p[1], 2); return c ? [p[0], p[1], ...project(H, c[0], c[1])] : p; });
    H = fit(pairs, n, true);
    const [bx, by] = project(H, 3.5, 3.5), [wx, wy] = project(H, 5.5, 3.5), contrast = at(img, wx, wy) - at(img, bx, by);
    if (contrast < 10) continue;
    // The alignment patterns on the timing lines come first. The straight-edged map knows which line they are on
    // but not how far along, because a tilted code is squeezed towards its far side, so the search is long and thin.
    // With them the map can become a perspective one. Then the rest, nearest the top-left first, correcting as we go.
    const marks = alignmentCentres(version).map(([x, y]) => [x + 0.5, y + 0.5]).sort((a, b) => a[0] * a[1] - b[0] * b[1]);
    const flatH = H, edge = [];
    for (const [u, v] of marks) {
      if (u > 7 && v > 7) continue;
      const c = v < 7 ? findAlignment(img, flatH, u, v, 7, 2, contrast) : findAlignment(img, flatH, u, v, 2, 7, contrast);
      if (c) edge.push([u, v, ...project(flatH, c[0], c[1])]);
    }
    const tilted = edge.some(p => p[1] < 7) && edge.some(p => p[0] < 7);
    if (tilted) { pairs.push(...edge); H = fit(pairs, n, false) || H; }
    for (const [u, v] of marks) {
      if (!(u > 7 && v > 7)) continue;
      const r = pairs.length > 3 ? 2 : 4, c = findAlignment(img, H, u, v, r, r, contrast); if (!c) continue;
      pairs.push([u, v, ...project(H, c[0], c[1])]);
      if (pairs.length >= 5) H = fit(pairs, n, false) || H;
    }
    // Drop, one at a time, any mark that sits far from where the finished map puts it.
    while (pairs.length > 6) {
      let worst = 0, which = -1;
      pairs.forEach((p, i) => { const [x, y] = project(H, p[0], p[1]), e = Math.hypot(x - p[2], y - p[3]); if (e > worst) { worst = e; which = i; } });
      if (worst < ms * 0.2) break;
      pairs.splice(which, 1); H = fit(pairs, n, false) || H;
    }
    // The timing lines (alternating squares along row 6 and column 6) say whether this version is right.
    let agree = 0, count = 0;
    for (const line of [0, 1]) {
      const g = []; for (let i = 7; i <= n - 8; i++) { const [x, y] = line ? project(H, 6.5, i + 0.5) : project(H, i + 0.5, 6.5); g.push(at(img, x, y)); }
      for (let i = 1; i + 1 < g.length; i++) { count++; if ((g[i] < (g[i - 1] + g[i + 1]) / 2) === ((i + 7) % 2 === 0)) agree++; }
    }
    const score = count ? agree / count : 0;
    if (!best || score > best.score) best = { version, n, H, score, marks: pairs.length, pixelsPerSquare: ms };
    if (score > 0.97) break;
  }
  return best && best.score > 0.8 ? best : null;
};

// ---------------------------------------------------------------------------------------------------------
// The outer code, read the ordinary way: one sample at the middle of each square.
const sampleOuter = (img, { n, H }) => {
  const g = new Float32Array(n * n), d = 0.14;
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    let s = 0; for (let j = -1; j <= 1; j++) for (let i = -1; i <= 1; i++) { const [px, py] = project(H, x + 0.5 + i * d, y + 0.5 + j * d); s += at(img, px, py); }
    g[y * n + x] = s / 9;
  }
  // Dark if darker than the average of the squares around it.
  const I = new Float64Array((n + 1) * (n + 1)), dark = new Uint8Array(n * n), r = 7;
  for (let y = 0; y < n; y++) { let row = 0; for (let x = 0; x < n; x++) { row += g[y * n + x]; I[(y + 1) * (n + 1) + x + 1] = I[y * (n + 1) + x + 1] + row; } }
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
    const x0 = Math.max(0, x - r), x1 = Math.min(n, x + r + 1), y0 = Math.max(0, y - r), y1 = Math.min(n, y + r + 1);
    dark[y * n + x] = g[y * n + x] < (I[y1 * (n + 1) + x1] - I[y0 * (n + 1) + x1] - I[y1 * (n + 1) + x0] + I[y0 * (n + 1) + x0]) / ((y1 - y0) * (x1 - x0)) ? 1 : 0;
  }
  return dark;
};
// An ordinary QR decoder for the outer squares (numbers, capitals and bytes; that is all a `miniapp:` code uses).
// On the iPhone this part is Vision's job. It leans on the tables inside the `qrcode` package.
const ALNUM = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:';
const readOuter = (dark, version) => {
  const core = 'qrcode/lib/core/', Format = require(core + 'format-info'), ECC = require(core + 'error-correction-code'), Utils = require(core + 'utils'), Levels = require(core + 'error-correction-level');
  const n = 17 + 4 * version, get = (row, col) => dark[row * n + col];
  let best = null;
  for (const name of ['L', 'M', 'Q', 'H']) for (let mask = 0; mask < 8; mask++) {
    const bits = Format.getEncodedBits(Levels[name], mask); let wrong = 0;
    for (let i = 0; i < 15; i++) {
      const bit = bits >> i & 1;
      wrong += (i < 6 ? get(i, 8) : i < 8 ? get(i + 1, 8) : get(n - 15 + i, 8)) !== bit;
      wrong += (i < 8 ? get(8, n - i - 1) : i < 9 ? get(8, 15 - i) : get(8, 14 - i)) !== bit;
    }
    if (!best || wrong < best.wrong) best = { wrong, name, mask };
  }
  if (best.wrong > 7) return { text: null, why: 'format unreadable' };
  const masks = [(i, j) => (i + j) % 2 === 0, i => i % 2 === 0, (i, j) => j % 3 === 0, (i, j) => (i + j) % 3 === 0, (i, j) => ((i / 2 | 0) + (j / 3 | 0)) % 2 === 0, (i, j) => i * j % 2 + i * j % 3 === 0, (i, j) => (i * j % 2 + i * j % 3) % 2 === 0, (i, j) => (i * j % 3 + (i + j) % 2) % 2 === 0];
  const fixed = functionMap(version), total = Utils.getSymbolTotalCodewords(version), words = new Uint8Array(total);
  let inc = -1, row = n - 1, bit = 0;
  for (let col = n - 1; col > 0; col -= 2) {
    if (col === 6) col--;
    for (;;) {
      for (let c = 0; c < 2; c++) if (!fixed[row * n + col - c]) { if (bit < total * 8 && (get(row, col - c) ^ masks[best.mask](row, col - c))) words[bit >> 3] |= 128 >> (bit & 7); bit++; }
      row += inc; if (row < 0 || row >= n) { row -= inc; inc = -inc; break; }
    }
  }
  const level = Levels[best.name], B = ECC.getBlocksCount(version, level), ecTotal = ECC.getTotalCodewordsCount(version, level), ec = ecTotal / B, short = Math.floor(total / B) - ec, longs = total % B;
  const blocks = Array.from({ length: B }, (_, i) => new Uint8Array(short + (i >= B - longs ? 1 : 0) + ec));
  let o = 0;
  for (let c = 0; c <= short; c++) for (let i = 0; i < B; i++) { const len = blocks[i].length - ec; if (c < len) blocks[i][c] = words[o++]; }
  for (let c = 0; c < ec; c++) for (let i = 0; i < B; i++) blocks[i][blocks[i].length - ec + c] = words[o++];
  const data = []; let fixedBytes = 0;
  for (const b of blocks) { const r = rsFix(b, ec); if (r < 0) return { text: null, why: 'outer code beyond repair' }; fixedBytes += r; data.push(...b.subarray(0, b.length - ec)); }
  let p = 0; const take = k => { let v = 0; for (let i = 0; i < k; i++, p++) v = v << 1 | (p >> 3 < data.length ? data[p >> 3] >> (7 - (p & 7)) & 1 : 0); return v; };
  const size = version < 10 ? 0 : version < 27 ? 1 : 2, out = [];
  while (p + 4 <= data.length * 8) {
    const mode = take(4);
    if (mode === 0) break;
    if (mode === 1) { let c = take([10, 12, 14][size]); for (; c >= 3; c -= 3) out.push(...Buffer.from(String(take(10)).padStart(3, '0'))); if (c === 2) out.push(...Buffer.from(String(take(7)).padStart(2, '0'))); if (c === 1) out.push(48 + take(4)); }
    else if (mode === 2) { let c = take([9, 11, 13][size]); for (; c >= 2; c -= 2) { const v = take(11); out.push(ALNUM.charCodeAt(v / 45 | 0), ALNUM.charCodeAt(v % 45)); } if (c) out.push(ALNUM.charCodeAt(take(6))); }
    else if (mode === 4) { let c = take([8, 16, 16][size]); for (; c > 0; c--) out.push(take(8)); }
    else return { text: null, why: 'outer code uses a mode this reader does not know' };
  }
  return { text: Buffer.from(out).toString(), level: best.name, mask: best.mask, fixed: fixedBytes };
};

// ---------------------------------------------------------------------------------------------------------
// The inner payload. Pure arithmetic on the grey picture and the map; this is the part to port.
// For each data square: sample the m cells; whichever w differ most from the square's own colour are the flipped ones.
const readInner = (img, { n, H, version }, dark, { k = 3, keep = k % 2 ? 1 : 2, w = 1, parity = 32 } = {}) => {
  const mode = modeOf(k, keep, w), fixed = functionMap(version), N = dataSquares(version), T = Math.floor(N * mode.bits / 8), m = mode.m;
  const stream = new Uint8Array(T), doubt = new Float32Array(T), vals = new Float32Array(m), order = new Array(m), sorted = new Float32Array(m), d = 0.15 / k;
  let t = 0, unknown = 0, marginSum = 0;
  for (let my = 0; my < n; my++) for (let mx = 0; mx < n; mx++) {
    if (fixed[my * n + mx]) continue;
    for (let c = 0; c < m; c++) {
      const u = mx + (mode.cells[c][0] + 0.5) / k, v = my + (mode.cells[c][1] + 0.5) / k;
      let s = 0; for (let j = -1; j <= 1; j += 2) for (let i = -1; i <= 1; i += 2) { const [x, y] = project(H, u + i * d, v + j * d); s += at(img, x, y); }
      vals[c] = s / 4; sorted[c] = s / 4; order[c] = c;
    }
    sorted.sort(); const median = (sorted[m >> 1] + sorted[(m - 1) >> 1]) / 2, sign = dark[my * n + mx] ? 1 : -1;
    for (let c = 0; c < m; c++) vals[c] = (vals[c] - median) * sign;
    order.sort((a, b) => vals[b] - vals[a]);
    const chosen = order.slice(0, w).sort((a, b) => a - b), margin = (vals[order[w - 1]] - vals[order[w]]) / Math.max(1, sorted[m - 1] - sorted[0]);
    let value = mode.rank.get(chosen.join(','));
    if (value >= 1 << mode.bits) { value &= (1 << mode.bits) - 1; unknown++; }
    marginSum += margin;
    for (let i = 0; i < mode.bits; i++) { const bit = t * mode.bits + i, byte = bit >> 3; if (byte < T) { if (value >> (mode.bits - 1 - i) & 1) stream[byte] |= 128 >> (bit & 7); doubt[byte] = Math.max(doubt[byte], 1 - margin); } }
    t++;
  }
  const out = fromStream(stream, T, parity, doubt);
  out.margin = marginSum / N; out.unknown = unknown;
  return out;
};

// The settings a reader tries, in order, when it is not told which was used.
// (See tools/nest-tests.json for how each did: the first is the gentlest, the third and fourth held up best
// to pretend ink spread, the last holds the most.)
const MODES = [{ k: 3, keep: 1, w: 1, parity: 32 }, { k: 4, keep: 2, w: 2, parity: 32 }, { k: 5, keep: 3, w: 2, parity: 32 }, { k: 5, keep: 3, w: 3, parity: 32 }, { k: 5, keep: 1, w: 4, parity: 32 }];

// A whole photo in, both payloads out. `outer` or `inner` is null when that part could not be read.
const decode = (img, { modes: tryModes = MODES } = {}) => {
  const biggest = Math.max(img.width, img.height), first = Math.max(1, Math.ceil(biggest / 1100));
  let result = { outer: null, inner: null, why: 'no code found' };
  for (const by of [...new Set([first, Math.max(1, first >> 1), first * 2, 1])]) {
    const where = locate(img, by);
    if (!where) continue;
    const dark = sampleOuter(img, where), outer = readOuter(dark, where.version);
    const now = { outer: outer.text, outerWhy: outer.why, outerFixed: outer.fixed, inner: null, version: where.version, timing: where.score, marks: where.marks, pixelsPerSquare: where.pixelsPerSquare };
    for (const mode of tryModes) {
      const inner = readInner(img, where, dark, mode);
      now.why = inner.why; now.margin = inner.margin;
      if (inner.bytes) { now.inner = inner.bytes; now.mode = mode; now.innerFixed = inner.fixed; now.innerWorst = inner.worst; now.why = undefined; break; }
    }
    // Once the outer code reads, the map is right, and another go would not read the inner payload any better.
    if (now.outer !== null || now.inner) return now;
    result = now;
  }
  return result;
};

module.exports = { encode, png, decode, capacity, MODES, modeOf, functionMap, alignmentCoords, alignmentCentres, dataSquares, layout, toStream, fromStream, rsParity, rsFix, crc32, locate, sampleOuter, readOuter, readInner, project };

// ---------------------------------------------------------------------------------------------------------
if (require.main === module) {
  const fs = require('fs'), [cmd, ...args] = process.argv.slice(2);
  const grey = file => { const { PNG } = require('pngjs'), p = PNG.sync.read(fs.readFileSync(file)), data = new Float32Array(p.width * p.height); for (let i = 0; i < data.length; i++) data[i] = p.data[i * 4] * 0.299 + p.data[i * 4 + 1] * 0.587 + p.data[i * 4 + 2] * 0.114; return { data, width: p.width, height: p.height }; };
  if (cmd === 'make' && args.length >= 3) {
    const { pack, packColor, packBeam, read } = require('./pack'), [k = 3, keep, w = 1, parity = 32] = args.slice(3).map(Number);
    const text = pack(fs.readFileSync(args[0], 'utf8'));
    // An inner .html file is packed the same way as any app (Brotli plus check bytes); anything else goes in as it is.
    const inner = /\.html?$/i.test(args[1]) ? read(packBeam(fs.readFileSync(args[1], 'utf8')).slice(8)) : fs.readFileSync(args[1]);
    const code = encode(text, inner, { k, keep: keep === undefined ? (k % 2 ? 1 : 2) : keep, w, parity });
    fs.writeFileSync(args[2], png(code, { scale: 3, margin: 4 }));
    console.log(`${args[2]}: outer version ${code.version} (${code.n} squares), inner ${inner.length} of ${code.room} bytes, ${code.side} cells across`);
  } else if (cmd === 'read' && args.length === 1) {
    const r = decode(grey(args[0]));
    console.log(JSON.stringify({ ...r, inner: r.inner ? r.inner.length + ' bytes' : null }, null, 1));
  } else if (cmd === 'serve') {
    // One request per line: { file (raw grey bytes), width, height, modes }. One answer per line.
    require('readline').createInterface({ input: process.stdin }).on('line', line => {
      let out;
      try { const q = JSON.parse(line), raw = fs.readFileSync(q.file), r = decode({ data: raw, width: q.width, height: q.height }, q.modes ? { modes: q.modes } : {}); out = { ...r, inner: r.inner ? r.inner.toString('base64') : null }; }
      catch (e) { out = { outer: null, inner: null, why: 'error: ' + e.message }; }
      process.stdout.write(JSON.stringify(out) + '\n');
    });
  } else { console.error('Usage: node tools/nest.js make <outer.html> <inner file> <out.png> [k keep w parity]\n       node tools/nest.js read <code.png>'); process.exit(1); }
}

// ---------------------------------------------------------------------------------------------------------
// THE FORMAT, for whoever ports the reader.
//
// 1. Outer code. An ordinary QR code (any version, any level) of the `miniapp:` text. n = 17 + 4 x version squares.
//    Square (x, y) has x counted from the left and y from the top, both from 0.
//
// 2. Data squares. All squares except the fixed patterns (functionMap above): the three 9x9 / 8x9 / 9x8 corner
//    blocks (finder, separator, format), row 6 and column 6 (timing), the 5x5 alignment patterns, and for version 7
//    up the two 3x6 version blocks. Data squares are numbered t = 0, 1, 2 ... in reading order: top row first,
//    left to right. There are N of them.
//
// 3. Cells. Each square is k x k cells; cell (i, j) is i from the left, j from the top. The middle keep x keep cells
//    (from (k-keep)/2 on both axes) are fixed. The other m = k*k - keep*keep cells are numbered c = 0 .. m-1 in
//    reading order. In a fixed-pattern square nothing is flipped.
//
// 4. One square's symbol. Exactly w of the m cells are the opposite colour to the square. List every w-element
//    set of cell numbers as an ascending tuple and sort the tuples in dictionary order ((0,1), (0,2) ... (m-2,m-1)).
//    The symbol's value is the tuple's place in that list. Only places 0 .. 2^b - 1 are used, where
//    b = floor(log2(C(m, w))). So a square carries b bits.
//
// 5. Bit stream. T = floor(N x b / 8) bytes. Square t carries stream bits t*b .. t*b + b - 1, most significant
//    first; bit q is bit (7 - q mod 8) of byte floor(q / 8). Bits beyond byte T-1 are zero.
//
// 6. Scramble. Stream byte i is XORed with the low byte of x after i+1 steps of x ^= x << 13; x ^= x >>> 17;
//    x ^= x << 5 (32-bit, unsigned), starting from x = 0x4E455354.
//
// 7. Blocks. B = ceil(T / 255) Reed-Solomon blocks. Block i is floor(T / B) bytes long, plus one if i < T mod B.
//    Each ends in P parity bytes (P = 32 here): GF(256) with polynomial 0x11D, generator roots a^0 .. a^(P-1),
//    exactly as in a QR code. The unscrambled stream is the blocks interleaved: byte 0 of every block that has
//    one, then byte 1 of every block, and so on (longer blocks come first, so nothing is skipped until the end).
//
// 8. Frame. The data parts of the blocks, joined in order, are: 0x4E, the payload length in three bytes (high
//    first), the payload, the CRC-32 (the zlib/PNG one, high byte first) of everything before it, then zeros.
//    Room for payload = T - B x P - 8 bytes.
//
// 9. Reading (readInner above). Have a map from square coordinates to pixels (a 3x3 perspective matrix fitted to
//    the centres of the finder and alignment patterns; (x + 0.5, y + 0.5) is the middle of square (x, y)).
//    For each data square: sample each of its m cells at the cell's middle, u = x + (i + 0.5) / k and
//    v = y + (j + 0.5) / k (here the mean of four bilinear samples 0.15 of a cell either side). Take the median
//    of the m samples. If the square is dark (its middle is darker than the squares around it), the w brightest
//    cells above the median are the flipped ones; if light, the w darkest. Sort their numbers, look up the place,
//    write b bits. A place of 2^b or more cannot have been sent: keep its low b bits and let the correction deal
//    with it. Then undo steps 6, 7, 8. A block that will not mend is tried again with its least certain bytes
//    marked as erasures (certainty = gap between the w-th and (w+1)-th cell, over the square's range).
//    If any block fails, or the first byte is not 0x4E, or the CRC is wrong: there is no inner payload. Say so.
//
// 10. Which k, keep, w. Not written in the code. The reader tries the settings in MODES in turn; the Reed-Solomon
//    blocks and the CRC reject every wrong one.

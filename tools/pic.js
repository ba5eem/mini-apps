// "The picture is the code": hides bytes in an ordinary picture as small colour changes a camera can read back.
// An experiment. Nothing in the reader reads these yet, and it has only been tried on pretend photos
// (tools/pic-sim.py), never on a real camera.
//
// How it works, in the order the numbers are needed to read one:
//   - The picture is cols x rows cells, each `cell` pixels square, inside a plain black line `frame` pixels thick
//     with white around it. The reader finds the line, and from its four corners where every cell is.
//   - Each cell holds one bit per colour plane. The planes are b (blue against yellow, Cb = B - Y), r (red against
//     green, Cr = R - Y) and y (brightness, Y = .299R + .587G + .114B). A bit is the sign of how much of one
//     smooth wave, sin(x) * sin(y), one cycle across the cell each way, the plane has in that cell. Anything in the
//     picture that only changes across the cell, or only down it, cancels out.
//   - The writer knows the picture, so it measures how much of the wave the picture already has in each cell and
//     adds only what is missing to reach the target on the right side. Flat places get a small fixed nudge, busy
//     places get more (up to `cap` times the nudge), and places that already lean the right way get nothing.
//   - The bytes get a CRC-32, then a repeat-accumulate LDPC code (made from a fixed random-number rule, so the
//     reader can build the same one), and the coded bits are dealt over the cells in a fixed shuffled order,
//     round and round until every cell is used. A 24-bit header (length, code rate, CRC-8) is repeated in
//     fixed cells of the first plane.
//   - The reader works with how sure each cell is, not just its sign, and never returns bytes whose CRC-32 is wrong.
//
//   node tools/pic.js embed cover.rgb bytes.bin out.rgb '{"cell":8,"channels":"b","strength":4}'
//   node tools/pic.js decode photo.rgb '{"presets":[{"cols":90,"rows":66,"cell":8,"frame":6,"channels":"b"}]}'
// A .rgb file is the width and the height as two 32-bit little-endian numbers, then red, green, blue bytes.
'use strict';

// ---------- small tools the reader must copy exactly ----------
// xorshift32. Every "random" choice in the format comes from this, so writer and reader agree.
const rng = seed => { let s = (seed >>> 0) || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s; }; };
const shuffle = (n, next) => {
  const p = new Uint32Array(n);
  for (let i = 0; i < n; i++) p[i] = i;
  for (let i = n - 1; i > 0; i--) { const j = next() % (i + 1), t = p[i]; p[i] = p[j]; p[j] = t; }
  return p;
};
const crc32 = bytes => {
  let c = 0xFFFFFFFF;
  for (const b of bytes) { c ^= b; for (let i = 0; i < 8; i++) c = c & 1 ? (c >>> 1) ^ 0xEDB88320 : c >>> 1; }
  return (c ^ 0xFFFFFFFF) >>> 0;
};
const crc8 = (value, bits) => { // of the top `bits` bits of value, most significant first; polynomial 0x07, starting from 0xFF
  let c = 0xFF;
  for (let i = bits - 1; i >= 0; i--) { c ^= ((value >>> i) & 1) << 7; c = c & 0x80 ? ((c << 1) ^ 0x07) & 0xFF : (c << 1) & 0xFF; }
  return c;
};

const SEED_HEADER = 0xB172A001, SEED_DATA = 0xB172A002, SEED_WHITE = 0xB172A003, SEED_CODE = 0xB172A004;
const HEADER_BITS = 24, HEADER_COPIES = 24;
const RATES = [[1, 3], [1, 2], [2, 3], [3, 4]];   // message bits : coded bits, by the header's rate number
const PLANES = 'bry';
// What to add to red, green and blue to move one plane by one and leave the other two alone.
const DELTA = { b: [0, -0.114 / 0.587, 1], r: [1, -0.299 / 0.587, 0], y: [1, 1, 1] };
const feature = (plane, r, g, b) => { const y = 0.299 * r + 0.587 * g + 0.114 * b; return plane === 'b' ? b - y : plane === 'r' ? r - y : y; };

// ---------- the error-correcting code ----------
// k message bits, m check bits. Every message bit is in 3 checks; check j also holds check bits j and j-1,
// so check bit j = check bit j-1 xor (the message bits in check j).
const code = (k, rateIndex) => {
  const [a, b] = RATES[rateIndex], m = Math.ceil(k * (b - a) / a), next = rng(SEED_CODE + k * 4 + rateIndex);
  const checks = Array.from({ length: m }, () => []);
  for (let j = 0, t = 0; j < 3; j++) {
    const perm = shuffle(k, next);
    for (let i = 0; i < k; i++, t++) {
      let c = t % m;
      while (checks[c].includes(perm[i])) c = (c + 1) % m;   // never the same bit twice in one check
      checks[c].push(perm[i]);
    }
  }
  return { k, m, n: k + m, checks };
};
const encode = (cd, bits) => {
  const out = new Uint8Array(cd.n); out.set(bits);
  for (let j = 0, p = 0; j < cd.m; j++) { for (const v of cd.checks[j]) p ^= bits[v]; out[cd.k + j] = p; }
  return out;
};
// Layered min-sum. llr > 0 means the bit is more likely 0. Returns the message bits, or null if no codeword was found.
const ldpc = (cd, llr, rounds = 80) => {
  const { k, m, n } = cd, L = Float64Array.from(llr);
  const start = new Uint32Array(m + 1);
  for (let j = 0; j < m; j++) start[j + 1] = start[j] + cd.checks[j].length + (j ? 2 : 1);
  const vars = new Uint32Array(start[m]), msg = new Float64Array(start[m]);
  for (let j = 0; j < m; j++) { let e = start[j]; for (const v of cd.checks[j]) vars[e++] = v; vars[e++] = k + j; if (j) vars[e++] = k + j - 1; }
  for (let round = 0; round < rounds; round++) {
    for (let j = 0; j < m; j++) {
      let min1 = Infinity, min2 = Infinity, at = -1, sign = 1;
      for (let e = start[j]; e < start[j + 1]; e++) {
        const q = L[vars[e]] - msg[e], mag = Math.abs(q);
        L[vars[e]] = q;
        if (q < 0) sign = -sign;
        if (mag < min1) { min2 = min1; min1 = mag; at = e; } else if (mag < min2) min2 = mag;
      }
      for (let e = start[j]; e < start[j + 1]; e++) {
        const q = L[vars[e]], r = 0.8 * (e === at ? min2 : min1) * (q < 0 ? -sign : sign);
        msg[e] = r; L[vars[e]] = q + r;
      }
    }
    let good = true;
    for (let j = 0; j < m && good; j++) { let p = 0; for (let e = start[j]; e < start[j + 1]; e++) p ^= L[vars[e]] < 0 ? 1 : 0; good = !p; }
    if (good) { const bits = new Uint8Array(k); for (let i = 0; i < k; i++) bits[i] = L[i] < 0 ? 1 : 0; return { bits, rounds: round + 1 }; }
  }
  return null;
};

// ---------- where each bit goes ----------
const layout = (cols, rows, channels) => {
  const cells = cols * rows, planes = channels.length, headerCells = shuffle(cells, rng(SEED_HEADER)).subarray(0, HEADER_BITS * HEADER_COPIES);
  const taken = new Uint8Array(cells); for (const c of headerCells) taken[c] = 1;
  const data = Array.from(shuffle(planes * cells, rng(SEED_DATA + planes))).filter(s => s >= cells || !taken[s]);   // slot = plane * cells + cell
  const next = rng(SEED_WHITE), white = new Uint8Array(planes * cells);
  for (let i = 0; i < white.length; i++) white[i] = next() & 1;   // each slot's bit is flipped by this, so the picture gets no pattern
  return { cells, planes, headerCells, data, white };
};
// The most bytes a picture of this shape can hold.
const capacity = (cols, rows, channels = 'b', rate = 1) => {
  const slots = cols * rows * channels.length - HEADER_BITS * HEADER_COPIES, [a, b] = RATES[rate];
  let k = Math.floor(slots * a / b / 8) * 8;
  while (k > 0 && k + Math.ceil(k * (b - a) / a) > slots) k -= 8;
  return Math.max(0, Math.min(4095, k / 8 - 4));
};
const wave = cell => Float64Array.from({ length: cell }, (_, i) => Math.sin(2 * Math.PI * (i + 0.5) / cell));

// ---------- writing ----------
// cover: { w, h, data } with red, green, blue bytes. It is cut down to a whole number of cells.
// Returns the picture with its frame, { w, h, data, cols, rows, ... }.
const embed = (cover, bytes, options = {}) => {
  const cell = options.cell || 8, frame = options.frame || 6, margin = options.margin === undefined ? 10 : options.margin;
  const channels = options.channels || 'b', rate = options.rate === undefined ? 1 : options.rate, cap = options.cap || 3;
  const strength = typeof options.strength === 'object' ? options.strength : { b: options.strength || 4, r: options.strength || 4, y: (options.strength || 4) / 2 };
  const cols = Math.floor(cover.w / cell), rows = Math.floor(cover.h / cell), W = cols * cell, H = rows * cell;
  if (bytes.length > capacity(cols, rows, channels, rate)) throw new Error(`Too big: ${bytes.length} bytes, this picture holds ${capacity(cols, rows, channels, rate)}.`);
  const lay = layout(cols, rows, channels);
  // The message: the bytes and their CRC-32, most significant bit first, then coded.
  const sum = crc32(bytes), all = [...bytes, sum >>> 24, sum >>> 16 & 255, sum >>> 8 & 255, sum & 255];
  const k = all.length * 8, bits = new Uint8Array(k);
  for (let i = 0; i < k; i++) bits[i] = all[i >> 3] >> (7 - (i & 7)) & 1;
  const cd = code(k, rate), word = encode(cd, bits);
  const head = (bytes.length << 4 | rate << 2) & 0xFFFF, header = (head << 8 | crc8(head, 16)) >>> 0;
  const slotBit = new Uint8Array(lay.planes * lay.cells);
  lay.headerCells.forEach((c, i) => { slotBit[c] = header >>> (HEADER_BITS - 1 - i % HEADER_BITS) & 1; });
  lay.data.forEach((s, t) => { slotBit[s] = word[t % cd.n]; });
  // Keep the picture a little way from pure black and white so there is room to nudge both ways.
  const room = [0, 0, 0];
  for (const p of channels) for (let i = 0; i < 3; i++) room[i] += Math.abs(DELTA[p][i]) * strength[p];
  const px = new Float64Array(W * H * 3);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let i = 0; i < 3; i++)
    px[(y * W + x) * 3 + i] = Math.min(255 - room[i], Math.max(room[i], cover.data[(y * cover.w + x) * 3 + i]));
  const base = Float64Array.from(px), g = wave(cell), full = (cell / 2) ** 2;
  // A camera blurs, and blur lets a cell's neighbours leak into it. So the writer also looks at the picture
  // slightly blurred (by `expect` pixels) and makes sure each cell reads the right way both sharp and blurred.
  const expect = options.expect === undefined ? 1 : options.expect, reach = Math.ceil(expect * 3);
  const kernel = Float64Array.from({ length: 2 * reach + 1 }, (_, i) => Math.exp(-((i - reach) ** 2) / (2 * expect * expect || 1)));
  const ksum = kernel.reduce((x, y) => x + y, 0), gain = Math.exp(-((2 * Math.PI * expect / cell) ** 2));
  const blur = f => {
    const t = new Float64Array(W * H), o = new Float64Array(W * H);
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { let v = 0; for (let i = -reach; i <= reach; i++) v += kernel[i + reach] * f[y * W + Math.min(W - 1, Math.max(0, x + i))]; t[y * W + x] = v / ksum; }
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { let v = 0; for (let i = -reach; i <= reach; i++) v += kernel[i + reach] * t[Math.min(H - 1, Math.max(0, y + i)) * W + x]; o[y * W + x] = v / ksum; }
    return o;
  };
  const project = f => {
    const d = new Float64Array(lay.cells);
    for (let cy = 0; cy < rows; cy++) for (let cx = 0; cx < cols; cx++) {
      let v = 0; for (let y = 0; y < cell; y++) for (let x = 0; x < cell; x++) v += g[x] * g[y] * f[(cy * cell + y) * W + cx * cell + x];
      d[cy * cols + cx] = v;
    }
    return d;
  };
  let moved = 0, capped = 0;
  for (let p = 0; p < lay.planes; p++) {
    const plane = channels[p], d = DELTA[plane], target = strength[plane] * full, most = strength[plane] * cap;
    const own = new Float64Array(W * H), amp = new Float64Array(lay.cells), side = new Int8Array(lay.cells);
    for (let i = 0; i < W * H; i++) own[i] = feature(plane, base[i * 3], base[i * 3 + 1], base[i * 3 + 2]);
    for (let c = 0; c < lay.cells; c++) side[c] = slotBit[p * lay.cells + c] ^ lay.white[p * lay.cells + c] ? -1 : 1;
    for (let round = 0; round < (expect ? 10 : 1); round++) {
      const f = Float64Array.from(own);
      for (let cy = 0; cy < rows; cy++) for (let cx = 0; cx < cols; cx++) {
        const a = side[cy * cols + cx] * amp[cy * cols + cx];
        if (a) for (let y = 0; y < cell; y++) for (let x = 0; x < cell; x++) f[(cy * cell + y) * W + cx * cell + x] += a * g[x] * g[y];
      }
      const sharp = project(f), soft = expect ? project(blur(f)) : sharp;
      for (let c = 0; c < lay.cells; c++) {
        const worst = Math.min(side[c] * sharp[c], expect ? side[c] * soft[c] / gain : Infinity);
        amp[c] = Math.min(most, Math.max(0, amp[c] + (expect ? 0.7 : 1) * (target - worst) / full));
      }
    }
    for (let cy = 0; cy < rows; cy++) for (let cx = 0; cx < cols; cx++) {
      const c = cy * cols + cx, add = amp[c];
      if (add <= 0) continue;
      if (add >= most) capped++;
      moved++;
      for (let y = 0; y < cell; y++) for (let x = 0; x < cell; x++) {
        const o = ((cy * cell + y) * W + cx * cell + x) * 3, a = side[c] * add * g[x] * g[y];
        px[o] += a * d[0]; px[o + 1] += a * d[1]; px[o + 2] += a * d[2];
      }
    }
  }
  const edge = frame + margin, w = W + 2 * edge, h = H + 2 * edge, data = new Uint8Array(w * h * 3).fill(255);
  for (let y = margin; y < h - margin; y++) for (let x = margin; x < w - margin; x++) data.fill(0, (y * w + x) * 3, (y * w + x) * 3 + 3);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) for (let i = 0; i < 3; i++)
    data[((y + edge) * w + x + edge) * 3 + i] = Math.min(255, Math.max(0, Math.round(px[(y * W + x) * 3 + i])));
  // The cover as it was compared against: cut to size and kept off pure black and white.
  const plain = new Uint8Array(W * H * 3); for (let i = 0; i < plain.length; i++) plain[i] = Math.round(base[i]);
  return { w, h, data, cols, rows, cell, frame, margin, channels, rate, codedBits: cd.n, copies: lay.data.length / cd.n, moved, capped, slots: lay.planes * lay.cells, plain: { w: W, h: H, data: plain } };
};

// ---------- finding the frame in a photo ----------
const homography = (from, to) => {   // the 8 numbers that take each `from` point to its `to` point
  const A = [];
  for (let i = 0; i < 4; i++) {
    const [u, v] = from[i], [x, y] = to[i];
    A.push([u, v, 1, 0, 0, 0, -x * u, -x * v, x], [0, 0, 0, u, v, 1, -y * u, -y * v, y]);
  }
  for (let c = 0; c < 8; c++) {
    let best = c; for (let r = c + 1; r < 8; r++) if (Math.abs(A[r][c]) > Math.abs(A[best][c])) best = r;
    [A[c], A[best]] = [A[best], A[c]];
    if (Math.abs(A[c][c]) < 1e-12) return null;
    for (let r = 0; r < 8; r++) if (r !== c) { const f = A[r][c] / A[c][c]; for (let i = c; i < 9; i++) A[r][i] -= f * A[c][i]; }
  }
  return A.map((row, i) => row[8] / row[i]);
};
// Corners of the outside of the black line, clockwise from top left, in photo pixels (a pixel's middle is a whole number).
const locate = photo => {
  const { w, h, data } = photo, luma = new Float32Array(w * h);
  for (let i = 0; i < w * h; i++) luma[i] = 0.299 * data[i * 3] + 0.587 * data[i * 3 + 1] + 0.114 * data[i * 3 + 2];
  const k = Math.max(1, Math.ceil(Math.max(w, h) / 640)), sw = Math.floor(w / k), sh = Math.floor(h / k), small = new Float32Array(sw * sh);
  for (let y = 0; y < sh; y++) for (let x = 0; x < sw; x++) {
    let s = 0; for (let j = 0; j < k; j++) for (let i = 0; i < k; i++) s += luma[(y * k + j) * w + x * k + i];
    small[y * sw + x] = s / (k * k);
  }
  const sorted = Float32Array.from(small).sort(), light = sorted[Math.floor(sorted.length * 0.95)];
  // Dark means well under the brightest thing nearby, so a dim side of the photo still counts.
  const R = Math.max(4, Math.round(sw / 24)), near = new Float32Array(sw * sh), tmp = new Float32Array(sw * sh);
  for (let y = 0; y < sh; y++) for (let x = 0; x < sw; x++) { let b = 0; for (let i = Math.max(0, x - R); i <= Math.min(sw - 1, x + R); i += 2) b = Math.max(b, small[y * sw + i]); tmp[y * sw + x] = b; }
  for (let y = 0; y < sh; y++) for (let x = 0; x < sw; x++) { let b = 0; for (let j = Math.max(0, y - R); j <= Math.min(sh - 1, y + R); j += 2) b = Math.max(b, tmp[j * sw + x]); near[y * sw + x] = b; }
  const dark = new Uint8Array(sw * sh);
  for (let i = 0; i < sw * sh; i++) dark[i] = small[i] < 0.45 * Math.max(near[i], 0.3 * light) ? 1 : 0;
  // The dark blob whose four far points span the most area is taken to be the frame (with whatever dark picture touches it).
  let best = null; const stack = new Int32Array(sw * sh);
  for (let s = 0; s < sw * sh; s++) if (dark[s] === 1) {
    let top = 0, count = 0; stack[top++] = s; dark[s] = 2;
    const far = [[Infinity, 0, 0], [-Infinity, 0, 0], [-Infinity, 0, 0], [Infinity, 0, 0]];   // top left, top right, bottom right, bottom left
    while (top) {
      const i = stack[--top], x = i % sw, y = (i - x) / sw; count++;
      if (x + y < far[0][0]) far[0] = [x + y, x, y];
      if (x - y > far[1][0]) far[1] = [x - y, x, y];
      if (x + y > far[2][0]) far[2] = [x + y, x, y];
      if (x - y < far[3][0]) far[3] = [x - y, x, y];
      if (x > 0 && dark[i - 1] === 1) { dark[i - 1] = 2; stack[top++] = i - 1; }
      if (x < sw - 1 && dark[i + 1] === 1) { dark[i + 1] = 2; stack[top++] = i + 1; }
      if (y > 0 && dark[i - sw] === 1) { dark[i - sw] = 2; stack[top++] = i - sw; }
      if (y < sh - 1 && dark[i + sw] === 1) { dark[i + sw] = 2; stack[top++] = i + sw; }
    }
    let area = 0; for (let i = 0; i < 4; i++) { const a = far[i], b = far[(i + 1) % 4]; area += a[1] * b[2] - b[1] * a[2]; }
    if (!best || area > best.area) best = { area, corners: far.map(f => [f[1] * k + (k - 1) / 2, f[2] * k + (k - 1) / 2]) };
  }
  if (!best || best.area < 0.02 * sw * sh) return null;
  const at = (x, y) => {
    if (x < 0 || y < 0 || x > w - 1.001 || y > h - 1.001) return -1;
    const x0 = Math.floor(x), y0 = Math.floor(y), fx = x - x0, fy = y - y0, o = y0 * w + x0;
    return (luma[o] * (1 - fx) + luma[o + 1] * fx) * (1 - fy) + (luma[o + w] * (1 - fx) + luma[o + w + 1] * fx) * fy;
  };
  // Along each side, look across it for where white turns to black, then put a straight line through those places.
  let corners = best.corners;
  for (const reach of [2 * k + 6, 5, 4]) {
    const cx = (corners[0][0] + corners[1][0] + corners[2][0] + corners[3][0]) / 4, cy = (corners[0][1] + corners[1][1] + corners[2][1] + corners[3][1]) / 4;
    const lines = [];
    for (let e = 0; e < 4; e++) {
      const A = corners[e], B = corners[(e + 1) % 4], len = Math.hypot(B[0] - A[0], B[1] - A[1]);
      let nx = (B[1] - A[1]) / len, ny = -(B[0] - A[0]) / len;
      if ((A[0] + B[0]) / 2 * nx + (A[1] + B[1]) / 2 * ny < cx * nx + cy * ny) { nx = -nx; ny = -ny; }   // pointing out
      let pts = [];
      const count = Math.max(24, Math.min(160, Math.round(len / 6)));
      for (let i = 0; i < count; i++) {
        const t = 0.06 + 0.88 * (i + 0.5) / count, px = A[0] + t * (B[0] - A[0]), py = A[1] + t * (B[1] - A[1]);
        const prof = []; let ok = true;
        for (let r = -reach; r <= reach + 1e-9; r += 0.5) { const v = at(px + r * nx, py + r * ny); if (v < 0) ok = false; prof.push(v); }
        if (!ok) continue;
        let peak = 0, where = -1;
        for (let i2 = 1; i2 < prof.length - 1; i2++) { const gr = prof[i2 + 1] - prof[i2 - 1]; if (gr > peak) { peak = gr; where = i2; } }
        if (where < 0 || peak < 0.08 * light) continue;
        let sg = 0, sr = 0;
        for (let i2 = Math.max(1, where - 4); i2 <= Math.min(prof.length - 2, where + 4); i2++) { const gr = Math.max(0, prof[i2 + 1] - prof[i2 - 1]); sg += gr; sr += gr * (i2 * 0.5 - reach); }
        const r = sr / sg; pts.push([px + r * nx, py + r * ny]);
      }
      if (pts.length < 8) return null;
      let line = null;
      for (let pass = 0; pass < 3; pass++) {
        let mx = 0, my = 0; for (const p of pts) { mx += p[0]; my += p[1]; } mx /= pts.length; my /= pts.length;
        let sxx = 0, sxy = 0, syy = 0; for (const p of pts) { sxx += (p[0] - mx) ** 2; sxy += (p[0] - mx) * (p[1] - my); syy += (p[1] - my) ** 2; }
        const ang = 0.5 * Math.atan2(2 * sxy, sxx - syy), dx = Math.cos(ang), dy = Math.sin(ang);
        line = [-dy, dx, -(-dy * mx + dx * my)];   // a*x + b*y + c = 0
        const dist = pts.map(p => Math.abs(line[0] * p[0] + line[1] * p[1] + line[2])), limit = Math.max(0.3, 2.5 * Float64Array.from(dist).sort()[dist.length >> 1]);
        const kept = pts.filter((p, i) => dist[i] <= limit);
        if (kept.length < 8 || kept.length === pts.length) break;
        pts = kept;
      }
      lines.push(line);
    }
    const next = [];
    for (let e = 0; e < 4; e++) {
      const a = lines[(e + 3) % 4], b = lines[e], det = a[0] * b[1] - a[1] * b[0];
      if (Math.abs(det) < 1e-9) return null;
      next.push([(a[1] * b[2] - b[1] * a[2]) / det, (b[0] * a[2] - a[0] * b[2]) / det]);
    }
    corners = next;
  }
  return corners;
};

// ---------- reading ----------
// Shrinks a photo by a whole number, averaging, so each sample taken later stands for all the camera pixels near it.
const shrink = (photo, k) => {
  if (k <= 1) return { w: photo.w, h: photo.h, data: Float32Array.from(photo.data) };
  const w = Math.floor(photo.w / k), h = Math.floor(photo.h / k), data = new Float32Array(w * h * 3);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) for (let c = 0; c < 3; c++) {
    let s = 0; for (let j = 0; j < k; j++) for (let i = 0; i < k; i++) s += photo.data[((y * k + j) * photo.w + x * k + i) * 3 + c];
    data[(y * w + x) * 3 + c] = s / (k * k);
  }
  return { w, h, data };
};
// How much of the wave each plane has in each of the listed cells. corners are in the shrunken photo's pixels.
const measure = (img, corners, preset, cellList, sub) => {
  const { cols, rows, cell, frame, channels } = preset, W = cols * cell + 2 * frame, H = rows * cell + 2 * frame;
  const m = homography([[0, 0], [W, 0], [W, H], [0, H]], corners), g = wave(cell), { w, h, data } = img;
  const out = channels.split('').map(() => new Float64Array(cellList.length)), acc = [0, 0, 0];
  if (!m) return out;
  for (let n = 0; n < cellList.length; n++) {
    const cx = cellList[n] % cols, cy = (cellList[n] - cx) / cols;
    acc[0] = acc[1] = acc[2] = 0;
    for (let y = 0; y < cell; y++) for (let x = 0; x < cell; x++) {
      const wt = g[x] * g[y];
      for (let sy = 0; sy < sub; sy++) for (let sx = 0; sx < sub; sx++) {
        const u = frame + cx * cell + x + (sx + 0.5) / sub, v = frame + cy * cell + y + (sy + 0.5) / sub, den = m[6] * u + m[7] * v + 1;
        const X = (m[0] * u + m[1] * v + m[2]) / den, Y = (m[3] * u + m[4] * v + m[5]) / den;
        if (X < 0 || Y < 0 || X > w - 1.001 || Y > h - 1.001) continue;
        const x0 = Math.floor(X), y0 = Math.floor(Y), fx = X - x0, fy = Y - y0, o = (y0 * w + x0) * 3;
        const w00 = (1 - fx) * (1 - fy) * wt, w10 = fx * (1 - fy) * wt, w01 = (1 - fx) * fy * wt, w11 = fx * fy * wt;
        for (let c = 0; c < 3; c++) acc[c] += data[o + c] * w00 + data[o + 3 + c] * w10 + data[o + w * 3 + c] * w01 + data[o + w * 3 + 3 + c] * w11;
      }
    }
    for (let p = 0; p < channels.length; p++) out[p][n] = feature(channels[p], acc[0], acc[1], acc[2]) / (sub * sub);
  }
  return out;
};
// Turns one plane's measurements into "how sure, and which way" numbers the code can use.
// A cell far bigger than the rest is the picture's own detail, not the hidden wave, so it counts for less, not more:
// the measurements are treated as the wave's size (the middle value of their sizes) plus noise with long tails.
const sureness = d => {
  const mags = Float64Array.from(d, Math.abs).sort(), mu = mags[mags.length >> 1] || 1e-9;
  const off = Float64Array.from(mags, v => Math.abs(v - mu)).sort(), width = Math.max(off[off.length >> 1], 0.15 * mu);
  return { mu, width, snr: mu / width, of: v => Math.log((1 + ((v + mu) / width) ** 2) / (1 + ((v - mu) / width) ** 2)) };
};

// photo: { w, h, data }. options.presets: the shapes to try, each { cols, rows, cell, frame, channels }.
// Returns { ok: true, bytes } or { ok: false, error }. Wrong bytes are never returned: the CRC-32 must match.
const decode = (photo, options = {}) => {
  const presets = options.presets || [{ cols: 90, rows: 66, cell: 8, frame: 6, channels: 'b' }];
  const found = options.corners || locate(photo);
  if (!found) return { ok: false, error: 'No frame found.' };
  let last = { ok: false, error: 'No header read.' };
  for (const preset of presets) {
    const { cols, rows, cell, frame, channels } = preset, W = cols * cell + 2 * frame;
    const across = Math.hypot(found[1][0] - found[0][0], found[1][1] - found[0][1]) / W;   // camera pixels per picture pixel
    const k = Math.max(1, Math.floor(across / 2)), img = shrink(photo, k), sub = across / k >= 1.5 ? 2 : 1;
    const corners = found.map(c => [(c[0] - (k - 1) / 2) / k, (c[1] - (k - 1) / 2) / k]);
    const lay = layout(cols, rows, channels);
    const every = Uint32Array.from({ length: lay.cells }, (_, i) => i), d = measure(img, corners, preset, every, sub);
    const llr = new Float64Array(lay.planes * lay.cells), snr = [];
    for (let p = 0; p < lay.planes; p++) {
      const s = sureness(d[p]); snr.push(+s.snr.toFixed(2));
      for (let c = 0; c < lay.cells; c++) { const slot = p * lay.cells + c, v = s.of(d[p][c]); llr[slot] = lay.white[slot] ? -v : v; }
    }
    // The header: add up its copies.
    let head = 0, rawWrong;
    for (let i = 0; i < HEADER_BITS; i++) { let s = 0; for (let j = 0; j < HEADER_COPIES; j++) s += llr[lay.headerCells[j * HEADER_BITS + i]]; head = head << 1 | (s < 0 ? 1 : 0); }
    head >>>= 0;
    const length = head >>> 12, rate = head >>> 10 & 3;
    if (options.truth) {   // for testing only: how many cells are on the wrong side, given the bytes that were put in
      const t = Buffer.from(options.truth, 'hex'), c = crc32(t), all = [...t, c >>> 24, c >>> 16 & 255, c >>> 8 & 255, c & 255], bits = new Uint8Array(all.length * 8);
      for (let i = 0; i < bits.length; i++) bits[i] = all[i >> 3] >> (7 - (i & 7)) & 1;
      const cd = code(bits.length, options.truthRate), word = encode(cd, bits), wrong = new Array(lay.planes).fill(0);
      lay.data.forEach((s, t2) => { if ((llr[s] < 0 ? 1 : 0) !== word[t2 % cd.n]) wrong[Math.floor(s / lay.cells)]++; });
      rawWrong = wrong.map(x => +(x / lay.data.length * lay.planes).toFixed(4));
    }
    if (crc8(head >>> 8, 16) !== (head & 255) || !length || length > capacity(cols, rows, channels, rate)) { last = { ok: false, error: 'No header read.', snr, across, rawWrong }; continue; }
    const cd = code((length + 4) * 8, rate), sum = new Float64Array(cd.n);
    lay.data.forEach((s, t) => { sum[t % cd.n] += llr[s]; });
    const got = ldpc(cd, sum);
    if (!got) { last = { ok: false, error: 'Too damaged to read.', snr, across, length, rawWrong }; continue; }
    const all = new Uint8Array(length + 4);
    for (let i = 0; i < cd.k; i++) all[i >> 3] |= got.bits[i] << (7 - (i & 7));
    const bytes = all.subarray(0, length), want = (all[length] << 24 | all[length + 1] << 16 | all[length + 2] << 8 | all[length + 3]) >>> 0;
    if (crc32(bytes) !== want) { last = { ok: false, error: 'Check failed.', snr, across, length }; continue; }
    // How many cells came out on the wrong side before correction, for the record.
    const word = encode(cd, got.bits); let wrong = 0;
    lay.data.forEach((s, t) => { if ((llr[s] < 0 ? 1 : 0) !== word[t % cd.n]) wrong++; });
    return { ok: true, bytes: Buffer.from(bytes), preset, rawWrong, snr, across, rounds: got.rounds, wrongCells: wrong / lay.data.length, corners: found };
  }
  return last;
};

Object.assign(exports, { embed, decode, locate, capacity, crc32, RATES, HEADER_BITS, HEADER_COPIES });

// ---------- files, for the simulator ----------
const fs = require('fs');
const readRgb = file => { const b = fs.readFileSync(file); return { w: b.readUInt32LE(0), h: b.readUInt32LE(4), data: new Uint8Array(b.buffer, b.byteOffset + 8, b.length - 8) }; };
const writeRgb = (file, img) => { const head = Buffer.alloc(8); head.writeUInt32LE(img.w); head.writeUInt32LE(img.h, 4); fs.writeFileSync(file, Buffer.concat([head, Buffer.from(img.data.buffer, img.data.byteOffset, img.data.length)])); };
exports.readRgb = readRgb; exports.writeRgb = writeRgb;
// A PNG of a picture, with the writer the colour codes use.
exports.png = img => {
  const rows = Buffer.alloc((img.w * 3 + 1) * img.h);
  for (let y = 0; y < img.h; y++) Buffer.from(img.data.buffer, img.data.byteOffset + y * img.w * 3, img.w * 3).copy(rows, y * (img.w * 3 + 1) + 1);
  return require('./color').pngOf(img.w, img.h, rows);
};

if (require.main === module) {
  const [, , what, ...args] = process.argv;
  if (what === 'embed') {
    const out = embed(readRgb(args[0]), fs.readFileSync(args[1]), JSON.parse(args[3] || '{}'));
    writeRgb(args[2], out); writeRgb(args[2] + '.plain', out.plain);
    const { data, plain, ...rest } = out; console.log(JSON.stringify(rest));
  } else if (what === 'decode') {
    const out = decode(readRgb(args[0]), JSON.parse(args[1] || '{}'));
    console.log(JSON.stringify({ ...out, bytes: out.bytes && out.bytes.toString('hex') }));
  } else if (what === 'capacity') {
    console.log(capacity(+args[0], +args[1], args[2] || 'b', +(args[3] || 1)));
  } else console.log('node tools/pic.js embed cover.rgb bytes.bin out.rgb [options]\nnode tools/pic.js decode photo.rgb [options]');
}

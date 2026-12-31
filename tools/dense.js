// A dense code: an experiment in how many bytes one still picture can carry from a screen to a phone camera.
// It is NOT made of QR codes. It is built the way a modem signal is:
//   - a square of colour cells, each channel (red, green, blue) at 2, 4, 8 or 16 strengths: 3, 6, 9 or 12 bits a cell;
//   - pilot cells of known colour every 4th row and column, from which the reader learns what the camera did
//     to the colours and the sharpness, and undoes it (a trained linear equaliser);
//   - soft decisions: every bit is handed on with how sure the reader is of it, to an LDPC code decoded by
//     belief propagation, which mends far more damage per spare bit than the Reed-Solomon code in a QR code;
//   - a CRC-32, so a wrong reading is refused, never accepted.
// Research only. A real iPhone has read them from a laptop's screen at 3 and 6 bits a cell by pointing at them,
// and at 9 bits a cell only now and then. Dense.swift in the reader is the decoder below, step for step, so
// change both together. tools/dense-sim.js tests this one on pretend photos.
//
//   node tools/dense.js encode <file> <out.png> [--n 177] [--bits 2] [--rate 16] [--scale 4]
//
// THE FORMAT (version 1)
// Cells are counted from the top left. T = n + 8 cells a side, where n is the side of the data square.
//   ring 0, 1   black frame, two cells thick. Its outer edge is what the reader finds first.
//   ring 2      timing: black where (row + column) is even, white where odd. Tells the reader what T is.
//   ring 3      header, read clockwise from cell (3,3). Cells go in pairs: white,black is a 1 and black,white a 0.
//               48 bits, repeated round the ring: bits-per-channel (4 bits), rate r (5), three flags (a marker,
//               strengths spaced by light, and one that is always 0), payload length in bytes (20), then
//               CRC-16/CCITT of those four bytes.
//   rows and columns 4 .. T-5   the n x n data square.
// In the data square a cell whose row and column are both multiples of 4 is a pilot. The rest, in reading
// order, are data cells. Each cell holds 3m bits: m for red, then m for green, then m for blue, most
// significant first, Gray coded (level = g ^ g>>1 ^ g>>2 ^ g>>3).
// HOW A LEVEL IS SHOWN. At first level L was the number round(255 L / (2^m - 1)): evenly spaced as numbers. A
// screen does not turn numbers into light evenly (73 of 255 is 7% of the light), so the dark levels sat close
// together as light, and a camera's blur mixes light. With the header's second flag set, the levels are the
// numbers in SHADES below instead: level L of n gives sinh(1.2 L / n) / sinh(1.2) of full light, which is even
// steps of light opened up a little at the bright end, where a camera's noise and its squeezing of highlights
// are worse. The tool writes these; the reader reads both.
// N = 3m x (data cells) bits in all. K = 8 floor(N r / 256) of them are the message: the payload, its CRC-32,
// then zeros. The other N - K are LDPC parity. Coded bit j is XORed with a scrambling bit and put in slot
// perm[j]; slot s is bit s % 3m of data cell floor(s / 3m).
// A MARKER (optional; the first of the header's three spare bits says it is there). The live camera in the
// reader only notices QR codes, so a dense code can carry a very small one in its middle to be noticed by:
// a white square 27 cells a side in the centre of the data square (starting at cell floor((n - 27) / 2) each
// way), with a version 1 QR code, one module to a cell, 3 cells in from its edges. Its text is `miniapp:*`
// and the CRC-16 of the payload as four capital hex digits. The cells under it are neither pilots nor data:
// both lists simply leave them out. A code needs a data square of 60 cells or more to carry one. The reader
// takes a still when it sees the marker, and reads the code from that.
// Every "random" choice comes from xorshift32 (see rng) with a fixed seed, so reader and writer agree.
'use strict';
const zlib = require('zlib');

const RINGS = 4, PILOT = 4, HEADER_BITS = 48, MARK = 27, MARK_MIN = 60, MARK_START = 'miniapp:*';
const SEED_PILOT = 0x9E3779B9, SEED_PERM = 0x85EBCA6B, SEED_SCRAMBLE = 0xC2B2AE35, SEED_LDPC = 0x27D4EB2F;
const COLUMN_WEIGHT = 3;
// The numbers a screen is given for each level when the levels are spaced by light (see the notes above), by m.
const SHADES = [null, [0, 255], [0, 142, 202, 255], [0, 95, 132, 161, 186, 209, 232, 255], [0, 65, 92, 112, 128, 142, 156, 168, 179, 191, 202, 212, 223, 234, 244, 255]];
const shades = (m, light) => light ? SHADES[m] : Array.from({ length: 1 << m }, (_, level) => Math.round(255 * level / ((1 << m) - 1)));
// How much light a screen gives for each number from 0 to 255 (the sRGB curve), with full light as 255.
const LIGHT = Float64Array.from({ length: 256 }, (_, v) => { const s = v / 255; return 255 * (s <= .04045 ? s / 12.92 : ((s + .055) / 1.055) ** 2.4); });
// Each number as itself, for measuring a picture in its own numbers (see "Two ways to undo the blur" below).
const PLAIN = Float64Array.from({ length: 256 }, (_, v) => v);

// xorshift32. below(k) is floor(x k / 2^32), exact in a double for k below 2^21 (in Swift: (UInt64(x) * UInt64(k)) >> 32).
const rng = seed => { let s = seed >>> 0 || 1; return () => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; s >>>= 0; return s; }; };
const below = (next, k) => Math.floor(next() / 4294967296 * k);
const shuffled = (array, seed) => {
  const next = rng(seed);
  for (let i = array.length - 1; i > 0; i--) { const j = below(next, i + 1), t = array[i]; array[i] = array[j]; array[j] = t; }
  return array;
};
const crc16 = bytes => { let c = 0xFFFF; for (const b of bytes) { c ^= b << 8; for (let i = 0; i < 8; i++) c = c & 0x8000 ? (c << 1 ^ 0x1021) & 0xFFFF : c << 1; } return c; };
const crc32 = bytes => zlib.crc32 ? zlib.crc32(bytes) >>> 0 : (() => { let c = 0xFFFFFFFF; for (const b of bytes) { c ^= b; for (let i = 0; i < 8; i++) c = c & 1 ? 0xEDB88320 ^ c >>> 1 : c >>> 1; } return (c ^ 0xFFFFFFFF) >>> 0; })();

// ---------- the shape of a code ----------
// Everything about a code with data side n, m bits a channel and rate r/32 that both ends must agree on.
const plans = new Map();
// Is cell (x, y) of an n-cell data square under the marker?
const underMark = (n, x, y) => { const a = (n - MARK) >> 1; return x >= a && x < a + MARK && y >= a && y < a + MARK; };
const plan = (n, m, r, marker = false) => {
  const key = n + '/' + m + '/' + r + (marker ? '/m' : '');
  if (plans.has(key)) return plans.get(key);
  const T = n + 2 * RINGS, pilots = [], cells = [];
  for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (!marker || !underMark(n, x, y)) (y % PILOT === 0 && x % PILOT === 0 ? pilots : cells).push((y + RINGS) * T + x + RINGS);
  const N = cells.length * 3 * m, K = Math.floor(N * r / 256) * 8, levels = 1 << m;
  const next = rng(SEED_PILOT), pilotLevels = new Uint8Array(pilots.length * 3);
  for (let i = 0; i < pilotLevels.length; i++) pilotLevels[i] = below(next, levels);
  const p = { n, m, r, T, marker, pilots, cells, N, K, levels, pilotLevels, capacity: K / 8 - 4 };
  plans.set(key, p);
  return p;
};
// The slow parts of a plan, made when first needed.
const perm = p => p.perm || (p.perm = shuffled(Uint32Array.from({ length: p.N }, (_, i) => i), SEED_PERM ^ p.N));
const scramble = p => { if (!p.scramble) { const next = rng(SEED_SCRAMBLE ^ p.N); p.scramble = Uint8Array.from({ length: p.N }, () => next() >>> 31); } return p.scramble; };

// ---------- the LDPC code ----------
// N bits, the first K the message. There are M = N - K checks. Message bit k is in COLUMN_WEIGHT checks:
// a list of 3K check numbers, i % M for i = 0 .. 3K-1, is shuffled, and bit k takes entries 3k, 3k+1, 3k+2
// (one that repeats an earlier one of the same bit is stepped on by 1, modulo M, until it does not).
// Parity bit i is in check i and check i + 1, so the parity is a running XOR and encoding takes no matrix work.
const ldpc = (N, K) => {
  const M = N - K, of = shuffled(Uint32Array.from({ length: K * COLUMN_WEIGHT }, (_, i) => i % M), SEED_LDPC ^ N ^ Math.imul(K, 31));
  for (let k = 0; k < K; k++) for (let a = 1; a < COLUMN_WEIGHT; a++) {
    const at = k * COLUMN_WEIGHT + a;
    for (let b = 0; b < a; b++) if (of[at] === of[at - a + b]) { of[at] = (of[at] + 1) % M; b = -1; }
  }
  // The same thing by check: which bits each check covers.
  const start = new Uint32Array(M + 1);
  for (const c of of) start[c + 1]++;
  for (let i = 0; i < M; i++) start[i + 1] += start[i] + (i ? 2 : 1);
  const bits = new Uint32Array(start[M]), fill = start.slice(0, M);
  for (let k = 0; k < K; k++) for (let a = 0; a < COLUMN_WEIGHT; a++) bits[fill[of[k * COLUMN_WEIGHT + a]]++] = k;
  for (let i = 0; i < M; i++) { if (i) bits[fill[i]++] = K + i - 1; bits[fill[i]++] = K + i; }
  return { N, K, M, of, start, bits };
};
const codeOf = p => p.code || (p.code = ldpc(p.N, p.K));
const ldpcEncode = (code, word) => { // word: N bits with the message in the first K; fills in the rest
  const { K, M, of } = code, sums = new Uint8Array(M);
  for (let k = 0; k < K; k++) if (word[k]) for (let a = 0; a < COLUMN_WEIGHT; a++) sums[of[k * COLUMN_WEIGHT + a]] ^= 1;
  for (let i = 0, run = 0; i < M; i++) word[K + i] = run ^= sums[i];
  return word;
};
// phi(x) = -log(tanh(x / 2)), which the decoder needs for every bit of every check: a table of it for x from 0 to
// 32 in steps of 1/256, each taken at its middle. phi undoes itself, so the one table serves both ways.
const PHI_STEPS = 256, PHI = Float32Array.from({ length: 32 * PHI_STEPS }, (_, i) => -Math.log(Math.tanh((i + .5) / (2 * PHI_STEPS))));
// Layered sum-product. llr[j] > 0 means bit j is probably 0. Returns the bits, whether every check holds, and how
// many do not.
//
// Each check tells each of its bits what the others add up to, and how surely. Working that out exactly takes phi
// of each bit. The decoder this replaced (min-sum) took the least sure of the other bits at four fifths of its
// word instead, which is quicker and nearly as good when most bits are clear. A phone's picture is not like that:
// its red and blue bits are little better than a coin toss, and there the short cut needed the picture to carry
// far more than the code's rate asks for.
//
// The count of checks that fail falls fast when the decoder is getting there, and creeps when it is working
// through a hard word. When 20 rounds have not taken a thousandth off it, the decoder is going nowhere and stops.
const ldpcDecode = (code, llr, rounds = 100) => {
  const { N, M, start, bits } = code, post = Float32Array.from(llr), msg = new Float32Array(bits.length), out = new Uint8Array(N);
  const failed = new Float64Array(Math.max(1, rounds)), last = PHI.length - 1;
  let ok = false, round = 0, failing = M;
  for (; round < rounds && !ok && !(round > 20 && failed[round - 1] > .999 * failed[round - 21]); round++) {
    for (let i = 0; i < M; i++) {
      // phi of each bit as it stands without this check's last word, and their sum.
      let total = 0, sign = 0;
      for (let e = start[i]; e < start[i + 1]; e++) {
        const b = bits[e], q = Math.fround(post[b] - msg[e]);
        post[b] = q;
        if (q < 0) sign ^= 1;
        const part = PHI[Math.min(last, Math.trunc(Math.abs(q) * PHI_STEPS))];
        msg[e] = part; total += part;
      }
      // To each bit: phi of the sum over the others, which is how sure they are together. Below the table's first
      // step, phi(x) is -log(x / 2) to a hair.
      for (let e = start[i]; e < start[i + 1]; e++) {
        const b = bits[e], q = post[b], others = total - msg[e];
        const size = others * PHI_STEPS >= 1 ? PHI[Math.min(last, Math.trunc(others * PHI_STEPS))] : Math.fround(Math.min(30, -Math.log(Math.max(others, 1e-13) / 2)));
        const m = (q < 0 ? 1 : 0) ^ sign ? -size : size;
        msg[e] = m; post[b] = q + m;
      }
    }
    failing = 0;
    for (let i = 0; i < M; i++) { let x = 0; for (let e = start[i]; e < start[i + 1]; e++) x ^= post[bits[e]] < 0 ? 1 : 0; failing += x; }
    ok = failing === 0; failed[round] = failing;
  }
  for (let j = 0; j < N; j++) out[j] = post[j] < 0 ? 1 : 0;
  return { bits: out, ok, rounds: round, failing };
};

// ---------- writing ----------
const grayToLevel = g => g ^ g >> 1 ^ g >> 2 ^ g >> 3;
const markerText = bytes => MARK_START + crc16(bytes).toString(16).toUpperCase().padStart(4, '0');
const headerBits = (m, r, length, marker, light) => {
  const b = Buffer.from([m << 4 | r >> 1, (r & 1) << 7 | (marker ? 0x40 : 0) | (light ? 0x20 : 0) | length >> 16, length >> 8 & 255, length & 255]), c = crc16(b);
  const all = [...b, c >> 8, c & 255], bits = [];
  for (const byte of all) for (let i = 7; i >= 0; i--) bits.push(byte >> i & 1);
  return bits;
};
// The cells of the header ring, clockwise from (3,3).
const ring = (T, k) => {
  const a = k, b = T - 1 - k, out = [];
  for (let x = a; x < b; x++) out.push(a * T + x);
  for (let y = a; y < b; y++) out.push(y * T + b);
  for (let x = b; x > a; x--) out.push(b * T + x);
  for (let y = b; y > a; y--) out.push(y * T + a);
  return out;
};
const rates = m => { const out = []; for (let r = 4; r <= 30; r++) out.push(r); return out; };

// bytes -> { T, rgb } where rgb is T x T x 3 bytes. Options: n (data side), bits (per channel: 1, 2, 3 or 4),
// rate (r of r/32; left out, the lowest that fits, which is the most forgiving), marker (true for a small QR
// code in the middle that the reader's live camera can notice), light (false for levels evenly spaced as
// numbers, the way the first dense codes were made).
const encode = (bytes, { n = 177, bits: m = 2, rate, marker = false, light = true } = {}) => {
  if (marker && n < MARK_MIN) throw new Error(`A ${n}-cell code is too small to carry a marker.`);
  if (rate === undefined) rate = rates(m).find(r => plan(n, m, r, marker).capacity >= bytes.length);
  if (rate === undefined || plan(n, m, rate, marker).capacity < bytes.length) throw new Error(`Too big: ${bytes.length} bytes, and a ${n}-cell code at ${3 * m} bits a cell holds ${plan(n, m, 30, marker).capacity} at most.`);
  const p = plan(n, m, rate, marker), { T, N, K, levels } = p, rgb = new Uint8Array(T * T * 3);
  const paint = (cell, r, g, b) => { rgb[cell * 3] = r; rgb[cell * 3 + 1] = g; rgb[cell * 3 + 2] = b; };
  for (let y = 0; y < T; y++) for (let x = 0; x < T; x++) {
    const k = Math.min(x, y, T - 1 - x, T - 1 - y), v = k < 2 || (k === 2 && (x + y) % 2 === 0) ? 0 : 255;
    paint(y * T + x, v, v, v);
  }
  const head = headerBits(m, rate, bytes.length, marker, light), path = ring(T, 3);
  for (let i = 0; i + 1 < path.length; i += 2) {
    const v = head[(i >> 1) % HEADER_BITS] ? 255 : 0;
    paint(path[i], v, v, v); paint(path[i + 1], 255 - v, 255 - v, 255 - v);
  }
  const table = shades(m, light), shade = level => table[level];
  p.pilots.forEach((cell, i) => paint(cell, shade(p.pilotLevels[i * 3]), shade(p.pilotLevels[i * 3 + 1]), shade(p.pilotLevels[i * 3 + 2])));
  // The message, its check, zeros; then parity; then scrambled into its slots.
  const word = new Uint8Array(N), body = Buffer.alloc(bytes.length + 4);
  Buffer.from(bytes).copy(body); body.writeUInt32BE(crc32(Buffer.from(bytes)), bytes.length);
  for (let i = 0; i < body.length * 8; i++) word[i] = body[i >> 3] >> (7 - (i & 7)) & 1;
  ldpcEncode(codeOf(p), word);
  const to = perm(p), flip = scramble(p), slots = new Uint8Array(N);
  for (let j = 0; j < N; j++) slots[to[j]] = word[j] ^ flip[j];
  p.cells.forEach((cell, i) => {
    for (let c = 0; c < 3; c++) {
      let g = 0; for (let b = 0; b < m; b++) g = g << 1 | slots[(i * 3 + c) * m + b];
      rgb[cell * 3 + c] = shade(grayToLevel(g));
    }
  });
  if (marker) {
    const a = ((n - MARK) >> 1) + RINGS, qr = require('qrcode').create(markerText(bytes), { errorCorrectionLevel: 'M', version: 1 }).modules;
    for (let y = 0; y < MARK; y++) for (let x = 0; x < MARK; x++) {
      const v = x >= 3 && y >= 3 && x < 3 + qr.size && y < 3 + qr.size && qr.get(y - 3, x - 3) ? 0 : 255;
      paint((a + y) * T + a + x, v, v, v);
    }
  }
  return { T, n, bits: m, rate, marker, light, rgb, capacity: p.capacity, word };
};
// A PNG of a code, `scale` pixels to a cell with `margin` white cells round it.
const png = ({ T, rgb }, { scale = 4, margin = 4 } = {}) => {
  const side = (T + margin * 2) * scale, rows = Buffer.alloc(side * (side * 3 + 1), 255);
  for (let y = 0; y < side; y++) {
    rows[y * (side * 3 + 1)] = 0;
    const cy = (y / scale | 0) - margin; if (cy < 0 || cy >= T) continue;
    for (let x = 0; x < side; x++) {
      const cx = (x / scale | 0) - margin; if (cx < 0 || cx >= T) continue;
      const at = y * (side * 3 + 1) + 1 + x * 3, from = (cy * T + cx) * 3;
      rows[at] = rgb[from]; rows[at + 1] = rgb[from + 1]; rows[at + 2] = rgb[from + 2];
    }
  }
  return require('./color.js').pngOf(side, side, rows);
};

// ---------- small linear algebra ----------
// Solves A x = b for symmetric positive A (n x n, row-major, changed in place) by elimination. b may hold several columns.
const solve = (A, b, n, cols = 1) => {
  for (let i = 0; i < n; i++) {
    let best = i; for (let j = i + 1; j < n; j++) if (Math.abs(A[j * n + i]) > Math.abs(A[best * n + i])) best = j;
    if (best !== i) { for (let k = 0; k < n; k++) { const t = A[i * n + k]; A[i * n + k] = A[best * n + k]; A[best * n + k] = t; } for (let k = 0; k < cols; k++) { const t = b[i * cols + k]; b[i * cols + k] = b[best * cols + k]; b[best * cols + k] = t; } }
    const d = A[i * n + i] || 1e-12;
    for (let j = i + 1; j < n; j++) {
      const f = A[j * n + i] / d; if (!f) continue;
      for (let k = i; k < n; k++) A[j * n + k] -= f * A[i * n + k];
      for (let k = 0; k < cols; k++) b[j * cols + k] -= f * b[i * cols + k];
    }
  }
  for (let i = n - 1; i >= 0; i--) for (let k = 0; k < cols; k++) {
    let s = b[i * cols + k]; for (let j = i + 1; j < n; j++) s -= A[i * n + j] * b[j * cols + k];
    b[i * cols + k] = s / (A[i * n + i] || 1e-12);
  }
  return b;
};
// The 3x3 matrix taking the unit square's corners to four points (clockwise from the top left).
const homography = pts => {
  const A = new Float64Array(64), b = new Float64Array(8), from = [[0, 0], [1, 0], [1, 1], [0, 1]];
  for (let i = 0; i < 4; i++) {
    const [u, v] = from[i], [x, y] = pts[i];
    A.set([u, v, 1, 0, 0, 0, -u * x, -v * x], i * 16); b[i * 2] = x;
    A.set([0, 0, 0, u, v, 1, -u * y, -v * y], i * 16 + 8); b[i * 2 + 1] = y;
  }
  // not symmetric, but solve() pivots, so it serves
  return [...solve(A, b, 8), 1];
};

// ---------- finding the code in a photo ----------
// img: w x h x 3 bytes. Returns the four corners of the frame's outer edge, clockwise, to a fraction of a pixel.
// A real photo has other dark things in it (the edge of the screen, a keyboard), so `rank` asks for the
// frame made from the dark blob with the rank-th biggest bounding box: the reader tries the first few.
// The edge is looked for in light, not in the numbers of the picture. A blurred edge is half way up in light
// where the edge really is, and well to the dark side of that in numbers; found by numbers, a soft picture's
// frame came out too small, and every cell near the rim was read a little off its place.
// A pixel counts as part of the frame when its brightest colour gives less than this share of the light that
// the picture's bright parts give. The first share is right for a sharp picture. In a soft one the white either
// side of a thin frame leaks into it, so when nothing found that way reads as a code, the search is run again
// with the second, which lets more through (and more of what is round the code, which is why it is second).
const CANDIDATES = 6, DARKS = [.13, .25];
const locate = (img, w, h, rank = 0, share = DARKS[0]) => {
  const top = new Uint8Array(w * h), grey = new Float32Array(w * h), hist = new Uint32Array(256);
  for (let i = 0; i < w * h; i++) {
    const r = img[i * 3], g = img[i * 3 + 1], b = img[i * 3 + 2];
    top[i] = Math.max(r, g, b); grey[i] = (LIGHT[r] + LIGHT[g] + LIGHT[b]) / 3; hist[top[i]]++;
  }
  let bright = 255; for (let seen = 0; bright > 0 && (seen += hist[bright]) < w * h * .1; bright--);
  let dark = 0; while (dark < 255 && LIGHT[dark] < share * LIGHT[bright]) dark++;
  const label = new Int32Array(w * h), stack = new Int32Array(w * h);
  // The frame is the dark blob with the biggest bounding box.
  let best = null, id = 0; const blobs = [];
  for (let s = 0; s < w * h; s++) {
    if (label[s] || top[s] >= dark) continue;
    id++; let sp = 0, x0 = w, x1 = 0, y0 = h, y1 = 0, count = 0; stack[sp++] = s; label[s] = id;
    while (sp) {
      const at = stack[--sp], x = at % w, y = at / w | 0; count++;
      if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
      if (x > 0 && !label[at - 1] && top[at - 1] < dark) { label[at - 1] = id; stack[sp++] = at - 1; }
      if (x < w - 1 && !label[at + 1] && top[at + 1] < dark) { label[at + 1] = id; stack[sp++] = at + 1; }
      if (y > 0 && !label[at - w] && top[at - w] < dark) { label[at - w] = id; stack[sp++] = at - w; }
      if (y < h - 1 && !label[at + w] && top[at + w] < dark) { label[at + w] = id; stack[sp++] = at + w; }
    }
    const area = (x1 - x0) * (y1 - y0);
    if (area >= 400) blobs.push({ id, area, count });
  }
  best = blobs.sort((p, q) => q.area - p.area || p.id - q.id)[rank];
  if (!best) return null;
  // Its four corners: the point furthest from its middle, the point furthest from that, and the furthest either side of the line between.
  let cx = 0, cy = 0;
  for (let i = 0; i < w * h; i++) if (label[i] === best.id) { cx += i % w; cy += i / w | 0; }
  cx /= best.count; cy /= best.count;
  const furthest = score => { let top = -Infinity, at = 0; for (let i = 0; i < w * h; i++) if (label[i] === best.id) { const s = score(i % w, i / w | 0); if (s > top) { top = s; at = i; } } return [at % w, at / w | 0]; };
  const a = furthest((x, y) => (x - cx) ** 2 + (y - cy) ** 2), c = furthest((x, y) => (x - a[0]) ** 2 + (y - a[1]) ** 2);
  const side = (x, y) => (c[0] - a[0]) * (y - a[1]) - (c[1] - a[1]) * (x - a[0]);
  const b = furthest(side), d = furthest((x, y) => -side(x, y));
  const mx = (a[0] + b[0] + c[0] + d[0]) / 4, my = (a[1] + b[1] + c[1] + d[1]) / 4;
  let rough = [a, b, c, d].sort((p, q) => Math.atan2(p[1] - my, p[0] - mx) - Math.atan2(q[1] - my, q[0] - mx));
  // Sharpen each side: find where the picture crosses from white to black along many short lines across it, and fit a straight line.
  const at = (x, y) => {
    if (x < 0 || y < 0 || x >= w - 1 || y >= h - 1) return 255;
    const xi = x | 0, yi = y | 0, fx = x - xi, fy = y - yi, i = yi * w + xi;
    return (grey[i] * (1 - fx) + grey[i + 1] * fx) * (1 - fy) + (grey[i + w] * (1 - fx) + grey[i + w + 1] * fx) * fy;
  };
  for (let pass = 0; pass < 2; pass++) {
    const lines = [];
    for (let k = 0; k < 4; k++) {
      const P = rough[k], Q = rough[(k + 1) % 4], len = Math.hypot(Q[0] - P[0], Q[1] - P[1]), dx = (Q[0] - P[0]) / len, dy = (Q[1] - P[1]) / len;
      const nx = dy, ny = -dx, reach = pass ? Math.max(3, len * .008) : Math.max(5, len * .015), pts = [];
      for (let t = len * .05; t < len * .95; t += 2) {
        const px = P[0] + dx * t, py = P[1] + dy * t; let lo = 255, hi = 0; const f = [];
        for (let s = -reach; s <= reach; s += .5) { const v = at(px + nx * s, py + ny * s); f.push(v); if (v < lo) lo = v; if (v > hi) hi = v; }
        if (hi - lo < 25) continue;
        const mid = (lo + hi) / 2;
        for (let i = f.length - 1; i > 0; i--) if (f[i] >= mid && f[i - 1] < mid) { const s = -reach + (i - (f[i] - mid) / (f[i] - f[i - 1])) * .5; pts.push([px + nx * s, py + ny * s]); break; }
      }
      if (pts.length < 8) return null;
      // a line through the points, twice, dropping the ones that sit off it
      let keep = pts, line;
      for (let round = 0; round < 3; round++) {
        let sx = 0, sy = 0; for (const p of keep) { sx += p[0]; sy += p[1]; } sx /= keep.length; sy /= keep.length;
        let xx = 0, xy = 0, yy = 0; for (const p of keep) { xx += (p[0] - sx) ** 2; xy += (p[0] - sx) * (p[1] - sy); yy += (p[1] - sy) ** 2; }
        const angle = Math.atan2(2 * xy, xx - yy) / 2, ux = Math.cos(angle), uy = Math.sin(angle);
        line = [sx, sy, ux, uy];
        const off = keep.map(p => Math.abs((p[0] - sx) * uy - (p[1] - sy) * ux)), limit = Math.max(.3, 2.5 * [...off].sort((p, q) => p - q)[off.length >> 1]);
        keep = keep.filter((p, i) => off[i] <= limit);
        if (keep.length < 8) return null;
      }
      lines.push(line);
    }
    rough = lines.map((l, k) => { // where side k-1 meets side k
      const m = lines[(k + 3) % 4], det = l[2] * m[3] - l[3] * m[2], t = ((m[0] - l[0]) * m[3] - (m[1] - l[1]) * m[2]) / det;
      return [l[0] + l[2] * t, l[1] + l[3] * t];
    });
  }
  return rough;
};

// The light of the photo at each cell of a T x T code whose corners are known, for red, green and blue (0 to 255):
// the mean of sub x sub points spread over the cell, 4 x 4 for small cells and up to 6 x 6 for big ones. It is
// the light that is averaged, not the picture's numbers, because that is what a lens's blur averaged. With
// `numbers` it is the picture's numbers that are averaged instead (see "Two ways to undo the blur" below).
const sample = (img, w, h, corners, T, sub, span = 1, numbers = false) => {
  const H = homography(corners), out = new Float32Array(T * T * 3), tone = numbers ? PLAIN : LIGHT;
  if (!sub) sub = Math.min(6, Math.max(4, Math.ceil(Math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]) / T / 1.5)));
  for (let y = 0; y < T; y++) for (let x = 0; x < T; x++) for (let sy = 0; sy < sub; sy++) for (let sx = 0; sx < sub; sx++) {
    const u = (x + .5 + ((sx + .5) / sub - .5) * span) / T, v = (y + .5 + ((sy + .5) / sub - .5) * span) / T, d = H[6] * u + H[7] * v + 1;
    const px = Math.min(w - 1.001, Math.max(0, (H[0] * u + H[1] * v + H[2]) / d)), py = Math.min(h - 1.001, Math.max(0, (H[3] * u + H[4] * v + H[5]) / d));
    const xi = px | 0, yi = py | 0, fx = px - xi, fy = py - yi, i = (yi * w + xi) * 3, o = (y * T + x) * 3, k = 1 / (sub * sub);
    for (let c = 0; c < 3; c++) out[o + c] += k * ((tone[img[i + c]] * (1 - fx) + tone[img[i + 3 + c]] * fx) * (1 - fy) + (tone[img[i + w * 3 + c]] * (1 - fx) + tone[img[i + w * 3 + 3 + c]] * fx) * fy);
  }
  return out;
};
// How many cells across the code is: the T whose timing ring shows the strongest black-white beat.
const cellsAcross = (img, w, h, corners) => {
  const H = homography(corners), V = LIGHT;
  const grey = (u, v) => {
    const d = H[6] * u + H[7] * v + 1, px = Math.min(w - 1.001, Math.max(0, (H[0] * u + H[1] * v + H[2]) / d)), py = Math.min(h - 1.001, Math.max(0, (H[3] * u + H[4] * v + H[5]) / d));
    const xi = px | 0, yi = py | 0, fx = px - xi, fy = py - yi, i = (yi * w + xi) * 3;
    let s = 0; for (let c = 0; c < 3; c++) s += (V[img[i + c]] * (1 - fx) + V[img[i + 3 + c]] * fx) * (1 - fy) + (V[img[i + w * 3 + c]] * (1 - fx) + V[img[i + w * 3 + 3 + c]] * fx) * fy;
    return s;
  };
  const size = Math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]);
  let best = 0, top = 0;
  for (let T = 24; T <= Math.min(520, size / 1.2); T++) {
    let sum = 0, count = 0;
    for (const cell of ring(T, 2)) { const x = cell % T, y = cell / T | 0; sum += ((x + y) % 2 ? 1 : -1) * grey((x + .5) / T, (y + .5) / T); count++; }
    const score = Math.abs(sum) / Math.sqrt(count);
    if (score > top) { top = score; best = T; }
  }
  return best;
};

// ---------- reading ----------
// The header, from samples of a T x T code, trying the four ways up. Returns { turn, m, r, length, marker, light } or null.
const readHeader = (S, T) => {
  const path = ring(T, 3);
  for (let turn = 0; turn < 4; turn++) {
    const sums = new Float64Array(HEADER_BITS);
    for (let i = 0; i + 1 < path.length; i += 2) {
      const a = turned(path[i], T, turn) * 3, b = turned(path[i + 1], T, turn) * 3;
      sums[(i >> 1) % HEADER_BITS] += S[a] + S[a + 1] + S[a + 2] - S[b] - S[b + 1] - S[b + 2];
    }
    const bytes = Buffer.alloc(6); sums.forEach((s, i) => { if (s > 0) bytes[i >> 3] |= 128 >> (i & 7); });
    if (crc16(bytes.subarray(0, 4)) !== bytes.readUInt16BE(4)) continue;
    const m = bytes[0] >> 4, r = (bytes[0] & 15) << 1 | bytes[1] >> 7, length = (bytes[1] & 15) << 16 | bytes[2] << 8 | bytes[3];
    if (m < 1 || m > 4 || r < 1 || bytes[1] & 0x10) continue;
    return { turn, m, r, length, marker: !!(bytes[1] & 0x40), light: !!(bytes[1] & 0x20) };
  }
  return null;
};
// Where cell `cell` of the code is in the samples when the photo is `turn` quarter turns round.
const turned = (cell, T, turn) => {
  let x = cell % T, y = cell / T | 0;
  for (let i = 0; i < turn; i++) { const t = x; x = T - 1 - y; y = t; }
  return y * T + x;
};

// Two ways to undo the blur. A lens blurs light, so the first reader measured the cells as light and undid the
// blur there. But a phone then works on its picture: it smooths the colour (the two differences between the
// colours' numbers) and leaves the brightness sharp, and it does that to the picture's numbers, which are not
// light (a number half way up is about a fifth of the light). No sum of light undoes a smoothing of numbers, and
// that is what left red and blue rough on a real phone while green was fine. So the cells are measured both
// ways, as light and as numbers, and the equaliser is fitted to each. The cells of known colour say which way
// carries more (see `carries` below), that way is tried first, and the other one only if it does not read.

// True when a picture that carries this many hundredths of each bit could be read at rate r of 32. r of every 32
// bits are the message, so the picture must carry at least that share of each bit, and no pretend photo has read
// with less than 8 hundredths more. The figure comes from the cells the fit was made on, which flatters it, so
// this errs towards trying.
const couldRead = (carries, r, over = 4) => carries * 32 >= r * 100 + over * 32, AT_ONCE = 12;

// Samples (T x T x 3 floats, any scale, the right way up) -> { bytes (null if they can't be read without doubt),
// scatter, carries }. The samples are light, or the picture's numbers when `numbers` says so. `scatter` is how
// far the known cells fall from their strengths before any mending, for red, green and blue, in hundredths of
// the gap between two strengths. It is no guide to a poor picture: once cells can't be told apart the fit pulls
// them all to the middle and the scatter falls again. `carries` is the guide there: how many hundredths of each
// bit the known cells say the picture carries. With `measure`, those two are all that is worked out.
// Options: taps (side of the equaliser's window in cells), rounds (LDPC, the most in one try), passes (the most tries).
// Each try after the first is trained on every cell with the last try's best guess. After the second, only a near miss
// gets a third, with no more than 4 in 100 of the checks failing, and after that only a nearer one, with no more than 1
// in 100: on pretend photos a big code that three tries had not read was hardly ever read by more, and a small one with
// a few stubborn bits left often was.
const attempt = (S, T, head, { taps = 5, rounds = 100, passes = 6, stats, numbers = false, measure = false } = {}) => {
  const n = T - 2 * RINGS, { m, r, length } = head, marker = !!head.marker;
  if (marker && n < MARK_MIN) throw new Error('The header does not make sense.');
  const p = plan(n, m, r, marker), { levels, N, K } = p;
  if (length > p.capacity || K <= 0) throw new Error('The header does not make sense.');
  // 1. Even out the light. The data is as good as random, so near any spot its mean and its spread tell the
  //    black level and the gain there. Both are fitted as smooth surfaces (quadratic in x and y), per colour.
  const Z = new Float32Array(S.length), basis = (x, y) => { const u = x / T * 2 - 1, v = y / T * 2 - 1; return [1, u, v, u * u, u * v, v * v]; };
  for (let c = 0; c < 3; c++) {
    const fit = value => {
      const A = new Float64Array(36), b = new Float64Array(6);
      for (let y = RINGS; y < T - RINGS; y++) for (let x = RINGS; x < T - RINGS; x++) {
        if (marker && underMark(n, x - RINGS, y - RINGS)) continue; // black and white, not data: it would skew the fit
        const f = basis(x, y), v = value(x, y);
        for (let i = 0; i < 6; i++) { b[i] += f[i] * v; for (let j = 0; j < 6; j++) A[i * 6 + j] += f[i] * f[j]; }
      }
      const k = solve(A, b, 6);
      return (x, y) => { const f = basis(x, y); let s = 0; for (let i = 0; i < 6; i++) s += k[i] * f[i]; return s; };
    };
    const mean = fit((x, y) => S[(y * T + x) * 3 + c]), spread = fit((x, y) => (S[(y * T + x) * 3 + c] - mean(x, y)) ** 2);
    for (let y = 0; y < T; y++) for (let x = 0; x < T; x++) Z[(y * T + x) * 3 + c] = (S[(y * T + x) * 3 + c] - mean(x, y)) / Math.sqrt(Math.max(spread(x, y), 1e-6));
  }
  // 2. The equaliser. The light a cell was sent as is taken to be a weighted sum of the light seen in the taps x
  //    taps cells round it, in all three colours, plus a constant. The weights are whatever fits the known cells
  //    best (least squares): that undoes blur, colour mixing and the camera's sharpening in one go. A lens's
  //    blur adds light to light and a phone's smoothing of colour adds number to number, so the cells and what
  //    they are fitted to are both light or both numbers.
  const half = taps >> 1, P = taps * taps * 3 + 1, offsets = [];
  for (let dy = -half; dy <= half; dy++) for (let dx = -half; dx <= half; dx++) offsets.push((dy * T + dx) * 3);
  const table = shades(m, head.light), row = new Float64Array(P), target = l => (numbers ? table[l] : LIGHT[table[l]]) / 255 - .5;
  const features = cell => { let k = 0; for (const o of offsets) { const at = cell * 3 + o; row[k++] = Z[at]; row[k++] = Z[at + 1]; row[k++] = Z[at + 2]; } row[k] = 1; };
  const to = perm(p), flip = scramble(p), code = codeOf(p), known = (length + 4) * 8;
  const E = new Float32Array(p.cells.length * 3), llr = new Float32Array(N);
  let trainCells = p.pilots, trainLevels = p.pilotLevels, result = null, scatter = [], carries = 0;
  for (let pass = 0; pass < Math.max(1, passes); pass++) {
    const A = new Float64Array(P * P), B = new Float64Array(P * 3);
    trainCells.forEach((cell, i) => {
      features(cell);
      for (let a = 0; a < P; a++) { const v = row[a]; if (!v) continue; for (let b = a; b < P; b++) A[a * P + b] += v * row[b]; for (let c = 0; c < 3; c++) B[a * 3 + c] += v * target(trainLevels[i * 3 + c]); }
    });
    for (let a = 0; a < P; a++) { for (let b = 0; b < a; b++) A[a * P + b] = A[b * P + a]; A[a * P + a] += 1e-6 * trainCells.length; }
    const W = solve(A, B, P, 3);
    const out = (cell, into, at) => { features(cell); for (let c = 0; c < 3; c++) { let s = 0; for (let a = 0; a < P; a++) s += row[a] * W[a * 3 + c]; into[at + c] = s; } };
    // 3. Where each level really lands, and how much the cells scatter round it, from the known cells again.
    const sum = new Float64Array(3 * levels), sq = new Float64Array(3 * levels), count = new Float64Array(3 * levels), e = new Float32Array(3);
    trainCells.forEach((cell, i) => { out(cell, e, 0); for (let c = 0; c < 3; c++) { const l = trainLevels[i * 3 + c], k = c * levels + l; sum[k] += e[c]; sq[k] += e[c] * e[c]; count[k]++; } });
    const centre = new Float64Array(3 * levels), spread = new Float64Array(3 * levels), noise = new Float64Array(3);
    for (let c = 0; c < 3; c++) {
      let within = 0;
      for (let l = 0; l < levels; l++) { const k = c * levels + l; centre[k] = count[k] > 3 ? sum[k] / count[k] : target(l); spread[k] = sq[k] - 2 * centre[k] * sum[k] + count[k] * centre[k] * centre[k]; within += spread[k]; }
      // The fit flatters itself on the cells it was fitted to; this puts that back.
      const back = (1 + P / trainCells.length) / Math.max(1, trainCells.length - P - levels) * trainCells.length;
      noise[c] = Math.max(1e-5, within / trainCells.length * back);
      // Each level scatters by its own amount (the brightest is squeezed when the camera lets in too much
      // light), so each gets its own figure, pulled towards the shared one where few cells show the level.
      for (let l = 0; l < levels; l++) { const k = c * levels + l; spread[k] = Math.max(1e-5, (spread[k] * back + 8 * noise[c]) / (count[k] + 8)); }
    }
    // 4. Soft decisions: for each bit, the log of how much likelier 0 is than 1.
    const like = new Float64Array(levels), slot = new Float32Array(N);
    // The soft decision for each bit of colour c of a cell seen as v.
    const soft = (v, c, each) => {
      let top = -Infinity;
      for (let l = 0; l < levels; l++) { const k = c * levels + l; like[l] = -((v - centre[k]) ** 2) / (2 * spread[k]) - .5 * Math.log(spread[k]); if (like[l] > top) top = like[l]; }
      for (let b = 0; b < m; b++) {
        let zero = 0, one = 0;
        for (let g = 0; g < levels; g++) { const w = Math.exp(like[grayToLevel(g)] - top); g >> (m - 1 - b) & 1 ? one += w : zero += w; }
        each(b, Math.max(-30, Math.min(30, Math.log((zero + 1e-30) / (one + 1e-30)))));
      }
    };
    if (pass === 0) {
      scatter = Array.from(noise, v => Math.min(999, Math.round(Math.sqrt(v) * (levels - 1) * 100)));
      // How much of each bit the picture carries, by the cells of known colour: 1 for a bit that comes out right
      // and sure, 0 for a coin toss, less for one that is sure and wrong.
      let held = 0; const grayOf = []; for (let g = 0; g < levels; g++) grayOf[grayToLevel(g)] = g;
      p.pilots.forEach((cell, i) => {
        out(cell, e, 0);
        const seen = [e[0], e[1], e[2]];
        for (let c = 0; c < 3; c++) { const g = grayOf[p.pilotLevels[i * 3 + c]]; soft(seen[c], c, (b, sure) => { held += 1 - Math.log2(1 + Math.exp(g >> (m - 1 - b) & 1 ? sure : -sure)); }); }
      });
      carries = Math.max(0, Math.min(100, Math.round(100 * held / Math.max(1, p.pilots.length * 3 * m))));
      if (stats) Object.assign(stats, { scatter, carries });
    }
    if (measure) break;
    p.cells.forEach((cell, i) => {
      out(cell, E, i * 3);
      for (let c = 0; c < 3; c++) soft(E[i * 3 + c], c, (b, sure) => { slot[(i * 3 + c) * m + b] = sure; });
    });
    for (let j = 0; j < N; j++) llr[j] = j >= known && j < K ? 40 : flip[j] ? -slot[to[j]] : slot[to[j]];
    const found = ldpcDecode(code, llr, rounds);
    if (stats) { stats.passes = pass + 1; stats.rounds = found.rounds; stats.noise = Array.from(noise); if (stats.truth) { let wrong = 0; for (let j = 0; j < N; j++) if ((llr[j] < 0 ? 1 : 0) !== stats.truth[j]) wrong++; (stats.rawErrors = stats.rawErrors || []).push(wrong / N); } }
    if (found.ok) {
      const body = Buffer.alloc(length + 4);
      for (let i = 0; i < body.length * 8; i++) if (found.bits[i]) body[i >> 3] |= 128 >> (i & 7);
      if (crc32(body.subarray(0, length)) === body.readUInt32BE(length)) { result = body.subarray(0, length); break; }
    }
    if (pass + 1 === passes || (pass > 0 && found.failing * (pass === 1 ? 25 : 100) > code.M)) break;
    // Not yet. Train again on every cell, using this attempt's best guess at each: far more cells to learn from,
    // and most guesses are right even when the whole did not decode.
    const guess = new Uint8Array(N); for (let j = 0; j < N; j++) guess[to[j]] = found.bits[j] ^ flip[j];
    const all = p.pilots.concat(p.cells), allLevels = new Uint8Array(all.length * 3); allLevels.set(p.pilotLevels);
    p.cells.forEach((cell, i) => { for (let c = 0; c < 3; c++) { let g = 0; for (let b = 0; b < m; b++) g = g << 1 | guess[(i * 3 + c) * m + b]; allLevels[(p.pilots.length + i) * 3 + c] = grayToLevel(g); } });
    trainCells = all; trainLevels = allLevels;
  }
  return { bytes: result, scatter, carries };
};

// Samples of light (T x T x 3 floats, any scale, the right way up) -> bytes, or throws.
const decodeSamples = (S, T, head, options = {}) => {
  const { bytes } = attempt(S, T, head, options);
  if (!bytes) throw new Error('Could not read the code.');
  return bytes;
};

// A photo (w x h x 3 bytes) -> bytes. Throws if no code is found or it cannot be read without doubt.
const decodePhoto = (img, w, h, options = {}) => {
  let corners = options.corners, T, raw, head, framed = false;
  const upright = from => {
    const S = new Float32Array(from.length);
    for (let cell = 0; cell < T * T; cell++) { const at = turned(cell, T, head.turn) * 3; S[cell * 3] = from[at]; S[cell * 3 + 1] = from[at + 1]; S[cell * 3 + 2] = from[at + 2]; }
    return S;
  };
  for (const share of DARKS) {
    for (let rank = 0; rank < CANDIDATES && !head; rank++) {
      if (!options.corners) corners = locate(img, w, h, rank, share);
      if (corners) {
        framed = true;
        T = cellsAcross(img, w, h, corners);
        if (T) { raw = sample(img, w, h, corners, T, options.sub, options.span); head = readHeader(raw, T); }
      }
      if (options.corners) break;
    }
    if (head || options.corners) break;
  }
  if (!head) throw new Error(framed ? 'Found a frame but no header.' : 'No code found.');
  if (options.stats) Object.assign(options.stats, { T, head, corners });
  // The cells measured both ways (see "Two ways to undo the blur"). The way the known cells say carries more is
  // tried first, and the other if that does not read. A way that carries too little to read is not tried.
  const ways = [{ way: 'light', cells: upright(raw) }, { way: 'numbers', cells: upright(sample(img, w, h, corners, T, options.sub, options.span, true)) }];
  const promise = ways.map(({ way, cells }) => attempt(cells, T, head, { ...options, stats: undefined, numbers: way === 'numbers', measure: true }));
  const order = promise[1].carries > promise[0].carries ? [1, 0] : [0, 1];
  if (options.stats) Object.assign(options.stats, { way: ways[order[0]].way, carries: promise[order[0]].carries, scatter: promise[order[0]].scatter });
  let beaten = -1;
  for (const index of order) {
    const carried = promise[index].carries;
    if (!couldRead(carried, head.r)) continue;
    // A way that carries no more than one that has just failed is only worth the sums if it should read at once.
    if (!couldRead(carried, head.r, AT_ONCE) && carried <= beaten) continue;
    const { way, cells } = ways[index], stats = options.stats ? {} : undefined, found = attempt(cells, T, head, { ...options, stats, numbers: way === 'numbers' });
    if (found.bytes) { if (options.stats) Object.assign(options.stats, stats, { way, carries: found.carries, scatter: found.scatter }); return found.bytes; }
    if (options.stats && index === order[0]) Object.assign(options.stats, stats);
    beaten = Math.max(beaten, carried);
  }
  throw new Error('Could not read the code.');
};

Object.assign(exports, { MARK_START, markerText, encode, png, decodePhoto, decodeSamples, attempt, couldRead, AT_ONCE, locate, sample, cellsAcross, readHeader, plan, perm, scramble, codeOf, ldpcEncode, ldpcDecode, rng, below, crc32 });

if (require.main === module) {
  const fs = require('fs'), [verb, file, out, ...rest] = process.argv.slice(2), opt = name => { const i = rest.indexOf('--' + name); return i < 0 ? undefined : +rest[i + 1]; };
  if (verb !== 'encode' || !out) { console.error('node tools/dense.js encode <file> <out.png> [--n 177] [--bits 2] [--rate 16] [--scale 4]'); process.exit(1); }
  const code = encode(fs.readFileSync(file), { n: opt('n') || 177, bits: opt('bits') || 2, rate: opt('rate') });
  fs.writeFileSync(out, png(code, { scale: opt('scale') || 4 }));
  console.log(`${out}: ${code.T} cells a side, ${code.bits * 3} bits a cell, rate ${code.rate}/32, room for ${code.capacity} bytes`);
}

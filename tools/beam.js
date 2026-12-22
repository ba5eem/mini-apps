// An animated code: colour codes shown one after another, for a nano app too big for one code.
// An experiment, and for screens only.
//
// The packed app from tools/pack.js is cut into blocks. Every frame is three ordinary QR codes on top of each
// other in cyan, magenta and yellow (see tools/color.js), and each of the three carries one packet by itself:
//
//   miniapp:/ + the packing alphabet's text for these bytes:
//   2 bytes  which app this is (a CRC-16 of the packed app)
//   3 bytes  how long the packed app is
//   3 bytes  the packet's number
//   n bytes  a block, or several blocks XORed together
//   2 bytes  a CRC-16 of everything before
//
// Packets numbered below the block count hold that one block. Every later packet holds a different mix of
// about half the blocks, picked by a random-number maker both sides run from the packet's number. So the
// reader needs no particular packets and no order: any set a little bigger than the block count will do,
// and a frame or a colour it failed to read costs nothing but time. The reader's side is
// reader/MiniReader/Beam.swift, so change both together.
const QR = require('qrcode'), zlib = require('zlib'), { read, write, check } = require('./pack');
const PREFIX = 'miniapp:', START = PREFIX + '/';
exports.START = START;
// Every frame is this QR version: 65 squares across, the size a real iPhone has read as a colour code
// with the least trouble. A bigger version carries more in each frame and is harder to read from video.
const VERSION = 12;
exports.VERSION = VERSION;

// Which blocks a packet holds. Change this and Beam.blocks(seed:count:) in the reader together.
const blocks = (seed, count) => {
  if (seed < count) return [seed];
  const out = [];
  let s = seed | 0;
  for (let i = 0; i < count; i++) {
    s = s + 0x6D2B79F5 | 0;
    let t = Math.imul(s ^ s >>> 15, 1 | s);
    t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
    if ((t ^ t >>> 14) & 1) out.push(i);
  }
  return out.length ? out : [seed % count];
};
exports.blocks = blocks;

// The most bytes of app one packet can carry and still fit a code of this version.
const room = (() => {
  const fits = n => { try { QR.create(START + write(Buffer.alloc(n + 10, 255)), { errorCorrectionLevel: 'L', version: VERSION }); return true; } catch (e) { return false; } };
  let n = 2; while (fits(n + 2)) n += 2;
  return n;
})();
exports.room = room;

// Everything needed to make packets for a packed app.
exports.stream = text => {
  if (!text.startsWith(PREFIX)) throw new Error('Not a packed app.');
  const bytes = read(text.slice(PREFIX.length)), count = Math.ceil(bytes.length / room);
  const block = i => { const b = Buffer.alloc(room); bytes.copy(b, 0, i * room, (i + 1) * room); return b; };
  const head = Buffer.concat([check(bytes), Buffer.from([bytes.length >> 16, bytes.length >> 8 & 255, bytes.length & 255])]);
  const packet = seed => {
    const mix = Buffer.alloc(room);
    for (const i of blocks(seed, count)) { const b = block(i); for (let k = 0; k < room; k++) mix[k] ^= b[k]; }
    const body = Buffer.concat([head, Buffer.from([seed >> 16, seed >> 8 & 255, seed & 255]), mix]);
    return START + write(Buffer.concat([body, check(body)]));
  };
  // Enough frames that any one of the three colours, read alone, is enough, with a wide margin.
  return { bytes: bytes.length, count, packet, frames: count + 20 };
};

// One frame: three packets as three codes of the same size, the way tools/color.js lays out a colour code.
exports.frame = (stream, f) => {
  const codes = [0, 1, 2].map(i => QR.create(stream.packet(f * 3 + i), { errorCorrectionLevel: 'L', version: VERSION }).modules);
  return { n: codes[0].size, codes: codes.map(c => c.data) };
};

// What the reader does: takes packets in any order, and hands back the packed app once it has enough.
// It keeps one row for each block it can already get at, and solves them all at the end.
exports.collector = () => {
  let id, length, size, count, rows = [], have = 0;
  const seen = new Set();
  return {
    get progress() { return count ? have / count : 0; },
    add(text) {
      if (!text.startsWith(START)) return false;
      let bytes; try { bytes = read(text.slice(START.length)); } catch (e) { return false; }
      if (bytes.length < 12 || !check(bytes.subarray(0, -2)).equals(bytes.subarray(-2))) return false;
      const stream = bytes.readUInt16BE(0), total = bytes.readUIntBE(2, 3), seed = bytes.readUIntBE(5, 3), payload = Buffer.from(bytes.subarray(8, -2));
      if (id === undefined) { id = stream; length = total; size = payload.length; count = Math.ceil(length / size); }
      if (stream !== id || total !== length || payload.length !== size || have === count || seen.has(seed)) return false;
      seen.add(seed);
      const mix = new Uint8Array(count); for (const i of blocks(seed, count)) mix[i] = 1;
      for (let i = 0; i < count; i++) {
        if (!mix[i]) continue;
        const row = rows[i];
        if (!row) { rows[i] = { mix, payload }; have++; return true; }
        for (let k = i; k < count; k++) mix[k] ^= row.mix[k];
        for (let k = 0; k < size; k++) payload[k] ^= row.payload[k];
      }
      return false;
    },
    // The packed app as text, or undefined while blocks are still missing.
    text() {
      if (!count || have < count) return;
      const solved = [];
      for (let i = count - 1; i >= 0; i--) {
        const p = Buffer.from(rows[i].payload);
        for (let k = i + 1; k < count; k++) if (rows[i].mix[k]) for (let b = 0; b < size; b++) p[b] ^= solved[k][b];
        solved[i] = p;
      }
      return PREFIX + write(Buffer.concat(solved).subarray(0, length));
    },
  };
};

// Every frame in one PNG picture, `across` frames to a row, one pixel to a square, each with `margin`
// white squares around it. The page draws one frame of it at a time.
exports.sheet = (frames, { margin = 2, across = 10 } = {}) => {
  const side = frames[0].n + margin * 2, w = side * across, h = side * Math.ceil(frames.length / across), rows = Buffer.alloc(h * (w * 3 + 1), 255);
  for (let y = 0; y < h; y++) rows[y * (w * 3 + 1)] = 0;
  frames.forEach(({ n, codes }, f) => {
    const left = (f % across) * side + margin, top = (f / across | 0) * side + margin;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) {
      const at = (top + y) * (w * 3 + 1) + 1 + (left + x) * 3;
      // Each ink takes away one colour of light: cyan red, magenta green, yellow blue.
      if (codes[1][y * n + x]) rows[at] = 0;
      if (codes[0][y * n + x]) rows[at + 1] = 0;
      if (codes[2][y * n + x]) rows[at + 2] = 0;
    }
  });
  return { side, across, png: require('./color').pngOf(w, h, rows) };
};

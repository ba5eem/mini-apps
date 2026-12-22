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
const QR = require('qrcode'), zlib = require('zlib'), { read, write, check, BEAM_LIMIT, FILE_LIMIT, FILE_UNPACKED_LIMIT } = require('./pack');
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

// A file is sent the same way, with one bit to say so: the top bit of the three length bytes. A reader from
// before files reads that as a length far over its limit and leaves the packet alone.
const FILE = 1 << 23;

// The most bytes one packet can carry and still fit a code of this version.
const rooms = {};
const roomOf = version => {
  if (rooms[version]) return rooms[version];
  const fits = n => { try { QR.create(START + write(Buffer.alloc(n + 10, 255)), { errorCorrectionLevel: 'L', version }); return true; } catch (e) { return false; } };
  // Whole pairs of bytes only: each pair is three characters.
  let low = 1, high = 2000;
  while (low < high) { const mid = low + high + 1 >> 1; fits(mid * 2) ? low = mid : high = mid - 1; }
  return rooms[version] = low * 2;
};
exports.roomOf = roomOf;
const room = roomOf(VERSION);
exports.room = room;

// Where each chunk starts, and after the last one, the block count. Up to 1,024 blocks are one chunk, which is
// every moving code made before files. More are cut into chunks of about 512, the same size to within one,
// so the reader's sums stay small however big the file is. Change this and Beam.chunks(count:) together.
const chunks = count => {
  const c = count > 1024 ? Math.ceil(count / 512) : 1;
  return Array.from({ length: c + 1 }, (_, i) => Math.floor(i * count / c));
};
exports.chunks = chunks;

// Everything needed to make packets for these bytes. Packet number s belongs to chunk s mod C, where C is
// how many chunks there are, and in that chunk it is packet s ÷ C, rounded down: one block of the chunk while
// that is below the chunk's size, and a mix of about half its blocks after. So counting s up by one visits
// every chunk in turn.
const streamOf = (bytes, { file = false, room: size = room } = {}) => {
  const count = Math.ceil(bytes.length / size), starts = chunks(count), c = starts.length - 1, stated = bytes.length | (file ? FILE : 0);
  const head = Buffer.concat([check(bytes), Buffer.from([stated >> 16, stated >> 8 & 255, stated & 255])]);
  const packet = seed => {
    const chunk = seed % c, start = starts[chunk], mix = Buffer.alloc(size);
    for (const i of blocks(Math.floor(seed / c), starts[chunk + 1] - start)) {
      const at = (start + i) * size, end = Math.min(at + size, bytes.length);
      for (let k = at; k < end; k++) mix[k - at] ^= bytes[k];
    }
    const body = Buffer.concat([head, Buffer.from([seed >> 16, seed >> 8 & 255, seed & 255]), mix]);
    return START + write(Buffer.concat([body, check(body)]));
  };
  // Enough frames that any one of the three colours, read alone, is enough, with a wide margin.
  return { bytes: bytes.length, count, chunks: c, packet, frames: count + 20 };
};
// For a packed app.
exports.stream = text => {
  if (!text.startsWith(PREFIX)) throw new Error('Not a packed app.');
  return streamOf(read(text.slice(PREFIX.length)));
};

// What is sent for a file: a header, then the file, squeezed with deflate when that makes it smaller.
//
//   1 byte    1, the header's version
//   1 byte    1 if the file was squeezed, 0 if it is sent as it is
//   32 bytes  the SHA-256 fingerprint of the file before squeezing
//   4 bytes   the file's length before squeezing
//   1 byte    how many bytes the name takes, 200 at most
//             the name, then the file
//
// The reader undoes it in BeamFile in reader/MiniReader/Beam.swift, and the sender page makes the same
// bytes in tools/site/send-core.js.
const NAME = 200;
// A name that is too long loses the end of its first part, and keeps its ending (.pdf and the like).
const cut = name => {
  const ending = (name.match(/\.[^.]{1,16}$/) || [''])[0], first = [...name.slice(0, name.length - ending.length)];
  while (Buffer.byteLength(first.join('') + ending) > NAME) first.pop();
  return Buffer.from(first.join('') + ending);
};
exports.fileBytes = ({ name, data }, { squeeze = true } = {}) => {
  const small = squeeze ? zlib.deflateRawSync(data, { level: 9 }) : data, squeezed = small.length < data.length, called = cut(String(name));
  const head = Buffer.alloc(39);
  head[0] = 1; head[1] = squeezed ? 1 : 0;
  require('crypto').createHash('sha256').update(data).digest().copy(head, 2);
  head.writeUInt32BE(data.length, 34); head[38] = called.length;
  return Buffer.concat([head, called, squeezed ? small : data]);
};
exports.fileStream = (file, { room: size = room, squeeze = true } = {}) => {
  const bytes = exports.fileBytes(file, { squeeze });
  if (bytes.length > FILE_LIMIT) throw new Error(`Too big: ${bytes.length} bytes to send, the limit is ${FILE_LIMIT}.`);
  return streamOf(bytes, { file: true, room: size });
};
// A name is only ever a name: no folders, nothing unseen, no dots in front.
const clean = name => name.replace(/[\u0000-\u001F\u007F]/g, '').split(/[\\/]/).pop().replace(/^\.+/, '') || 'file';
// The file back from what was sent, or an error if the header and the file don't agree.
exports.openFile = bytes => {
  const bad = () => { throw new Error('The file did not arrive whole.'); };
  if (bytes.length < 39 || bytes[0] !== 1 || bytes[1] > 1 || bytes[38] > NAME || bytes.length < 39 + bytes[38]) bad();
  const length = bytes.readUInt32BE(34), body = bytes.subarray(39 + bytes[38]);
  if (length > FILE_UNPACKED_LIMIT) bad();
  let data = body;
  if (bytes[1]) try { data = zlib.inflateRawSync(body, { maxOutputLength: Math.max(1, length) }); } catch (e) { bad(); }
  const sha = require('crypto').createHash('sha256').update(data).digest();
  if (data.length !== length || !sha.equals(bytes.subarray(2, 34))) bad();
  return { name: clean(bytes.subarray(39, 39 + bytes[38]).toString()), data: Buffer.from(data), sha };
};

// One frame: three packets as three codes of the same size, the way tools/color.js lays out a colour code.
exports.frame = (stream, f) => {
  const codes = [0, 1, 2].map(i => QR.create(stream.packet(f * 3 + i), { errorCorrectionLevel: 'L', version: VERSION }).modules);
  return { n: codes[0].size, codes: codes.map(c => c.data) };
};

// What the reader does: takes packets in any order, and hands back what was sent once it has enough.
// For each chunk it keeps one row for each block it can already get at, and solves them all at the end.
exports.collector = () => {
  let id, stated, file, length, size, count, parts, have = 0;
  return {
    get progress() { return count ? have / count : 0; },
    get done() { return !!count && have === count; },
    // True once the first packet has said this is a file and not a nano app.
    get file() { return !!file; },
    add(text) {
      if (!text.startsWith(START)) return false;
      let bytes; try { bytes = read(text.slice(START.length)); } catch (e) { return false; }
      if (bytes.length < 12 || !check(bytes.subarray(0, -2)).equals(bytes.subarray(-2))) return false;
      const stream = bytes.readUInt16BE(0), total = bytes.readUIntBE(2, 3), seed = bytes.readUIntBE(5, 3), payload = Buffer.from(bytes.subarray(8, -2));
      if (id === undefined) {
        const n = total & FILE - 1;
        if (!n || n > (total & FILE ? FILE_LIMIT : BEAM_LIMIT)) return false;
        id = stream; stated = total; file = total & FILE; length = n; size = payload.length; count = Math.ceil(length / size);
        const starts = chunks(count);
        parts = starts.slice(1).map((end, i) => ({ start: starts[i], n: end - starts[i], rows: [], seen: new Set() }));
      }
      if (stream !== id || total !== stated || payload.length !== size) return false;
      const part = parts[seed % parts.length], local = Math.floor(seed / parts.length), { n, rows } = part;
      if (part.seen.has(local)) return false;
      part.seen.add(local);
      const mix = new Uint8Array(n); for (const i of blocks(local, n)) mix[i] = 1;
      for (let i = 0; i < n; i++) {
        if (!mix[i]) continue;
        const row = rows[i];
        if (!row) { rows[i] = { mix, payload }; have++; return true; }
        for (let k = i; k < n; k++) mix[k] ^= row.mix[k];
        for (let k = 0; k < size; k++) payload[k] ^= row.payload[k];
      }
      return false;
    },
    // Everything that was sent, or undefined while blocks are still missing.
    bytes() {
      if (!count || have < count) return;
      const out = Buffer.alloc(count * size);
      for (const { start, n, rows } of parts) for (let i = n - 1; i >= 0; i--) {
        const at = (start + i) * size;
        rows[i].payload.copy(out, at);
        for (let k = i + 1; k < n; k++) if (rows[i].mix[k]) { const from = (start + k) * size; for (let b = 0; b < size; b++) out[at + b] ^= out[from + b]; }
      }
      return out.subarray(0, length);
    },
    // A nano app as its packed text. A file has no such text: open what bytes() gives with openFile.
    text() {
      const bytes = file ? undefined : this.bytes();
      return bytes && PREFIX + write(bytes);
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

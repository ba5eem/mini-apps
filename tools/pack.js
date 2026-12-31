// Turns an HTML page into the text that goes inside a Mini Reader QR code or link.
// The page is squeezed with Brotli, two check bytes are added, and the bytes are written with the 41 characters
// below. A QR code stores those in 5.5 bits each, where ordinary text takes 8, so the code comes out smaller.
// The reader does the reverse in reader/MiniReader/MiniApp.swift.
const zlib = require('zlib'), B = zlib.constants;
const PREFIX = 'miniapp:', ABC = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ$*+-.';
const LIMIT = 2854; // the most bytes that fit in the biggest QR code, written this way
exports.LIMIT = LIMIT;

// CRC-16/CCITT of the page, so a damaged code is noticed instead of run.
const check = bytes => {
  let c = 0xFFFF;
  for (const b of bytes) { c ^= b << 8; for (let i = 0; i < 8; i++) c = c & 0x8000 ? (c << 1 ^ 0x1021) & 0xFFFF : c << 1; }
  return Buffer.from([c >> 8, c & 255]);
};
// Two bytes become three characters, lowest first. A last odd byte becomes two.
// The final character is never the full stop, which some apps drop from the end of a link.
const write = bytes => {
  let out = '';
  for (let i = 0; i < bytes.length; i += 2) {
    const pair = i + 1 < bytes.length;
    let n = pair ? bytes[i] << 8 | bytes[i + 1] : bytes[i];
    for (let k = pair ? 3 : 2; k--; n = n / 41 | 0) out += ABC[n % 41];
  }
  return out;
};
const read = text => {
  const v = [...text].map(c => ABC.indexOf(c)), out = [];
  if (!v.length || v.includes(-1) || v.length % 3 === 1) throw new Error('Not a packed app.');
  for (let i = 0; i < v.length; i += 3) {
    const pair = i + 2 < v.length, n = v[i] + v[i + 1] * 41 + (pair ? v[i + 2] * 1681 : 0);
    if (n > (pair ? 65535 : 255)) throw new Error('Not a packed app.');
    pair ? out.push(n >> 8, n & 255) : out.push(n);
  }
  return Buffer.from(out);
};

// The page squeezed, with its check bytes, written as text. It still has to fit in a code.
const squeeze = (html, limit) => {
  const page = Buffer.from(html.trim());
  const small = zlib.brotliCompressSync(page, { params: { [B.BROTLI_PARAM_QUALITY]: 11, [B.BROTLI_PARAM_SIZE_HINT]: page.length } });
  const bytes = Buffer.concat([small, check(page)]);
  if (bytes.length > limit) throw new Error(`Too big: ${bytes.length} bytes, the limit is ${limit}.`);
  // The reader gives a page this much room to unpack into (see unpacked() in MiniApp.swift).
  if (page.length >= 1 << 18) throw new Error(`Too big: the page is ${page.length} bytes before packing, and the reader stops at ${1 << 18}.`);
  return PREFIX + write(bytes);
};
exports.write = write; exports.read = read; exports.check = check;
exports.pack = html => squeeze(html, LIMIT);
// The same text for a colour code (tools/color.js), which holds three times as much.
const COLOR_LIMIT = 8578;
exports.COLOR_LIMIT = COLOR_LIMIT;
exports.packColor = html => squeeze(html, COLOR_LIMIT);
// And for an animated code (tools/beam.js), which is as many colour codes as it takes, shown one after another.
// The limit is a choice, not a wall: at this size the animation is about a minute long.
const BEAM_LIMIT = 100000;
exports.BEAM_LIMIT = BEAM_LIMIT;
exports.packBeam = html => squeeze(html, BEAM_LIMIT);
// A file sent by moving code (tools/beam.js) may take up this many bytes, its header counted, and unpack to
// this many. BeamCollector and BeamFile in the reader have the same numbers.
exports.FILE_LIMIT = 5000000;
exports.FILE_UNPACKED_LIMIT = 25000000;
// How many bytes a packed app takes up in its code.
exports.size = text => { const n = text.length - PREFIX.length; return (n / 3 | 0) * 2 + (n % 3 ? 1 : 0); };
exports.unpack = text => {
  if (!text.startsWith(PREFIX)) throw new Error('Not a packed app.');
  const bytes = read(text.slice(PREFIX.length)), page = zlib.brotliDecompressSync(bytes.subarray(0, -2));
  if (!check(page).equals(bytes.subarray(-2))) throw new Error('The packed app is damaged.');
  return page.toString();
};

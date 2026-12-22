// The sender page's packet maker: the same packets tools/beam.js makes for a file, made in the browser.
// tools/send-test.js checks the two against each other, so change them together, and BeamFile and
// BeamCollector in the reader with them.
(function (root) {
  'use strict';
  const QRMake = typeof module !== 'undefined' && module.exports ? require('./qr-make') : root.QRMake;
  const ABC = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ$*+-.', START = 'miniapp:/';
  // The top bit of a packet's three length bytes says "this is a file".
  // A file may take 5,000,000 bytes to send, and be 25,000,000 before squeezing: the numbers in tools/pack.js.
  const FILE = 1 << 23, FILE_LIMIT = 5000000, UNPACKED_LIMIT = 25000000, NAME = 200;

  // CRC-16/CCITT of the first `end` bytes.
  const check = (bytes, end) => {
    let c = 0xFFFF;
    for (let i = 0; i < end; i++) { c ^= bytes[i] << 8; for (let k = 0; k < 8; k++) c = c & 0x8000 ? (c << 1 ^ 0x1021) & 0xFFFF : c << 1; }
    return c;
  };
  // Bytes as text in the packing alphabet: two bytes become three characters, lowest first.
  const write = bytes => {
    const codes = [];
    for (let i = 0; i < bytes.length; i += 2) {
      const pair = i + 1 < bytes.length;
      let n = pair ? bytes[i] << 8 | bytes[i + 1] : bytes[i];
      for (let k = pair ? 3 : 2; k--; n = n / 41 | 0) codes.push(ABC.charCodeAt(n % 41));
    }
    let out = '';
    for (let i = 0; i < codes.length; i += 8192) out += String.fromCharCode.apply(null, codes.slice(i, i + 8192));
    return out;
  };
  // Which blocks of its chunk a packet holds.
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
  // Where each chunk starts: one chunk up to 1,024 blocks, and chunks of about 512 over that.
  const chunks = count => {
    const c = count > 1024 ? Math.ceil(count / 512) : 1, out = [];
    for (let i = 0; i <= c; i++) out.push(Math.floor(i * count / c));
    return out;
  };
  // The most bytes of the file one packet can carry in a code of this version.
  const rooms = {};
  const roomOf = version => {
    if (rooms[version]) return rooms[version];
    const fits = n => QRMake.fits(START + '0'.repeat((n + 10) / 2 * 3), version);
    let low = 1, high = 2000;
    while (low < high) { const mid = low + high + 1 >> 1; fits(mid * 2) ? low = mid : high = mid - 1; }
    return rooms[version] = low * 2;
  };

  // SHA-256, for a browser that keeps its own from a page opened from the disk.
  const K = new Uint32Array(64);
  for (let n = 2, i = 0; i < 64; n++) { let prime = true; for (let d = 2; d * d <= n; d++) if (n % d === 0) { prime = false; break; } if (prime) K[i++] = Math.cbrt(n) % 1 * 4294967296; }
  const sha256 = bytes => {
    const h = Uint32Array.of(0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19);
    const length = bytes.length, padded = new Uint8Array((length + 9 + 63 >> 6) << 6), w = new Uint32Array(64);
    padded.set(bytes); padded[length] = 128;
    const view = new DataView(padded.buffer);
    view.setUint32(padded.length - 8, length / 536870912); view.setUint32(padded.length - 4, length * 8 >>> 0);
    const turn = (x, n) => x >>> n | x << 32 - n;
    for (let at = 0; at < padded.length; at += 64) {
      for (let i = 0; i < 16; i++) w[i] = view.getUint32(at + i * 4);
      for (let i = 16; i < 64; i++) w[i] = (turn(w[i - 2], 17) ^ turn(w[i - 2], 19) ^ w[i - 2] >>> 10) + w[i - 7] + (turn(w[i - 15], 7) ^ turn(w[i - 15], 18) ^ w[i - 15] >>> 3) + w[i - 16];
      let [a, b, c, d, e, f, g, hh] = h;
      for (let i = 0; i < 64; i++) {
        const t1 = hh + (turn(e, 6) ^ turn(e, 11) ^ turn(e, 25)) + (e & f ^ ~e & g) + K[i] + w[i] | 0, t2 = (turn(a, 2) ^ turn(a, 13) ^ turn(a, 22)) + (a & b ^ a & c ^ b & c) | 0;
        hh = g; g = f; f = e; e = d + t1 | 0; d = c; c = b; b = a; a = t1 + t2 | 0;
      }
      h[0] += a; h[1] += b; h[2] += c; h[3] += d; h[4] += e; h[5] += f; h[6] += g; h[7] += hh;
    }
    const out = new Uint8Array(32), o = new DataView(out.buffer);
    h.forEach((x, i) => o.setUint32(i * 4, x));
    return out;
  };

  // A name that is too long loses the end of its first part and keeps its ending (.pdf and the like).
  const cut = name => {
    const utf8 = new TextEncoder(), ending = (name.match(/\.[^.]{1,16}$/) || [''])[0], first = Array.from(name.slice(0, name.length - ending.length));
    while (utf8.encode(first.join('') + ending).length > NAME) first.pop();
    return utf8.encode(first.join('') + ending);
  };
  // What is sent for a file: the header, then the file, squeezed if `small` (the file put through
  // deflate) is given and is smaller. `sha` is the file's SHA-256.
  const fileBytes = (name, data, small, sha) => {
    const squeezed = !!small && small.length < data.length, body = squeezed ? small : data, called = cut(String(name));
    const out = new Uint8Array(39 + called.length + body.length);
    out[0] = 1; out[1] = squeezed ? 1 : 0;
    out.set(sha, 2);
    new DataView(out.buffer).setUint32(34, data.length);
    out[38] = called.length;
    out.set(called, 39); out.set(body, 39 + called.length);
    return out;
  };

  // Everything needed to make packets for these bytes, `room` of them in a packet. Packet number s belongs
  // to chunk s mod C and is packet s ÷ C of it, rounded down.
  const stream = (bytes, room) => {
    if (bytes.length > FILE_LIMIT) throw new Error('Too big.');
    const count = Math.ceil(bytes.length / room), starts = chunks(count), c = starts.length - 1, stated = bytes.length | FILE, id = check(bytes, bytes.length);
    const packet = seed => {
      const chunk = seed % c, start = starts[chunk], body = new Uint8Array(room + 10);
      body[0] = id >> 8; body[1] = id & 255;
      body[2] = stated >> 16; body[3] = stated >> 8 & 255; body[4] = stated & 255;
      body[5] = seed >> 16; body[6] = seed >> 8 & 255; body[7] = seed & 255;
      for (const i of blocks(Math.floor(seed / c), starts[chunk + 1] - start)) {
        const at = (start + i) * room, end = Math.min(at + room, bytes.length);
        for (let k = at; k < end; k++) body[8 + k - at] ^= bytes[k];
      }
      const sum = check(body, room + 8);
      body[room + 8] = sum >> 8; body[room + 9] = sum & 255;
      return START + write(body);
    };
    return { bytes: bytes.length, count, chunks: c, packet };
  };

  const api = { START, FILE_LIMIT, UNPACKED_LIMIT, roomOf, sha256, fileBytes, stream };
  if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.SendCore = api;
})(this);

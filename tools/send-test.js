// Tests for sending a file by moving code (docs/moving-code-megabytes-design.md): the packets and the sums in
// tools/beam.js, the QR maker and the packet maker the sender page carries, and the page itself in a test browser.
//
//   node tools/send-test.js            everything (the page tests need Playwright)
//   node tools/send-test.js --quick    without the biggest files and without the browser
const crypto = require('crypto'), zlib = require('zlib'), fs = require('fs'), path = require('path');
const beam = require('./beam'), pack = require('./pack');
const quick = process.argv.includes('--quick');
const problems = [];
let ran = 0;
const test = (name, fn) => { ran++; try { fn(); } catch (e) { problems.push(`${name}: ${e.message}`); } };
const ok = (yes, what) => { if (!yes) throw new Error(what); };
const same = (a, b, what) => ok(Buffer.compare(Buffer.from(a), Buffer.from(b)) === 0, what);
const throws = (fn, what) => { let threw = false; try { fn(); } catch (e) { threw = true; } ok(threw, what); };
const sha = b => crypto.createHash('sha256').update(b).digest();

// The same "random" bytes every run, so a failure can be had again.
const maker = seed => () => (seed = seed + 0x6D2B79F5 | 0, ((seed ^ seed >>> 15) * (1 | seed) >>> 0) / 4294967296);
const noise = (n, seed = 1) => { const r = maker(seed), b = Buffer.alloc(n); for (let i = 0; i < n; i++) b[i] = r() * 256; return b; };
// What a packet says about itself, read without the collector.
const fields = text => {
  const b = pack.read(text.slice(beam.START.length));
  return { stream: b.readUInt16BE(0), length: b.readUIntBE(2, 3), seed: b.readUIntBE(5, 3), payload: b.subarray(8, -2) };
};
// Sends a stream to a collector the way a phone would see it: starting anywhere, three packets in ten never
// read, and the rest in a muddled order. Returns how many packets were sent.
const send = (stream, got, { loss = 0.3, seed = 7 } = {}) => {
  const r = maker(seed);
  let next = r() * 5000 | 0, sent = 0;
  while (!got.done) {
    const batch = [];
    for (let i = 0; i < 50; i++, next++, sent++) if (r() >= loss) batch.push(stream.packet(next));
    for (let i = batch.length - 1; i > 0; i--) { const j = r() * (i + 1) | 0; [batch[i], batch[j]] = [batch[j], batch[i]]; }
    for (const p of batch) got.add(p);
    ok(sent < stream.count * 6 + 4000, `not whole after ${sent} packets for ${stream.count} blocks`);
  }
  return sent;
};

// ---- Moving codes made before this change are made the same way now.
test('an old moving code is made as before', () => {
  const fixed = Buffer.alloc(5000); for (let i = 0; i < 5000; i++) fixed[i] = (i * i * 31 + 7 * i + 3) % 251;
  const s = beam.stream('miniapp:' + pack.write(fixed)), h = crypto.createHash('sha256');
  for (let i = 0; i < 60; i++) h.update(s.packet(i));
  ok(s.count === 15, `15 blocks expected, got ${s.count}`);
  // Taken from tools/beam.js as it stood on 22 December 2026, before files and chunks.
  ok(h.digest('hex') === '248bcfce41f016181bafa42b718fa20fe41efd262f1f229ac5ebdf9e976e5aab', 'the packets have changed');
});

// ---- Chunks.
test('up to 1,024 blocks is one chunk', () => {
  for (const k of [1, 2, 500, 1024]) same(Uint32Array.from(beam.chunks(k)), Uint32Array.from([0, k]), `${k} blocks`);
});
test('more than 1,024 blocks is cut into chunks of about 512, the same size to within one', () => {
  for (const k of [1025, 1056, 2472, 8929, 14881]) {
    const starts = beam.chunks(k), c = starts.length - 1, sizes = starts.slice(1).map((s, i) => s - starts[i]);
    ok(c === Math.ceil(k / 512), `${k} blocks: ${c} chunks`);
    ok(starts[0] === 0 && starts[c] === k, `${k} blocks: the chunks don't cover it`);
    ok(Math.max(...sizes) - Math.min(...sizes) <= 1, `${k} blocks: sizes ${Math.min(...sizes)} to ${Math.max(...sizes)}`);
    starts.forEach((s, i) => ok(s === Math.floor(i * k / c), `${k} blocks: chunk ${i} starts at ${s}`));
  }
});
test('counting packets up visits every chunk in turn, and the first ones are plain blocks', () => {
  const data = noise(2100, 3), stream = beam.fileStream({ name: 'a.bin', data }, { room: 2 }), sent = beam.fileBytes({ name: 'a.bin', data });
  const starts = beam.chunks(stream.count), c = starts.length - 1;
  ok(stream.count > 1024 && c === 3 && stream.chunks === 3, `${stream.count} blocks in ${c} chunks`);
  for (let s = 0; s < 900; s++) {
    const at = (starts[s % c] + Math.floor(s / c)) * 2;
    same(fields(stream.packet(s)).payload, sent.subarray(at, at + 2), `packet ${s}`);
  }
});
test('a later packet mixes blocks of its own chunk only', () => {
  const data = noise(2100, 4), stream = beam.fileStream({ name: 'a.bin', data }, { room: 2 }), sent = beam.fileBytes({ name: 'a.bin', data });
  const starts = beam.chunks(stream.count), c = starts.length - 1;
  for (const s of [c * 600, c * 600 + 1, c * 70000 + 2, 16777215]) {
    const chunk = s % c, n = starts[chunk + 1] - starts[chunk], mix = Buffer.alloc(2);
    for (const i of beam.blocks(Math.floor(s / c), n)) { const at = (starts[chunk] + i) * 2; mix[0] ^= sent[at]; mix[1] ^= sent[at + 1] || 0; }
    same(fields(stream.packet(s)).payload, mix, `packet ${s}`);
  }
});

// ---- The mark that says "a file".
test('a file\'s packets carry the mark, and a nano app\'s do not', () => {
  const f = fields(beam.fileStream({ name: 'n.txt', data: Buffer.from('hello') }).packet(0));
  ok(f.length >= 1 << 23, 'no mark on a file');
  ok((f.length & 0x7FFFFF) === beam.fileBytes({ name: 'n.txt', data: Buffer.from('hello') }).length, 'the length is wrong');
  ok(f.length > pack.BEAM_LIMIT, 'a reader from before this change would not ignore it');
  ok(fields(beam.stream('miniapp:' + pack.write(noise(900))).packet(0)).length === 900, 'a nano app changed');
});

// ---- What is sent for a file.
test('the header is laid out as the design says', () => {
  const data = Buffer.from('some words, some words, some words, some words, some words, some words'), b = beam.fileBytes({ name: 'né.txt', data });
  ok(b[0] === 1, 'version');
  ok(b[1] === 1, 'this file squeezes, so it should be sent squeezed');
  same(b.subarray(2, 34), sha(data), 'fingerprint');
  ok(b.readUInt32BE(34) === data.length, 'length');
  ok(b[38] === 7, 'the name is 7 bytes');
  ok(b.subarray(39, 46).toString() === 'né.txt', 'name');
  same(zlib.inflateRawSync(b.subarray(46)), data, 'the squeezed file');
  const plain = beam.fileBytes({ name: 'x', data: noise(300) });
  ok(plain[1] === 0 && plain.length === 39 + 1 + 300, 'noise should be sent as it is');
});
test('a file comes back with its name and fingerprint', () => {
  for (const data of [Buffer.alloc(0), Buffer.from([7]), noise(5000), Buffer.from('abc '.repeat(4000))]) {
    const back = beam.openFile(beam.fileBytes({ name: 'report.pdf', data }));
    same(back.data, data, `${data.length} bytes`);
    ok(back.name === 'report.pdf', 'name');
    same(back.sha, sha(data), 'fingerprint');
  }
});
test('a long name is cut to 200 bytes and keeps its ending', () => {
  const b = beam.fileBytes({ name: 'é'.repeat(150) + '.tar.gz', data: Buffer.from('x') });
  ok(b[38] <= 200, `the name takes ${b[38]} bytes`);
  const name = beam.openFile(b).name;
  ok(name.endsWith('.gz') && !name.includes('\uFFFD'), `got ${name}`);
  ok(beam.openFile(beam.fileBytes({ name: 'a'.repeat(200), data: Buffer.from('x') })).name.length === 200, 'a name of exactly 200 bytes should be kept');
});
test('a name with a folder in it loses the folder', () => {
  const open = name => beam.openFile(beam.fileBytes({ name, data: Buffer.from('x') })).name;
  ok(open('../../etc/passwd') === 'passwd', open('../../etc/passwd'));
  ok(open('C:\\Users\\me\\notes.txt') === 'notes.txt', open('C:\\Users\\me\\notes.txt'));
  ok(open('..') === 'file', open('..'));
  ok(open('') === 'file', open(''));
  ok(open('a\u0000b\nc.txt') === 'abc.txt', open('a\u0000b\nc.txt'));
});
test('a header that lies is turned down', () => {
  const data = Buffer.from('abc '.repeat(500)), good = beam.fileBytes({ name: 'a.txt', data });
  const change = fn => { const b = Buffer.from(good); fn(b); return b; };
  throws(() => beam.openFile(change(b => { b[0] = 2; })), 'a version it does not know');
  throws(() => beam.openFile(change(b => { b[1] = 2; })), 'a squeeze it does not know');
  throws(() => beam.openFile(change(b => { b[5] ^= 1; })), 'a wrong fingerprint');
  throws(() => beam.openFile(change(b => b.writeUInt32BE(data.length + 1, 34))), 'a length one too long');
  throws(() => beam.openFile(change(b => b.writeUInt32BE(data.length - 1, 34))), 'a length one too short');
  throws(() => beam.openFile(change(b => b.writeUInt32BE(26000000, 34))), 'a length over 25 MB');
  throws(() => beam.openFile(change(b => { b[38] = 201; })), 'a name over 200 bytes');
  throws(() => beam.openFile(good.subarray(0, 30)), 'a header cut short');
  throws(() => beam.openFile(good.subarray(0, 41)), 'a name cut short');
  const plain = beam.fileBytes({ name: 'a.bin', data: noise(100) });
  throws(() => beam.openFile(Buffer.concat([plain, Buffer.from([0])])), 'a byte too many');
});

// ---- The limits.
test('a file may be sent up to the limit and not one byte over', () => {
  ok(pack.FILE_LIMIT === 5000000, 'the limit is 5,000,000 bytes');
  const fits = noise(pack.FILE_LIMIT - 40, 9);
  ok(beam.fileBytes({ name: 'a', data: fits }).length === pack.FILE_LIMIT, 'the test file is not at the limit');
  beam.fileStream({ name: 'a', data: fits });
  throws(() => beam.fileStream({ name: 'ab', data: fits }), 'one byte over the limit was taken');
});
test('the collector turns down what is too long', () => {
  const packet = (length, room = 336) => {
    const body = Buffer.concat([Buffer.from([1, 2, length >> 16, length >> 8 & 255, length & 255, 0, 0, 0]), Buffer.alloc(room, 5)]);
    return beam.START + pack.write(Buffer.concat([body, pack.check(body)]));
  };
  const takes = text => { const c = beam.collector(); c.add(text); return c.progress > 0; };
  ok(takes(packet(pack.BEAM_LIMIT)), 'a nano app at its limit');
  ok(!takes(packet(pack.BEAM_LIMIT + 1)), 'a nano app over its limit');
  ok(takes(packet(1 << 23 | pack.FILE_LIMIT)), 'a file at its limit');
  ok(!takes(packet(1 << 23 | pack.FILE_LIMIT + 1)), 'a file over its limit');
  ok(!takes(packet(0)) && !takes(packet(1 << 23)), 'nothing at all');
});
test('the collector keeps to the first code it saw', () => {
  const a = beam.fileStream({ name: 'a', data: noise(3000, 1) }), b = beam.fileStream({ name: 'b', data: noise(3000, 2) }), got = beam.collector();
  ok(got.add(a.packet(0)), 'the first packet');
  ok(!got.add(a.packet(0)), 'the same packet again');
  ok(!got.add(b.packet(1)), 'a packet of another file');
  ok(!got.add(beam.fileStream({ name: 'a', data: noise(3000, 1) }, { room: 100 }).packet(1)), 'a packet of another size');
  ok(!got.add('miniapp:/ABC') && !got.add('hello'), 'not a packet');
  ok(got.file && !got.done && got.bytes() === undefined, 'it should be a file, and not whole');
});

// ---- The whole way: a file, through packets a phone only partly reads, and back.
const rooms = { 65: beam.roomOf(12), 117: beam.roomOf(25), 177: beam.roomOf(40) };
test('a packet holds what the design says', () => {
  ok(rooms[65] === 336 && rooms[117] === 1214 && rooms[177] === 2842, JSON.stringify(rooms));
  ok(beam.room === 336, 'today\'s code changed size');
});
const sizes = quick ? [1, 100e3, 1e6] : [1, 100e3, 1e6, 3e6, pack.FILE_LIMIT - 60];
const report = [];
for (const size of sizes) for (const squares of [65, 117, 177]) test(`${size} bytes by codes of ${squares} squares`, () => {
  const data = noise(size, size + squares), name = `file-${size}.bin`;
  const stream = beam.fileStream({ name, data }, { room: rooms[squares] }), got = beam.collector();
  const t0 = process.hrtime.bigint(), sent = send(stream, got), back = beam.openFile(got.bytes());
  const seconds = Number(process.hrtime.bigint() - t0) / 1e9;
  same(back.data, data, 'the file came back different');
  ok(back.name === name, 'name');
  same(back.sha, sha(data), 'fingerprint');
  ok(got.file && got.progress === 1, 'the collector should say it is a file and whole');
  report.push(`  ${String(size).padStart(8)} bytes, ${String(squares).padStart(3)} squares: ${String(stream.count).padStart(5)} blocks in ${String(stream.chunks).padStart(2)} chunk(s), ${(sent / stream.count).toFixed(2)} packets sent for each block, ${seconds.toFixed(1)} s, ${Math.round(process.memoryUsage().rss / 1e6)} MB`);
});
test('a file that squeezes well comes back too', () => {
  const data = Buffer.from('The quick brown fox. '.repeat(60000)), stream = beam.fileStream({ name: 'fox.txt', data }), got = beam.collector();
  ok(stream.bytes < data.length / 10, `sent ${stream.bytes} bytes for ${data.length}`);
  send(stream, got);
  same(beam.openFile(got.bytes()).data, data, 'the file came back different');
});
test('a nano app still comes back as text, and is not a file', () => {
  const text = 'miniapp:' + pack.write(noise(20000, 5)), stream = beam.stream(text), got = beam.collector();
  send(stream, got);
  ok(got.text() === text && !got.file, 'the nano app came back different');
});

// ---- What the sender page carries: a QR maker and a packet maker of its own, because the build's qrcode
// package doesn't run in a browser. Both must make exactly what the build's tools make.
const QR = require('qrcode'), make = require('./site/qr-make'), core = require('./site/send-core');
test('the page\'s QR maker draws the same squares as the qrcode package, at every size', () => {
  // The smallest code of all, 21 squares, has no room for a packet. The rest get a full packet, half of one,
  // and the shortest there can be.
  for (let version = 2; version <= 40; version++) {
    const most = beam.roomOf(version) + 10;
    for (const bytes of [most, Math.max(12, most >> 1 & ~1), 12]) {
      const text = beam.START + pack.write(noise(bytes, version * 100 + bytes));
      const theirs = QR.create(text, { errorCorrectionLevel: 'L', version, maskPattern: make.MASK }).modules, ours = make.make(text, version);
      ok(ours.n === theirs.size, `version ${version}: ${ours.n} squares, not ${theirs.size}`);
      same(ours.data, theirs.data, `version ${version}, ${bytes} bytes: the squares differ`);
    }
  }
});
test('the page\'s QR maker says no to what does not fit', () => {
  throws(() => make.make(beam.START + pack.write(noise(beam.roomOf(12) + 12)), 12), 'a packet two bytes too long for 65 squares');
});
test('the page works out the same room in a packet as the build', () => {
  for (const version of [12, 25, 40]) ok(core.roomOf(version) === beam.roomOf(version), `version ${version}: ${core.roomOf(version)} and ${beam.roomOf(version)}`);
});
test('the page\'s own fingerprint is SHA-256', () => {
  for (const n of [0, 1, 55, 56, 63, 64, 65, 1000, 100003]) same(core.sha256(noise(n, n + 1)), sha(noise(n, n + 1)), `${n} bytes`);
});
test('the page makes the same header as the build', () => {
  for (const [name, data] of [['a.txt', Buffer.from('abc '.repeat(900))], ['noise.bin', noise(4000, 8)], ['é'.repeat(150) + '.tar.gz', Buffer.from('x')], ['', Buffer.alloc(0)]]) {
    const small = zlib.deflateRawSync(data, { level: 9 });
    same(core.fileBytes(name, data, small, core.sha256(data)), beam.fileBytes({ name, data }), `${name.slice(0, 12)}: the bytes to send differ`);
    same(core.fileBytes(name, data, null, core.sha256(data)), beam.fileBytes({ name, data }, { squeeze: false }), `${name.slice(0, 12)}: differ when not squeezed`);
  }
});
test('the page makes the same packets as the build', () => {
  ok(core.FILE_LIMIT === pack.FILE_LIMIT && core.UNPACKED_LIMIT === pack.FILE_UNPACKED_LIMIT, 'the limits differ');
  for (const [size, room] of [[1, 336], [5000, 336], [2100, 2], [700000, 336], [3000000, 2842]]) {
    const data = noise(size, size), theirs = beam.fileStream({ name: 'f.bin', data }, { room }), ours = core.stream(beam.fileBytes({ name: 'f.bin', data }), room);
    ok(ours.count === theirs.count && ours.chunks === theirs.chunks, `${size} bytes: ${ours.count} blocks in ${ours.chunks}, not ${theirs.count} in ${theirs.chunks}`);
    for (const seed of [0, 1, 2, theirs.count - 1, theirs.count, theirs.count * 3 + 1, 70001, 16777215]) ok(ours.packet(seed) === theirs.packet(seed), `${size} bytes: packet ${seed} differs`);
  }
  throws(() => core.stream(new Uint8Array(pack.FILE_LIMIT + 1), 336), 'one byte over the limit was taken');
});

// ---- The page itself, in a test browser, opened from the disk the way it will be used.
// A PNG picture as red, green, blue and alpha for each pixel: enough of the format for a screenshot.
const png = file => {
  const idat = [];
  let w, h, kind;
  for (let at = 8; at < file.length;) {
    const length = file.readUInt32BE(at), type = file.toString('latin1', at + 4, at + 8), body = file.subarray(at + 8, at + 8 + length);
    if (type === 'IHDR') { w = body.readUInt32BE(0); h = body.readUInt32BE(4); kind = body[9]; ok(body[8] === 8 && (kind === 2 || kind === 6) && !body[12], 'a kind of PNG this test can\'t read'); }
    if (type === 'IDAT') idat.push(body);
    at += 12 + length;
  }
  const raw = zlib.inflateSync(Buffer.concat(idat)), bpp = kind === 6 ? 4 : 3, line = w * bpp, px = Buffer.alloc(w * h * 4, 255), row = Buffer.alloc(line), before = Buffer.alloc(line);
  for (let y = 0; y < h; y++) {
    const filter = raw[y * (line + 1)], from = y * (line + 1) + 1;
    for (let i = 0; i < line; i++) {
      const a = i >= bpp ? row[i - bpp] : 0, b = before[i], c = i >= bpp ? before[i - bpp] : 0, p = a + b - c;
      const guess = filter === 0 ? 0 : filter === 1 ? a : filter === 2 ? b : filter === 3 ? a + b >> 1 : Math.abs(p - a) <= Math.abs(p - b) && Math.abs(p - a) <= Math.abs(p - c) ? a : Math.abs(p - b) <= Math.abs(p - c) ? b : c;
      row[i] = raw[from + i] + guess & 255;
    }
    for (let x = 0; x < w; x++) row.copy(px, (y * w + x) * 4, x * bpp, x * bpp + bpp);
    row.copy(before);
  }
  return { w, h, px };
};
// The page's settings, as the design has them.
const SETTINGS = [
  { id: 'careful', version: 12, colour: true, across: 1, down: 1, fps: 6 }, { id: 'normal', version: 12, colour: true, across: 2, down: 2, fps: 10 },
  { id: 'fast', version: 12, colour: true, across: 3, down: 2, fps: 15 }, { id: 'plain', version: 40, colour: false, across: 2, down: 1, fps: 15 },
];
// Checks a photograph of the page's code against the codes the build's tools make for the same packets:
// every square the right shade, and every pixel pure, so nothing is smeared.
const TAKES = [1, 0, 2];
const checkPicture = (shot, s, f, stream) => {
  const n = s.version * 4 + 17, tile = n + 8, each = shot.w / (s.across * tile), layers = s.colour ? 3 : 1, perFrame = s.across * s.down * layers;
  ok(Number.isInteger(each) && each >= 1 && shot.h === s.down * tile * each, `the picture is ${shot.w} by ${shot.h}, which is not a whole number of pixels to a square`);
  for (let i = 0; i < shot.px.length; i++) ok(shot.px[i] === 0 || shot.px[i] === 255, `frame ${f}: a pixel that is neither full nor empty`);
  for (let t = 0; t < s.across * s.down; t++) for (let l = 0; l < layers; l++) {
    const want = QR.create(stream.packet(f * perFrame + t * layers + l), { errorCorrectionLevel: 'L', version: s.version, maskPattern: make.MASK }).modules.data;
    const left = (t % s.across) * tile + 4, top = Math.floor(t / s.across) * tile + 4;
    for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) for (const [dx, dy] of [[0, 0], [each - 1, each - 1], [each >> 1, each >> 1]]) {
      const at = (((top + y) * each + dy) * shot.w + (left + x) * each + dx) * 4;
      const dark = s.colour ? shot.px[at + TAKES[l]] === 0 : shot.px[at] === 0 && shot.px[at + 1] === 0 && shot.px[at + 2] === 0;
      ok(dark === !!want[y * n + x], `frame ${f}, code ${t}, layer ${l}: square ${x},${y} is wrong`);
    }
  }
  // The white edge round every code.
  for (let t = 0; t < s.across * s.down; t++) for (let k = 0; k < tile; k++) for (const [x, y] of [[k, 0], [k, 3], [0, k], [3, k], [k, tile - 1], [tile - 1, k]]) {
    const at = (((Math.floor(t / s.across) * tile + y) * each) * shot.w + ((t % s.across) * tile + x) * each) * 4;
    ok(shot.px[at] === 255 && shot.px[at + 1] === 255 && shot.px[at + 2] === 255, `frame ${f}, code ${t}: the white edge is not white`);
  }
  return each;
};
const pageTests = async () => {
  let chromium;
  try { ({ chromium } = require('playwright')); } catch (e) { console.log('The page was not tested: Playwright is not installed.'); return; }
  const atest = async (name, fn) => { ran++; try { await fn(); } catch (e) { problems.push(`${name}: ${e.message.split('\n')[0]}`); } };
  const built = path.join(__dirname, '..', 'site', 'send', 'index.html'), address = require('url').pathToFileURL(built).href;
  test('the built page is the one the build makes now', () => ok(fs.readFileSync(built, 'utf8') === require('./build-site').sendPage(), 'site/send/index.html is out of date (run npm run build)'));
  const browser = await chromium.launch();
  // The test file fills its last block exactly, in both sizes of packet. A last block padded with noughts
  // makes a long run of digits, which the qrcode package writes in a tighter way of its own that the page's
  // maker doesn't have. Both codes read as the same text, but they aren't the same squares.
  const name = 'test file.bin', data = noise(68208 - 39 - name.length, 77), wrong = [];
  ok(beam.fileBytes({ name, data }).length === 68208 && 68208 % 336 === 0 && 68208 % 2842 === 0, 'the test file should fill its last block');
  // Opens the page with the clock in the test's hands, and notes anything it tries to load and any complaint.
  const open = async (options = {}, at = address) => {
    const context = await browser.newContext({ viewport: { width: 1500, height: 950 }, ...options }), page = await context.newPage();
    page.on('request', r => { if (r.url() !== at) wrong.push(`asked for ${r.url()}`); });
    page.on('pageerror', e => wrong.push(`error: ${e.message}`));
    page.on('console', m => { if (m.type() === 'error') wrong.push(`console: ${m.text()}`); });
    // Time stands still in the page except when the test moves it on, so a frame can be photographed.
    await page.clock.install({ time: new Date('2026-12-22T12:00:00') });
    await page.goto(at);
    await page.clock.pauseAt(new Date('2026-12-22T12:00:01'));
    return page;
  };
  const give = async (page, file = { name, mimeType: 'application/octet-stream', buffer: data }) => {
    await page.setInputFiles('#pick', file);
    for (let i = 0; !(await page.evaluate(() => !document.getElementById('facts').hidden || !document.getElementById('no').hidden)); i++) {
      ok(i < 500, 'the page never answered about the file');
      await new Promise(done => setTimeout(done, 20));
    }
  };
  const hex = b => b.toString('hex').match(/.{8}/g).join(' ');
  // The code as the screen shows it, cut out of a picture of the whole window. It must start and end on
  // whole pixels of the screen.
  const photograph = async page => {
    const box = await page.evaluate(() => { const r = document.getElementById('code').getBoundingClientRect(); return [r.left, r.top, r.width, r.height].map(v => v * devicePixelRatio); });
    ok(box.every(v => Math.abs(v - Math.round(v)) < 0.05), `the code sits at ${box.map(v => v.toFixed(2))} screen pixels, which are not whole`);
    const [left, top, w, h] = box.map(Math.round), all = png(await page.screenshot()), px = Buffer.alloc(w * h * 4);
    ok(left >= 0 && top >= 0 && left + w <= all.w && top + h <= all.h, 'the code runs off the window');
    for (let y = 0; y < h; y++) all.px.copy(px, y * w * 4, ((top + y) * all.w + left) * 4, ((top + y) * all.w + left + w) * 4);
    return { w, h, px };
  };

  await atest('the page shows the file\'s name, size and fingerprint', async () => {
    const page = await open();
    ok(await page.getAttribute('#start', 'aria-disabled') === 'true', 'Start should wait for a file');
    await give(page);
    ok(await page.textContent('#f-name') === name, 'name');
    ok(await page.textContent('#f-size') === '68 kB', `size: ${await page.textContent('#f-size')}`);
    ok(await page.textContent('#f-sha') === hex(sha(data)), 'fingerprint');
    ok(await page.getAttribute('#start', 'aria-disabled') === 'false', 'Start should be ready');
    ok(await page.isHidden('#keep'), 'a page opened from the disk has no need of Save this page');
    await page.context().close();
  });
  for (const [what, options] of [['an ordinary screen', {}], ['a sharp screen', { deviceScaleFactor: 2, viewport: { width: 1280, height: 800 } }], ['a screen set to 150%', { deviceScaleFactor: 1.5, viewport: { width: 1280, height: 720 } }]]) {
    await atest(`on ${what}, every setting plays the packets the build makes, in whole pixels, at its own speed`, async () => {
      const page = await open(options);
      await give(page);
      for (const s of SETTINGS) {
        const stream = beam.fileStream({ name, data }, { room: beam.roomOf(s.version) }), seen = [];
        await page.check(`input[value=${s.id}]`);
        await page.click('#start');
        ok(await page.isVisible('#stage'), `${s.id}: nothing is playing`);
        // A fifth of a second in which the page measures the screen, then two seconds of playing.
        await page.clock.runFor(250);
        for (let i = 0; i < 12; i++) {
          await page.clock.runFor(170);
          const f = Number(await page.getAttribute('#code', 'data-frame'));
          checkPicture(await photograph(page), s, f, stream);
          seen.push(f);
        }
        const off = await page.evaluate(() => { const c = document.getElementById('code').getBoundingClientRect(), r = document.getElementById('code').parentElement.getBoundingClientRect(); return [c.left + c.width / 2 - r.left - r.width / 2, c.top + c.height / 2 - r.top - r.height / 2]; });
        ok(Math.abs(off[0]) <= 6 && Math.abs(off[1]) <= 6, `${s.id}: the code is ${off.map(Math.round)} pixels away from the middle`);
        ok(seen.every((f, i) => !i || f >= seen[i - 1]), `${s.id}: the frames went backwards: ${seen}`);
        const shown = seen[11] - seen[0], due = s.fps * 11 * 0.17;
        ok(Math.abs(shown - due) <= 2, `${s.id}: ${shown} frames in ${(11 * 0.17).toFixed(2)} seconds, and ${due.toFixed(1)} were due`);
        await page.keyboard.press('Escape');
        ok(await page.isHidden('#stage'), `${s.id}: Escape should stop it`);
        ok(await page.evaluate(() => document.activeElement.id) === 'start', `${s.id}: Start should have the keyboard back`);
      }
      await page.context().close();
    });
  }
  await atest('Stop stops it, and it can be started again', async () => {
    const page = await open();
    await give(page);
    await page.click('#start');
    ok(await page.evaluate(() => document.activeElement.id) === 'stop', 'Stop should have the keyboard');
    await page.clock.runFor(1500);
    ok(/Sending test file\.bin · 0:01/.test(await page.textContent('#count')), `the line under the code says: ${await page.textContent('#count')}`);
    await page.click('#stop');
    ok(await page.isHidden('#stage'), 'still playing');
    await page.focus('#start'); await page.keyboard.press('Enter');
    ok(await page.isVisible('#stage') && await page.getAttribute('#code', 'data-frame') === '0', 'it should start again from the first frame');
    await page.context().close();
  });
  await atest('a file that squeezes is sent squeezed', async () => {
    const page = await open();
    await give(page, { name: 'words.txt', mimeType: 'text/plain', buffer: Buffer.from('The quick brown fox. '.repeat(5000)) });
    ok(/squeezed/.test(await page.textContent('#f-send')), await page.textContent('#f-send'));
    ok(await page.textContent('#f-size') === '105 kB', await page.textContent('#f-size'));
    await page.context().close();
  });
  await atest('a file that is too big is turned down, and a file after it is taken', async () => {
    const page = await open();
    await give(page, { name: 'big.bin', mimeType: 'application/octet-stream', buffer: noise(pack.FILE_LIMIT - 30, 5) });
    ok(await page.isVisible('#no') && /5\.00 MB/.test(await page.textContent('#no')), `it should say why: ${await page.textContent('#no')}`);
    ok(await page.getAttribute('#start', 'aria-disabled') === 'true' && await page.isHidden('#facts'), 'Start should not be ready');
    await page.click('#start', { force: true });
    ok(await page.isHidden('#stage'), 'it played a file it turned down');
    await give(page);
    ok(await page.isHidden('#no') && await page.getAttribute('#start', 'aria-disabled') === 'false', 'the next file should be taken');
    await page.context().close();
  });
  await atest('a computer that asks for less motion starts on the slowest setting and is told why', async () => {
    const page = await open({ reducedMotion: 'reduce' });
    ok(await page.isVisible('#calm') && await page.isChecked('input[value=careful]'), 'no note, or not the slowest setting');
    await page.context().close();
    const other = await open();
    ok(await other.isHidden('#calm') && await other.isChecked('input[value=careful]'), 'the note shows when nobody asked');
    await other.context().close();
  });
  await atest('the page cannot reach a network even when asked to', async () => {
    const page = await open();
    const tried = await page.evaluate(async () => {
      const out = {};
      try { await fetch('https://example.com/'); out.fetch = 'went'; } catch (e) { out.fetch = 'stopped'; }
      out.picture = await new Promise(done => { const i = new Image(); i.onload = () => done('went'); i.onerror = () => done('stopped'); i.src = 'https://example.com/a.png'; });
      const s = document.createElement('script'); s.textContent = 'window.added = 1'; document.body.append(s);
      out.script = window.added ? 'ran' : 'stopped';
      return out;
    });
    ok(tried.fetch === 'stopped' && tried.picture === 'stopped' && tried.script === 'stopped', JSON.stringify(tried));
    // Those three are meant to be refused, and the browser says so on its console.
    wrong.splice(0, wrong.length, ...wrong.filter(w => !/Content Security Policy|example\.com/.test(w)));
    await page.context().close();
  });
  await atest('on the site it offers a copy to save, and uses its own fingerprint where the browser gives none', async () => {
    const context = await browser.newContext({ viewport: { width: 1500, height: 950 } }), page = await context.newPage(), at = 'http://bitzy.test/send/';
    await page.route('**/*', r => r.request().url() === at ? r.fulfill({ contentType: 'text/html', body: fs.readFileSync(built) }) : r.abort());
    page.on('request', r => { if (r.url() !== at) wrong.push(`asked for ${r.url()}`); });
    await page.goto(at);
    ok(await page.evaluate(() => !(self.crypto && crypto.subtle)), 'this test wants a page the browser gives no SHA-256 to');
    ok(await page.isVisible('#save') && await page.getAttribute('#save', 'download') === 'bitzy-send.html', 'no Save this page');
    await give(page);
    ok(await page.textContent('#f-sha') === hex(sha(data)), 'fingerprint');
    await context.close();
  });
  await atest('it fits a narrow window', async () => {
    const page = await open({ viewport: { width: 360, height: 700 } });
    await give(page);
    ok(await page.evaluate(() => document.scrollingElement.scrollWidth) <= 360, 'the page is wider than the window');
    await page.context().close();
  });
  test('the page asks for nothing and complains of nothing', () => ok(!wrong.length, wrong.slice(0, 4).join('; ')));
  await browser.close();
};

module.exports = { test, ok, same, problems, report, quick, noise, maker, fields, sha };
if (require.main === module) (async () => {
  if (!quick) await pageTests();
  if (report.length) console.log(`Files through the collector, three packets in ten lost:\n${report.join('\n')}`);
  if (problems.length) { console.error(`\n${problems.length} of ${ran} failed:\n- ${problems.join('\n- ')}`); process.exit(1); }
  console.log(`All ${ran} sending tests passed.`);
})();

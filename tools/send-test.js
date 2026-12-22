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

module.exports = { test, ok, same, problems, report, quick, noise, maker, fields, sha };
if (require.main === module) (async () => {
  if (report.length) console.log(`Files through the collector, three packets in ten lost:\n${report.join('\n')}`);
  if (problems.length) { console.error(`\n${problems.length} of ${ran} failed:\n- ${problems.join('\n- ')}`); process.exit(1); }
  console.log(`All ${ran} sending tests passed.`);
})();

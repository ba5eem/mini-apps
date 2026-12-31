// Makes packets with tools/beam.js for the Swift harness to gather.
const beam = require('../beam'), pack = require('../pack'), crypto = require('crypto'), fs = require('fs');
const maker = seed => () => (seed = seed + 0x6D2B79F5 | 0, ((seed ^ seed >>> 15) * (1 | seed) >>> 0) / 4294967296);
const noise = (n, seed) => { const r = maker(seed), b = Buffer.alloc(n); for (let i = 0; i < n; i++) b[i] = r() * 256; return b; };
const lossy = (stream, seed) => { const r = maker(seed), got = beam.collector(), out = []; let next = r() * 3000 | 0; while (!got.done) { const batch = []; for (let i = 0; i < 50; i++, next++) if (r() >= 0.3) batch.push(stream.packet(next)); for (let i = batch.length - 1; i > 0; i--) { const j = r() * (i + 1) | 0; [batch[i], batch[j]] = [batch[j], batch[i]]; } for (const p of batch) { got.add(p); out.push(p); } } return out; };
const file = (label, name, data, room, extra = {}) => ({ label, kind: 'file', texts: lossy(beam.fileStream({ name, data }, { room }), data.length + room), name: extra.name || name, size: data.length, sha: crypto.createHash('sha256').update(data).digest('hex'), sent: beam.fileBytes({ name, data }).length, ...extra });
const cases = [
  file('one byte', 'a.bin', Buffer.from([7]), 336),
  file('nothing', 'empty.txt', Buffer.alloc(0), 336),
  file('100 kB, 65 squares', 'hundred.bin', noise(100000, 1), 336),
  file('1 MB, 65 squares, 6 chunks', 'one.bin', noise(1000000, 2), 336),
  file('3 MB, 177 squares, 3 chunks', 'three.bin', noise(3000000, 3), 2842),
  file('5 MB at the limit, 65 squares, 30 chunks', 'five.bin', noise(pack.FILE_LIMIT - 47, 4), 336),
  file('5 MB at the limit, 117 squares, 9 chunks', 'five.bin', noise(pack.FILE_LIMIT - 47, 5), 1214),
  file('squeezed text', 'fox.txt', Buffer.from('The quick brown fox. '.repeat(60000)), 336),
  file('tiny packets, 3 chunks', 'tiny.bin', noise(2100, 6), 2),
  file('a name with a folder', '../../etc/passwd', Buffer.from('x'), 336, { name: 'passwd' }),
  file('a long name', 'é'.repeat(150) + '.tar.gz', Buffer.from('x'), 336, { name: 'é'.repeat(98) + '.gz' }),
];
{ const text = 'miniapp:' + pack.write(noise(20000, 7)); cases.push({ label: 'a nano app', kind: 'app', texts: lossy(beam.stream(text), 9), size: 20000, sha: crypto.createHash('sha256').update(pack.read(text.slice(8))).digest('hex') }); }
// Headers that lie: sent whole, to be turned down.
const lie = (label, fn) => { const data = Buffer.from('abc '.repeat(500)), b = beam.fileBytes({ name: 'a.txt', data }); fn(b); const body = b; const packets = []; const size = 336, count = Math.ceil(b.length / size); const head = Buffer.concat([pack.check(b), Buffer.from([(b.length | 1 << 23) >> 16, b.length >> 8 & 255, b.length & 255])]); for (let s = 0; s < count; s++) { const blk = Buffer.alloc(size); b.copy(blk, 0, s * size, (s + 1) * size); const bd = Buffer.concat([head, Buffer.from([s >> 16, s >> 8 & 255, s & 255]), blk]); packets.push(beam.START + pack.write(Buffer.concat([bd, pack.check(bd)]))); } cases.push({ label, kind: 'lie', texts: packets }); };
lie('a wrong fingerprint', b => { b[5] ^= 1; }); lie('a version it does not know', b => { b[0] = 2; }); lie('a length one too long', b => b.writeUInt32BE(2001, 34)); lie('a length over 25 MB', b => b.writeUInt32BE(26000000, 34)); lie('a name over 200 bytes', b => { b[38] = 201; });
const tooBig = l => { const body = Buffer.concat([Buffer.from([1, 2, l >> 16, l >> 8 & 255, l & 255, 0, 0, 0]), Buffer.alloc(336, 5)]); return beam.START + pack.write(Buffer.concat([body, pack.check(body)])); };
const out = { cases, chunks: [1, 500, 1024, 1025, 1056, 2472, 8929, 14881].map(k => [k, beam.chunks(k)]), blocks: [[3, 8], [100, 8], [70000, 50], [513, 496], [99999, 300]].map(([s, c]) => [s, c, beam.blocks(s, c)]),
  limits: [[tooBig(100000), true], [tooBig(100001), false], [tooBig(1 << 23 | 5000000), true], [tooBig(1 << 23 | 5000001), false], [tooBig(0), false], [tooBig(1 << 23), false]] };
fs.writeFileSync(process.argv[2], JSON.stringify(out));
console.log(cases.map(c => `${c.label}: ${c.texts.length} packets`).join('\n'));

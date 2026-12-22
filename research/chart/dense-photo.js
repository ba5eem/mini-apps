// Helper for dense-photo.py. Makes a dense code's cells with tools/dense.js, and reads a picture with the
// decoder in tools/dense.js, which Dense.swift in the iPhone app follows step for step. Research only.
//
//   node dense-photo.js encode <n> <bits a colour> <bytes> <seed> <out>     cells to <out>, the bytes to <out>.bytes, the code word to <out>.word
//   node dense-photo.js decode <picture.rgb> <width> <height> <out>         reads a picture of that code
'use strict';
const fs = require('fs'), path = require('path');
const dense = require(path.join(__dirname, '..', '..', 'tools', 'dense.js'));
const [verb, ...rest] = process.argv.slice(2);

if (verb === 'encode') {
  const [n, bits, length, seed, out] = rest, next = dense.rng(+seed), bytes = Buffer.alloc(+length);
  for (let i = 0; i < bytes.length; i++) bytes[i] = next() >>> 24;          // made-up bytes: the code scrambles them anyway
  // No rate given, so the lowest that fits, as the page chooses. No marker: the codes a phone tried on 22 December 2026 had none.
  const code = dense.encode(bytes, { n: +n, bits: +bits });
  fs.writeFileSync(out, Buffer.from(code.rgb));
  fs.writeFileSync(out + '.bytes', bytes);
  fs.writeFileSync(out + '.word', Buffer.from(code.word));
  console.log(JSON.stringify({ T: code.T, rate: code.rate, capacity: code.capacity, spare: 1 - code.rate / 32 }));
} else if (verb === 'decode') {
  const [file, w, h, code] = rest, img = fs.readFileSync(file), want = fs.readFileSync(code + '.bytes');
  const stats = { truth: fs.readFileSync(code + '.word') }, began = Date.now();
  let out;
  try {
    const got = Buffer.from(dense.decodePhoto(img, +w, +h, { stats }));
    out = { read: got.equals(want), wrong: !got.equals(want) };
  } catch (e) { out = { read: false, wrong: false, why: e.message }; }
  // rawErrors: the share of the code's bits that were wrong before mending, at each pass of the reader.
  console.log(JSON.stringify({ ...out, found: stats.T || 0, raw: stats.rawErrors || [], passes: stats.passes || 0, rounds: stats.rounds || 0, ms: Date.now() - began }));
} else {
  console.error('See the top of this file.'); process.exit(1);
}

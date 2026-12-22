#!/usr/bin/env node
// Photographs dense codes with the physical pretend camera in dense-cam.py and reads them with dense.js.
//
//   node tools/dense-cam.js [--bits 3] [--rate 17] [--n 109] [--count 2] [--px 3] [setting ...]
//
// --bits is bits a colour (1 to 4, so 3 to 12 bits a cell). Each setting is a name from SETTINGS below, or JSON
// for dense-cam.py; with none, every named one is tried. For each it prints how many photos read, and for each
// photo the share of bits that were wrong before mending (at the first go and, if it took one, the second) and the
// rounds of mending the last go took.
// Research: needs Python with numpy and Pillow, and takes a few seconds a photo.
const fs = require('fs'), os = require('os'), path = require('path'), { execFileSync } = require('child_process');
const dense = require('./dense');

const AIR = { dpr: 1.741 };   // a MacBook Air's screen at its default size
const SETTINGS = {
  plain: {},                                                                          // a Retina screen, a sharp lens
  typical: { ...AIR, glare: .01, shade: .8, blur: 1, contrast: .3 },
  rough: { ...AIR, glare: .02, shade: .8, blur: 1.2, contrast: .4, expose: 1.05 },
  slanted: { ...AIR, glare: .01, shade: .8, blur: 1.2, blur_to: 3, contrast: .3, vivid: .4, motion: 3 },
  worse: { ...AIR, glare: .02, shade: .8, blur: 1.5, blur_to: 3.5, blur_v: true, contrast: .4, vivid: .5, motion: 4, expose: 1 },
  far: { blur: 1.5, zoom: .9 },                                                       // half the pixels to a cell
  blurred: { blur: 6 },                                                               // out of focus: nothing over 3 bits a cell reads
};

const args = process.argv.slice(2), named = [];
const opt = { bits: 3, rate: 17, n: 109, count: 2, px: 3 };
for (let i = 0; i < args.length; i++) {
  if (args[i].startsWith('--')) opt[args[i].slice(2)] = +args[++i];
  else named.push(args[i]);
}
const tries = (named.length ? named : Object.keys(SETTINGS)).map(name => {
  if (SETTINGS[name]) return [name, SETTINGS[name]];
  try { return [name, JSON.parse(name)]; } catch { console.error(`No setting called ${name}. There are: ${Object.keys(SETTINGS).join(', ')}`); process.exit(1); }
});

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'dense-cam-'));
const capacity = dense.plan(opt.n, opt.bits, opt.rate, true).capacity;
console.log(`${opt.n + 8} cells across, ${opt.bits * 3} bits a cell, rate ${opt.rate}/32, ${capacity} bytes, ${opt.px} CSS pixels to a cell`);
for (const [name, settings] of tries) {
  let ok = 0; const notes = [];
  for (let t = 0; t < opt.count; t++) {
    const next = dense.rng(opt.n * 31 + opt.bits * 7 + opt.rate + t), data = Buffer.alloc(capacity);
    for (let i = 0; i < capacity; i++) data[i] = next() >>> 24;
    const code = dense.encode(data, { n: opt.n, bits: opt.bits, rate: opt.rate, marker: true }), stats = { truth: code.word };
    const png = path.join(dir, 'code.png'), out = path.join(dir, 'photo.rgb');
    fs.writeFileSync(png, dense.png(code, { scale: 1, margin: 4 }));
    const shot = JSON.parse(execFileSync('python3', [path.join(__dirname, 'dense-cam.py'), JSON.stringify({ png, out, px: opt.px, seed: t * 7919 + 13, ...settings })]));
    let result;
    try { result = dense.decodePhoto(fs.readFileSync(out), shot.w, shot.h, { stats }).equals(data) ? 'read' : 'READ WRONG'; } catch (e) { result = e.message; }
    if (result === 'read') ok++;
    const wrong = (stats.rawErrors || []).map(e => (e * 100).toFixed(1)).join('/');
    notes.push(`${result}${wrong ? `, ${wrong}% wrong` : ''}${stats.rounds ? `, ${stats.rounds} rounds` : ''}, ${shot.cell.toFixed(1)} pixels to a cell`);
  }
  console.log(`${name.padEnd(10)} ${ok} of ${opt.count}   ${notes.join('   |   ')}`);
}
fs.rmSync(dir, { recursive: true, force: true });

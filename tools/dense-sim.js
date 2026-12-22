// Tests dense codes (tools/dense.js) against pretend phone photos and writes what it finds to tools/dense-tests.json.
// Research, not part of `npm test`. Needs Python with numpy and Pillow (and zxing-cpp for the colour-code comparison).
//
//   node tools/dense-sim.js                      the whole table (slow: tens of minutes)
//   node tools/dense-sim.js sweep '[{"n":177,"bits":2,"rate":16,"level":"video","trials":10,"seed":1}, ...]'   several settings, one line each
//   node tools/dense-sim.js try n=177 bits=2 rate=16 level=medium trials=10 [ppc=3] [taps=5] ...   one setting, with detail
//
// A pretend photo is made by tools/dense-sim-photo.py, which is color-sim.py's camera with its numbers made
// adjustable: the code is shown at a size that is not a whole number of pixels a cell, tilted, turned, blurred,
// dimmed on one side, given grain and saved as a JPEG. "medium" is exactly what color-sim.py does, at 3 photo
// pixels a cell, which is the size where today's full colour code just reads there (550 pixels for 185 cells).
// A trial passes only if the bytes that come back are the bytes that went in. A wrong answer that was accepted
// would be counted separately as `wrong` (the CRC-32 is there so that this stays at none).
'use strict';
const fs = require('fs'), os = require('os'), path = require('path'), { spawn, fork } = require('child_process'), readline = require('readline');
const dense = require('./dense.js');
const TMP = process.env.DENSE_TMP || os.tmpdir(), SCALE = 8;

const LEVELS = {
  mild: { ppc: 4, blur: .7, noise: .015, tilt: .02, turn: 4, dim: [.85, .95], quality: 95, subsampling: 0 },
  medium: { ppc: 3, blur: 1, noise: .025, tilt: .04, turn: 8, dim: [.7, .9], quality: 95, subsampling: 0 },     // color-sim.py's photo()
  harsh: { ppc: 2.5, blur: 1.3, noise: .04, tilt: .06, turn: 12, dim: [.6, .85], quality: 85, subsampling: 0, gamma: .25, mix: 1.3 },
  video: { ppc: 3, blur: 1, noise: .025, tilt: .04, turn: 8, dim: [.7, .9], quality: 85, subsampling: 2 },      // color-sim.py's video frame: colour at half sharpness
  sensor: { ppc: 3, blur: 1, noise: .025, tilt: .04, turn: 8, dim: [.7, .9], quality: 95, subsampling: 0, mosaic: 1 }, // medium, with one colour per sensor pixel
  // Things the five above leave out. The first four are medium with one thing more; `together` is all of them, and colour at half sharpness.
  bowed: { ppc: 3, blur: 1, noise: .025, tilt: .04, turn: 8, dim: [.7, .9], quality: 95, subsampling: 0, bow: -.015 },
  light: { ppc: 3, blur: 1, noise: .025, tilt: .04, turn: 8, dim: [.7, .9], quality: 95, subsampling: 0, light: 1 },
  glare: { ppc: 3, blur: 1, noise: .025, tilt: .04, turn: 8, dim: [.7, .9], quality: 95, subsampling: 0, light: 1, haze: .08 },
  together: { ppc: 4, blur: 1.2, noise: .015, tilt: .04, turn: 8, dim: [.7, .9], quality: 90, subsampling: 2, light: 1, haze: .05, bow: -.01, mosaic: 1 },
};
const FIRST = ['mild', 'medium', 'harsh', 'video', 'sensor'], LATER = ['bowed', 'light', 'glare', 'together'];

// One Python camera per process.
let camera, waiting = [], pictures = 0; // `pictures` counts the code pictures written, so the camera knows when the file is a new one
const shoot = request => new Promise(resolve => {
  if (!camera) {
    camera = spawn('python3', [path.join(__dirname, 'dense-sim-photo.py')], { stdio: ['pipe', 'pipe', 'inherit'] });
    readline.createInterface({ input: camera.stdout }).on('line', line => waiting.shift()(JSON.parse(line)));
  }
  waiting.push(resolve); camera.stdin.write(JSON.stringify(request) + '\n');
});
const bytesOf = (length, seed) => { const next = dense.rng(seed), out = Buffer.alloc(length); for (let i = 0; i < length; i++) out[i] = next() >>> 24; return out; };

// Runs `trials` photos of one setting. job: { n, bits, rate, level, trials, seed, ...overrides of the level, taps, sub, passes, payload }
const run = async job => {
  const level = { ...LEVELS[job.level], ...job.over }, out = { ok: 0, wrong: 0, trials: job.trials, notFound: 0, noHeader: 0, raw: 0, rounds: 0, ms: 0, passes2: 0 };
  if (job.baseline) { for (let t = 0; t < job.trials; t++) if ((await shoot({ baseline: true, seed: job.seed + t, ...level })).ok) out.ok++; return out; }
  const capacity = dense.plan(job.n, job.bits, job.rate).capacity, file = path.join(TMP, `dense-${process.pid}`);
  for (let t = 0; t < job.trials; t++) {
    if (t === 5 && !out.ok && !job.patient) { out.trials = 5; break; } // hopeless: stop early
    // A new message every few photos; a new photo every time.
    if (t % 5 === 0) { job.data = job.payload ? Buffer.from(job.payload, 'base64') : bytesOf(capacity, job.seed * 7919 + t + 1); job.code = dense.encode(job.data, job); pictures++; fs.writeFileSync(file + '.png', dense.png(job.code, { scale: SCALE, margin: 4 })); }
    const shot = await shoot({ png: file + '.png', out: file + '.rgb', scale: SCALE, seed: job.seed * 104729 + t, which: pictures, ...level });
    const img = fs.readFileSync(file + '.rgb'), stats = { truth: job.code.word }, began = Date.now();
    try {
      const back = dense.decodePhoto(img, shot.w, shot.h, { stats, taps: job.taps, sub: job.sub, span: job.span, passes: job.passes, rounds: job.rounds });
      back.equals(job.data) ? out.ok++ : out.wrong++;
    } catch (e) { if (/No code/.test(e.message)) out.notFound++; else if (/header/.test(e.message)) out.noHeader++; }
    out.ms += Date.now() - began; out.raw += stats.rawErrors ? stats.rawErrors[0] : 0; out.rounds += stats.rounds || 0; if (stats.passes > 1) out.passes2++;
  }
  out.raw = +(out.raw / out.trials).toFixed(4); out.rounds = Math.round(out.rounds / out.trials); out.ms = Math.round(out.ms / out.trials);
  return out;
};

// Shares jobs out among as many copies of this script as there are processors.
const runAll = (jobs, each) => new Promise(resolve => {
  let next = 0, busy = 0;
  const workers = Array.from({ length: Math.min(jobs.length, +process.env.DENSE_WORKERS || os.cpus().length) }, () => fork(__filename, ['worker']));
  const give = w => { if (next < jobs.length) { busy++; w.send({ i: next, job: jobs[next++] }); } else { w.kill(); if (!busy) resolve(); } };
  for (const w of workers) { w.on('message', ({ i, result }) => { busy--; each(jobs[i], result); give(w); }); give(w); }
});

const main = async () => {
  const [verb, ...rest] = process.argv.slice(2);
  if (verb === 'worker') {
    process.on('message', async ({ i, job }) => process.send({ i, result: await run(job) }));
    process.on('disconnect', () => { if (camera) camera.kill(); process.exit(0); });
    return;
  }
  if (verb === 'try') {
    const job = { n: 177, bits: 2, rate: 16, level: 'medium', trials: 10, seed: 1, over: {} };
    for (const word of rest) { const [k, v] = word.split('='); if (k in job || ['taps', 'sub', 'span', 'passes', 'rounds', 'baseline'].includes(k)) job[k] = isNaN(v) ? v : +v; else job.over[k] = +v; }
    const result = await run(job);
    console.log(JSON.stringify({ ...job, code: undefined, data: undefined, capacity: job.baseline ? 8578 : dense.plan(job.n, job.bits, job.rate).capacity, ...result }));
    camera.kill(); return;
  }
  if (verb === 'sweep') { // many settings from a JSON list of jobs on the command line; prints one line each
    const jobs = JSON.parse(rest[0]);
    await runAll(jobs, (job, result) => console.log(JSON.stringify({ ...job, capacity: job.baseline ? 8578 : dense.plan(job.n, job.bits, job.rate).capacity, ...result })));
    return;
  }
  await table();
};
// The whole table. Each entry of `asks` is one setting; long ones are cut into pieces so every processor has work.
const table = async () => {
  const pack = require('./pack.js'), started = Date.now();
  const GRIDS = [109, 177, 250], WIDTH = 555;
  const SETTINGS = [[1, 16], [1, 24], [1, 28], [2, 12], [2, 16], [2, 20], [2, 24], [2, 28], [3, 12], [3, 16], [3, 20], [3, 24], [3, 26], [3, 28], [3, 29]];
  const asks = [], ask = (group, what, trials) => asks.push({ group, ...what, trials, seed: 11 });
  for (const level of FIRST) {
    const trials = level === 'medium' ? 50 : 20;
    ask('baseline', { baseline: 1, level }, trials);
    for (const n of GRIDS) for (const [bits, rate] of SETTINGS) ask('grid', { n, bits, rate, level }, trials);
  }
  // What those leave out, for fewer settings.
  for (const level of LATER) for (const n of [109, 177]) for (const [bits, rate] of [[1, 24], [2, 16], [2, 24], [3, 16], [3, 24]]) ask('grid', { n, bits, rate, level }, 20);
  // The same picture size for every grid: 555 photo pixels across the code and its margin, which is the full colour code at 3 pixels a cell.
  for (const n of [109, 141, 177, 213, 250]) for (const [bits, rate] of [[2, 16], [2, 24], [2, 28], [3, 16], [3, 24], [3, 28]]) ask('same_size', { n, bits, rate, level: 'medium', over: { ppc: +(WIDTH / (n + 16)).toFixed(4) } }, 20);
  // The 177 grid at other sizes in the photo.
  for (const ppc of [1.5, 2, 2.5, 4, 6]) { ask('size', { baseline: 1, level: 'medium', over: { ppc } }, 20); for (const [bits, rate] of [[1, 24], [2, 16], [2, 24], [3, 16], [3, 24], [3, 28]]) ask('size', { n: 177, bits, rate, level: 'medium', over: { ppc } }, 20); }
  // The real thing: every Plus game behind one menu, packed as the reader expects it.
  const html = fs.readFileSync(path.join(__dirname, '../apps/beam/arcade.html'), 'utf8'), text = pack.packBeam(html), packed = pack.read(text.slice('miniapp:'.length));
  const fit = dense.encode(packed, { n: 177, bits: 3 });
  for (const level of Object.keys(LEVELS)) ask('arcade', { n: 177, bits: 3, rate: fit.rate, level, payload: packed.toString('base64'), patient: 1 }, 20);

  const tally = async list => {
    const pieces = [];
    list.forEach((a, i) => { for (let from = 0; from < a.trials; from += 25) pieces.push({ ...a, group: undefined, i, trials: Math.min(25, a.trials - from), seed: a.seed + from * 13 + (a.extra || 0) }); });
    let done = 0;
    await runAll(pieces, (piece, r) => {
      const a = list[piece.i]; a.result = a.result || { ok: 0, wrong: 0, trials: 0, notFound: 0, noHeader: 0 };
      for (const k in a.result) a.result[k] += r[k];
      if (++done % 20 === 0) console.error(`${done}/${pieces.length} pieces, ${Math.round((Date.now() - started) / 1000)} s`);
    });
  };
  await tally(asks);
  // The headline needs more than 50 photos behind it. For each grid, take the biggest settings that passed every
  // medium photo so far and give them 250 more.
  const medium = n => asks.filter(a => a.group === 'grid' && a.n === n && a.level === 'medium').sort((a, b) => dense.plan(n, b.bits, b.rate).capacity - dense.plan(n, a.bits, a.rate).capacity);
  const more = GRIDS.flatMap(n => medium(n).filter(a => a.result.ok === a.result.trials).slice(0, 2)).map(a => ({ ...a, result: undefined, trials: 250, extra: 100000, first: a }));
  await tally(more);
  for (const m of more) for (const k in m.result) m.first.result[k] += m.result[k];

  const short = r => ({ ok: r.ok, photos: r.trials, ...(r.wrong ? { wrong: r.wrong } : {}), ...(r.notFound + r.noHeader ? { not_found: r.notFound + r.noHeader } : {}) });
  const rows = (group, keys) => {
    const out = [];
    for (const a of asks.filter(a => a.group === group)) {
      const id = keys(a), key = JSON.stringify(id); let row = out.find(r => r.key === key);
      if (!row) out.push(row = { key, ...id, results: {} });
      row.results[a.level === 'medium' && a.over ? a.over.ppc : a.level] = short(a.result);
    }
    return out.map(({ key, ...row }) => row);
  };
  const describe = a => a.baseline ? { code: 'colour code (3 QR codes)', cells: 177, bits_per_cell: 3, bytes: 8578 } : { code: 'dense', cells: a.n, cells_with_frame: a.n + 8, bits_per_cell: a.bits * 3, rate: a.rate + '/32', bytes: dense.plan(a.n, a.bits, a.rate).capacity };
  const passes = r => r.photos >= 300 && r.ok >= r.photos * .99;
  const grid = rows('grid', describe);
  const best = n => grid.filter(g => g.cells === n && passes(g.results.medium)).sort((a, b) => b.bytes - a.bytes)[0] || null;
  const results = {
    about: 'Simulated only: pretend photos from tools/dense-sim-photo.py, which is the camera of tools/color-sim.py. What a real phone has read is in reader/TESTING.md. ok/photos: how many photos gave back exactly the bytes put in.',
    levels: LEVELS,
    level_notes: { medium: 'exactly color-sim.py photo(): 3 photo pixels a cell, blur 1 px, grain 0.025, tilt, turn, one side dimmed, JPEG 95', video: 'medium, but JPEG 85 with colour at half resolution (color-sim.py video frame)', sensor: 'medium, plus a sensor that sees one colour per pixel (Bayer) and fills in the rest', harsh: '2.5 pixels a cell, more blur, grain, tilt and colour mixing, and an unknown tone curve', mild: '4 pixels a cell, less of everything', bowed: 'medium, and a lens that bows straight lines', light: 'medium, but colours mix and blur as light does, not as pixel values do', glare: 'light, and 8% of white shining on the glass, so that black is grey', together: '4 pixels a cell: bowed, blurred as light, 5% glare, one colour per sensor pixel, JPEG 90 with colour at half resolution' },
    baseline: rows('baseline', describe)[0],
    grids: grid,
    headline: Object.fromEntries(GRIDS.map(n => [n, best(n)])),
    same_size: { photo_pixels_across: WIDTH, note: 'every grid squeezed into the same 555 photo pixels (code plus 4 cells of margin each side), medium otherwise', rows: rows('same_size', a => ({ ...describe(a), pixels_per_cell: a.over.ppc })).map(r => ({ ...r, result: Object.values(r.results)[0], results: undefined })) },
    by_size: { note: 'medium, with the code at other sizes in the photo; keys are photo pixels a cell (3 is in `grids`)', rows: rows('size', describe) },
    arcade: { file: 'apps/beam/arcade.html', page_bytes: Buffer.byteLength(html.trim()), packed_bytes: packed.length, code: describe({ n: 177, bits: 3, rate: fit.rate }), unpacks_to_the_page: pack.unpack('miniapp:' + pack.write(packed)) === html.trim(), results: rows('arcade', () => ({}))[0].results },
    seconds: Math.round((Date.now() - started) / 1000),
  };
  fs.writeFileSync(path.join(__dirname, 'dense-tests.json'), JSON.stringify(results, null, 2) + '\n');
  console.log(JSON.stringify({ baseline: results.baseline, headline: results.headline, arcade: results.arcade }, null, 1));
};
if (require.main === module) main();
exports.LEVELS = LEVELS; exports.run = run;

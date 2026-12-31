// What the dense codes of tools/dense.js hold in a picture 375 page pixels wide, and how that compares with the
// dense codes a real iPhone was shown on 22 December 2026.  ARITHMETIC ONLY: it asks tools/dense.js how many bytes
// a code of a given size holds.  It reads nothing and photographs nothing.
//
//     node research/sim/dense-in-375.js            prints the tables
//     node research/sim/dense-in-375.js --write    and writes results/dense-in-375.txt
//
// The phone results quoted here were not made by this folder.  They are copied from reader/TESTING.md, NEXT.md and
// tools/site/color.html as they stood on 22 December 2026, and the sizes on the page are from the pages built at
// commits aea72de (first try) and 12dc9ac (second try) and 148afe5 (the 5 KB game).  See E17 in ../log.md.
const fs = require('fs'), path = require('path');
const dense = require('../../tools/dense.js');

const WIDE = 375, GOAL = 100000, MARGIN = 4;            // page pixels across; bytes; cells of white round a code
const lines = [], say = s => lines.push(s);
const num = n => Math.round(n).toLocaleString('en-US');
// The lowest rate that fits, which is what dense.encode picks: the most of the code spare for mending.
const rateFor = (n, m, bytes, marker) => [16, 18, 20, 22, 24, 26, 28, 30].find(r => dense.plan(n, m, r, marker).capacity >= bytes);

say('Dense codes (tools/dense.js) in a picture 375 page pixels wide.  ARITHMETIC ONLY.');
say('');
say('1. What a dense code 375 page pixels wide holds, by the size of its cells.');
say('   The code has a black frame of 4 cells and 4 cells of white round it, and a small QR code in its middle');
say('   (the marker).  "Spare" is the share of the data cells given to mending errors.');
say('');
say('   page pixels   cells    data     bits     spare   bytes     of 100 KB   bits of app to a page');
say('   to a cell     across   square   a cell                                 pixel of the picture');
for (const px of [3, 2, 1]) {
  const n = Math.floor(WIDE / px) - 2 * MARGIN - 8;      // the data square: what is left inside margin and frame
  for (const m of [1, 2, 3]) for (const r of [16, 28]) {
    const p = dense.plan(n, m, r, true), wide = (p.T + 2 * MARGIN) * px;
    say(`   ${String(px).padEnd(13)} ${String(p.T).padEnd(8)} ${String(n).padEnd(8)} ${String(3 * m).padEnd(8)} ${(Math.round(100 - r / 0.32) + '%').padEnd(7)} ${num(p.capacity).padStart(7)}   ${(p.capacity / GOAL * 100).toFixed(0).padStart(5)}%      ${(p.capacity * 8 / (wide * wide)).toFixed(2).padStart(6)}`);
  }
}
say('');
say(`   100 KB in ${WIDE} x ${WIDE} page pixels is ${(GOAL * 8 / (WIDE * WIDE)).toFixed(2)} bits of app to a page pixel of the picture.`);
say('');

// What a real iPhone was shown.  name, bytes, data square, bits a channel, page pixels to a cell, marker, what happened.
const ORBIT = 2556, ARCADE = 16751;
const shown = [
  ['first try (page as built at aea72de)', [
    ['Orbit Plus', ORBIT, 109, 1, 3, false, 'opened, not every time'],
    ['Plus Arcade', ARCADE, 221, 2, 3, false, 'did not read'],
    ['Plus Arcade', ARCADE, 177, 3, 3, false, 'did not read'],
  ]],
  ['second try, the picture button (page as built at 12dc9ac)', [
    ['Orbit Plus', ORBIT, 109, 1, 3, false, 'opened at the first press'],
    ['Orbit Plus', ORBIT, 86, 2, 3, false, 'opened at the first press'],
    ['Orbit Plus', ORBIT, 70, 3, 3, false, 'opened at the third press'],
    ['Plus Arcade', ARCADE, 171, 3, 2, false, 'did not open'],
  ]],
];
say('2. The dense codes a real iPhone was shown on 22 December 2026, from a MacBook\'s own screen at about a');
say('   hand\'s length.  MEASURED BY OTHER SESSIONS, copied from reader/TESTING.md.  The sizes are worked out here');
say('   and agree with the pages built at those commits (cells across, width and spare).  What the MacBook\'s');
say('   display was set to, and how many camera pixels each cell got, were not recorded.');
for (const [when, codes] of shown) {
  say('');
  say(`   ${when}`);
  say('   code          bytes    cells    bits     page pixels   wide on    spare   bits of app to a   what happened');
  say('                          across   a cell   to a cell     the page           page pixel');
  for (const [name, bytes, n, m, px, marker, what] of codes) {
    const r = rateFor(n, m, bytes, marker), p = dense.plan(n, m, r, marker), wide = (p.T + 2 * MARGIN) * px;
    say(`   ${name.padEnd(13)} ${num(bytes).padStart(6)}   ${String(p.T).padEnd(8)} ${String(3 * m).padEnd(8)} ${String(px).padEnd(13)} ${String(wide).padEnd(10)} ${(Math.round(100 - r / 0.32) + '%').padEnd(7)} ${(bytes * 8 / (wide * wide)).toFixed(2).padEnd(18)} ${what}`);
  }
}
say('');
say('   Also that day: a 5 KB game in a dense code 105 cells across at 6 bits a cell did not read.  The colour page');
say('   as built then (148afe5) drew it 4 page pixels to a cell, 452 wide.  Where it was tried from and the error');
say('   code were not noted.');
say('');

// The comparison the goal turns on.
const read = dense.plan(70, 3, 16, false), readWide = (read.T + 2 * MARGIN) * 3;
const same = dense.plan(109, 3, 16, false), best = dense.plan(359, 3, 28, true);
say('3. The goal against the densest dense code a real iPhone has read.');
say(`   That code: Orbit Plus, ${num(ORBIT)} bytes at 9 bits a cell, cells 3 page pixels wide, half of it spare, ${readWide} page pixels`);
say(`   wide: ${(ORBIT * 8 / (readWide * readWide)).toFixed(2)} bits of app to a page pixel of the picture.`);
say(`   The same kind of code made 375 page pixels wide holds ${num(same.capacity)} bytes (${(same.capacity * 8 / (WIDE * WIDE)).toFixed(2)} bits to a page pixel).`);
say(`   100 KB is ${(GOAL / same.capacity).toFixed(0)} times that.`);
say(`   The same design with cells one page pixel wide and an eighth of it spare holds ${num(best.capacity)} bytes.`);
say('   No phone has read a dense code with cells smaller than 3 page pixels: the one try at 2 did not open.');

console.log(lines.join('\n'));
if (process.argv.includes('--write')) {
  const out = path.join(__dirname, 'results', 'dense-in-375.txt');
  fs.writeFileSync(out, lines.join('\n') + '\n');
  console.log('\nWritten to ' + path.relative(process.cwd(), out));
}

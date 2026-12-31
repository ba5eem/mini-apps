// Builds the website in site/ from tools/site and apps/catalog.json. Run with: npm run build
const fs = require('fs'), path = require('path'), crypto = require('crypto'), QR = require('qrcode'), { pack, packColor, packBeam, size, LIMIT, COLOR_LIMIT, BEAM_LIMIT } = require('./pack'), color = require('./color'), beam = require('./beam'), dense = require('./dense'), { read: packedBytes } = require('./pack'), { arcade, bigArcade } = require('./arcade'), { lux, LUX_LIMIT } = require('./lux');
const CATEGORIES = require('./categories');
const root = path.join(__dirname, '..');
const read = (...p) => fs.readFileSync(path.join(root, ...p), 'utf8');
const write = (file, text) => { const p = path.join(root, 'site', file); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, text); };
const copy = (from, to) => { const p = path.join(root, 'site', to); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.copyFileSync(path.join(root, from), p); };
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

const EMAIL = 'hello@cyclebyte.dev', REPO = 'https://github.com/ba5eem/mini-apps';
// Where people download Mini Reader. Until there is a link, pages say it's on the way.
const { readerName, readerLink, getLink, libraryVersion = 3 } = require('../package.json');
const reader = process.env.READER_LINK || readerLink;
// The site's address, worked out from the Get page's address so the two can't disagree.
const SITE = getLink.replace(/get\/$/, '');
// Files copied as they are. The two pictures are made by tools/make-art.js.
const STATIC = ['style.css', 'mark.svg', 'fraunces.woff2', 'fraunces-italic.woff2', 'og.png', 'touch-icon.png'];

const rgb = hex => [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255);
const six = hex => (hex.length === 4 ? hex.replace(/[0-9a-f]/gi, '$&$&') : hex).toLowerCase();
// Black or white text, whichever is easier to read on the app's color.
const ink = hex => {
  const [r, g, b] = rgb(six(hex)).map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  return .2126 * r + .7152 * g + .0722 * b > .179 ? '#0b0f14' : '#fff';
};
// Hue (0 to 360), saturation and lightness (0 to 1), for putting the mosaic in rainbow order.
const hsl = hex => {
  const [r, g, b] = rgb(six(hex)), max = Math.max(r, g, b), min = Math.min(r, g, b), l = (max + min) / 2, d = max - min;
  const h = !d ? 0 : max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4;
  return [h * 60, d ? d / (1 - Math.abs(2 * l - 1)) : 0, l];
};

// `files: false` only reads the app, for tools/make-art.js, and writes nothing into site/.
async function loadApp({ file, kind, category, about, uses }, { files = true } = {}) {
  const html = read('apps', file).trim(), link = pack(html), id = path.basename(file, '.html');
  const find = (re, what) => { const m = html.match(re); if (!m) throw new Error(`${file} has no ${what}`); return esc(m[1]); };
  const color = find(/name=theme-color content=(#(?:[0-9a-f]{3}){1,2})\b/i, 'theme-color');
  const code = QR.create(link, { errorCorrectionLevel: 'L' }).modules, margin = 2, modules = code.size + margin * 2;
  // The code's squares, four to a letter, so the library can draw it only when someone asks for it.
  let bits = '';
  for (let i = 0; i < code.data.length; i += 4) bits += ((code.data[i] << 3) | (code.data[i + 1] << 2) | (code.data[i + 2] << 1) | code.data[i + 3]).toString(16);
  if (files) write(`library/a/${id}.json`, JSON.stringify({ link, n: code.size, bits }));
  const svg = await QR.toString(link, { type: 'svg', errorCorrectionLevel: 'L', margin });
  const title = find(/<title>([^<]+)/, 'title');
  if (files) copy(`apps/previews/${id}.jpg`, `previews/${id}.jpg`);
  return {
    id, kind, category, about, uses, link, color, title, ink: ink(color), icon: find(/name=icon content=([^ >]+)/, 'icon'),
    modules: code.size, bytes: size(link), kb: (size(link) / 1000).toFixed(1),
    // The page draws every square a whole number of pixels wide (--n squares), so codes stay crisp enough to scan.
    qr: `<div class="qr" style="--n:${modules}" role="img" aria-label="QR code for ${title}">${svg}</div>`,
  };
}

// The Plus games, in apps/color/ and listed in apps/plus.json: <id>-plus.html is a bigger version of apps/<id>.html, and any
// other name is a game that only comes as a Plus game. They are too big
// for the promises made about nano apps (under 2 KB, an ordinary QR code), so they are kept out of the catalog and its
// counts, and each gets a colour code: site/color/<its name>.png, one pixel to a square with `margin` around it.
// The widest a Plus game's colour code may be: a real iPhone didn't read one of 177 squares. It leaves room for about 2.9 KB.
// "move" in plus.json splits a game's three codes another way, for one an iPhone didn't read (see layers() in color.js).
const WIDEST = 105;
function loadPluses(apps, margin = 2) {
  return JSON.parse(read('apps/plus.json')).map(({ file, about, uses, move }) => {
    const id = path.basename(file, '.html'), from = apps.find(x => `${x.id}-plus` === id), html = read('apps/color', file).trim();
    if (id.endsWith('-plus') && !from) throw new Error(`apps/color/${file} has no smaller version in the catalog. A new game's name doesn't end in -plus.`);
    if (apps.some(x => x.id === id)) throw new Error(`apps/color/${file} has the same name as an app in the catalog`);
    const link = packColor(html), code = color.layers(link, move), find = re => esc(html.match(re)[1]), theme = find(/name=theme-color content=(#[0-9a-f]+)/i);
    write(`color/${id}.png`, color.png(code, { margin }));
    write(`library/a/${id}.json`, JSON.stringify({ link, n: code.n, png: `../color/${id}.png` }));
    copy(`apps/previews/${id}.jpg`, `previews/${id}.jpg`);
    return { id, from, link, code, about, uses, category: 'plus', plus: true, color: theme, ink: ink(theme), title: find(/<title>([^<]+)/), icon: find(/name=icon content=([^ >]+)/), bytes: size(link), kb: (size(link) / 1000).toFixed(1) };
  });
}

// The Bitzy symbol: a square shaped like a QR code, where every other square is one nano app in its own
// color, in rainbow order with the greys last. It grows with the catalog up to 500 apps, so the squares stay
// big enough to press. Past that it shows apps picked evenly across the rainbow, as many as fill the square.
// --i runs from 0 to 90 however many apps there are, so the squares always light up in about a second.
const rainbow = apps => [...apps].sort((a, b) => {
  const A = hsl(a.color), B = hsl(b.color), ga = A[1] < .12, gb = B[1] < .12;
  return ga !== gb ? ga - gb : ga ? A[2] - B[2] : A[0] - B[0] || A[2] - B[2];
});
const MOST = 500;
function mosaic(apps, link) {
  const all = rainbow(apps), room = n => n * n - 27; // three 3 by 3 corners are taken
  let N = 11; while (room(N) < all.length && room(N + 1) <= MOST) N++;
  const shown = Math.min(all.length, room(N)), order = Array.from({ length: shown }, (_, i) => all[Math.floor(i * all.length / shown)]);
  const size = 520, gap = 7, cell = (size - gap * (N - 1)) / N, at = i => (i * (cell + gap)).toFixed(1), n = v => v.toFixed(1);
  const corners = [[0, 0], [0, N - 3], [N - 3, 0]];
  let out = '', i = 0;
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    const corner = corners.find(([cr, cc]) => r >= cr && r < cr + 3 && c >= cc && c < cc + 3);
    if (corner) {
      if (r !== corner[0] || c !== corner[1]) continue;
      const w = cell * 3 + gap * 2, x = c * (cell + gap), y = r * (cell + gap), first = !r && !c;
      out += `<rect x="${n(x + cell * .3)}" y="${n(y + cell * .3)}" width="${n(w - cell * .6)}" height="${n(w - cell * .6)}" rx="${n(cell * .25)}" fill="none" stroke="#0b0c0e" stroke-width="${n(cell * .6)}"/>`
        + `<rect x="${n(x + w / 2 - cell * .38)}" y="${n(y + w / 2 - cell * .38)}" width="${n(cell * .76)}" height="${n(cell * .76)}" rx="${n(cell * .12)}" fill="${first ? '#ff4d1a' : '#0b0c0e'}"/>`;
      continue;
    }
    const a = order[i++], box = `x="${at(c)}" y="${at(r)}" width="${n(cell)}" height="${n(cell)}" rx="${n(cell * .16)}"`;
    if (!a) out += `<rect ${box} fill="#e9e8e4"/>`;
    else {
      const square = `<rect ${box} fill="${six(a.color)}"${hsl(a.color)[2] > .9 ? ' stroke="#cfcdc7"' : ''} style="--i:${Math.round(i * 90 / order.length)}"/>`;
      out += link ? `<a href="${link}#${a.id}" aria-label="${a.title}, ${a.kb} KB"><title>${a.title}, ${a.kb} KB</title>${square}</a>` : square;
    }
  }
  return `<svg class="mosaic" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${size} ${size}"${link ? '' : ' role="img" aria-label="The Bitzy symbol"'}>${out}</svg>`;
}
// The icon, for the browser tab, beside the name and on the iPhone's home screen: a picture in the style of
// the mosaic, not real apps. Color runs off all four sides, in rainbow rows with thin black lines, and the
// three corner marks sit one square in so the iPhone's rounded corners don't cut them.
// `round` rounds the tile itself. The iPhone rounds its own, so its picture stays square.
const icon = ({ round = 0 } = {}) => {
  const S = 1024, N = 11, gap = 12, over = 14, black = '#0b0c0e', cell = (S + 2 * over - (N - 1) * gap) / N;
  const n = v => +v.toFixed(1), at = i => i * (cell + gap) - over, marks = [[1, 1], [1, N - 4], [N - 4, 1]];
  const hex = (h, s, l) => '#' + [0, 8, 4].map(v => { const k = (v + h / 30) % 12; return Math.round(255 * (l - s * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1)))).toString(16).padStart(2, '0'); }).join('');
  let out = `<rect width="${S}" height="${S}" fill="${black}"/>`, i = 0;
  for (let r = 0; r < N; r++) for (let c = 0; c < N; c++) {
    if (marks.some(([y, x]) => r >= y && r < y + 3 && c >= x && c < x + 3)) continue;
    const color = hex(i * 340 / (N * N - 27), [.8, .7, .86, .74][i % 4], [.54, .61, .49, .58, .52][i % 5]); i++;
    out += `<rect x="${n(at(c))}" y="${n(at(r))}" width="${n(cell)}" height="${n(cell)}" rx="${n(cell * .16)}" fill="${color}"/>`;
  }
  marks.forEach(([r, c], j) => {
    const w = cell * 3 + gap * 2, x = at(c), y = at(r);
    out += `<rect x="${n(x + cell * .3)}" y="${n(y + cell * .3)}" width="${n(w - cell * .6)}" height="${n(w - cell * .6)}" rx="${n(cell * .25)}" fill="${black}" stroke="#fff" stroke-width="${n(cell * .6)}"/>`
      + `<rect x="${n(x + w / 2 - cell * .38)}" y="${n(y + w / 2 - cell * .38)}" width="${n(cell * .76)}" height="${n(cell * .76)}" rx="${n(cell * .12)}" fill="${j ? '#fff' : '#ff4d1a'}"/>`;
  });
  const clip = round ? `<clipPath id="tile"><rect width="${S}" height="${S}" rx="${round}"/></clipPath>` : '';
  return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${S} ${S}">${clip}<g${round ? ' clip-path="url(#tile)"' : ''}>${out}</g></svg>`;
};
exports.mosaic = mosaic; exports.loadApp = loadApp; exports.icon = icon;

// The sender for a file by moving code (docs/moving-code-megabytes-design.md): one file with its style and
// script inside it, which loads nothing. Its first lines let only that one style and that one script run, by
// their fingerprints, and forbid everything else, so it can't fetch or send. It is not wrapped like the other
// pages, because it has to work saved to a disk with none of the site beside it.
function sendPage() {
  const { FILE_LIMIT } = require('./pack'), named = s => s.replaceAll('Mini Reader', readerName);
  const script = named(['qr-make.js', 'send-core.js', 'send.js'].map(f => read('tools/site', f).trim()).join('\n'));
  if (/<\/script/i.test(script)) throw new Error('The sender page\'s script would end early.');
  const hash = text => `'sha256-${require('crypto').createHash('sha256').update(text).digest('base64')}'`;
  let html = named(read('tools/site', 'send.html')).replace(/\{\{(FILE_MB|SITE|REPO)\}\}/g, (m, key) => ({ FILE_MB: FILE_LIMIT / 1e6, SITE, REPO })[key]);
  const style = html.match(/<style>([\s\S]*?)<\/style>/)[1];
  const csp = `default-src 'none'; script-src ${hash(script)}; style-src ${hash(style)}; base-uri 'none'; form-action 'none'`;
  html = html.replace('{{CSP}}', csp).replace('{{SCRIPT}}', () => script);
  // The page says its own weight, and saying it must not change it by enough to matter.
  return html.replace('{{PAGE_KB}}', Math.round(Buffer.byteLength(html) / 1000));
}
exports.sendPage = sendPage;

// The library is one big code. It is `wide` squares across, with three 3 by 3 corners taken, so it needs this many rows.
const rowsFor = (count, wide) => Math.ceil((count + 27) / wide);
const NARROW = 12;   // squares across on a phone. On a wide screen the code is as close to square as it can be.
const uses = a => a.uses ? esc(a.uses.toLowerCase().replace(/gps|nfc|face id/g, m => m === 'face id' ? 'Face ID' : m.toUpperCase())) : '';
// The Plus games come first in version 3: the top of the wall, and the first list of names. Version 2 is one QR code
// drawn from the catalog, so it goes without them.
function library(apps, pluses) {
  const WIDE = Math.ceil(Math.sqrt(apps.length + 27));
  const order = rainbow(apps), rows = rowsFor(apps.length, WIDE), rowsM = rowsFor(apps.length, NARROW);
  const cat = Object.fromEntries(CATEGORIES.map(c => [c.id, c]));
  // --d is how far down the code a square sits (0 to 1), so the squares can light up from the top.
  const squares = order.map((a, i) => `<a class="sq" id="${a.id}" href="#${a.id}" style="--c:${six(a.color)};--d:${(i / order.length).toFixed(2)}" aria-label="${a.title}, ${a.kb} KB"></a>`).join('');
  // Pale squares fill the last row. The wide and the narrow code need different numbers of them.
  const spare = wide => wide * rowsFor(apps.length, wide) - 27 - apps.length;
  const fillers = Array.from({ length: Math.max(spare(WIDE), spare(NARROW)) }, (_, i) => `<i class="sq none${i < spare(WIDE) ? ' w' : ''}${i < spare(NARROW) ? ' n' : ''}"></i>`).join('');
  const eyes = '<i class="eye a"></i><i class="eye b"></i><i class="eye c"></i>';
  const all = [...pluses, ...order];
  const names = CATEGORIES.map(c => [c, all.filter(a => a.category === c.id).sort((a, b) => a.title.localeCompare(b.title))]).filter(([, list]) => list.length)
    .map(([c, list]) => `<div class="group" data-group="${c.id}"><h3><span aria-hidden="true">${c.icon}</span> ${esc(c.name)}</h3><ul>${list.map(a => `<li><a href="#${a.id}">${a.title}</a></li>`).join('')}</ul></div>`).join('\n');
  // What the page needs to know about each app. The code itself is fetched when the app is opened.
  const data = all.map(a => ({ id: a.id, t: a.title, i: a.icon, c: six(a.color), ink: a.ink, a: a.about, kb: a.kb, g: cat[a.category] ? cat[a.category].name : '', k: [a.category, ...(a.uses ? ['hardware'] : [])], u: uses(a), ...(a.plus ? { plus: a.from ? 1 : 2 } : {}) }));
  return {
    ROWS: rows, ROWS_M: rowsM, WIDE, NARROW, SQUARES: eyes + squares + fillers, NAMES: names,
    APP_DATA: JSON.stringify(data).replace(/</g, '\\u003c'),
  };
}

// The Lux codes on the colour codes page (tools/lux.js): two to try on a phone, labelled with their rows in reader/TESTING.md.
async function luxCodes() {
  const pages = [{ file: 'lux-arcade', page: arcade() }, { file: 'lux-big-arcade', page: bigArcade() }], num = n => n.toLocaleString('en-US');
  fs.mkdirSync(path.join(root, 'apps/lux'), { recursive: true });
  fs.writeFileSync(path.join(root, 'apps/lux/big-arcade.html'), pages[1].page + '\n');
  const codes = [];
  for (const { file, page } of pages) {
    const code = await lux(page, file.replace('lux-', ''));
    write(`color/${file}.png`, code.png);
    codes.push({ ...code, file, title: esc(page.match(/<title>([^<]+)/)[1]), kb: (code.bytes.length / 1000).toFixed(1), games: page.match(/(\d+) games in one code/)[1] });
  }
  const [small, big] = codes;
  if (big.bytes.length < 32000 || small.size !== big.size) throw new Error('color.html says the second Lux code holds 32 KB and that both come in the same size. Change the page.');
  return {
    L_LIST: codes.map((c, i) => `<details name="lux"${i ? '' : ' open'}><summary><span><b class="tag">L${i + 1}</b> ${c.title}</span> <span class="mono">${c.kb} KB, ${c.games} games</span></summary><figure><p class="tagline"><b class="tag">L${i + 1}</b> Scan this one for test L${i + 1}.</p><div class="qr"><img src="${c.file}.png" width="${c.side}" height="${c.height}" style="width:${c.side}px" alt="Lux code for ${c.title}, with a small QR code under it"></div><figcaption class="mono">${c.side} by ${c.side} pixels, and a small QR code under it. ${num(c.bytes.length)} bytes.</figcaption></figure></details>`).join('\n'),
    L_SIDE: small.side, L_NAME: small.title, L_KB: small.kb, L_GAMES: small.games, L_BIG: big.title, L_BIG_KB: big.kb, L_BIG_GAMES: big.games,
    L_LIMIT: num(LUX_LIMIT), L_TIMES: Math.floor(LUX_LIMIT / LIMIT),
  };
}

// The colour codes page: the biggest app as an ordinary code and as a colour code, and what the tests in
// tools/color-sim.py found. The page's sentences are checked against the test results, so they can't drift apart.
function colorPage(apps, pluses) {
  const says0 = (ok, what) => { if (!ok) throw new Error(`color.html says ${what}, and it isn't. Change the page.`); };
  const a = apps.reduce((x, y) => y.bytes > x.bytes ? y : x), code = color.layers(a.link), margin = 2;
  write('color/code.png', color.png(code, { margin }));
  color.INKS.forEach((ink, i) => write(`color/${ink.name}.png`, color.png(code, { margin, only: i })));
  // A second, smaller pair for trying on a phone: one well-known app both ways, at the same square size.
  const o = apps.find(x => x.id === 'orbit'), small = color.layers(o.link);
  write('color/orbit.png', color.png(small, { margin }));
  says0(small.n < o.modules, 'the colour code for Orbit is smaller than its black-and-white one');
  // A bigger Orbit that uses the room: its colour code must be no wider than Orbit's black-and-white one.
  const plusOrbit = pluses.find(x => x.id === 'orbit-plus'), plusLink = plusOrbit.link, plus = plusOrbit.code;
  const plusBW = QR.create(plusLink, { errorCorrectionLevel: 'L' }).modules.size, widest = Math.max(...pluses.map(x => x.code.n));
  says0(widest <= WIDEST && WIDEST <= o.modules, `no Plus game's colour code is wider than ${WIDEST} squares, or than Orbit's black-and-white one`);
  // One code shows at a time, so the camera has a single code in view.
  const plusList = pluses.map((x, i) => `<details name="plus"${i ? '' : ' open'}><summary>${x.title} <span class="mono">${x.kb} KB</span></summary><figure><div class="qr"><img src="${x.id}.png" width="${x.code.n + margin * 2}" height="${x.code.n + margin * 2}" style="--n:${x.code.n + margin * 2}" alt="Colour code for ${x.title}" loading="lazy"></div><figcaption class="mono">${x.code.n} squares across.${x.from ? ` The original ${x.from.title} is ${x.from.kb} KB.` : ''}</figcaption></figure></details>`).join('\n');
  // An animated code: every bigger version of a library game in one nano app, too big for any single code, as frames in one picture.
  const arcadePage = arcade();
  fs.mkdirSync(path.join(root, 'apps/beam'), { recursive: true });
  fs.writeFileSync(path.join(root, 'apps/beam/arcade.html'), arcadePage + '\n');
  const moving = beam.stream(packBeam(arcadePage)), sheet = beam.sheet(Array.from({ length: moving.frames }, (_, f) => beam.frame(moving, f)), { margin });
  write('color/arcade-frames.png', sheet.png);
  says0(moving.bytes > COLOR_LIMIT, 'the arcade is too big for one colour code');
  // Dense codes: not QR codes at all. A ladder to try on a phone, from the most forgiving to the most packed.
  // A real iPhone read 3 and 6 bits a cell and neither 9 nor 12, so none goes past 6. The first two are the
  // kinds it read. The rest hold more by having smaller cells, and give up spare as they go.
  const num = n => n.toLocaleString('en-US');
  const bytesOf = link => Buffer.from(packedBytes(link.replace(/^miniapp:/, '')));
  // All are one size, and each has a small QR code in its middle for the camera to notice. Each holds a different
  // nano app, with one more game behind the menu at each step. The reader remembers a dense code by that small
  // QR code, which is made from what the dense code holds, so two codes holding the same app would be answered
  // from memory and tell nothing about the second.
  const fewer = only => { const page = arcade(only); return { page, title: esc(page.match(/<title>([^<]+)/)[1]), bytes: bytesOf(packBeam(page)) }; };
  const orbitBytes = bytesOf(plusLink), ladder = ['orbit', 'stack', 'snake', 'mines', 'bricks', 'merge'];
  const pair = fewer(ladder.slice(0, 2)), trio = fewer(ladder.slice(0, 3));
  // The pictures are named after what is in them, so a browser never shows a stale one.
  for (const f of fs.readdirSync(path.join(root, 'site/color'))) if (/^dense-.*\.png$/.test(f)) fs.unlinkSync(path.join(root, 'site/color', f));
  const denseWide = 375, denseMargin = 4;
  const denses = [
    { title: plusOrbit.title, bytes: orbitBytes, bits: 1, px: 3 },
    { ...pair, bits: 2, px: 3 },
    { ...trio, bits: 1, px: 2 },
    { ...fewer(ladder.slice(0, 4)), bits: 2, px: 2 },
    { ...fewer(ladder.slice(0, 5)), bits: 2, px: 2 },
    { ...fewer(ladder.slice(0, 6)), bits: 2, px: 2 },
  ].map((d, i) => {
    // As many cells as fit in the width at that many pixels each: the picture's margin, the frame's four rings, the data.
    const n = Math.floor(denseWide / d.px) - 2 * denseMargin - 8;
    const code = dense.encode(d.bytes, { n, bits: d.bits, marker: true }), side = code.T + 2 * denseMargin, picture = dense.png(code, { scale: 1, margin: denseMargin });
    const file = `dense-d${i + 1}-${crypto.createHash('sha1').update(picture).digest('hex').slice(0, 8)}`;
    write(`color/${file}.png`, picture);
    return { ...d, file, code, side, wide: side * d.px, spare: Math.round(100 - code.rate / .32) };
  });
  says0(denses[0].wide === denseWide && denses.every(d => d.wide <= denseWide && d.wide > denseWide - d.px), 'no dense code is wider than the first');
  says0(new Set(denses.map(d => dense.markerText(d.bytes))).size === denses.length, 'every dense code holds a different nano app');
  says0(denses.every((d, i) => !i || d.bytes.length > denses[i - 1].bytes.length), 'each dense code holds more than the one before');
  const over = denses.filter(d => d.bytes.length > COLOR_LIMIT), smallCells = denses.slice(2);
  says0(denses.map(d => d.bits).join() === '1,2,1,2,2,2' && denses.slice(0, 2).every(d => d.px === 3) && smallCells.every(d => d.px === 2), 'the dense codes go 3 and 6 bits a cell, then 3, 6, 6 and 6 with smaller cells');
  says0(over.length === 2 && over.every(d => d.bits === 2 && d.px === 2), 'the last two dense codes hold more than a colour code can');
  const six = smallCells.slice(1);
  says0(six.length === 3 && six.slice(1).every((d, i) => d.spare < six[i].spare), 'of the last three dense codes, each has less spare than the one before');
  says0(smallCells[0].code.T ** 2 > 2 * denses[0].code.T ** 2, 'the smaller cells are more than twice as many in the same square');
  // The most a real iPhone has read from one dense code is the third: three games, 3 bits a cell, the smaller cells.
  // The page says that is less than a colour code holds, and more than the phone has read from a single colour
  // code. The biggest of those it has read is the one of Orbit Plus (the same bytes as the first dense code).
  const denseRead = denses[2];
  says0(denseRead.bits === 1 && denseRead.px === 2 && denseRead.bytes.length < COLOR_LIMIT && denseRead.bytes.length > orbitBytes.length, 'the most a phone has read from a dense code is less than a colour code holds and more than it has read from one');
  // How many still pictures the reader takes of a dense code is the reader's to say.
  const densePictures = +read('reader/MiniReader/ScannerView.swift').match(/static let pictures = (\d+)/)[1];
  const denseList = denses.map((d, i) => `<details name="dense"${i ? '' : ' open'}><summary><span><b class="tag">D${i + 1}</b> ${d.title}</span> <span class="mono">${(d.bytes.length / 1000).toFixed(1)} KB, ${d.bits * 3} bits a cell</span></summary><figure><p class="tagline"><b class="tag">D${i + 1}</b> Scan this one for test D${i + 1}.</p><div class="qr"><img src="${d.file}.png" width="${d.side}" height="${d.side}" style="--n:${d.side};width:${d.wide}px" alt="Dense code for ${d.title}" loading="lazy"></div><figcaption class="mono">${d.wide} pixels wide, ${d.code.T} cells across of ${d.px} pixels, ${1 << d.bits} strengths of each colour, ${d.spare}% of it spare for mending.</figcaption></figure></details>`).join('\n');
  const dt = JSON.parse(read('tools/dense-tests.json')), dgrid = Object.values(dt.grids).filter(g => g.cells === 177);
  const of = r => `${r.ok} of ${r.photos}`, drow = (name, g) => `<tr><th scope="row">${name}</th><td>${num(g.bytes)}</td><td>${of(g.results.medium)}</td><td>${of(g.results.video)}</td><td>${of(g.results.harsh)}</td></tr>`;
  // One row for each number of strengths: the setting that holds the most and still read at least nine photos in
  // ten at the roughest level that many strengths read at. The best one is the tests' own headline, which asks more.
  const reads = r => r.photos >= 20 && r.ok >= .9 * r.photos;
  const most = (bits, level) => dgrid.filter(g => g.bits_per_cell === bits && reads(g.results[level])).sort((a, b) => b.bytes - a.bytes)[0];
  const dSafe = most(3, 'harsh'), dMid = most(6, 'video'), dBest = dt.headline['177'], dTop = most(12, 'medium');
  says0(dSafe && dMid && dBest && dTop && dt.baseline.bytes === COLOR_LIMIT, 'the dense tests have a setting for each row of the table');
  says0(dBest.bits_per_cell === 9 && dBest.results.medium.photos >= 300 && !dBest.results.video.ok, 'the most a dense code held was at 9 bits a cell, in sharp stills only');
  says0(dMid.bytes > COLOR_LIMIT && dMid.bytes < dBest.bytes && dgrid.every(g => g.bits_per_cell < 9 || !reads(g.results.video)), 'in a video frame the most that read was at 6 bits a cell, and more than a colour code holds');
  says0(dgrid.every(g => g.bits_per_cell === 3 || !g.results.harsh.ok), 'in rough photos only 3 bits a cell read');
  says0(dTop.bytes < dBest.bytes, 'sixteen strengths held less than eight');
  const t = JSON.parse(read('tools/site/color-tests.json'));
  const row = (name, middle, px) => `<tr><th scope="row">${name}</th><td>${middle}</td>${px ? `<td>${num(px)} pixels` : '<td class="no">Never read'}</td></tr>`;
  const says = (ok, what) => { if (!ok) throw new Error(`color.html says ${what}, and tools/site/color-tests.json no longer agrees. Change the page.`); };
  says(t.app.color < t.app.bw && t.full.color > t.full.bw, 'a colour code reads smaller for the same app, and a full one needs a wider picture');
  says(t.app.color_video >= t.app.bw, 'video loses the gain');
  says(t.app.print === null && t.app.print_unmixed, 'printed inks only read once the mixing is undone');
  says(t.six.perfect && !t.six.blurred, '64 colours read from a perfect picture and fail with a blur');
  return {
    C_NAME: a.title, C_KB: a.kb, C_BW: a.qr, C_BW_N: a.modules, C_N: code.n, C_SIDE: code.n + margin * 2,
    O_NAME: o.title, O_KB: o.kb, O_BW: o.qr, O_BW_N: o.modules, O_N: small.n, O_SIDE: small.n + margin * 2,
    // The same picture at fewer screen pixels to a square, to find where a phone stops reading it.
    O_STEPS: [2, 1.5, 1].map(px => `<figure><div class="qr"><img src="orbit.png" width="${small.n + margin * 2}" height="${small.n + margin * 2}" style="width:${(small.n + margin * 2) * px}px" alt="Colour code for ${o.title}, ${px} pixels to a square"></div><figcaption class="mono">${(small.n + margin * 2) * px} pixels wide</figcaption></figure>`).join(''),
    O_WIDE: (small.n + margin * 2) * 3, O_SMALL: small.n + margin * 2, O_BW_SMALL: o.modules + margin * 2,
    B_NAME: esc(arcadePage.match(/<title>([^<]+)/)[1]), B_KB: (moving.bytes / 1000).toFixed(1), B_BLOCKS: moving.count, B_FRAMES: moving.frames,
    B_N: beam.frame(moving, 0).n, B_SIDE: sheet.side, B_ACROSS: sheet.across, B_ROOM: beam.room, B_BEST: Math.ceil(moving.count / 3), B_SPEED: 6,
    B_TIMES: (moving.bytes / COLOR_LIMIT).toFixed(1), B_LIMIT_KB: BEAM_LIMIT / 1000, B_SHEET_KB: Math.round(sheet.png.length / 1000),
    // Sending a file by moving code: the page that does it, and the widest plain code it shows.
    S_FILE_MB: require('./pack').FILE_LIMIT / 1e6, S_PAGE_KB: Math.round(Buffer.byteLength(sendPage()) / 1000), S_WIDEST: 17 + 4 * 40,
    D_LIST: denseList, D_BEST: num(dBest.bytes), D_BEST_TIMES: (dBest.bytes / COLOR_LIMIT).toFixed(1), D_MID: num(dMid.bytes), D_MID_TIMES: (dMid.bytes / COLOR_LIMIT).toFixed(1),
    D_ROWS: [drow('Colour code (three QR codes)', dt.baseline), ...[dSafe, dMid, dBest, dTop].map(g => drow(`Dense, ${g.bits_per_cell} bits a cell`, g))].join('\n'),
    D_SHARE: 16, D_LAST: denses.length, D_WIDE: denses[0].wide,
    D_ORBIT: plusOrbit.title, D_ORBIT_KB: (orbitBytes.length / 1000).toFixed(1), D_TOP_KB: (denses.at(-1).bytes.length / 1000).toFixed(1),
    D_BIG_PX: denses[0].px, D_SMALL_PX: smallCells[0].px, D_PICTURES: densePictures, D_READ_KB: (denseRead.bytes.length / 1000).toFixed(1),
    P_LIST: plusList, P_COUNT: pluses.length, P_BIGGER: pluses.filter(x => x.from).length, P_NEW: pluses.filter(x => !x.from).length, P_WIDEST: widest, P_MIN_KB: (Math.min(...pluses.map(x => x.bytes)) / 1000).toFixed(1), P_MAX_KB: (Math.max(...pluses.map(x => x.bytes)) / 1000).toFixed(1),
    P_KB: (size(plusLink) / 1000).toFixed(1), P_N: plus.n, P_SIDE: plus.n + margin * 2, P_TIMES: (size(plusLink) / o.bytes).toFixed(1), P_BW_N: plusBW,
    O_NARROWER: Math.round((1 - small.n / o.modules) * 100), O_AREA: Math.round((1 - (small.n / o.modules) ** 2) * 100),
    C_NARROWER: Math.round((1 - code.n / a.modules) * 100), COLOR_LIMIT: num(COLOR_LIMIT),
    C_TIMES: (COLOR_LIMIT / LIMIT).toFixed(1).replace('.0', ''), C_ROOM: (COLOR_LIMIT / a.bytes).toFixed(1),
    T_PHOTOS: t.photos, T_APP_KB: (t.app.bytes / 1000).toFixed(1), T_FULL_N: t.full.squares, T_SIX_KB: (t.six.bytes / 1000).toFixed(1),
    T_SAVING: Math.round((1 - t.app.color / t.app.bw) * 100), T_FULL_COST: Math.round((t.full.color / t.full.bw - 1) * 100),
    T_APP_ROWS: [row('Black and white', t.app.bw_squares, t.app.bw), row('Colour, in a still photo', t.app.color_squares, t.app.color),
      row('Colour, in a video frame', t.app.color_squares, t.app.color_video), row('Colour, printed, inks as they are', t.app.color_squares, t.app.print),
      row('Colour, printed, ink mixing undone', t.app.color_squares, t.app.print_unmixed)].join(''),
    T_FULL_ROWS: [row('Black and white', num(t.full.bw_bytes), t.full.bw), row('Colour, in a still photo', num(t.full.color_bytes), t.full.color),
      row('Colour, in a video frame', num(t.full.color_bytes), t.full.color_video), row('Colour, printed, ink mixing undone', num(t.full.color_bytes), t.full.print_unmixed)].join(''),
  };
}

const FOOT = [['', 'Home'], ['library/', 'Library'], ['color/', 'Colour codes'], ['idea/', 'Suggest an app'], ['about/', 'About'], ['privacy/', 'Privacy']];
const pages = [];
function page(name, dir, values) {
  let body = read('tools/site', `${name}.html`);
  const meta = key => body.match(new RegExp(`<!--${key}: (.*?)-->\\n`))[1];
  const title = meta('title'), description = meta('description'), ROOT = dir ? '../' : './', url = SITE + dir;
  // A page can ask for files of its own with a line like <!--files: library.css library.js-->
  // and name the files its scripts load later with <!--loads: ...-->, so they are copied and counted too.
  const list = key => (body.match(new RegExp(`<!--${key}: (.*?)-->\\n`)) || [, ''])[1].split(' ').filter(Boolean);
  const extra = list('files'), later = list('loads');
  for (const f of [...extra, ...later]) copy(`tools/site/${f}`, f);
  body = body.replace(/<!--(title|description|files|loads): .*?-->\n/g, '');
  const a = (to, label, cls) => `<a href="${ROOT}${to}"${to === dir ? ' aria-current="page"' : ''}${cls ? ` class="${cls}"` : ''}>${label}</a>`;
  const html = `<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title} · Mini Reader</title>
<meta name="description" content="${description}">
<link rel="canonical" href="${url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Mini Reader">
<meta property="og:title" content="${title}">
<meta property="og:description" content="${description}">
<meta property="og:url" content="${url}">
<meta property="og:image" content="${SITE}og.png">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#ffffff">
<link rel="icon" href="${ROOT}icon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="${ROOT}touch-icon.png">
<link rel="preload" href="${ROOT}fraunces.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="${ROOT}style.css">${extra.filter(f => f.endsWith('.css')).map(f => `\n<link rel="stylesheet" href="${ROOT}${f}">`).join('')}
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="bar"><a class="logo" href="${ROOT}"><img src="${ROOT}icon.svg" alt="">bitzy</a><nav aria-label="Main">${a('library/', `<span><span class="roomy">All </span>${values.MANY} <span class="roomy">nano </span>apps</span>`)}<a class="roomy" href="${ROOT}#places">For your business</a>${a('get/', 'Get Mini Reader', 'get-it')}</nav></header>
${body}<footer><p>Designed and built by <a href="https://cyclebyte.dev">CycleByte</a></p><nav aria-label="Footer">${FOOT.map(([to, label]) => a(to, label)).join('')}<a href="${ROOT}#places">For your business</a><a href="${ROOT}about/#support">Support</a><a href="${ROOT}about/#hire">Hire me</a><a href="${REPO}">GitHub</a></nav><p class="mono">{{WEIGHT}}</p></footer>
${extra.filter(f => f.endsWith('.js')).map(f => `<script src="${ROOT}${f}" defer></script>\n`).join('')}</body>
</html>
`.replace(/\{\{(\w+)\}\}/g, (m, key) => {
    if (key === 'WEIGHT') return m; // filled in below, once the page's size is known
    const v = { ROOT, EMAIL, REPO, ...values }[key];
    if (v === undefined) throw new Error(`${name}.html asks for {{${key}}}, which doesn't exist`);
    return v;
  });
  // The pages are written with the name Mini Reader. To rename it everywhere, change readerName in package.json.
  const named = html.replaceAll('Mini Reader', esc(readerName)).replaceAll('Mini%20Reader', encodeURIComponent(readerName));
  // What a first visit downloads: this page, its styles and scripts and the two fonts. Pictures come on top.
  const shared = ['style.css', ...extra, ...later.filter(f => !/LICENSE$/.test(f)), 'fraunces.woff2', 'fraunces-italic.woff2'].reduce((n, f) => n + fs.statSync(path.join(root, 'tools/site', f)).size, 0);
  const kb = Math.round((Buffer.byteLength(named) + shared) / 1000);
  write(`${dir}index.html`, named.replace('{{WEIGHT}}', `This page weighs ${kb} KB before pictures. All ${values.MANY} nano apps together weigh ${values.TOTAL_KB} KB.`));
  pages.push(url);
}

if (require.main === module) (async () => {
  const apps = [];
  for (const entry of JSON.parse(read('apps/catalog.json'))) apps.push(await loadApp(entry));
  for (const a of apps) console.log(`${a.title}: ${a.kb} KB`);
  const pluses = loadPluses(apps), shelf = libraryVersion === 3 ? pluses : [];
  const count = kind => apps.filter(a => a.kind === kind).length;
  const app = id => { const a = apps.find(a => a.id === id); if (!a) throw new Error(`The home page shows ${id}, which isn't in the catalog`); return a; };
  // The small code for people who don't have the reader yet. It goes to a page here, so printed codes
  // keep working when the app's name or App Store link changes.
  const getSvg = await QR.toString(getLink, { type: 'svg', errorCorrectionLevel: 'M', margin: 2 });
  const getCode = QR.create(getLink, { errorCorrectionLevel: 'M' }).modules.size + 4;
  const get = `<div class="get"><p>First time?</p><div class="qr" style="--n:${getCode}" role="img" aria-label="QR code for getting Mini Reader">${getSvg}</div><p>Get Mini Reader</p></div>`;
  const real = app('hotel');
  // The apps drawn on things on the home page, and how wide each code prints, to the nearest half centimetre.
  // It allows 0.45 mm for each square of the code and a margin of two squares each side. That is a working figure, not yet tried in print.
  const THINGS = ['coffee', 'hotel', 'pizza', 'stamps'], printCm = a => Math.round((a.modules + 4) * .45 / 5) / 2;
  // The home page says every nano app is under 2 KB.
  if (apps.some(a => a.bytes >= 2000)) throw new Error('A nano app is 2 KB or more. Change "under 2 KB" in tools/site/home.html.');

  const values = {
    // How many apps there are, said roughly (1000+, then 1500+), because the library keeps growing.
    MANY: `${Math.floor(apps.length / 500) * 500}+`, PLUS: pluses.length, GAMES: count('game'), UTILITIES: count('utility'), SAMPLES: count('sample'), HARDWARE: [...apps, ...shelf].filter(a => a.uses).length,
    BIGGEST: Math.max(...apps.map(a => a.kb)).toFixed(1), LIMIT: LIMIT.toLocaleString('en-US'),
    TOTAL_KB: Math.round(apps.reduce((n, a) => n + a.bytes, 0) / 1000),
    MAIL_IDEA: `mailto:${EMAIL}?subject=${encodeURIComponent('A nano app for my place')}&amp;body=${encodeURIComponent('My place:\n\nWhat people do while they wait:\n\nMy idea, if I have one:\n')}`,
    READER_STATUS: reader ? `<a href="${esc(reader)}">Get Mini Reader</a>.` : 'Mini Reader is coming to the App Store.',
    READER_BUTTON: reader ? `<p class="row" style="margin-top:22px"><a class="btn full" href="${esc(reader)}">Get Mini Reader for iPhone</a></p>` : '',
    CTA: reader ? `<a class="btn full" href="${esc(reader)}">Get Mini Reader for iPhone</a>` : `<a class="btn full" href="./get/">Coming soon to the App Store</a>`,
    MOSAIC: mosaic(apps, './library/'),
    // The picture codes on the coaster and cards are the small Get code, which is real and easy to scan.
    MINI: getSvg.replace('<svg ', '<svg aria-hidden="true" '),
    REAL_CODE: real.qr, REAL_NAME: real.title, REAL_KB: real.kb,
    ...Object.fromEntries(THINGS.flatMap(id => [[`C_${id}`, app(id).color], [`KB_${id}`, app(id).kb], [`CM_${id}`, printCm(app(id))]])),
    CM_MIN: Math.min(...THINGS.map(id => printCm(app(id)))), CM_MAX: Math.max(...THINGS.map(id => printCm(app(id)))),
    // The lit square on the 2 KB screen opens this game.
    LIT_ID: 'orbit', LIT_NAME: app('orbit').title,
    GET: get,
    GET_STEPS: reader ? 'Once it’s on your iPhone, open it, tap Scan and point it at the big code.' : 'It’s coming to the App Store soon, and this page will have the link.',
    // One filter button per category that has apps, in the categories' order.
    CATEGORY_BUTTONS: CATEGORIES.map(c => [c, [...shelf, ...apps].filter(a => a.category === c.id).length]).filter(([, n]) => n)
      .map(([c, n]) => `<button aria-pressed="false" data-show="${c.id}"${c.id === 'plus' ? ' class="plus"' : ''}><span aria-hidden="true">${c.icon}</span> ${esc(c.name)} ${n}</button>`).join(''),
    // The idea page opens GitHub's own form (.github/ISSUE_TEMPLATE/app-idea.yml) with the answers filled in.
    IDEA_LINK: `${REPO}/issues/new`, IDEA_CATEGORIES: CATEGORIES.filter(c => c.id !== 'plus').map(c => `<option>${esc(c.name)}</option>`).join(''),
    ...library(apps, shelf),
    ...colorPage(apps, pluses),
    ...await luxCodes(),
    P_SHELF: shelf.length ? ' They are also in <a href="../library/#orbit-plus">the library</a>, under Plus.' : '',
  };
  page('home', '', values);
  // Two libraries are kept: 2 is the flat code, 3 is the cube that opens into a wall. libraryVersion in package.json picks one.
  page(`library${libraryVersion}`, 'library/', values);
  page('color', 'color/', values);
  page('idea', 'idea/', values);
  page('about', 'about/', values);
  page('privacy', 'privacy/', values);
  page('get', 'get/', values);
  write('send/index.html', sendPage());
  for (const f of STATIC) copy(`tools/site/${f}`, f);
  write('icon.svg', icon({ round: 229 }));
  // Codes and previews of apps that are no longer in the catalog are removed.
  const ids = new Set([...apps, ...pluses].map(x => x.id));
  for (const [dir, ext] of [['library/a', '.json'], ['previews', '.jpg']]) {
    for (const f of fs.readdirSync(path.join(root, 'site', dir))) if (f.endsWith(ext) && !ids.has(path.basename(f, ext))) fs.rmSync(path.join(root, 'site', dir, f));
  }
  // The library as the iPhone app carries it, for its Explore screen: each app's name, emoji, color, line
  // of description, category and the same text its QR code holds. The app reads it from its own bundle.
  const plain = t => t.replace(/&(amp|lt|gt|quot|#39);/g, (_, e) => ({ amp: '&', lt: '<', gt: '>', quot: '"', '#39': "'" })[e]);
  const cats = Object.fromEntries(CATEGORIES.map(c => [c.id, c]));
  fs.writeFileSync(path.join(root, 'reader/MiniReader/Explore.json'), JSON.stringify([...pluses, ...apps].map(a => ({
    t: plain(a.title), i: plain(a.icon), c: six(a.color), d: a.ink !== '#fff', a: a.about, kb: a.kb,
    g: cats[a.category] ? `${cats[a.category].icon} ${cats[a.category].name}` : '', l: a.link,
  }))) + '\n');
  write('sitemap.xml', `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${pages.map(u => `<url><loc>${u}</loc></url>`).join('\n')}\n</urlset>\n`);
  write('robots.txt', `User-agent: *\nAllow: /\nSitemap: ${SITE}sitemap.xml\n`);
})().catch(e => { console.error(e.message); process.exit(1); });

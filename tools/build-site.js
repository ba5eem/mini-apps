// Builds the website in site/ from tools/site and apps/catalog.json. Run with: npm run build
const fs = require('fs'), path = require('path'), QR = require('qrcode'), { pack } = require('./pack');
const CATEGORIES = require('./categories');
const root = path.join(__dirname, '..');
const read = (...p) => fs.readFileSync(path.join(root, ...p), 'utf8');
const write = (file, text) => { const p = path.join(root, 'site', file); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.writeFileSync(p, text); };
const copy = (from, to) => { const p = path.join(root, 'site', to); fs.mkdirSync(path.dirname(p), { recursive: true }); fs.copyFileSync(path.join(root, from), p); };
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

const EMAIL = 'hello@cyclebyte.dev', REPO = 'https://github.com/ba5eem/mini-apps';
// Where people download Mini Reader. Until there is a link, pages say it's on the way.
const { readerName, readerLink, getLink } = require('../package.json');
const reader = process.env.READER_LINK || readerLink;
// The site's address, worked out from the Get page's address so the two can't disagree.
const SITE = getLink.replace(/get\/$/, '');
// Files copied as they are. The two pictures are made by tools/make-art.js.
const STATIC = ['style.css', 'site.js', 'icon.svg', 'mark.svg', 'fraunces.woff2', 'fraunces-italic.woff2', 'og.png', 'touch-icon.png'];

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

async function loadApp({ file, kind, category, about, uses }) {
  const html = read('apps', file).trim(), link = pack(html), id = path.basename(file, '.html');
  const find = (re, what) => { const m = html.match(re); if (!m) throw new Error(`${file} has no ${what}`); return esc(m[1]); };
  const color = find(/name=theme-color content=(#(?:[0-9a-f]{3}){1,2})\b/i, 'theme-color');
  const margin = 2, modules = QR.create(link, { errorCorrectionLevel: 'L' }).modules.size + margin * 2;
  const svg = await QR.toString(link, { type: 'svg', errorCorrectionLevel: 'L', margin });
  const title = find(/<title>([^<]+)/, 'title');
  copy(`apps/previews/${id}.jpg`, `previews/${id}.jpg`);
  return {
    id, kind, category, about, uses, link, color, title, ink: ink(color), icon: find(/name=icon content=([^ >]+)/, 'icon'),
    chars: link.length, kb: (link.length / 1000).toFixed(1),
    // The page draws every square a whole number of pixels wide (--n squares), so codes stay crisp enough to scan.
    qr: `<div class="qr" style="--n:${modules}" role="img" aria-label="QR code for ${title}">${svg}</div>`,
  };
}

// The Bitzy symbol: a square shaped like a QR code, where every other square is one nano app in its own
// color, in rainbow order with the greys last. It grows by itself as apps are added to the catalog.
// --i runs from 0 to 90 however many apps there are, so the squares always light up in about a second.
function mosaic(apps, link) {
  const order = [...apps].sort((a, b) => {
    const A = hsl(a.color), B = hsl(b.color), ga = A[1] < .12, gb = B[1] < .12;
    return ga !== gb ? ga - gb : ga ? A[2] - B[2] : A[0] - B[0] || A[2] - B[2];
  });
  let N = 11; while (N * N - 27 < order.length) N++; // three 3 by 3 corners are taken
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
exports.mosaic = mosaic; exports.loadApp = loadApp;

const tile = a => `<article class="tile" id="${a.id}" data-kind="${a.kind} ${a.category}${a.uses ? ' hardware' : ''}" style="--c:${a.color};--ink:${a.ink}" aria-label="${a.title}">
<div class="info"><h2><span aria-hidden="true">${a.icon}</span>${a.title}</h2><p>${esc(a.about)}</p><p class="size">${a.kb} KB, all of it in the code</p>${a.uses ? `<p class="uses">Uses: ${esc(a.uses.toLowerCase().replace(/gps|nfc|face id/g, m => m === 'face id' ? 'Face ID' : m.toUpperCase()))}</p>` : ''}</div>
<img class="shot" src="../previews/${a.id}.jpg" width="360" height="779" alt="${a.title} on a phone" loading="lazy">
${a.qr}
<div class="row actions"><a class="btn full" href="${a.link}">Add to Mini Reader</a><button class="copy">Copy</button></div>
</article>`;

const FOOT = [['', 'Home'], ['library/', 'Library'], ['about/', 'About'], ['privacy/', 'Privacy']];
const pages = [];
function page(name, dir, values) {
  let body = read('tools/site', `${name}.html`);
  const meta = key => body.match(new RegExp(`<!--${key}: (.*?)-->\\n`))[1];
  const title = meta('title'), description = meta('description'), ROOT = dir ? '../' : './', url = SITE + dir;
  body = body.replace(/<!--(title|description): .*?-->\n/g, '');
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
<link rel="stylesheet" href="${ROOT}style.css">
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="bar"><a class="logo" href="${ROOT}"><img src="${ROOT}icon.svg" alt="">bitzy</a><nav aria-label="Main">${a('library/', `All ${values.ALL} nano apps`)}<a href="${ROOT}#places">For your place</a>${a('get/', 'Get Mini Reader', 'get-it')}</nav></header>
${body}<footer><p>Designed and built by <a href="https://cyclebyte.dev">CycleByte</a></p><nav aria-label="Footer">${FOOT.map(([to, label]) => a(to, label)).join('')}<a href="${ROOT}about/#support">Support</a><a href="${ROOT}about/#hire">Hire me</a><a href="${REPO}">GitHub</a></nav><p class="mono">{{WEIGHT}}</p></footer>
<script src="${ROOT}site.js" defer></script>
</body>
</html>
`.replace(/\{\{(\w+)\}\}/g, (m, key) => {
    if (key === 'WEIGHT') return m; // filled in below, once the page's size is known
    const v = { ROOT, EMAIL, REPO, ...values }[key];
    if (v === undefined) throw new Error(`${name}.html asks for {{${key}}}, which doesn't exist`);
    return v;
  });
  // The pages are written with the name Mini Reader. To rename it everywhere, change readerName in package.json.
  const named = html.replaceAll('Mini Reader', esc(readerName));
  // What a first visit downloads: this page, the styles, the script and the two fonts. Pictures come on top.
  const shared = ['style.css', 'site.js', 'fraunces.woff2', 'fraunces-italic.woff2'].reduce((n, f) => n + fs.statSync(path.join(root, 'tools/site', f)).size, 0);
  const kb = Math.round((Buffer.byteLength(named) + shared) / 1000);
  write(`${dir}index.html`, named.replace('{{WEIGHT}}', `This page weighs ${kb} KB before pictures. All ${values.ALL} nano apps together weigh ${values.TOTAL_KB} KB.`));
  pages.push(url);
}

if (require.main === module) (async () => {
  const apps = [];
  for (const entry of JSON.parse(read('apps/catalog.json'))) apps.push(await loadApp(entry));
  for (const a of apps) console.log(`${a.title}: ${a.kb} KB`);
  const count = kind => apps.filter(a => a.kind === kind).length;
  const app = id => { const a = apps.find(a => a.id === id); if (!a) throw new Error(`The home page shows ${id}, which isn't in the catalog`); return a; };
  // The small code for people who don't have the reader yet. It goes to a page here, so printed codes
  // keep working when the app's name or App Store link changes.
  const getSvg = await QR.toString(getLink, { type: 'svg', errorCorrectionLevel: 'M', margin: 2 });
  const getCode = QR.create(getLink, { errorCorrectionLevel: 'M' }).modules.size + 4;
  const get = `<div class="get"><p>First time?</p><div class="qr" style="--n:${getCode}" role="img" aria-label="QR code for getting Mini Reader">${getSvg}</div><p>Get Mini Reader</p></div>`;
  const real = app('hotel');

  const values = {
    ALL: apps.length, GAMES: count('game'), UTILITIES: count('utility'), SAMPLES: count('sample'), HARDWARE: apps.filter(a => a.uses).length,
    BIGGEST: Math.max(...apps.map(a => a.kb)).toFixed(1),
    TOTAL_KB: Math.round(apps.reduce((n, a) => n + a.chars, 0) / 1000),
    MAIL_IDEA: `mailto:${EMAIL}?subject=${encodeURIComponent('A nano app for my place')}&amp;body=${encodeURIComponent('My place:\n\nWhat people do while they wait:\n\nMy idea, if I have one:\n')}`,
    READER_STATUS: reader ? `<a href="${esc(reader)}">Get Mini Reader</a>.` : 'Mini Reader is coming to the App Store.',
    READER_BUTTON: reader ? `<p class="row" style="margin-top:22px"><a class="btn full" href="${esc(reader)}">Get Mini Reader for iPhone</a></p>` : '',
    CTA: reader ? `<a class="btn full" href="${esc(reader)}">Get Mini Reader for iPhone</a>` : `<a class="btn full" href="./get/">Coming soon to the App Store</a>`,
    MOSAIC: mosaic(apps, './library/'),
    // The picture codes on the coaster and cards are the small Get code, which is real and easy to scan.
    MINI: getSvg.replace('<svg ', '<svg aria-hidden="true" '),
    REAL_CODE: real.qr, REAL_NAME: real.title, REAL_KB: real.kb,
    ...Object.fromEntries(['coffee', 'hotel', 'pizza', 'stamps'].flatMap(id => [[`C_${id}`, app(id).color], [`KB_${id}`, app(id).kb]])),
    GET: get,
    GET_STEPS: reader ? 'Once it’s on your iPhone, open it, tap Scan and point it at the big code.' : 'It’s coming to the App Store soon, and this page will have the link.',
    // One filter button per category that has apps, in the categories' order.
    CATEGORY_BUTTONS: CATEGORIES.map(c => [c, apps.filter(a => a.category === c.id).length]).filter(([, n]) => n)
      .map(([c, n]) => `<button aria-pressed="false" data-show="${c.id}"><span aria-hidden="true">${c.icon}</span> ${esc(c.name)} ${n}</button>`).join(''),
    TILES: apps.map(tile).join('\n'),
  };
  page('home', '', values);
  page('library', 'library/', values);
  page('about', 'about/', values);
  page('privacy', 'privacy/', values);
  page('get', 'get/', values);
  for (const f of STATIC) copy(`tools/site/${f}`, f);
  write('sitemap.xml', `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${pages.map(u => `<url><loc>${u}</loc></url>`).join('\n')}\n</urlset>\n`);
  write('robots.txt', `User-agent: *\nAllow: /\nSitemap: ${SITE}sitemap.xml\n`);
})().catch(e => { console.error(e.message); process.exit(1); });

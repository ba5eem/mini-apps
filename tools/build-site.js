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

// The businesses on the home page, each with the sample app it shows.
const SAMPLES = [
  ['pizza', 'Restaurant', 'Print it on the menu. They catch toppings while the real pizza bakes.'],
  ['coffee', 'Café', 'Print it on the cup. They find the pairs until their name is called.'],
  ['hotel', 'Hotel', 'Print it on the key card. Guests get the Wi-Fi password and the pool hours before they’re even online.'],
];

// Black or white text, whichever is easier to read on the app's color.
const ink = hex => {
  const full = hex.length === 4 ? hex.replace(/[0-9a-f]/gi, '$&$&') : hex;
  const [r, g, b] = [1, 3, 5].map(i => parseInt(full.slice(i, i + 2), 16) / 255)
    .map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  return .2126 * r + .7152 * g + .0722 * b > .179 ? '#0b0f14' : '#fff';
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
    kb: (link.length / 1000).toFixed(1),
    // The page draws every square a whole number of pixels wide (--n squares), so codes stay crisp enough to scan.
    qr: `<div class="qr" style="--n:${modules}" role="img" aria-label="QR code for ${title}">${svg}</div>`,
  };
}

const tile = a => `<article class="tile" id="${a.id}" data-kind="${a.kind} ${a.category}${a.uses ? ' hardware' : ''}" style="--c:${a.color};--ink:${a.ink}" aria-label="${a.title}">
<div class="info"><h2><span aria-hidden="true">${a.icon}</span>${a.title}</h2><p>${esc(a.about)}</p><p class="size">${a.kb} KB, all of it in the code</p>${a.uses ? `<p class="uses">Uses: ${esc(a.uses.toLowerCase().replace(/gps|nfc|face id/g, m => m === 'face id' ? 'Face ID' : m.toUpperCase()))}</p>` : ''}</div>
<img class="shot" src="../previews/${a.id}.jpg" width="360" height="779" alt="${a.title} on a phone" loading="lazy">
${a.qr}
<div class="row actions"><a class="btn full" href="${a.link}">Add to Mini Reader</a><button class="copy">Copy</button></div>
</article>`;

const NAV = [['', 'Home'], ['library/', 'Library'], ['about/', 'About'], ['privacy/', 'Privacy']];
function page(name, dir, values) {
  let body = read('tools/site', `${name}.html`);
  const meta = key => body.match(new RegExp(`<!--${key}: (.*?)-->\\n`))[1];
  const title = meta('title'), description = meta('description'), ROOT = dir ? '../' : './';
  body = body.replace(/<!--(title|description): .*?-->\n/g, '');
  const nav = items => items.map(([to, label]) => `<a href="${ROOT}${to}"${to === dir ? ' aria-current="page"' : ''}>${label}</a>`).join('');
  const html = `<!DOCTYPE html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>${title} · Mini Reader</title>
<meta name="description" content="${description}">
<link rel="icon" href="${ROOT}icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="${ROOT}style.css">
<body>
<a class="skip" href="#main">Skip to content</a>
<header class="bar"><a class="logo" href="${ROOT}"><img src="${ROOT}icon.svg" alt="">Mini Reader</a><nav aria-label="Main">${nav(NAV.slice(1, 3))}</nav></header>
${body}<footer><p>Designed and built by <a href="https://cyclebyte.dev">CycleByte</a></p><nav aria-label="Footer">${nav(NAV)}<a href="${ROOT}about/#support">Support</a><a href="${ROOT}about/#hire">Hire me</a><a href="${REPO}">GitHub</a></nav></footer>
<script src="${ROOT}site.js"></script>
</body>
</html>
`.replace(/\{\{(\w+)\}\}/g, (_, key) => {
    const v = { ROOT, EMAIL, REPO, ...values }[key];
    if (v === undefined) throw new Error(`${name}.html asks for {{${key}}}, which doesn't exist`);
    return v;
  });
  // The pages are written with the name Mini Reader. To rename it everywhere, change readerName in package.json.
  write(`${dir}index.html`, html.replaceAll('Mini Reader', esc(readerName)));
}

(async () => {
  const apps = [];
  for (const entry of JSON.parse(read('apps/catalog.json'))) apps.push(await loadApp(entry));
  for (const a of apps) console.log(`${a.title}: ${a.kb} KB`);
  const count = kind => apps.filter(a => a.kind === kind).length;
  const samples = SAMPLES.map(([id, place, say]) => ({ ...apps.find(a => a.id === id), place, say }));
  const first = samples[0];
  // The small code for people who don't have the reader yet. It goes to a page here, so printed codes
  // keep working when the app's name or App Store link changes.
  const getCode = QR.create(getLink, { errorCorrectionLevel: 'M' }).modules.size + 4;
  const get = `<div class="get"><p>First time?</p><div class="qr" style="--n:${getCode}" role="img" aria-label="QR code for getting Mini Reader">${await QR.toString(getLink, { type: 'svg', errorCorrectionLevel: 'M', margin: 2 })}</div><p>Get Mini Reader</p></div>`;

  const values = {
    ALL: apps.length, GAMES: count('game'), UTILITIES: count('utility'), SAMPLES: count('sample'), HARDWARE: apps.filter(a => a.uses).length,
    BIGGEST: Math.max(...apps.map(a => a.kb)).toFixed(1),
    MAIL_IDEA: `mailto:${EMAIL}?subject=${encodeURIComponent('A mini app for my business')}&amp;body=${encodeURIComponent('My business:\n\nWhat people do while they wait:\n\nMy idea, if I have one:\n')}`,
    READER_STATUS: reader ? `<a href="${esc(reader)}">Get Mini Reader</a>.` : 'Mini Reader is coming to the App Store.',
    READER_BUTTON: reader ? `<p class="row" style="margin-top:22px"><a class="btn full" href="${esc(reader)}">Get Mini Reader for iPhone</a></p>` : '',
    PICK: samples.map((s, i) => `<button aria-pressed="${!i}" data-color="${s.color}" data-ink="${s.ink}" data-say="${esc(s.say)}">${s.place}</button>`).join(''),
    SAY: esc(first.say), HERO_COLOR: first.color, HERO_INK: first.ink,
    DEMOS: samples.map((s, i) => `<div class="demo"${i ? ' hidden' : ''}><img class="shot" src="./previews/${s.id}.jpg" width="360" height="779" alt="${s.title}, a sample app, on a phone"><div class="codes">${s.qr}${get}</div></div>`).join('\n'),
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
  copy('tools/site/style.css', 'style.css');
  copy('tools/site/site.js', 'site.js');
  copy('tools/site/icon.svg', 'icon.svg');
  copy('tools/site/gabarito.woff2', 'gabarito.woff2');
})().catch(e => { console.error(e.message); process.exit(1); });

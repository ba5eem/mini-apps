// Builds site/index.html from apps/catalog.json. Run with: npm run build
const fs = require('fs'), path = require('path'), QR = require('qrcode'), { pack } = require('./pack');
const root = path.join(__dirname, '..');
const read = (...p) => fs.readFileSync(path.join(root, ...p), 'utf8');
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

// Black or white text, whichever is easier to read on the app's color.
const ink = hex => {
  const full = hex.length === 4 ? hex.replace(/[0-9a-f]/gi, '$&$&') : hex;
  const [r, g, b] = [1, 3, 5].map(i => parseInt(full.slice(i, i + 2), 16) / 255)
    .map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  return .2126 * r + .7152 * g + .0722 * b > .179 ? '#0b0f14' : '#fff';
};

(async () => {
  const links = [], panels = [];
  for (const { file, about } of JSON.parse(read('apps/catalog.json'))) {
    const html = read('apps', file).trim(), link = pack(html), id = path.basename(file, '.html');
    const find = (re, what) => { const m = html.match(re); if (!m) throw new Error(`${file} has no ${what}`); return esc(m[1]); };
    const title = find(/<title>([^<]+)/, 'title'), icon = find(/name=icon content=([^ >]+)/, 'icon');
    const color = find(/name=theme-color content=(#(?:[0-9a-f]{3}){1,2})\b/i, 'theme-color');
    const size = `${(link.length / 1000).toFixed(1)} KB`;
    // Draw every square a whole number of pixels wide, so codes stay crisp enough to scan.
    const margin = 2, modules = QR.create(link, { errorCorrectionLevel: 'L' }).modules.size + margin * 2;
    const width = modules * Math.max(1, Math.floor(440 / modules));
    const qr = await QR.toString(link, { type: 'svg', errorCorrectionLevel: 'L', margin, width });
    console.log(`${title}: ${size}`);
    links.push(`<a href="#${id}">${title}</a>`);
    panels.push(`<section data-id="${id}" data-color="${color}" data-ink="${ink(color)}" style="--c:${color};--ink:${ink(color)}" aria-label="${title}">
<div class="info"><h2><span aria-hidden="true">${icon}</span>${title}</h2><p>${esc(about)}</p><p class="size">${size}, all of it in the code</p>
<div class="actions"><a class="add" href="${link}">Add to Mini Reader</a><button class="copy">Copy</button><button class="try">Try it</button></div></div>
<div class="screen"><iframe title="${title}, running live" sandbox="allow-scripts" data-app="${esc(html)}"></iframe></div>
<div class="qr" role="img" aria-label="QR code for ${title}">${qr}</div>
</section>`);
  }
  const page = read('tools/site-template.html')
    .replace('FONT', () => fs.readFileSync(path.join(__dirname, 'gabarito.woff2')).toString('base64'))
    .replace('<!--LINKS-->', () => links.join('\n')).replace('<!--PANELS-->', () => panels.join('\n'));
  fs.mkdirSync(path.join(root, 'site'), { recursive: true });
  fs.writeFileSync(path.join(root, 'site/index.html'), page);
})().catch(e => { console.error(e.message); process.exit(1); });

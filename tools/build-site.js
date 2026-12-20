// Builds site/index.html from apps/catalog.json. Run with: npm run build
const fs = require('fs'), path = require('path'), QR = require('qrcode'), { pack } = require('./pack');
const root = path.join(__dirname, '..');
const esc = s => s.replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

(async () => {
  const catalog = JSON.parse(fs.readFileSync(path.join(root, 'apps/catalog.json'), 'utf8'));
  const cards = await Promise.all(catalog.map(async ({ file, about }) => {
    const html = fs.readFileSync(path.join(root, 'apps', file), 'utf8').trim(), link = pack(html);
    const find = (re, what) => { const m = html.match(re); if (!m) throw new Error(`${file} has no ${what}`); return esc(m[1]); };
    const title = find(/<title>([^<]+)/, 'title'), icon = find(/name=icon content=([^ >]+)/, 'icon'), color = find(/name=theme-color content=([^ >]+)/, 'theme-color');
    // Draw every square a whole number of pixels wide, so codes stay crisp enough to scan.
    const margin = 2, modules = QR.create(link, { errorCorrectionLevel: 'L' }).modules.size + margin * 2;
    const width = modules * Math.max(1, Math.floor(532 / modules));
    const qr = await QR.toString(link, { type: 'svg', errorCorrectionLevel: 'L', margin, width });
    console.log(`${title}: ${(link.length / 1000).toFixed(1)} KB`);
    return `<article>
  <div class="qr" role="img" aria-label="QR code for ${title}">${qr}</div>
  <header><span class="icon" style="background:${color}">${icon}</span><div><h2>${title}</h2><small>${(link.length / 1000).toFixed(1)} KB</small></div></header>
  <p>${esc(about)}</p>
  <div class="actions"><a class="add" href="${link}">Add to Mini Reader</a><button data-app="${esc(html)}" data-title="${title}">Try it here</button></div>
</article>`;
  }));
  const page = fs.readFileSync(path.join(__dirname, 'site-template.html'), 'utf8').replace('<!--CARDS-->', () => cards.join('\n'));
  fs.mkdirSync(path.join(root, 'site'), { recursive: true });
  fs.writeFileSync(path.join(root, 'site/index.html'), page);
})().catch(e => { console.error(e.message); process.exit(1); });

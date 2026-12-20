// Checks every app in the catalog without a browser: it packs into a QR code, has a face, and has a preview.
// Run with: npm run check
const fs = require('fs'), path = require('path'), { pack, LIMIT } = require('./pack');
const CATEGORIES = require('./categories').map(c => c.id);
const root = path.join(__dirname, '..'), apps = path.join(root, 'apps');
const catalog = JSON.parse(fs.readFileSync(path.join(apps, 'catalog.json'), 'utf8'));
const problems = [], seen = new Set();
const fail = (file, why) => problems.push(`${file}: ${why}`);

for (const entry of catalog) {
  const { file, kind, category, about } = entry, id = path.basename(file || '', '.html');
  if (!file || !fs.existsSync(path.join(apps, file))) { fail(file, 'file not found'); continue; }
  if (seen.has(file)) fail(file, 'listed twice'); seen.add(file);
  if (!['game', 'utility', 'sample'].includes(kind)) fail(file, `kind "${kind}" isn't game, utility or sample`);
  if (!CATEGORIES.includes(category)) fail(file, `category "${category}" isn't one of ${CATEGORIES.join(', ')}`);
  if (!about) fail(file, 'no "about" text');
  if (!fs.existsSync(path.join(apps, 'previews', `${id}.jpg`))) fail(file, `no preview at apps/previews/${id}.jpg (run npm run previews)`);
  const html = fs.readFileSync(path.join(apps, file), 'utf8');
  if (!/<title>[^<]+<\/title>/.test(html)) fail(file, 'no <title>');
  if (!/name=icon content=[^ >"']+/.test(html)) fail(file, 'no icon meta, unquoted');
  if (!/name=theme-color content=#(?:[0-9a-f]{3}){1,2}\b/i.test(html)) fail(file, 'no theme-color meta, unquoted');
  // Nothing can be downloaded inside Mini Reader.
  const link = html.match(/(?:src|href)\s*=\s*["']?(?:https?:)?\/\//i) || html.match(/(?:fetch|XMLHttpRequest|WebSocket|import)\s*\(\s*["'`]https?:/);
  if (link) fail(file, `loads something from the internet: ${link[0]}`);
  try { entry.size = pack(html).length; } catch (e) { fail(file, e.message); }
}
for (const f of fs.readdirSync(apps)) if (f.endsWith('.html') && !seen.has(f)) fail(f, 'not in apps/catalog.json');

const sized = catalog.filter(a => a.size).sort((a, b) => b.size - a.size);
console.log(`${catalog.length} apps. Biggest: ${sized.slice(0, 3).map(a => `${a.file} ${a.size}`).join(', ')} (limit ${LIMIT}).`);
const counts = CATEGORIES.map(c => `${c} ${catalog.filter(a => a.category === c).length}`);
console.log(`By category: ${counts.join(', ')}`);
if (problems.length) { console.error(`\n${problems.length} problem(s):\n- ${problems.join('\n- ')}`); process.exit(1); }
console.log('All checks passed.');

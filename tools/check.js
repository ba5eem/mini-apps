// Checks every app in the catalog without a browser: it packs into a QR code, has a face, and has a preview.
// Run with: npm run check
const fs = require('fs'), path = require('path'), { pack, unpack, size, LIMIT } = require('./pack');
const CATEGORIES = require('./categories').map(c => c.id);
const root = path.join(__dirname, '..'), apps = path.join(root, 'apps');
const catalog = JSON.parse(fs.readFileSync(path.join(apps, 'catalog.json'), 'utf8'));
const problems = [], seen = new Set();
const fail = (file, why) => problems.push(`${file}: ${why}`);

const icons = {};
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
  // Each app gets its own icon, so people can tell them apart in the reader.
  const icon = (html.match(/name=icon content=([^ >"']+)/) || [])[1];
  if (icon) { const key = icon.replace(/\uFE0F/g, ''); if (icons[key]) fail(file, `same icon ${icon} as ${icons[key]}`); else icons[key] = file; }
  if (!/name=theme-color content=#(?:[0-9a-f]{3}){1,2}\b/i.test(html)) fail(file, 'no theme-color meta, unquoted');
  // Nothing can be downloaded inside Mini Reader.
  const link = html.match(/(?:src|href)\s*=\s*["']?(?:https?:)?\/\//i) || html.match(/(?:fetch|XMLHttpRequest|WebSocket|import)\s*\(\s*["'`]https?:/);
  if (link) fail(file, `loads something from the internet: ${link[0]}`);
  if (html.includes('// key|text|choice>key')) storyCheck(file, html);
  try {
    const text = pack(html);
    entry.size = size(text);
    if (unpack(text) !== html.trim()) fail(file, "doesn't unpack to the same page");
  } catch (e) { fail(file, e.message); }
}
// Story template apps: every choice leads somewhere, and every scene and ending can be reached.
function storyCheck(file, html) {
  const data = (html.match(/DATA=`([\s\S]*?)`/) || [])[1];
  if (!data) return fail(file, 'story has no DATA block');
  const scenes = {}, lines = data.trim().split('\n');
  for (const l of lines) { const [k, ...rest] = l.split('|'); scenes[k] = k.startsWith('E') ? [] : rest.slice(1).map(c => c.split('>')[1]).filter(Boolean); }
  const start = lines[0].split('|')[0], seen = new Set(), states = new Set(), queue = [[start, '']];
  while (queue.length) {
    const [k, flags] = queue.shift(), key = k + '/' + flags;
    if (states.has(key)) continue; states.add(key); seen.add(k);
    if (!scenes[k]) { fail(file, `a choice leads to missing scene "${k}"`); continue; }
    for (const t of scenes[k]) {
      const m = t.match(/^([^+?]+)(?:([+?])(.+))?$/), have = flags.split(',').filter(Boolean);
      if (m[2] === '?' && !have.includes(m[3])) continue;
      const next = m[2] === '+' ? [...new Set([...have, m[3]])].sort().join(',') : flags;
      queue.push([m[1], next]);
    }
  }
  for (const k of Object.keys(scenes)) if (!seen.has(k)) fail(file, `story scene "${k}" can't be reached`);
}

for (const f of fs.readdirSync(apps)) if (f.endsWith('.html') && !seen.has(f)) fail(f, 'not in apps/catalog.json');

// The Plus games each fit a colour code, and the arcade made from them survives a moving code read badly:
// only one of the three colours, starting part-way through, with frames lost.
{
  const { packColor, packBeam } = require('./pack'), beam = require('./beam'), { arcade } = require('./arcade');
  const dir = path.join(apps, 'color');
  for (const f of fs.readdirSync(dir)) {
    const html = fs.readFileSync(path.join(dir, f), 'utf8');
    try { if (unpack(packColor(html)) !== html.trim()) fail(`color/${f}`, "doesn't unpack to the same page"); } catch (e) { fail(`color/${f}`, e.message); }
  }
  const page = arcade();
  if (fs.readFileSync(path.join(apps, 'beam/arcade.html'), 'utf8').trim() !== page) fail('beam/arcade.html', 'is out of date (run npm run build)');
  const text = packBeam(page), stream = beam.stream(text), got = beam.collector();
  for (let n = 0, f = 23; n < stream.frames * 2 && !got.text(); n++, f = (f + 1) % stream.frames) if (n % 5) got.add(stream.packet(f * 3 + 1));
  if (got.text() !== text) fail('beam/arcade.html', "doesn't come back whole from one colour of its moving code");
  // A dense code of the arcade, drawn three pixels to a cell on white, reads back to the same bytes.
  const dense = require('./dense'), bytes = Buffer.from(require('./pack').read(text.replace(/^miniapp:/, ''))), code = dense.encode(bytes, { n: 221, bits: 2 });
  const scale = 3, side = (code.T + 8) * scale, picture = Buffer.alloc(side * side * 3, 255);
  for (let y = 0; y < code.T * scale; y++) for (let x = 0; x < code.T * scale; x++) Buffer.from(code.rgb.buffer).copy(picture, ((y + 4 * scale) * side + x + 4 * scale) * 3, ((y / scale | 0) * code.T + (x / scale | 0)) * 3, ((y / scale | 0) * code.T + (x / scale | 0)) * 3 + 3);
  let back; try { back = dense.decodePhoto(picture, side, side); } catch (e) { back = null; }
  if (!back || !back.equals(bytes)) fail('beam/arcade.html', "doesn't come back whole from its dense code");
  // The same with a marker in its middle, the small QR code the reader's camera notices a dense code by.
  const marked = dense.encode(bytes, { n: 221, bits: 2, marker: true }), across = marked.T + 8, drawn = Buffer.alloc(across * 3 * across * 3 * 3, 255);
  for (let y = 0; y < marked.T * 3; y++) for (let x = 0; x < marked.T * 3; x++) Buffer.from(marked.rgb.buffer).copy(drawn, ((y + 12) * across * 3 + x + 12) * 3, (((y / 3) | 0) * marked.T + ((x / 3) | 0)) * 3, (((y / 3) | 0) * marked.T + ((x / 3) | 0)) * 3 + 3);
  let again; try { again = dense.decodePhoto(drawn, across * 3, across * 3); } catch (e) { again = null; }
  if (!again || !again.equals(bytes)) fail('beam/arcade.html', "doesn't come back whole from its dense code with a marker");
  if (!/^miniapp:\*[0-9A-F]{4}$/.test(dense.markerText(bytes))) fail('beam/arcade.html', 'has a marker the reader would not know');
  // A phone smooths the colour of its pictures (the two differences between the colours' numbers) and leaves the
  // brightness sharp, and it does that to the picture's numbers, not to light. A small dense code drawn eight
  // pixels to a cell and smoothed that way reads back, and the reader says it read the cells as numbers.
  const small = dense.encode(bytes.subarray(0, 500), { n: 70, bits: 3, rate: 4, marker: true }), wide = (small.T + 8) * 8, sharp = Buffer.alloc(wide * wide * 3, 255);
  for (let y = 0; y < small.T * 8; y++) for (let x = 0; x < small.T * 8; x++) for (let k = 0; k < 3; k++) sharp[((y + 32) * wide + x + 32) * 3 + k] = small.rgb[((y >> 3) * small.T + (x >> 3)) * 3 + k];
  const smoothedColour = (img, size, sigma) => {
    const count = size * size, bright = new Float32Array(count), blue = new Float32Array(count), red = new Float32Array(count), out = Buffer.alloc(count * 3);
    for (let i = 0; i < count; i++) { const r = img[i * 3], g = img[i * 3 + 1], b = img[i * 3 + 2]; bright[i] = .299 * r + .587 * g + .114 * b; blue[i] = (b - bright[i]) / 1.772; red[i] = (r - bright[i]) / 1.402; }
    const reach = Math.max(1, Math.round(3 * sigma)), bell = []; let total = 0;
    for (let k = -reach; k <= reach; k++) { bell.push(Math.exp(-.5 * k * k / (sigma * sigma))); total += bell[bell.length - 1]; }
    const smooth = plane => {
      const over = new Float32Array(count), down = new Float32Array(count), at = v => Math.min(size - 1, Math.max(0, v));
      for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) { let sum = 0; for (let k = -reach; k <= reach; k++) sum += bell[k + reach] * plane[y * size + at(x + k)]; over[y * size + x] = sum / total; }
      for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) { let sum = 0; for (let k = -reach; k <= reach; k++) sum += bell[k + reach] * over[at(y + k) * size + x]; down[y * size + x] = sum / total; }
      return down;
    };
    const softBlue = smooth(blue), softRed = smooth(red), byte = v => Math.min(255, Math.max(0, Math.round(v)));
    for (let i = 0; i < count; i++) { const r = bright[i] + 1.402 * softRed[i], b = bright[i] + 1.772 * softBlue[i]; out[i * 3] = byte(r); out[i * 3 + 1] = byte((bright[i] - .299 * r - .114 * b) / .587); out[i * 3 + 2] = byte(b); }
    return out;
  };
  const stats = {}; let soft; try { soft = dense.decodePhoto(smoothedColour(sharp, wide, 4), wide, wide, { stats }); } catch (e) { soft = null; }
  if (!soft || !soft.equals(bytes.subarray(0, 500))) fail('beam/arcade.html', "has a dense code that doesn't read once a phone has smoothed its colour");
  else if (stats.way !== 'numbers' || !(stats.carries > 50 && stats.carries <= 100)) fail('beam/arcade.html', 'has a dense code whose reader does not say how it read it');
}

const sized = catalog.filter(a => a.size).sort((a, b) => b.size - a.size);
console.log(`${catalog.length} apps. Biggest: ${sized.slice(0, 3).map(a => `${a.file} ${a.size}`).join(', ')} (limit ${LIMIT}).`);
const counts = CATEGORIES.map(c => `${c} ${catalog.filter(a => a.category === c).length}`);
console.log(`By category: ${counts.join(', ')}`);
if (problems.length) { console.error(`\n${problems.length} problem(s):\n- ${problems.join('\n- ')}`); process.exit(1); }
console.log('All checks passed.');

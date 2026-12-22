// Checks every app in the catalog without a browser: it packs into a QR code, has a face, and has a preview.
// Run with: npm run check
const fs = require('fs'), path = require('path'), { pack, unpack, size, LIMIT } = require('./pack');
const { WIDEST, denseFor, packedBytes } = require('./plus-code'), color = require('./color');
const CATEGORIES = require('./categories').map(c => c.id).filter(id => id !== 'plus');
const root = path.join(__dirname, '..'), apps = path.join(root, 'apps');
const catalog = JSON.parse(fs.readFileSync(path.join(apps, 'catalog.json'), 'utf8'));
const problems = [], seen = new Set();
const fail = (file, why) => problems.push(`${file}: ${why}`);

const icons = {}, titles = {};
// The part of the phone each mini() call needs, as the catalog's "uses" names it.
const HARDWARE = { location: 'GPS', torch: 'Camera flash', buzz: 'vibration', nfc: 'NFC', altitude: 'Barometer', steps: 'Step counter', face: 'Face ID' };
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
  if (!html.startsWith('<!DOCTYPE html>')) fail(file, "doesn't start with <!DOCTYPE html>");
  // Two apps with one name can't be told apart in the library or in Mini Reader.
  const title = (html.match(/<title>([^<]+)<\/title>/) || [])[1];
  if (title) { if (titles[title]) fail(file, `same title "${title}" as ${titles[title]}`); else titles[title] = file; }
  // What an app asks the phone for has to be listed, so the library can say so. iPhones have no navigator.vibrate.
  if (/navigator\.vibrate/.test(html)) fail(file, "uses navigator.vibrate, which does nothing on an iPhone: use mini('buzz', ...)");
  for (const [, call] of html.matchAll(/mini\(\s*['"`](\w+)/g)) {
    const part = HARDWARE[call];
    if (part && !(entry.uses || '').toLowerCase().includes(part.toLowerCase())) fail(file, `calls mini('${call}') but "uses" in the catalog doesn't list ${part}`);
  }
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
  const plus = JSON.parse(fs.readFileSync(path.join(apps, 'plus.json'), 'utf8'));
  for (const { file, about } of plus) {
    if (!fs.existsSync(path.join(dir, file))) fail(`color/${file}`, 'is in apps/plus.json but not found');
    if (!about) fail(`color/${file}`, 'no "about" text in apps/plus.json');
    const shot = `apps/previews/${path.basename(file, '.html')}.jpg`;
    if (!fs.existsSync(path.join(root, shot))) fail(`color/${file}`, `no preview at ${shot} (run npm run previews)`);
  }
  for (const f of fs.readdirSync(dir)) {
    const html = fs.readFileSync(path.join(dir, f), 'utf8'), entry = plus.find(a => a.file === f);
    if (!entry) fail(`color/${f}`, 'not in apps/plus.json');
    else for (const [, call] of html.matchAll(/mini\(\s*['"`](\w+)/g)) if (HARDWARE[call] && !(entry.uses || '').toLowerCase().includes(HARDWARE[call].toLowerCase())) fail(`color/${f}`, `calls mini('${call}') but "uses" in apps/plus.json doesn't list ${HARDWARE[call]}`);
    const title = (html.match(/<title>([^<]+)/) || [])[1];
    if (titles[title]) fail(`color/${f}`, `same title "${title}" as ${titles[title]}`); else titles[title] = `color/${f}`;
    try { if (unpack(packColor(html)) !== html.trim()) fail(`color/${f}`, "doesn't unpack to the same page");
      // One too big for a colour code of the widest size has a dense code, which must read back too.
      if (color.layers(packColor(html)).n > WIDEST) {
        const code = denseFor(html), scale = 3, side = (code.T + 8) * scale, picture = Buffer.alloc(side * side * 3, 255), cells = Buffer.from(code.rgb.buffer);
        for (let y = 0; y < code.T * scale; y++) for (let x = 0; x < code.T * scale; x++) cells.copy(picture, ((y + 4 * scale) * side + x + 4 * scale) * 3, ((y / scale | 0) * code.T + (x / scale | 0)) * 3, ((y / scale | 0) * code.T + (x / scale | 0)) * 3 + 3);
        if (code.T > WIDEST || !require('./dense').decodePhoto(picture, side, side).equals(packedBytes(html))) fail(`color/${f}`, "doesn't come back whole from its dense code");
      } } catch (e) { fail(`color/${f}`, e.message); }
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
}

const sized = catalog.filter(a => a.size).sort((a, b) => b.size - a.size);
console.log(`${catalog.length} apps. Biggest: ${sized.slice(0, 3).map(a => `${a.file} ${a.size}`).join(', ')} (limit ${LIMIT}).`);
const counts = CATEGORIES.map(c => `${c} ${catalog.filter(a => a.category === c).length}`);
console.log(`By category: ${counts.join(', ')}`);
if (problems.length) { console.error(`\n${problems.length} problem(s):\n- ${problems.join('\n- ')}`); process.exit(1); }
console.log('All checks passed.');

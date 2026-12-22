// The real sizes of the codes this project has made, from the same tools the website uses.
// Used on 22 December 2026 to check the 100 KB proposal's starting point against the repository.
//
//     node research/sim/repo_facts.js > research/sim/results/repo_facts-at-COMMIT.txt
//
// Give each run a new name. results/repo_facts.txt is the first run, for E1 in ../log.md, and must stay as it is.
const fs = require('fs'), path = require('path'), root = path.join(__dirname, '..', '..');
const { pack, packColor, size, LIMIT, COLOR_LIMIT } = require(path.join(root, 'tools/pack')), color = require(path.join(root, 'tools/color')), QR = require('qrcode');
const cat = JSON.parse(fs.readFileSync(path.join(root, 'apps/catalog.json'), 'utf8'));
const apps = cat.map(a => { const link = pack(fs.readFileSync(path.join(root, 'apps', a.file), 'utf8')); return { id: a.file, bytes: size(link), link }; }).sort((a, b) => b.bytes - a.bytes);
const big = apps[0], c = color.layers(big.link);
console.log('apps', apps.length, 'biggest', big.id, big.bytes, 'B  bw modules', QR.create(big.link, { errorCorrectionLevel: 'L' }).modules.size, 'colour modules', c.n, '=> /color/ big code px (4px/module, margin 2):', (c.n + 4) * 4);
console.log('median', apps[apps.length >> 1].bytes, 'B   limits: black and white', LIMIT, 'B, colour', COLOR_LIMIT, 'B');
for (const f of fs.readdirSync(path.join(root, 'apps/color')).filter(f => f.endsWith('-plus.html'))) {
  const html = fs.readFileSync(path.join(root, 'apps/color', f), 'utf8').trim(), link = packColor(html), code = color.layers(link);
  console.log(f.padEnd(22), 'raw html', String(html.length).padStart(6), 'packed', String(size(link)).padStart(5), 'B  colour modules', code.n, ' shown at 3px ->', (code.n + 4) * 3, 'px');
}
const orbit = apps.find(a => a.id === 'orbit.html'), oc = color.layers(orbit.link);
console.log('orbit', orbit.bytes, 'B colour modules', oc.n, 'bw', QR.create(orbit.link, { errorCorrectionLevel: 'L' }).modules.size);
console.log('full colour: 177 modules,', 177 * 177, 'modules x3 =', 177 * 177 * 3, 'gross bits ->', COLOR_LIMIT * 8, 'net bits; rate', (COLOR_LIMIT * 8 / (177 * 177 * 3)).toFixed(3));

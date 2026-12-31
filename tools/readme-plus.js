// Writes the Plus games' table in README.md from apps/plus.json. Run with: node tools/readme-plus.js
const fs = require('fs'), path = require('path'), root = path.join(__dirname, '..'), file = path.join(root, 'README.md');
const site = `${require('../package.json').getLink.replace(/get\/$/, '')}library/`;
const cells = JSON.parse(fs.readFileSync(path.join(root, 'apps/plus.json'), 'utf8')).map(a => {
  const id = path.basename(a.file, '.html'), title = fs.readFileSync(path.join(root, 'apps/color', a.file), 'utf8').match(/<title>([^<]+)/)[1];
  return `<td align="center"><a href="${site}#${id}"><img src="apps/previews/${id}.jpg" width="110" alt="${title}"></a><br><b>${title}</b></td>`;
});
const rows = [];
while (cells.length) rows.push(cells.splice(0, 6).join('\n'));
const table = `<!--plus-->\n<table><tr>\n${rows.join('\n</tr><tr>\n')}\n</tr></table>\n<!--/plus-->`, readme = fs.readFileSync(file, 'utf8');
if (!/<!--plus-->[\s\S]*<!--\/plus-->/.test(readme)) throw new Error('README.md has no <!--plus--> marks');
fs.writeFileSync(file, readme.replace(/<!--plus-->[\s\S]*<!--\/plus-->/, () => table));

// Makes a Plus game in apps/color/ from its readable source in tools/plus/, for the games too long to write short by hand.
//   node tools/shrink.js invaders-plus
// It needs Terser, which isn't installed with this project: npm install --no-save terser
// The build doesn't run this, so run it after changing a source and commit both files.
const fs = require('fs'), path = require('path'), { minify } = require('terser'), { packColor, size, COLOR_LIMIT } = require('./pack');
// Names of properties that are safe to shorten. Never one that is saved on the phone, or old saves would stop working.
const SHORT = /^(col|row|way|hit|home|spin)$/;
(async () => {
  for (const id of process.argv.slice(2)) {
    const html = fs.readFileSync(path.join(__dirname, 'plus', `${id}.html`), 'utf8').trim(), from = html.indexOf('<script>') + 8, to = html.lastIndexOf('</script>');
    const { code } = await minify(html.slice(from, to), { ecma: 2020, compress: { passes: 3, toplevel: true, unsafe_math: true }, mangle: { toplevel: true, properties: { regex: SHORT } }, format: { quote_style: 1 } });
    const page = html.slice(0, from) + code + html.slice(to);
    fs.writeFileSync(path.join(__dirname, '../apps/color', `${id}.html`), page + '\n');
    console.log(`apps/color/${id}.html: ${size(packColor(page))} bytes packed, of ${COLOR_LIMIT}`);
  }
})().catch(e => { console.error(e.message); process.exit(1); });

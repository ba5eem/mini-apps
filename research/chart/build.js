// Builds chart.html, the test picture as one self-contained page, from chart.src.html and pattern.js.
//
//     node research/chart/build.js           writes chart.html
//     node research/chart/build.js --check   fails if chart.html is not what the sources would build
const fs = require('fs'), path = require('path'), here = name => path.join(__dirname, name);
const page = fs.readFileSync(here('chart.src.html'), 'utf8'), pattern = fs.readFileSync(here('pattern.js'), 'utf8');
if (!page.includes('/*PATTERN*/') || pattern.includes('</script')) throw new Error('The page or the pattern cannot be joined.');
const built = page.replace('/*PATTERN*/', () => pattern.trim());
if (process.argv.includes('--check')) {
  if (fs.readFileSync(here('chart.html'), 'utf8') !== built) { console.error('chart.html is out of date. Run: node research/chart/build.js'); process.exit(1); }
  console.log('chart.html is up to date.');
} else {
  fs.writeFileSync(here('chart.html'), built);
  console.log(`chart.html written, ${Buffer.byteLength(built).toLocaleString('en')} bytes.`);
}

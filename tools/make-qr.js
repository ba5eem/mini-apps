// Usage: npm run qr -- <page.html> <out.png>   the app's code alone
//        npm run qr -- <page.html> <out.png> --color   a colour code, which is smaller or holds three times as much (see tools/color.js)
//        npm run qr -- <page.html> <out.svg>   ready to print, with a small code beside it for getting the reader app
const fs = require('fs'), QR = require('qrcode'), { pack, packColor, size, LIMIT, COLOR_LIMIT } = require('./pack'), color = require('./color'), { readerName, getLink } = require('../package.json');
const [page, out, how] = process.argv.slice(2);
if (!page || !out || (how && (how !== '--color' || !/\.png$/i.test(out)))) { console.error('Usage: npm run qr -- <page.html> <out.png or out.svg>\n       npm run qr -- <page.html> <out.png> --color'); process.exit(1); }
if (how) {
  const text = packColor(fs.readFileSync(page, 'utf8')), code = color.layers(text);
  fs.writeFileSync(out, color.png(code, { scale: 6, margin: 4 }));
  console.log(`${out}: ${size(text)} of ${COLOR_LIMIT} bytes used, ${code.n} squares across`);
  return;
}
const text = pack(fs.readFileSync(page, 'utf8'));

// Sizes are in millimeters. Dense codes need about 75 mm to scan easily from paper.
async function sheet() {
  const svg = async (link, size, x, y, level) => (await QR.toString(link, { type: 'svg', errorCorrectionLevel: level, margin: 4 }))
    .replace('<svg ', `<svg x="${x}" y="${y}" width="${size}" height="${size}" `);
  const words = (s, y, size, weight) => `<text x="104" y="${y}" text-anchor="middle" font-family="system-ui,Helvetica,Arial,sans-serif" font-size="${size}" font-weight="${weight}">${s}</text>`;
  return `<svg xmlns="http://www.w3.org/2000/svg" width="124mm" height="84mm" viewBox="0 0 124 84"><rect width="124" height="84" fill="#fff"/>
${await svg(text, 84, 0, 0, 'L')}
${words('First time?', 30, 4.2, 700)}
${await svg(getLink, 28, 90, 31, 'M')}
${words('Get ' + readerName.replace(/&/g, '&amp;').replace(/</g, '&lt;'), 63, 4.2, 700)}
</svg>
`;
}

(/\.svg$/i.test(out) ? sheet().then(s => fs.writeFileSync(out, s)) : QR.toFile(out, text, { errorCorrectionLevel: 'L', margin: 4, scale: 10 }))
  .then(() => console.log(`${out}: ${size(text)} of ${LIMIT} bytes used`));

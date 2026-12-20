// Usage: npm run qr -- <page.html> <out.png>
const fs = require('fs'), QR = require('qrcode'), { pack, LIMIT } = require('./pack');
const [page, out] = process.argv.slice(2);
if (!page || !out) { console.error('Usage: npm run qr -- <page.html> <out.png>'); process.exit(1); }
const text = pack(fs.readFileSync(page, 'utf8'));
QR.toFile(out, text, { errorCorrectionLevel: 'L', margin: 4, scale: 10 })
  .then(() => console.log(`${out}: ${text.length} of ${LIMIT} characters used`));

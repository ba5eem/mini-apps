// Turns an HTML page into the text that goes inside a Mini Reader QR code or link.
const zlib = require('zlib');
const LIMIT = 2953; // the most a QR code can hold
exports.LIMIT = LIMIT;
exports.pack = html => {
  const text = 'miniapp:' + zlib.deflateSync(html.trim(), { level: 9 }).toString('base64url');
  if (text.length > LIMIT) throw new Error(`Too big: ${text.length} characters, the limit is ${LIMIT}.`);
  return text;
};

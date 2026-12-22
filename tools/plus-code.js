// The code for a Plus game too big for a colour code of WIDEST squares: a dense code of exactly that width.
// 6 bits a cell, not 9: with 5 KB inside, it read more of the rough pretend photos, though less of it is spare.
const dense = require('./dense'), { packBeam, read } = require('./pack');
exports.WIDEST = 105;
exports.packedBytes = html => Buffer.from(read(packBeam(html).replace(/^miniapp:/, '')));
exports.denseFor = html => dense.encode(exports.packedBytes(html), { n: exports.WIDEST - 8, bits: 2, marker: true });

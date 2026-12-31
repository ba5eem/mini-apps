// Step 3 of 3 (see run.sh). The texts zxing read go through the collector, and the file must come back the same.
const beam = require('../beam'), fs = require('fs'), crypto = require('crypto');
const d = require('path').resolve(process.argv[2]) + '/', texts = require(d + 'texts.json'), meta = require(d + 'meta.json'), data = fs.readFileSync(d + 'file.bin');
let bad = 0;
for (const [key, list] of Object.entries(texts)) {
  const got = beam.collector(); let used = 0;
  for (const t of list) { if (got.done) break; got.add(t); used++; }
  let line;
  try {
    const back = beam.openFile(got.bytes()), sent = got.bytes();
    const same = back.data.equals(data) && back.name === 'notes for the trip.txt' && back.sha.toString('hex') === meta.sha;
    if (!same) bad++;
    line = `${same ? 'whole' : 'DIFFERENT'}: ${list.length} codes read, ${used} needed, ${sent.length} bytes sent for ${data.length}, squeezed ${sent[1]}, file=${got.file}`;
  } catch (e) { bad++; line = `NOT WHOLE (${(got.progress * 100).toFixed(0)}%) from ${list.length} codes: ${e && e.message}`; }
  console.log(key.padEnd(10), line);
}
const shown = meta['careful-1'].facts[3].replace(/ /g, '');
console.log('fingerprint on the page matches:', shown === meta.sha, '| facts:', meta['careful-1'].facts.slice(0, 3).join(' | '));
console.log(bad ? `${bad} FAILED` : 'ALL WHOLE');
process.exit(bad || shown !== meta.sha ? 1 : 0);

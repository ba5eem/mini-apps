// The sender page: takes a file, and plays it as a moving code. It comes after qr-make.js and send-core.js in
// the page's one script. Nothing here fetches or sends anything, and the page's first lines forbid it.
(function () {
  'use strict';
  const $ = id => document.getElementById(id);
  // The settings. A colour code is three packets on top of each other; a plain one is one packet. Careful is
  // today's moving code, the only kind a real iPhone has read, so it comes first and is where the page starts.
  const SETTINGS = [
    { id: 'careful', name: 'Careful', version: 12, colour: true, across: 1, down: 1, fps: 6, shows: 'One colour code, 6 times a second.' },
    { id: 'normal', name: 'Normal', version: 12, colour: true, across: 2, down: 2, fps: 10, shows: 'Four colour codes at once, 10 times a second.' },
    { id: 'fast', name: 'Fast', version: 12, colour: true, across: 3, down: 2, fps: 15, shows: 'Six colour codes at once, 15 times a second. Turn the phone sideways.' },
    { id: 'plain', name: 'Plain', version: 40, colour: false, across: 2, down: 1, fps: 15, shows: 'Two big black-and-white codes, 15 times a second. Turn the phone sideways.' },
  ];
  // White squares round every code, and which of red, green and blue each of a colour code's three layers
  // takes away: the same as sheet() in tools/beam.js.
  const QUIET = 4, TAKES = [1, 0, 2], NUMBERS = 1 << 24;
  for (const s of SETTINGS) {
    s.room = SendCore.roomOf(s.version);
    s.packets = s.across * s.down * (s.colour ? 3 : 1);
    s.offers = s.packets * s.room * s.fps;
  }

  const size = n => n < 1000 ? `${n} ${n === 1 ? 'byte' : 'bytes'}` : n < 1e6 ? `${(n / 1000).toFixed(n < 1e4 ? 1 : 0)} kB` : `${(n / 1e6).toFixed(2)} MB`;
  const time = s => s < 90 ? `${Math.max(1, Math.round(s))} ${Math.round(s) > 1 ? 'seconds' : 'second'}` : `${(s / 60).toFixed(1)} minutes`;
  const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
  const hex = bytes => Array.from(bytes, b => b.toString(16).padStart(2, '0')).join('').match(/.{8}/g).join(' ');

  let file = null, chosen = SETTINGS[0], run = null;

  // ---- The settings.
  const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  $('calm').hidden = !calm;
  const speeds = $('speeds');
  for (const s of SETTINGS) {
    const label = document.createElement('label'), input = document.createElement('input'), name = document.createElement('b'), rate = document.createElement('span'), what = document.createElement('span');
    input.type = 'radio'; input.name = 'speed'; input.value = s.id; input.checked = s === chosen;
    input.addEventListener('change', () => { chosen = s; });
    name.textContent = s.name; rate.className = 'mono'; what.className = 'what'; what.textContent = s.shows;
    s.rate = rate;
    label.append(input, name, rate, what);
    speeds.append(label);
  }
  const rates = () => { for (const s of SETTINGS) s.rate.textContent = `${Math.round(s.offers / 1000)} kB a second${file ? `, ${time(file.bytes.length / s.offers)}` : ''}`; };
  rates();

  // ---- Choosing a file.
  const fingerprint = async data => {
    try { if (self.crypto && crypto.subtle) return new Uint8Array(await crypto.subtle.digest('SHA-256', data)); } catch (e) { /* the page's own will do */ }
    return SendCore.sha256(data);
  };
  // The file put through deflate, or nothing where the browser can't.
  const squeeze = async data => {
    try {
      if (!self.CompressionStream) return null;
      return new Uint8Array(await new Response(new Blob([data]).stream().pipeThrough(new CompressionStream('deflate-raw'))).arrayBuffer());
    } catch (e) { return null; }
  };
  const ready = () => {
    $('start').setAttribute('aria-disabled', file ? 'false' : 'true');
    $('start-why').textContent = file ? '' : 'Choose a file first.';
  };
  const refuse = why => { file = null; $('facts').hidden = true; $('no').textContent = why; $('no').hidden = false; $('working').textContent = ''; rates(); ready(); };
  let asked = 0;
  const take = async picked => {
    const mine = ++asked;
    $('no').hidden = true; $('facts').hidden = true; file = null; ready();
    if (picked.size > SendCore.UNPACKED_LIMIT) return refuse(`${picked.name} is ${size(picked.size)}. The most this can send is a file that squeezes down to ${size(SendCore.FILE_LIMIT)}, and never one over ${size(SendCore.UNPACKED_LIMIT)}.`);
    $('working').textContent = 'Reading the file…';
    let data, sha, small;
    try {
      data = new Uint8Array(await picked.arrayBuffer());
      sha = await fingerprint(data); small = await squeeze(data);
    } catch (e) { if (mine === asked) refuse('That file couldn’t be read.'); return; }
    if (mine !== asked) return;
    const bytes = SendCore.fileBytes(picked.name, data, small, sha);
    if (bytes.length > SendCore.FILE_LIMIT) return refuse(`${picked.name} takes ${size(bytes.length)} to send, and the most this can send is ${size(SendCore.FILE_LIMIT)}.`);
    file = { name: picked.name, bytes, streams: {} };
    $('f-name').textContent = picked.name; $('f-size').textContent = size(data.length);
    $('f-send').textContent = bytes[1] ? `${size(bytes.length)}, squeezed` : size(bytes.length);
    $('f-sha').textContent = hex(sha);
    $('facts').hidden = false; $('working').textContent = '';
    rates(); ready();
  };
  $('pick').addEventListener('change', e => { if (e.target.files[0]) take(e.target.files[0]); });
  const drop = $('drop');
  for (const kind of ['dragenter', 'dragover']) addEventListener(kind, e => { e.preventDefault(); drop.classList.add('over'); });
  for (const kind of ['dragleave', 'drop']) addEventListener(kind, e => { e.preventDefault(); drop.classList.remove('over'); });
  addEventListener('drop', e => { const f = e.dataTransfer && e.dataTransfer.files[0]; if (f && !run) take(f); });

  // ---- One frame: a grid of codes, one screen pixel to a square, each a different packet.
  const frame = (stream, s, f) => {
    const n = s.version * 4 + 17, tile = n + QUIET * 2, w = s.across * tile, picture = new ImageData(w, s.down * tile), px = picture.data, layers = s.colour ? 3 : 1;
    px.fill(255);
    for (let t = 0; t < s.across * s.down; t++) {
      const left = t % s.across * tile + QUIET, top = Math.floor(t / s.across) * tile + QUIET;
      for (let l = 0; l < layers; l++) {
        const code = QRMake.make(stream.packet((f * s.packets + t * layers + l) % NUMBERS), s.version).data;
        for (let y = 0; y < n; y++) for (let x = 0; x < n; x++) if (code[y * n + x]) {
          const at = ((top + y) * w + left + x) * 4;
          if (s.colour) px[at + TAKES[l]] = 0; else px[at] = px[at + 1] = px[at + 2] = 0;
        }
      }
    }
    return picture;
  };

  // ---- Playing.
  const stage = $('stage'), canvas = $('code'), ctx = canvas.getContext('2d'), small = document.createElement('canvas'), smallCtx = small.getContext('2d');
  // Every square is a whole number of the screen's own pixels, as many as fit.
  const fit = () => {
    const dpr = devicePixelRatio || 1, room = canvas.parentElement, wide = Math.floor(room.clientWidth * dpr), high = Math.floor(room.clientHeight * dpr);
    const each = Math.max(1, Math.floor(Math.min(wide / small.width, high / small.height)));
    canvas.width = small.width * each; canvas.height = small.height * each;
    canvas.style.width = `${canvas.width / dpr}px`; canvas.style.height = `${canvas.height / dpr}px`;
    // In the middle, or as near as lets it start on a whole pixel both of the page and of the screen. A
    // browser moves anything else to the nearest one, and half a pixel off would smear every square.
    const whole = spare => { let at = Math.max(0, Math.floor(spare / 2 / dpr)); while (at > 0 && Math.abs(at * dpr - Math.round(at * dpr)) > 0.001) at--; return `${at}px`; };
    canvas.style.left = whole(wide - canvas.width); canvas.style.top = whole(high - canvas.height);
    ctx.imageSmoothingEnabled = false;
    $('grain').textContent = each < 3 ? `Each square is only ${each} screen ${each === 1 ? 'pixel' : 'pixels'}. Make this window bigger.` : `Each square is ${each} screen pixels.`;
    if (run && run.shown) draw(run.shown);
  };
  const draw = shown => {
    smallCtx.putImageData(shown.picture, 0, 0);
    ctx.drawImage(small, 0, 0, small.width, small.height, 0, 0, canvas.width, canvas.height);
    canvas.dataset.frame = shown.f;
  };
  const start = () => {
    if (!file || run) return;
    const s = chosen, stream = file.streams[s.room] || (file.streams[s.room] = SendCore.stream(file.bytes, s.room)), tile = s.version * 4 + 17 + QUIET * 2;
    // `next` is the next frame to make, and `queue` the ones made and not yet shown.
    run = { s, stream, next: 0, queue: [], shown: null, began: 0, last: 0, gaps: [], every: 0, ticks: 0, late: 0, wake: null, redraw: 0 };
    small.width = s.across * tile; small.height = s.down * tile;
    document.body.classList.add('playing'); stage.hidden = false;
    fit();
    run.queue.push({ f: run.next, picture: frame(stream, s, run.next++) });
    run.shown = run.queue.shift(); draw(run.shown);
    $('count').textContent = `Sending ${file.name}`;
    $('stop').focus();
    try { if (navigator.wakeLock) navigator.wakeLock.request('screen').then(w => { if (run) run.wake = w; else w.release(); }, () => {}); } catch (e) { /* the screen may sleep */ }
    run.redraw = requestAnimationFrame(tick);
  };
  const tick = now => {
    const r = run;
    if (!r) return;
    r.redraw = requestAnimationFrame(tick);
    const gap = r.last ? now - r.last : 0;
    r.last = now;
    if (!r.every) {
      // The first redraws only measure how often this screen redraws, so each frame can be held for a
      // whole number of them.
      if (gap) r.gaps.push(gap);
      if (r.gaps.length >= 12) {
        const mid = r.gaps.slice().sort((a, b) => a - b)[6];
        r.interval = mid; r.every = Math.max(1, Math.round(1000 / r.s.fps / mid)); r.began = now;
      }
    } else {
      // A redraw the screen skipped makes a frame stay too long. Count those, to show the person.
      if (gap > r.interval * 1.6) r.late += Math.round(gap / r.interval) - 1;
      if (++r.ticks % r.every === 0) {
        if (r.queue.length) { r.shown = r.queue.shift(); draw(r.shown); } else r.late++;
      }
      if (r.ticks % 15 === 0) {
        const sent = (r.shown.f + 1) * r.s.packets / r.stream.count;
        $('count').textContent = `Sending ${file.name} · ${clock((now - r.began) / 1000)} · shown ${sent < 10 ? sent.toFixed(1) : Math.round(sent)} times over${r.late ? ` · ${r.late} late ${r.late === 1 ? 'frame' : 'frames'}` : ''}`;
      }
    }
    // Make frames ahead of time, about a second's worth, a few milliseconds at a go.
    const until = performance.now() + 6;
    while (r.queue.length < r.s.fps && (performance.now() < until || !r.queue.length)) r.queue.push({ f: r.next, picture: frame(r.stream, r.s, r.next++) });
  };
  const stop = () => {
    if (!run) return;
    if (run.wake) run.wake.release();
    // Without this, a redraw still waiting would carry on into the next run, and that one would play twice as fast.
    cancelAnimationFrame(run.redraw);
    run = null;
    stage.hidden = true; document.body.classList.remove('playing');
    delete canvas.dataset.frame;
    $('start').focus();
  };
  $('start').addEventListener('click', start);
  $('stop').addEventListener('click', stop);
  addEventListener('keydown', e => { if (e.key === 'Escape') stop(); });
  addEventListener('resize', () => { if (run) fit(); });
  // A copy saved from the site is opened from the disk, where there is nothing more to save.
  if (location.protocol === 'file:') $('keep').hidden = true;
  ready();
})();

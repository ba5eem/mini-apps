// The library: one big code where every square is a nano app. Squares open into the app's own page,
// and its QR code is fetched and drawn only then.
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const apps = JSON.parse($('#apps').textContent), byId = Object.fromEntries(apps.map(a => [a.id, a]));
const code = $('#code'), squares = $$('a.sq'), sheet = $('#sheet'), readout = $('#readout'), scan = $('.scan');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
for (const a of apps) a.find = `${a.t} ${a.a} ${a.g}`.toLowerCase();

// Which squares are showing: a category button and the search box together.
let show = '', query = '';
const fits = a => (!show || a.k.includes(show)) && (!query || a.find.includes(query));
const showing = () => squares.filter(s => !s.classList.contains('off'));
function filter() {
  let n = 0;
  for (const s of squares) {
    const ok = fits(byId[s.id]);
    s.classList.toggle('off', !ok);
    s.tabIndex = ok ? 0 : -1;
    s.ariaHidden = ok ? null : 'true';
    n += ok;
  }
  for (const li of $$('.group li')) li.hidden = !fits(byId[li.firstChild.hash.slice(1)]);
  for (const g of $$('.group')) g.hidden = !g.querySelector('li:not([hidden])');
  $('#count').textContent = n === apps.length ? '' : n ? `${n} of ${apps.length}` : 'Nothing matches';
  // Sweep the line down again, as if the code were being read afresh.
  scan.style.animation = 'none'; scan.offsetWidth; scan.style.animation = '';
}
$$('.kinds button').forEach((b, i, all) => b.onclick = () => {
  all.forEach(o => o.setAttribute('aria-pressed', o === b));
  show = b.dataset.show; filter();
});
$('#q').oninput = e => { query = e.target.value.trim().toLowerCase(); filter(); };

// The line above the code says what the pointer or the keyboard is on.
const say = s => readout.textContent = s ? `${byId[s.id].i} ${s.ariaLabel.replace(', ', ' · ')} · ${byId[s.id].g}` : '\u00a0';
code.addEventListener('pointerover', e => say(e.target.closest('a.sq')));
code.addEventListener('focusin', e => say(e.target.closest('a.sq')));

// Squares near the pointer swell, like a lens passing over the code.
let centers = [], grown = [];
const measure = () => { const box = code.getBoundingClientRect(); centers = squares.map(s => { const r = s.getBoundingClientRect(); return [r.x - box.x + r.width / 2, r.y - box.y + r.height / 2, r.width]; }); };
const lens = (x, y) => {
  const next = [];
  if (x !== null) squares.forEach((s, i) => {
    const [cx, cy, w] = centers[i], p = 1 - Math.hypot(cx - x, cy - y) / (w * 3);
    if (p > 0) { s.style.setProperty('--p', p.toFixed(2)); next.push(s); }
  });
  for (const s of grown) if (!next.includes(s)) s.style.removeProperty('--p');
  grown = next;
};
if (!calm && matchMedia('(hover:hover) and (pointer:fine)').matches) {
  let waiting = false;
  code.addEventListener('pointermove', e => {
    if (waiting) return;
    waiting = true;
    requestAnimationFrame(() => { waiting = false; if (!centers.length) measure(); const box = code.getBoundingClientRect(); lens(e.clientX - box.x, e.clientY - box.y); });
  });
  code.addEventListener('pointerleave', () => { lens(null); say(null); });
  addEventListener('resize', () => centers = []);
}

// Now and then a square catches the light.
if (!calm) setInterval(() => {
  if (document.hidden || sheet.open) return;
  const on = showing(), s = on[Math.random() * on.length | 0];
  if (!s) return;
  s.animate([{}, { filter: 'brightness(1.7)', scale: 1 }, {}], 900);
}, 600);

// Arrow keys walk the code.
code.addEventListener('keydown', e => {
  const s = e.target.closest('a.sq'), on = showing(), i = on.indexOf(s);
  if (!s || i < 0) return;
  let to;
  if (e.key === 'ArrowRight') to = on[i + 1];
  else if (e.key === 'ArrowLeft') to = on[i - 1];
  else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    // The nearest showing square in the column above or below.
    const r = s.getBoundingClientRect(), down = e.key === 'ArrowDown';
    to = on.filter(o => { const q = o.getBoundingClientRect(); return Math.abs(q.x - r.x) < r.width / 2 && (down ? q.y > r.y : q.y < r.y); })
      .sort((a, b) => Math.abs(a.getBoundingClientRect().y - r.y) - Math.abs(b.getBoundingClientRect().y - r.y))[0];
  } else return;
  e.preventDefault();
  if (to) to.focus();
});

// Draws a QR code from its squares, four to a letter. Every square is a whole number of screen dots wide,
// so the code stays crisp enough to scan.
function draw({ n, bits }) {
  const canvas = $('#qr'), edge = 2, cells = n + edge * 2, dots = devicePixelRatio || 1;
  const room = Math.min(420, innerWidth - 100, innerHeight - 200), px = Math.max(1, Math.floor(room * dots / cells));
  canvas.width = canvas.height = px * cells;
  canvas.style.width = canvas.style.height = `${px * cells / dots}px`;
  const g = canvas.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, canvas.width, canvas.height);
  g.fillStyle = '#000';
  for (let i = 0; i < n * n; i++) if (parseInt(bits[i >> 2], 16) >> (3 - (i & 3)) & 1) g.fillRect((i % n + edge) * px, ((i / n | 0) + edge) * px, px, px);
}

// One app, opened.
let current = null;
const add = $('#add'), copy = $('#copy');
function fill(a) {
  const on = showing().map(s => s.id), list = on.includes(a.id) ? on : squares.map(s => s.id);
  sheet.style.setProperty('--c', a.c); sheet.style.setProperty('--ink', a.ink);
  $('#sheet-icon').textContent = a.i;
  $('#sheet-title').innerHTML = a.t;
  $('#sheet-about').textContent = a.a;
  $('#sheet-size').textContent = `${a.kb} KB, all of it in the code`;
  $('#sheet-uses').innerHTML = a.u ? `Uses: ${a.u}` : '';
  $('#pos').textContent = `${list.indexOf(a.id) + 1} of ${list.length}`;
  const shot = $('#sheet-shot'); shot.src = `../previews/${a.id}.jpg`; shot.alt = `${$('#sheet-title').textContent} on a phone`;
  const canvas = $('#qr'); canvas.width = canvas.height = 0; canvas.ariaLabel = `QR code for ${$('#sheet-title').textContent}`;
  add.removeAttribute('href'); copy.disabled = true; copy.textContent = 'Copy';
  sheet.dataset.list = list.join(' ');
  fetch(`./a/${a.id}.json`).then(r => r.json()).then(d => {
    if (current !== a.id) return;
    add.href = d.link; copy.disabled = false; draw(d);
  }).catch(() => { if (current === a.id) $('#sheet-size').textContent += '. Its code couldn’t be loaded. Check your connection.'; });
}
// The square grows into the page and shrinks back, where the browser can do that.
const morph = (square, change) => {
  if (!document.startViewTransition || calm || !square) return change();
  square.style.viewTransitionName = 'app';
  document.startViewTransition(() => { square.style.viewTransitionName = ''; change(); });
};
function open(id, animate = true) {
  const a = byId[id];
  if (!a) return;
  current = id;
  const change = () => { fill(a); if (!sheet.open) sheet.showModal(); sheet.scrollTop = 0; };
  if (sheet.open || !animate) change(); else morph(document.getElementById(id), change);
  history.replaceState(null, '', `#${id}`);
}
function shut() {
  const square = document.getElementById(current);
  current = null;
  history.replaceState(null, '', location.pathname);
  if (!document.startViewTransition || calm || !square) sheet.close();
  else document.startViewTransition(() => { sheet.close(); square.style.viewTransitionName = 'app'; }).finished.finally(() => square.style.viewTransitionName = '');
  if (square && !square.classList.contains('off')) square.focus({ preventScroll: true });
}
const step = by => { const list = sheet.dataset.list.split(' '); open(list[(list.indexOf(current) + by + list.length) % list.length]); };
$('#shut').onclick = shut;
$('#prev').onclick = () => step(-1);
$('#next').onclick = () => step(1);
sheet.addEventListener('cancel', e => { e.preventDefault(); shut(); });   // the Escape key
sheet.addEventListener('keydown', e => { if (e.key === 'ArrowRight') step(1); else if (e.key === 'ArrowLeft') step(-1); });
copy.onclick = async () => {
  try { await navigator.clipboard.writeText(add.getAttribute('href')); copy.textContent = 'Copied'; }
  catch { copy.textContent = 'Couldn’t copy'; }
  setTimeout(() => copy.textContent = 'Copy', 2500);
};
$('#main').addEventListener('click', e => {
  const link = e.target.closest('a.sq, .group a');
  if (!link) return;
  e.preventDefault();
  open(link.hash.slice(1));
});

// Surprise me: the pick skips around the code a few times before it lands.
$('#lucky').onclick = () => {
  const on = showing();
  if (!on.length) return;
  const land = on[Math.random() * on.length | 0];
  if (calm) return open(land.id);
  let hops = 9;
  const hop = last => {
    if (last) last.classList.remove('pick');
    if (!hops--) return open(land.id);
    const s = hops ? on[Math.random() * on.length | 0] : land;
    s.classList.add('pick');
    setTimeout(() => hop(s), 70 + (9 - hops) * 14);
  };
  hop();
};

// A link from the home page names its square after the #.
const fromAddress = () => { const id = decodeURIComponent(location.hash.slice(1)); if (byId[id] && id !== current) open(id, false); };
addEventListener('hashchange', fromAddress);
fromAddress();
// A browser can bring back what was typed in the search box.
if ($('#q').value) { query = $('#q').value.trim().toLowerCase(); filter(); }

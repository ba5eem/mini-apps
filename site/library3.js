// The library, version 3. This file runs the search, the list by name and the page that opens for one app.
// The 3D scene is in library3d.js and is loaded from here; if it can't run, the page still works without it.
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const apps = JSON.parse($('#apps').textContent), byId = Object.fromEntries(apps.map(a => [a.id, a]));
const main = $('#main'), sheet = $('#sheet');
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
for (const a of apps) a.find = `${a.t} ${a.a} ${a.g}`.toLowerCase();
let scene = null;

// Which apps are showing: a category button and the search box together.
let show = '', query = '';
const fits = a => (!show || a.k.includes(show)) && (!query || a.find.includes(query));
const showing = () => apps.filter(fits).map(a => a.id);
function filter() {
  const n = showing().length;
  for (const li of $$('.group li')) li.hidden = !fits(byId[li.firstChild.hash.slice(1)]);
  for (const g of $$('.group')) g.hidden = !g.querySelector('li:not([hidden])');
  $('#count').textContent = n === apps.length ? '' : n ? `${n} of ${apps.length}` : 'Nothing matches';
  if (scene) scene.refresh();
}
$$('.kinds button').forEach((b, i, all) => b.onclick = () => {
  all.forEach(o => o.setAttribute('aria-pressed', o === b));
  show = b.dataset.show; filter();
});
$('#q').oninput = e => { query = e.target.value.trim().toLowerCase(); filter(); };

// Draws a QR code from its squares, four to a letter. Every square is a whole number of screen dots wide,
// so the code stays crisp enough to scan.
// A Plus game's colour code comes as a picture instead, one pixel to a square with the same edge around it.
// A moving code's picture holds many frames, `across` to a row, and `frame` says which one to show.
function draw({ n, bits, across = 1 }, picture, frame = 0) {
  const canvas = $('#qr'), edge = 2, cells = n + edge * 2, dots = devicePixelRatio || 1;
  const room = Math.min(420, innerWidth - 100, innerHeight - 200), px = Math.max(1, Math.floor(room * dots / cells));
  canvas.width = canvas.height = px * cells;
  canvas.style.width = canvas.style.height = `${px * cells / dots}px`;
  const g = canvas.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, canvas.width, canvas.height);
  if (picture) { g.imageSmoothingEnabled = false; g.drawImage(picture, frame % across * cells, (frame / across | 0) * cells, cells, cells, 0, 0, canvas.width, canvas.height); return; }
  g.fillStyle = '#000';
  for (let i = 0; i < n * n; i++) if (parseInt(bits[i >> 2], 16) >> (3 - (i & 3)) & 1) g.fillRect((i % n + edge) * px, ((i / n | 0) + edge) * px, px, px);
}

// A moving code plays when asked, and stops when another app is opened, the sheet is shut or the page is hidden.
const play = $('#play');
let timer = 0;
function halt() { clearInterval(timer); timer = 0; play.textContent = 'Play the code'; play.setAttribute('aria-pressed', false); }
function moving(d, picture) {
  $('#play-row').hidden = !d.frames;
  let frame = 0;
  play.onclick = () => {
    if (timer) return halt();
    play.textContent = 'Stop'; play.setAttribute('aria-pressed', true);
    timer = setInterval(() => draw(d, picture, frame = (frame + 1) % d.frames), 1000 / d.speed);
  };
}
document.addEventListener('visibilitychange', () => { if (document.hidden) halt(); });

// One app, opened.
let current = null, cameFrom = null;
const add = $('#add'), copy = $('#copy');
function fill(a) {
  const on = showing(), list = on.includes(a.id) ? on : apps.map(a => a.id);
  sheet.style.setProperty('--c', a.c); sheet.style.setProperty('--ink', a.ink);
  $('#sheet-icon').textContent = a.i;
  $('#sheet-title').innerHTML = a.t;
  $('#sheet-about').textContent = a.a;
  $('#sheet-size').textContent = `${a.kb} KB, all of it in the code`;
  $('#sheet-uses').innerHTML = a.u ? `Uses: ${a.u}` : '';
  $('#pos').textContent = `${list.indexOf(a.id) + 1} of ${list.length}`;
  $('#sheet-plus').hidden = !a.plus;
  const shot = $('#sheet-shot'); shot.src = `../previews/${a.id}.jpg`; shot.alt = `${$('#sheet-title').textContent} on a phone`;
  const canvas = $('#qr'); canvas.width = canvas.height = 0; canvas.ariaLabel = `${a.plus ? 'Colour' : 'QR'} code for ${$('#sheet-title').textContent}`;
  add.removeAttribute('href'); copy.disabled = true; copy.textContent = 'Copy';
  sheet.dataset.list = list.join(' ');
  halt(); $('#play-row').hidden = true;
  fetch(`./a/${a.id}.json`).then(r => r.json()).then(async d => {
    if (current !== a.id) return;
    add.href = d.link; copy.disabled = false;
    let picture;
    if (d.png) { picture = new Image(); picture.src = d.png; await picture.decode(); if (current !== a.id) return; }
    draw(d, picture); moving(d, picture);
  }).catch(() => { if (current === a.id) $('#sheet-size').textContent += '. Its code couldn’t be loaded. Check your connection.'; });
}
function open(id) {
  const a = byId[id];
  if (!a) return;
  current = id;
  if (scene && scene.stopHop) scene.stopHop();
  fill(a);
  if (!sheet.open) { cameFrom = document.activeElement; sheet.showModal(); }
  sheet.scrollTop = 0;
  history.replaceState(null, '', `#${id}`);
}
function shut() {
  current = null; halt();
  history.replaceState(null, '', location.pathname + location.search);
  sheet.close();
  if (cameFrom && cameFrom.isConnected) cameFrom.focus({ preventScroll: true });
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
main.addEventListener('click', e => {
  const link = e.target.closest('.group a');
  if (!link) return;
  e.preventDefault();
  open(link.hash.slice(1));
});

// Surprise me: with the wall showing, the pick skips around it a few times before it lands.
$('#lucky').onclick = () => {
  const on = showing();
  if (!on.length) return;
  const land = on[Math.random() * on.length | 0];
  if (calm || !scene) return open(land);
  const hops = Array.from({ length: 8 }, () => on[Math.random() * on.length | 0]).concat(land);
  scene.hop(hops, () => open(land));
};

// A link from the home page names its app after the #.
const fromAddress = () => {
  let id = '';
  try { id = decodeURIComponent(location.hash.slice(1)); } catch { return; }   // an address that isn't written properly
  if (byId[id] && id !== current) open(id);
};
addEventListener('hashchange', fromAddress);
fromAddress();
// A browser can bring back what was typed in the search box.
if ($('#q').value) { query = $('#q').value.trim().toLowerCase(); filter(); }

// The 3D scene. The page is laid out for it first, and put back if it can't start.
const can3d = () => { try { const c = document.createElement('canvas'); return !!(c.getContext('webgl2') || c.getContext('webgl')); } catch { return false; } };
if (can3d()) {
  main.classList.add('three'); main.classList.toggle('calm', calm);
  const head = () => main.style.setProperty('--head', `${$('header.bar').offsetHeight}px`);
  head(); addEventListener('resize', head);
  import('./library3d.js')
    .then(m => { scene = m.default({ apps, calm, fits, open, isOpen: () => sheet.open }); })
    .catch(() => main.classList.remove('three', 'calm'));
}

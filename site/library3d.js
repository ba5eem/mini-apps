// The library's 3D scene. One set of small cubes, four for each nano app, is moved by scrolling through
// four shapes: a cube with QR corners, a loose cloud, tiles, and a wall of apps that can be picked.
// Three.js is copied into three/ (see three/LICENSE). Nothing is fetched from another site.
import * as THREE from './three/three.module.min.js';
import { EffectComposer } from './three/EffectComposer.js';
import { RenderPass } from './three/RenderPass.js';
import { UnrealBloomPass } from './three/UnrealBloomPass.js';
import { OutputPass } from './three/OutputPass.js';

export default function start({ apps, calm, fits, open, isOpen }) {
  const $ = s => document.querySelector(s);
  const show = $('#show'), view = $('#view'), canvas = $('#gl'), pick = $('#pick'), tip = $('#tip'), said = $('#said'), rail = $('#rail');
  const touch = matchMedia('(hover: none) and (pointer: coarse)').matches;
  const NA = apps.length, N = NA * 4, STORY = calm ? 0 : 6;   // screens of scrolling the story takes

  const cl = x => x < 0 ? 0 : x > 1 ? 1 : x;
  const ss = (a, b, x) => { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); };
  const io = x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
  const back = x => { const c = 1.25; x -= 1; return 1 + (c + 1) * x * x * x + c * x * x; };
  const mix = (a, b, t) => a + (b - a) * t;
  let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

  // Each app's own color, lifted so that dark ones still glow. Greys stay grey.
  const cols3 = apps.map(a => {
    const o = {}; new THREE.Color(a.c).getHSL(o, THREE.SRGBColorSpace);
    return new THREE.Color().setHSL(o.h, o.s < .12 ? o.s : Math.max(o.s, .7), Math.min(Math.max(o.l, .47), .6), THREE.SRGBColorSpace);
  });

  /* ---------- the cube: a shell, so every piece is on show ---------- */
  let S = 4; while (S * S * S - (S - 2) ** 3 < N) S++;
  const PITCH = 2 / S, CUBIE = PITCH * .9, half = (S - 1) / 2, E = S - 1;
  let shell = [];
  for (let x = 0; x < S; x++) for (let y = 0; y < S; y++) for (let z = 0; z < S; z++) {
    if (x && y && z && x < E && y < E && z < E) continue;
    shell.push({ x, y, z });
  }
  // Spare places are left empty in the middle of the underside, where nobody looks.
  const under0 = p => p.y === 0 ? Math.hypot(p.x - half, p.z - half) : 99;
  shell.sort((a, b) => under0(a) - under0(b));
  shell = shell.slice(shell.length - N);
  // Color runs round the cube, so the four pieces of one app start as neighbours.
  const sect = p => Math.floor((Math.atan2(p.z - half, p.x - half) + Math.PI) / (2 * Math.PI) * 48);
  shell.sort((a, b) => sect(a) - sect(b) || a.y - b.y || a.x - b.x || a.z - b.z);
  // What a QR code would show at this place: a corner mark, or a square that is on or off.
  function moduleAt(p) {
    let u, v;
    if (p.z === E || p.z === 0) { u = p.x; v = p.y; }
    else if (p.x === E || p.x === 0) { u = p.z; v = p.y; }
    else { u = p.x; v = p.z; }
    const eye = (a, b) => {
      if (a < 0 || b < 0 || a > 7 || b > 7) return null;
      if (a === 7 || b === 7) return 'off';
      if (a >= 2 && a <= 4 && b >= 2 && b <= 4) return 'hot';
      return (a === 0 || a === 6 || b === 0 || b === 6) ? 'white' : 'off';
    };
    const r = S >= 16 ? eye(u, E - v) || eye(E - u, E - v) || eye(u, v) : null;
    if (r) return r;
    return ((u * 73856093 ^ v * 19349663 ^ (p.x + p.y * 3 + p.z * 7) * 83492791) >>> 0) % 100 < 56 ? 'on' : 'off';
  }
  const A = new Float32Array(N * 3), B = new Float32Array(N * 3), colA = new Float32Array(N * 3), colZ = new Float32Array(N * 3);
  const order1 = new Float32Array(N), axis = new Float32Array(N * 3), spin = new Float32Array(N), phase = new Float32Array(N);
  const WHITE = new THREE.Color('#b9b7b2'), HOT = new THREE.Color('#ff4d1a'), v3 = new THREE.Vector3();
  for (let i = 0; i < N; i++) {
    const p = shell[i], c0 = cols3[i >> 2];
    const x = (p.x - half) * PITCH, y = (p.y - half) * PITCH, z = (p.z - half) * PITCH;
    A.set([x, y, z], i * 3);
    v3.set(x + (rnd() - .5) * .9, y + (rnd() - .5) * .9, z + (rnd() - .5) * .9).normalize().multiplyScalar(1.5 + Math.pow(rnd(), .7) * 3.4);
    B.set([v3.x * 1.25, v3.y * .72 + .5, v3.z], i * 3);
    const m = moduleAt(p), c = m === 'white' ? WHITE : m === 'hot' ? HOT : c0, k = m === 'off' ? .05 : 1;
    colA.set([c.r * k, c.g * k, c.b * k], i * 3);
    colZ.set([c0.r, c0.g, c0.b], i * 3);
    order1[i] = cl((Math.hypot(x - 1, y - 1, z - 1) / 3.47) * .85 + rnd() * .15);
    v3.set(rnd() - .5, rnd() - .5, rnd() - .5).normalize(); axis.set([v3.x, v3.y, v3.z], i * 3);
    spin[i] = (rnd() - .5) * 2.4; phase[i] = rnd() * 6.283;
  }

  /* ---------- tiles and the wall ---------- */
  const TP = .27, TH = .055, FLOOR = -1.5, WALL_FOOT = FLOOR + .45;   // tile pitch, half a tile piece
  const C = new Float32Array(NA * 3), D = new Float32Array(NA * 3), qC = [], order2 = new Float32Array(NA), order3 = new Float32Array(NA);
  for (let j = 0; j < NA; j++) { qC.push(new THREE.Quaternion().setFromEuler(new THREE.Euler((rnd() - .5) * 1.5, (rnd() - .5) * 1.5, (rnd() - .5) * 1.2))); order2[j] = rnd(); }

  /* ---------- scene ---------- */
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  const BG = new THREE.Color('#0b0c0e');
  const scene = new THREE.Scene(); scene.background = BG; scene.fog = new THREE.Fog(BG, 9, 30);
  const camera = new THREE.PerspectiveCamera(38, 1, .1, 80);
  scene.add(new THREE.HemisphereLight(0xffffff, 0x20222a, .9));
  const key = new THREE.DirectionalLight(0xffffff, 2.2); key.position.set(3, 5, 6); scene.add(key);
  const rim = new THREE.DirectionalLight(0x88aaff, .8); rim.position.set(-5, 2, -4); scene.add(rim);
  const heart = new THREE.PointLight(0xff4d1a, 0, 9, 1.6); scene.add(heart);

  // Each piece also glows in its own color.
  const glow = { value: .5 };
  const mat = new THREE.MeshStandardMaterial({ roughness: .32, metalness: .05 });
  mat.onBeforeCompile = sh => {
    sh.uniforms.uGlow = glow;
    sh.fragmentShader = 'uniform float uGlow;\n' + sh.fragmentShader.replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += vColor * uGlow;');
  };
  const mesh = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), mat, N);
  mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  mesh.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(N * 3), 3);
  mesh.instanceColor.setUsage(THREE.DynamicDrawUsage);
  mesh.frustumCulled = false; scene.add(mesh);
  mesh.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6);   // the pieces move, so never rule a pointer out early
  // The floor is dark glass: the same pieces are drawn again upside down beneath it.
  const under = new THREE.Group(); under.scale.y = -1; under.position.y = FLOOR * 2; scene.add(under);
  const twin = new THREE.InstancedMesh(mesh.geometry, mat, N);
  twin.instanceMatrix = mesh.instanceMatrix; twin.instanceColor = mesh.instanceColor; twin.frustumCulled = false; under.add(twin);
  const floor = new THREE.Mesh(new THREE.PlaneGeometry(120, 120), new THREE.MeshBasicMaterial({ color: BG, transparent: true, opacity: .8 }));
  floor.rotation.x = -Math.PI / 2; floor.position.y = FLOOR; scene.add(floor);
  const core = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({ color: 0x050506, roughness: .6 }));
  const coreSize = 2 - PITCH * 1.6; scene.add(core);
  const coreTwin = core.clone(); under.add(coreTwin);

  // The apps' pictures, laid over the wall once it has settled.
  const art = document.createElement('canvas'), actx = art.getContext('2d');
  const artTex = new THREE.CanvasTexture(art); artTex.colorSpace = THREE.SRGBColorSpace; artTex.anisotropy = 4;
  const artMat = new THREE.MeshBasicMaterial({ map: artTex, transparent: true, opacity: 0, depthWrite: false, toneMapped: false });
  const artMesh = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), artMat); scene.add(artMesh);

  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), .55, .7, .72); composer.addPass(bloom);
  composer.addPass(new OutputPass());

  /* ---------- sizes: how many tiles across, how far back the camera stands, how long the page is ---------- */
  let cols, rows, fitD, visH, topM, overW = 0, overPx = 0, wallTop, yc0, sideways, vw = 1, vh = 1, dirty = true, started = false;
  // The frames stop while the wall is at rest. Anything that changes the picture calls this to start them again.
  function poke() { if (started && !running) { clock.getDelta(); frame(); } }
  // The place each app has in the wall, counted from the top left, and the app in each place. Where the wall
  // runs on down the page, the apps that match a search come first, or they would be out of sight.
  let runsOn = false; const place = new Int32Array(NA), inPlace = new Int32Array(NA);
  function arrange() {
    const all = apps.map((_, j) => j), first = runsOn ? all.filter(j => fits(apps[j])) : all, rest = runsOn ? all.filter(j => !fits(apps[j])) : [];
    first.concat(rest).forEach((j, k) => { place[j] = k; inPlace[k] = j; });
  }
  function drawArt() {
    const cell = Math.min(64, Math.floor(4096 / Math.max(cols, rows)));
    // The graphics card keeps a texture at the size it was first given, so a wall of another shape needs a new one.
    if (art.width !== cols * cell || art.height !== rows * cell) artTex.dispose();
    art.width = cols * cell; art.height = rows * cell;
    actx.clearRect(0, 0, art.width, art.height);
    actx.textAlign = 'center'; actx.textBaseline = 'middle';
    actx.font = `${Math.round(cell * .47)}px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif`;
    apps.forEach((a, j) => {
      actx.globalAlpha = fits(a) ? 1 : .1;
      actx.fillText(a.i, (place[j] % cols + .5) * cell, (((place[j] / cols) | 0) + .54) * cell);
      if (a.plus) {   // a white frame and a plus sign in the corner
        const X = place[j] % cols * cell, Y = (place[j] / cols | 0) * cell, w = cell * .07, s = cell * .26, m = cell * .14;
        actx.strokeStyle = actx.fillStyle = '#fff'; actx.lineWidth = w; actx.strokeRect(X + m, Y + m, cell - m * 2, cell - m * 2);
        actx.fillRect(X + cell - m - s, Y + m, s, s);
        actx.fillStyle = '#0b0c0e'; actx.fillRect(X + cell - m - s * .8, Y + m + s * .4, s * .6, s * .2); actx.fillRect(X + cell - m - s * .6, Y + m + s * .2, s * .2, s * .6);
      }
    });
    artTex.needsUpdate = true; dirty = true; poke();
  }
  function layout() {
    vw = view.clientWidth; vh = view.clientHeight;
    if (!vw || !vh) return;
    renderer.setPixelRatio(Math.min(devicePixelRatio || 1, vw < 700 ? 1.5 : 2));
    renderer.setSize(vw, vh, false); composer.setSize(vw, vh);
    camera.aspect = vw / vh; camera.updateProjectionMatrix();
    sideways = camera.aspect > 1;
    const t = Math.tan(camera.fov * Math.PI / 360), top = Math.min(.45, (pick.offsetHeight + 16) / vh), foot = 36 / vh;
    runsOn = vw < 700 || touch; arrange();
    if (runsOn) {                               // for a finger: big tiles, and the wall runs on down the page
      cols = Math.max(8, Math.floor(vw / 40)); rows = Math.ceil(NA / cols);
      fitD = (cols * TP / 2 + .12) / (t * camera.aspect);
    } else {                                               // the whole wall fits the screen
      cols = Math.max(4, Math.ceil(Math.sqrt(NA * (vw * .92) / (vh * (1 - top - foot)))));
      rows = Math.ceil(NA / cols);
      fitD = Math.max((cols * TP / 2 + .3) / (t * camera.aspect), rows * TP / (2 * t * (1 - top - foot)));
    }
    visH = 2 * fitD * t; topM = top * visH;
    overW = Math.max(0, rows * TP + topM + foot * visH - visH); overPx = Math.round(overW / visH * vh);
    wallTop = WALL_FOOT + rows * TP; yc0 = wallTop + topM - visH / 2;
    show.style.height = `${(STORY + 1) * vh + overPx}px`;
    seed = 99;
    for (let j = 0; j < NA; j++) {
      const c = place[j] % cols, r = (place[j] / cols) | 0;
      const x = (c - (cols - 1) / 2) * TP, y = wallTop - (r + .5) * TP;
      D.set([x, y, 0], j * 3);
      const dy = Math.max(-visH * .7, Math.min(visH * .7, (y - yc0) * 1.25));
      C.set([x * 1.3 + (rnd() - .5) * .8, yc0 * .75 + dy + (rnd() - .5) * .8, (rnd() - .5) * 4.5], j * 3);
      order3[j] = c / cols * .8 + rnd() * .2;
    }
    artMesh.scale.set(cols * TP, rows * TP, 1); artMesh.position.set(0, wallTop - rows * TP / 2, .04);
    drawArt(); readScroll();
  }

  /* ---------- scrolling ---------- */
  let target = calm ? 1 : 0, p = target, qT = 0, q = 0;
  function readScroll() {
    const s = -show.getBoundingClientRect().top;
    if (!calm) target = cl(s / (STORY * vh));
    qT = overPx ? cl((s - STORY * vh) / overPx) : 0;
    poke();
  }
  addEventListener('scroll', readScroll, { passive: true });
  const STOPS = [0, .27, .52, .76, 1];
  const names = ['Tiny', 'Nothing to install', 'Offline', 'The library', 'Pick one'];
  if (!calm) STOPS.forEach((s, i) => {
    const b = document.createElement('button'); b.ariaLabel = names[i];
    b.onclick = () => scrollTo({ top: show.getBoundingClientRect().top + scrollY + s * STORY * vh, behavior: 'smooth' });
    rail.append(b);
  });
  // The quick way: straight to the wall, by the button or with #wall on the address.
  const toWall = smooth => scrollTo({ top: show.getBoundingClientRect().top + scrollY + STORY * vh, behavior: smooth ? 'smooth' : 'instant' });
  const skip = $('#skip'); skip.onclick = () => { toWall(false); canvas.focus({ preventScroll: true }); };
  const caps = [...view.querySelectorAll('.cap')], hint = $('#hint');
  let wasLive = null;
  const live = () => p > .92;
  function chrome() {
    caps.forEach(c => c.classList.toggle('on', p >= +c.dataset.from && p <= +c.dataset.to));
    const on = p > .9;
    if (on !== wasLive) { wasLive = on; pick.classList.toggle('on', on); pick.inert = !on; }
    hint.style.opacity = p < .04 ? 1 : 0;
    skip.hidden = on;
    let near = 0; STOPS.forEach((s, i) => { if (Math.abs(s - p) < Math.abs(STOPS[near] - p)) near = i; });
    [...rail.children].forEach((b, i) => b.classList.toggle('on', i === near));
  }

  /* ---------- picking a tile ---------- */
  const ray = new THREE.Raycaster(), ptr = new THREE.Vector2(), look = { x: 0, y: 0 };
  let hover = -1, hopping = 0; const lift = new Float32Array(NA), shade = new Float32Array(NA).fill(1);
  const label = j => `${apps[j].t}, ${apps[j].kb} KB, ${apps[j].g}`;
  function at(e) {
    if (!live()) return -1;
    const r = canvas.getBoundingClientRect();
    ptr.set((e.clientX - r.left) / r.width * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    ray.setFromCamera(ptr, camera);
    const hit = ray.intersectObject(mesh, false)[0], j = hit ? hit.instanceId >> 2 : -1;
    return j >= 0 && fits(apps[j]) ? j : -1;
  }
  const setHover = j => { if (j !== hover) { hover = j; dirty = true; poke(); } };
  canvas.addEventListener('pointermove', e => {
    const r = canvas.getBoundingClientRect();
    look.x = (e.clientX - r.left) / r.width - .5; look.y = (e.clientY - r.top) / r.height - .5; dirty = true; poke();
    if (e.pointerType === 'touch') return;
    setHover(at(e));
    canvas.style.cursor = hover >= 0 ? 'pointer' : '';
    if (hover >= 0) {
      tip.innerHTML = `${apps[hover].i} ${apps[hover].t}<span>${apps[hover].kb} KB</span>`;
      tip.style.left = `${e.clientX - r.left}px`; tip.style.top = `${e.clientY - r.top}px`;
    }
    tip.style.opacity = hover >= 0 ? 1 : 0;
  });
  canvas.addEventListener('pointerleave', () => { setHover(-1); tip.style.opacity = 0; });
  canvas.addEventListener('click', e => { const j = at(e); if (j >= 0) open(apps[j].id); });
  // Arrow keys walk the wall, Enter opens.
  canvas.addEventListener('keydown', e => {
    if (!live()) return;
    const step = { ArrowRight: 1, ArrowLeft: -1, ArrowDown: cols, ArrowUp: -cols }[e.key];
    if (step) {
      e.preventDefault(); tip.style.opacity = 0;
      let k = hover < 0 ? (step > 0 ? -1 : NA) : place[hover];
      if (hover < 0 && Math.abs(step) > 1) k = step > 0 ? -step : NA - 1 - step;
      do k += step; while (k >= 0 && k < NA && !fits(apps[inPlace[k]]));
      if (k >= 0 && k < NA) { setHover(inPlace[k]); said.textContent = label(inPlace[k]); }
    } else if ((e.key === 'Enter' || e.key === ' ') && hover >= 0) { e.preventDefault(); open(apps[hover].id); }
  });
  canvas.addEventListener('blur', () => setHover(-1));

  /* ---------- every frame ---------- */
  const qA = new THREE.Quaternion(), qB = new THREE.Quaternion(), qT3 = new THREE.Quaternion(), qq = new THREE.Quaternion(), ID = new THREE.Quaternion();
  const yaw = new THREE.Quaternion(), tilt = new THREE.Quaternion().setFromEuler(new THREE.Euler(.38, 0, 0));
  const pos = new THREE.Vector3(), tp = new THREE.Vector3(), off = new THREE.Vector3(), scl = new THREE.Vector3(), ax = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  const m4 = new THREE.Matrix4(), M = mesh.instanceMatrix.array, K = mesh.instanceColor.array;
  const e2 = new Float32Array(NA), e3 = new Float32Array(NA);
  const clock = new THREE.Clock(); let time = 0, seen = true, running = false;

  function frame() {
    running = false;
    if (!seen || document.hidden || isOpen()) return;       // started again when the view is back
    const dt = Math.min(clock.getDelta(), .05);
    const ease = r => 1 - Math.exp(-dt * r);
    let moving = dirty || p !== target || q !== qT || p < 1;
    p += (target - p) * ease(5.5); if (Math.abs(target - p) < .0002) p = target;
    q += (qT - q) * ease(9); if (Math.abs(qT - q) < .0002) q = qT;
    for (let j = 0; j < NA; j++) {
      const l = j === hover ? 1 : 0, s = fits(apps[j]) ? 1 : .06;
      if (lift[j] !== l) { lift[j] += (l - lift[j]) * ease(14); if (Math.abs(l - lift[j]) < .003) lift[j] = l; moving = true; }
      if (shade[j] !== s) { shade[j] += (s - shade[j]) * ease(8); if (Math.abs(s - shade[j]) < .003) shade[j] = s; moving = true; }
    }
    if (!moving) return;                                    // the wall is at rest: no more frames until something changes
    running = true; requestAnimationFrame(frame);
    dirty = false;
    if (!calm) time += dt;
    chrome();

    const cx = sideways ? 1.25 * (1 - ss(.08, .3, p)) : 0, cy = sideways ? .1 : 1.0 * (1 - ss(.08, .3, p));
    yaw.setFromAxisAngle(UP, time * .22 + p * 5 + .7); qA.copy(tilt).multiply(yaw);
    for (let j = 0; j < NA; j++) {
      e2[j] = io(cl((p - .38 - .12 * order2[j]) / .14));
      e3[j] = back(cl((p - .62 - .10 * order3[j]) / .14));
    }
    for (let i = 0; i < N; i++) {
      const j = i >> 2, i3 = i * 3, j3 = j * 3;
      const e1 = io(cl((p - .10 - .14 * order1[i]) / .14)), t2 = e2[j], t3 = e3[j];
      pos.set(A[i3], A[i3 + 1], A[i3 + 2]).applyQuaternion(qA); pos.x += cx; pos.y += cy;   // in the cube
      qq.copy(qA);
      if (e1 > 0) {                                        // in the cloud
        const w = time * .35 + phase[i];
        tp.set(B[i3] + Math.sin(w) * .09, B[i3 + 1] + Math.cos(w * .8) * .09, B[i3 + 2] + Math.sin(w * 1.3) * .09);
        pos.lerp(tp, e1);
        ax.set(axis[i3], axis[i3 + 1], axis[i3 + 2]); qB.setFromAxisAngle(ax, phase[i] + time * spin[i] + p * 9 * spin[i]);
        qq.slerp(qB, e1);
      }
      let sx = CUBIE, sz = CUBIE;
      if (t2 > 0) {                                        // in a tile, then in the wall
        const k = 1 + lift[j] * .32, w = time * .5 + order2[j] * 6.283, f = 1 - cl(t3);
        qT3.copy(qC[j]).slerp(ID, cl(t3));
        tp.set(mix(C[j3] + Math.sin(w) * .06 * f, D[j3], t3), mix(C[j3 + 1] + Math.cos(w) * .06 * f, D[j3 + 1], t3), mix(C[j3 + 2], D[j3 + 2], t3) + lift[j] * .02);
        off.set((i & 1 ? TH : -TH) * k, (i & 2 ? TH : -TH) * k, 0).applyQuaternion(qT3);
        tp.add(off); pos.lerp(tp, t2); qq.slerp(qT3, t2);
        sx = mix(CUBIE, TH * 2 * k, t2); sz = mix(CUBIE, .036, t2);
      }
      scl.set(sx, sx, sz); m4.compose(pos, qq, scl); m4.toArray(M, i * 16);
      const s = mix(1, shade[j], t2) * (1 + lift[j] * .5);
      K[i3] = mix(colA[i3], colZ[i3], e1) * s; K[i3 + 1] = mix(colA[i3 + 1], colZ[i3 + 1], e1) * s; K[i3 + 2] = mix(colA[i3 + 2], colZ[i3 + 2], e1) * s;
    }
    mesh.instanceMatrix.needsUpdate = true; mesh.instanceColor.needsUpdate = true;

    const cs = coreSize * (1 - ss(.1, .2, p));
    core.visible = coreTwin.visible = cs > .01;
    core.position.set(cx, cy, 0); core.quaternion.copy(qA); core.scale.setScalar(cs || .001);
    coreTwin.position.copy(core.position); coreTwin.quaternion.copy(qA); coreTwin.scale.copy(core.scale);
    heart.position.set(cx * .5, cy, 0); heart.intensity = 60 * ss(.1, .22, p) * (1 - ss(.3, .5, p));
    glow.value = mix(mix(.3, .55, ss(.1, .3, p)), .38, ss(.6, .9, p));
    bloom.strength = mix(mix(.42, .6, ss(.1, .3, p)), .32, ss(.7, .92, p));
    artMat.opacity = ss(.84, .93, p);

    const near = sideways ? 6.6 : 9.2, far = sideways ? 9.5 : 12.5;
    const z = mix(mix(near, far, ss(.08, .38, p)), fitD, ss(.5, .88, p));
    const yc = yc0 - q * overW;
    const ty = mix(mix(sideways ? 0 : .5, yc0 * .75, ss(.3, .6, p)), yc, ss(.6, .88, p));
    const sway = calm ? 0 : 1 - ss(.8, .95, p) * .8;
    camera.position.set(look.x * .7 * sway, mix(.9, ty, ss(.45, .88, p)) - look.y * .4 * sway, z);
    camera.lookAt(0, ty, 0);
    composer.render();
  }
  const wake = () => { dirty = true; clock.getDelta(); if (!running) frame(); };
  new IntersectionObserver(es => { seen = es[0].isIntersecting; if (seen) wake(); }).observe(view);
  document.addEventListener('visibilitychange', wake);
  $('#sheet').addEventListener('close', wake);
  new ResizeObserver(() => { layout(); wake(); }).observe(view);
  canvas.addEventListener('webglcontextlost', e => e.preventDefault());
  canvas.addEventListener('webglcontextrestored', wake);
  layout();
  if (location.hash === '#wall') { toWall(false); readScroll(); }
  p = target; q = qT; chrome(); started = true; frame();

  return {
    // The search or a category button changed what is showing.
    refresh() { if (hover >= 0 && !fits(apps[hover])) hover = -1; if (!runsOn) return drawArt(); layout(); if (live()) toWall(false); },
    // Light up a few tiles in turn, then call back.
    hop(ids, done) {
      let i = 0;
      const next = () => {
        if (i === ids.length) { hopping = 0; setHover(-1); return done(); }
        setHover(apps.findIndex(a => a.id === ids[i]));
        hopping = setTimeout(next, 70 + i++ * 16);
      };
      clearTimeout(hopping);   // a second press starts again instead of running beside the first
      next();
    },
    // Stops a hop that is under way, when something else opens an app first.
    stopHop() { clearTimeout(hopping); hopping = 0; },
  };
}

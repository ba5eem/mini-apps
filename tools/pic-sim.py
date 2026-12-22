"""Tests "the picture is the code" (tools/pic.js) against pretend phone photos of a screen, and writes what it
finds to tools/pic-tests.json. It is research, not part of `npm test`. Nothing here has seen a real camera.

    pip install pillow numpy
    python3 tools/pic-sim.py try cover=shots cell=8 channels=b strength=4 rate=1 level=medium scale=2 trials=10
    python3 tools/pic-sim.py full [quick=1]     the whole table, about half an hour on four processors
    python3 tools/pic-sim.py real [out=folder]  one real app in its own screenshot, saved to look at
    python3 tools/pic-sim.py look art 6:br:6-6:2 folder     save one picture and a close-up, to judge by eye

A pretend photo is made the way tools/color-sim.py makes one (a screen whose colours bleed into each other,
tilted, turned, blurred, dimmed on one side, grainy, saved as a JPEG), with three things added because a
picture's colours matter here more than a code's: a colour cast, a brightness curve, and a size that is not a
whole number of camera pixels per screen pixel. 'medium' is color-sim's photo. 'video' is medium saved the way
phone video is, with colour at half sharpness (4:2:0), which is what the iPhone reader would really be given.
"""
import io, json, os, random, subprocess, sys, tempfile, time
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SCRATCH = os.environ.get('PIC_SCRATCH') or os.path.join(tempfile.gettempdir(), 'pic-sim')
os.makedirs(SCRATCH, exist_ok=True)
W, H = 720, 528   # the picture: about what a laptop shows at a comfortable size. 90 x 66 cells of 8, 120 x 88 of 6, 180 x 132 of 4.
FRAME, MARGIN = 6, 10
DEBUG = bool(os.environ.get('PIC_DEBUG'))   # also say why each failure failed

LEVELS = {  # the first six are tools/nest-sim.py's; cast, curve and half are added here
    'mild':   dict(nudge=.02, turn=4,  blur=.6,  dim=(.85, .95), grain=.015, jpeg=95, half=False, cast=.03, curve=.05),
    'medium': dict(nudge=.04, turn=8,  blur=1.0, dim=(.70, .90), grain=.025, jpeg=95, half=False, cast=.06, curve=.10),
    'video':  dict(nudge=.04, turn=8,  blur=1.0, dim=(.70, .90), grain=.025, jpeg=85, half=True,  cast=.06, curve=.10),
    'harsh':  dict(nudge=.06, turn=12, blur=1.5, dim=(.55, .80), grain=.040, jpeg=80, half=True,  cast=.12, curve=.20),
}
SCREEN = np.array([[.80, .14, .03], [.12, .78, .12], [.03, .14, .80]])   # color-sim's: each colour picks up a little of its neighbours

# ---------- cover pictures ----------
def shots():
    a = Image.open(os.path.join(HERE, '..', 'apps', 'previews', 'orbit.jpg')).convert('RGB').crop((0, 125, 360, 125 + H))
    b = Image.open(os.path.join(HERE, '..', 'apps', 'previews', 'airhockey.jpg')).convert('RGB').crop((0, 125, 360, 125 + H))
    out = Image.new('RGB', (W, H)); out.paste(a, (0, 0)); out.paste(b, (360, 0)); return np.asarray(out)

def art():
    """A drawn evening scene: smooth sky, a sun, hills, stars and a little water. Simple game-style artwork."""
    rng = random.Random(3); big = 2
    y = np.linspace(0, 1, H * big)[:, None, None]
    top, low = np.array([38, 30, 92.]), np.array([252, 150, 96.])
    sky = top + (low - top) * np.clip(y * 1.5, 0, 1) ** 1.3 + np.zeros((1, W * big, 1))
    im = Image.fromarray(sky.astype(np.uint8)); d = ImageDraw.Draw(im)
    for _ in range(90):
        x, yy, r = rng.uniform(0, W * big), rng.uniform(0, H * big * .45), rng.uniform(1, 3.2)
        d.ellipse((x - r, yy - r, x + r, yy + r), fill=(255, 244, 214))
    d.ellipse((430 * big, 190 * big, 590 * big, 350 * big), fill=(255, 226, 130))
    for base, amp, col, ph in ((330, 46, (120, 70, 120), 0), (380, 36, (78, 52, 104), 2), (430, 28, (44, 36, 78), 4)):
        pts = [(x, (base + amp * np.sin(x / (95. * big) + ph) + amp * .4 * np.sin(x / (37. * big) + ph * 2)) * big) for x in range(0, W * big + 8, 8)]
        d.polygon(pts + [(W * big, H * big), (0, H * big)], fill=col)
    d.rectangle((0, 478 * big, W * big, H * big), fill=(30, 40, 86))
    for i in range(26):
        x, yy, l = rng.uniform(0, W * big), rng.uniform(484, 524) * big, rng.uniform(20, 70) * big
        d.line((x, yy, x + l, yy), fill=(86, 96, 150), width=big * 2)
    for i in range(7):
        x = (60 + i * 100 + rng.uniform(-20, 20)) * big; hh = rng.uniform(50, 100) * big; b = 478 * big
        d.polygon([(x, b - hh), (x - hh * .3, b), (x + hh * .3, b)], fill=(22, 26, 56))
    return np.asarray(im.resize((W, H), Image.LANCZOS))

def flat():
    return np.zeros((H, W, 3), np.uint8) + np.array([46, 124, 140], np.uint8)

def busy():
    """Confetti over rough coloured cloud: detail everywhere, at every size."""
    r = np.random.default_rng(5); cloud = np.zeros((H, W, 3))
    for size, amount in ((4, 60), (12, 50), (40, 40), (160, 30)):
        small = r.uniform(-1, 1, (H // size + 2, W // size + 2, 3))
        cloud += amount * np.asarray([np.asarray(Image.fromarray(small[:, :, c].astype(np.float32)).resize((W, H), Image.BICUBIC)) for c in range(3)]).transpose(1, 2, 0)
    im = Image.fromarray(np.clip(128 + cloud, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); rng = random.Random(5)
    for _ in range(1500):
        x, y, s = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(3, 11); col = tuple(rng.randrange(256) for _ in range(3))
        (d.ellipse if rng.random() < .5 else d.rectangle)((x - s, y - s, x + s, y + s), fill=col)
    return np.asarray(im)

COVERS = {'shots': shots, 'art': art, 'flat': flat, 'busy': busy}

# ---------- talking to tools/pic.js ----------
def write_rgb(path, a):
    a = np.ascontiguousarray(a, np.uint8)
    with open(path, 'wb') as f: f.write(np.array([a.shape[1], a.shape[0]], '<u4').tobytes()); f.write(a.tobytes())

def read_rgb(path):
    raw = open(path, 'rb').read(); w, h = np.frombuffer(raw[:8], '<u4')
    return np.frombuffer(raw, np.uint8, offset=8).reshape(int(h), int(w), 3)

def node(*args):
    done = subprocess.run(['node', os.path.join(HERE, 'pic.js'), *args], capture_output=True, text=True)
    if done.returncode: raise RuntimeError(done.stderr.strip().split('\n')[-1])
    return json.loads(done.stdout)

def preset_of(cfg):
    return dict(cols=W // cfg['cell'], rows=H // cfg['cell'], cell=cfg['cell'], frame=FRAME, channels=cfg['channels'])

def capacity(cfg):
    p = preset_of(cfg); return int(subprocess.run(['node', os.path.join(HERE, 'pic.js'), 'capacity', str(p['cols']), str(p['rows']), p['channels'], str(cfg['rate'])], capture_output=True, text=True).stdout)

def embed(cover, payload, cfg, tag):
    """The picture with its frame, and the cover it should be compared with."""
    c, b, o = (os.path.join(SCRATCH, f'{tag}.{x}') for x in ('cover.rgb', 'bytes.bin', 'out.rgb'))
    write_rgb(c, cover); open(b, 'wb').write(payload)
    opts = dict(cell=cfg['cell'], frame=FRAME, margin=MARGIN, channels=cfg['channels'], rate=cfg['rate'], strength=cfg['strength'], cap=cfg.get('cap', 3), **({'expect': cfg['expect']} if 'expect' in cfg else {}))
    info = node('embed', c, b, o, json.dumps(opts))
    out, plain = read_rgb(o), read_rgb(o + '.plain')
    for p in (c, b, o, o + '.plain'): os.remove(p)
    return out, plain, info

def decode(photo, cfg, tag, extra=None, truth=None):
    p = os.path.join(SCRATCH, f'{tag}.photo.rgb'); write_rgb(p, photo)
    more = dict(truth=truth.hex(), truthRate=cfg['rate']) if truth else {}
    try: return node('decode', p, json.dumps(dict(presets=extra or [preset_of(cfg)], **more)))
    finally: os.remove(p)

# ---------- how visible the change is ----------
def lab(rgb):
    v = rgb.astype(float) / 255; v = np.where(v > .04045, ((v + .055) / 1.055) ** 2.4, v / 12.92)
    xyz = v @ np.array([[.4124, .3576, .1805], [.2126, .7152, .0722], [.0193, .1192, .9505]]).T / np.array([.9505, 1, 1.089])
    f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def visibility(plain, out):
    inner = out[FRAME + MARGIN:-(FRAME + MARGIN), FRAME + MARGIN:-(FRAME + MARGIN)]
    mse = np.mean((inner.astype(float) - plain.astype(float)) ** 2)
    de = np.sqrt(((lab(inner) - lab(plain)) ** 2).sum(-1))
    return dict(psnr=round(float(10 * np.log10(255 ** 2 / mse)), 1) if mse else None, delta_e_mean=round(float(de.mean()), 2), delta_e_95=round(float(np.percentile(de, 95)), 2),
                biggest_step=int(np.abs(inner.astype(int) - plain.astype(int)).max()))

def save_look(plain, out, stem, at=None):
    """Saves the cover, the picture with its frame, and a four-times close-up of the same piece of each, side by side."""
    edge = FRAME + MARGIN; inner = out[edge:-edge, edge:-edge]; x, y = at or (250, 200); n = 150
    Image.fromarray(plain).save(stem + '-cover.png'); Image.fromarray(out).save(stem + '-picture.png')
    pair = np.full((n * 4, n * 8 + 16, 3), 255, np.uint8)
    pair[:, :n * 4] = np.kron(plain[y:y + n, x:x + n], np.ones((4, 4, 1), np.uint8)); pair[:, n * 4 + 16:] = np.kron(inner[y:y + n, x:x + n], np.ones((4, 4, 1), np.uint8))
    Image.fromarray(pair).save(stem + '-closeup.png')
    return [stem + e for e in ('-cover.png', '-picture.png', '-closeup.png')]

# ---------- the pretend photo ----------
def warp(to, w, h):
    rows = []
    for (x, y), (u, v) in zip(to, [(0, 0), (w, 0), (w, h), (0, h)]):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    return np.linalg.solve(np.array(rows, float), np.array([0, 0, w, 0, w, h, 0, h], float))

def smooth(a, sigma):
    """A Gaussian blur of a float picture, one direction then the other."""
    r = max(1, int(np.ceil(sigma * 3))); k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma * sigma)); k /= k.sum()
    for axis in (0, 1):
        pad = np.pad(a, [(r, r) if i == axis else (0, 0) for i in range(a.ndim)], mode='edge'); a = np.zeros_like(a)
        for i, w in enumerate(k): a += w * (pad[i:i + a.shape[0]] if axis == 0 else pad[:, i:i + a.shape[1]])
    return a

def photo(picture, scale, level, rng):
    """A pretend photo of the picture on a screen, with about `scale` camera pixels to each screen pixel.
    The light is kept as fractions all the way to the camera's own rounding at the end: a real lens does not
    round what a screen shows to whole steps, and rounding early would wipe out changes this small by accident."""
    L = LEVELS[level]; nr = np.random.default_rng(rng.randrange(1 << 30))
    lit = .04 + .90 * np.clip((picture / 255.) @ SCREEN.T, 0, 1)
    lit = lit ** (1 + rng.uniform(-L['curve'], L['curve'])) * np.array([1 + rng.uniform(-L['cast'], L['cast']) for _ in range(3)])
    s = scale * rng.uniform(.94, 1.06)
    w, h = round(picture.shape[1] * s), round(picture.shape[0] * s)
    rw, rh = int(w * 1.3), int(h * 1.3); ex, ey = (rw - w) / 2, (rh - h) / 2; nudge = lambda: rng.uniform(-L['nudge'], L['nudge']) * w
    corners = [(ex + nudge(), ey + nudge()), (ex + w + nudge(), ey + nudge()), (ex + w + nudge(), ey + h + nudge()), (ex + nudge(), ey + h + nudge())]
    how = warp(corners, w, h); desk = (200 / 255, 200 / 255, 196 / 255); turn = rng.uniform(-L['turn'], L['turn'])
    cover = np.asarray(Image.new('F', (w, h), 1.).transform((rw, rh), Image.PERSPECTIVE, how, Image.BICUBIC).rotate(turn, Image.BICUBIC))
    cover = np.clip(cover, 0, 1); planes = []
    for c in range(3):
        flat = Image.fromarray(lit[:, :, c].astype(np.float32), 'F').resize((w, h), Image.LANCZOS if s < 1.2 else Image.BICUBIC)
        moved = np.asarray(flat.transform((rw, rh), Image.PERSPECTIVE, how, Image.BICUBIC).rotate(turn, Image.BICUBIC))
        planes.append(moved * cover + desk[c] * (1 - cover))
    light = smooth(np.stack(planes, -1).astype(np.float32), L['blur']) * np.linspace(1, rng.uniform(*L['dim']), rw, dtype=np.float32)[None, :, None]
    light = np.clip(light + nr.normal(0, L['grain'], light.shape).astype(np.float32), 0, 1)
    file = io.BytesIO()
    Image.fromarray((light * 255 + .5).astype(np.uint8)).save(file, 'JPEG', quality=L['jpeg'], subsampling=2 if L['half'] else 0)
    return np.asarray(Image.open(file).convert('RGB'))

# ---------- one setting ----------
def run(job):
    """job: cover, cell, channels, strength, rate, bytes (or None for as many as fit), level, scale, trials, seed."""
    cfg = job; tag = f'{os.getpid()}-{time.time_ns()}'
    rng = random.Random(json.dumps(job, sort_keys=True))
    room = capacity(cfg); size = min(room, cfg.get('bytes') or room)
    out = dict(job, capacity=room, bytes=size, read=0, wrong=0, no_frame=0, cells_wrong=[], why=[])
    if size < 1: return dict(out, error='nothing fits')
    cover = COVERS[cfg['cover']]()
    for t in range(cfg['trials']):
        if t % 5 == 0:   # new bytes now and then, so one lucky message cannot flatter a setting
            payload = bytes(rng.randrange(256) for _ in range(size)); stego, plain, info = embed(cover, payload, cfg, tag)
            out.update(visibility(plain, stego), copies=round(info['copies'], 2), capped=round(info['capped'] / info['slots'], 3), untouched=round(1 - info['moved'] / info['slots'], 3))
        got = decode(photo(stego, cfg['scale'], cfg['level'], rng), cfg, tag, truth=payload if DEBUG else None)
        if got.get('ok'):
            if bytes.fromhex(got['bytes']) == payload: out['read'] += 1; out['cells_wrong'].append(got['wrongCells'])
            else: out['wrong'] += 1
        elif got.get('error') == 'No frame found.': out['no_frame'] += 1
        elif DEBUG: out['why'].append((got.get('error'), got.get('rawWrong'), got.get('snr')))
    out['cells_wrong'] = round(float(np.mean(out['cells_wrong'])), 3) if out['cells_wrong'] else None
    return out

def show(r):
    print(f"{r['cover']:5} cell {r['cell']:2} {r['channels']:3} strength {'-'.join(str(v) for v in r['strength'].values()) if isinstance(r['strength'], dict) else r['strength']:<7} rate {r['rate']} {r['bytes']:4} bytes x{r.get('copies', 0):<5} {r['level']:6} scale {r['scale']:<3} "
          f"read {r['read']:3}/{r['trials']:<3} wrong {r['wrong']} noframe {r['no_frame']}  cells wrong {r['cells_wrong']}  PSNR {r.get('psnr')} dE {r.get('delta_e_mean')} / {r.get('delta_e_95')} {r.get('why') or ''}", flush=True)
    return r

def strengths(channels, text):
    """'4' for every plane, or '6-4-2' for one each in the order of the planes."""
    parts = [float(x) for x in str(text).split('-')]; return {p: parts[i % len(parts)] for i, p in enumerate(channels)}

def many(jobs, procs=4):
    with Pool(procs) as pool: return [show(r) for r in pool.imap(run, jobs)]

def split(job, parts=4):
    """One setting as several jobs with different seeds, so the processors share it."""
    each = -(-job['trials'] // parts); return [dict(job, trials=each, seed=i) for i in range(parts)]

def merged(results):
    """Results of split jobs added back together, in the order first seen."""
    table = {}
    for r in results:
        key = json.dumps({k: r[k] for k in ('cover', 'cell', 'channels', 'strength', 'rate', 'bytes', 'level', 'scale')}, sort_keys=True)
        if key not in table: table[key] = dict(r, cells_wrong=[]); table[key].pop('seed', None); table[key]['cells_wrong'] = [r['cells_wrong']] if r['cells_wrong'] is not None else []
        else:
            t = table[key]
            for k in ('trials', 'read', 'wrong', 'no_frame'): t[k] += r[k]
            if r['cells_wrong'] is not None: t['cells_wrong'].append(r['cells_wrong'])
    for t in table.values(): t['cells_wrong'] = round(float(np.mean(t['cells_wrong'])), 3) if t['cells_wrong'] else None
    return list(table.values())

# ---------- the whole table ----------
# Each setting, with how it looks. The look is Claude's own judgement of the saved pictures at their real size and
# at four times, not a test on people: 'invisible' = could not find it even enlarged, 'faint' = cannot see it at
# real size, a fine grain shows when enlarged, 'visible' = a grain shows at real size on smooth areas.
SETTINGS = {
    'blue only, gentle':      dict(cell=8,  channels='b',   strength='4',     rate=2, look='invisible'),
    'two colours, cell 8':    dict(cell=8,  channels='br',  strength='6-4',   rate=3, look='faint'),
    'two colours, lighter':   dict(cell=6,  channels='br',  strength='4-4',   rate=1, look='faint'),
    'two colours':            dict(cell=6,  channels='br',  strength='6-6',   rate=2, look='faint'),
    'two colours, less spare': dict(cell=6, channels='br',  strength='6-6',   rate=3, look='faint'),
    'two colours, stronger':  dict(cell=6,  channels='br',  strength='8-8',   rate=3, look='visible'),
    'colours and brightness': dict(cell=8,  channels='bry', strength='6-4-2', rate=2, look='visible'),
    'brightness only':        dict(cell=8,  channels='y',   strength='2',     rate=1, look='visible'),
    'big cells, for video':   dict(cell=12, channels='br',  strength='4-4',   rate=1, look='faint'),
    'busy picture, fewer bytes': dict(cell=6, channels='br', strength='6-6',  rate=0, bytes=400, look='faint'),
}
HEADLINE = 'two colours'

def plan(quick):
    """(setting, cover, level, scale, photos) for everything in the table."""
    n = (lambda x: max(2, x // 8)) if quick else (lambda x: x); out = []
    for cover in ('shots', 'art', 'flat'):
        out.append((HEADLINE, cover, 'medium', 2, n(100)))
        out.append(('two colours, less spare', cover, 'medium', 2, n(40)))
        for level in ('mild', 'video', 'harsh'): out.append((HEADLINE, cover, level, 2, n(12)))
        for name in ('blue only, gentle', 'colours and brightness', 'big cells, for video'):
            for level in ('mild', 'medium', 'video', 'harsh'): out.append((name, cover, level, 2, n(12)))
        for name in ('two colours, cell 8', 'two colours, lighter', 'two colours, stronger'): out.append((name, cover, 'medium', 2, n(12)))
        for level in ('medium', 'video'): out.append(('brightness only', cover, level, 2, n(12)))
    for cover in ('shots', 'art'):
        for scale in (1, 1.5, 3): out.append((HEADLINE, cover, 'medium', scale, n(12)))
        out.append(('big cells, for video', cover, 'medium', 1, n(12)))
    for name in (HEADLINE, 'busy picture, fewer bytes', 'big cells, for video', 'blue only, gentle'):
        for level in ('medium', 'video'): out.append((name, 'busy', level, 2, n(12)))
    return out

def job_of(name, cover, level, scale, photos):
    s = SETTINGS[name]
    return dict(cover=cover, cell=s['cell'], channels=s['channels'], strength=strengths(s['channels'], s['strength']), rate=s['rate'], bytes=s.get('bytes'), level=level, scale=scale, trials=photos, name=name)

def full(args):
    quick = 'quick' in args; log = os.path.join(SCRATCH, 'full.jsonl'); jobs = [j for p in plan(quick) for j in split(job_of(*p))]
    results = []
    with Pool(4) as pool, open(log, 'w') as f:
        for r in pool.imap_unordered(run, jobs):
            show(r); results.append(r); f.write(json.dumps(r) + '\n'); f.flush()
    write_tests(results, quick)

def write_tests(results, quick=False):
    rows = {}
    for r in results:
        s = SETTINGS[r['name']]; key = (r['name'], r['cover'])
        row = rows.setdefault(key, dict(setting=r['name'], cover=r['cover'], cell=s['cell'], planes=s['channels'], strength=s['strength'], rate='/'.join(map(str, [[1, 3], [1, 2], [2, 3], [3, 4]][s['rate']])),
                                         bytes=r['bytes'], room=r['capacity'], copies=r.get('copies'), psnr=r.get('psnr'), delta_e_mean=r.get('delta_e_mean'), delta_e_95=r.get('delta_e_95'), look=s['look'], photos={}))
        cell = row['photos'].setdefault(f"{r['level']} x{r['scale']:g}", dict(photos=0, read=0, wrong=0, no_frame=0))
        for a, b in (('photos', 'trials'), ('read', 'read'), ('wrong', 'wrong'), ('no_frame', 'no_frame')): cell[a] += r[b]
    path = os.path.join(HERE, 'pic-tests.json'); old = json.load(open(path)) if os.path.exists(path) else {}
    head = [row for (name, cover), row in rows.items() if name == HEADLINE and cover in ('shots', 'art', 'flat')]
    got = [row['photos'].get('medium x2', dict(photos=0, read=0)) for row in head]
    report = dict(
        about='Bytes hidden in an ordinary picture as small colour changes (tools/pic.js), read back from pretend phone photos of a screen (tools/pic-sim.py). Simulated only: no real camera, no real screen, no printer.',
        quick_run=quick, picture=dict(width=W, height=H, frame=FRAME, margin=MARGIN), levels=LEVELS,
        look='Claude looking at the saved pictures at real size and enlarged four times, not a test on people.',
        headline=dict(setting=HEADLINE, bytes=head[0]['bytes'] if head else None, look=SETTINGS[HEADLINE]['look'], level='medium', camera_pixels_per_screen_pixel=2,
                      photos=sum(g['photos'] for g in got), read=sum(g['read'] for g in got), covers=[row['cover'] for row in head]),
        rows=list(rows.values()), real=old.get('real'))
    json.dump(report, open(path, 'w'), indent=1); print('wrote', path)

# ---------- one real app in one real picture ----------
def real(args):
    name = args.get('setting', HEADLINE); s = SETTINGS[name]; level, scale = args.get('level', 'medium'), float(args.get('scale', 2)); folder = args.get('out', SCRATCH)
    cfg = dict(cell=s['cell'], channels=s['channels'], strength=strengths(s['channels'], s['strength']), rate=s['rate']); room = capacity(cfg)
    # The biggest app in the library that fits, packed exactly as it would be for a QR code.
    app = json.loads(subprocess.run(['node', '-e', r"""
const { pack, read, size } = require('./pack'), fs = require('fs'), want = process.argv[2], room = +process.argv[1];
const all = JSON.parse(fs.readFileSync('../apps/catalog.json', 'utf8')).map(a => ({ file: a.file, text: pack(fs.readFileSync('../apps/' + a.file, 'utf8')) })).map(a => ({ ...a, bytes: size(a.text) }));
const fit = all.filter(a => want ? a.file === want + '.html' : a.bytes <= room).sort((a, b) => b.bytes - a.bytes)[0];
console.log(JSON.stringify({ file: fit.file, text: fit.text, hex: read(fit.text.slice(8)).toString('hex') }));
""", str(room), args.get('app', '')], cwd=HERE, capture_output=True, text=True, check=True).stdout)
    payload = bytes.fromhex(app['hex']); ident = app['file'][:-5]
    # The cover is the app's own screenshot from the library, twice its size, cut to the picture's shape.
    shot = Image.open(os.path.join(HERE, '..', 'apps', 'previews', ident + '.jpg')).convert('RGB').resize((W, 1558), Image.BICUBIC)
    top = int(args.get('top', 300)); cover = np.asarray(shot.crop((0, top, W, top + H)))
    out, plain, info = embed(cover, payload, cfg, 'real'); files = save_look(plain, out, os.path.join(folder, f'pic-real-{ident}'), (int(args.get('x', 250)), int(args.get('y', 200))))
    rng = random.Random('real'); shotphoto = photo(out, scale, level, rng); Image.fromarray(shotphoto).save(os.path.join(folder, f'pic-real-{ident}-photo.jpg'), quality=95)
    others = [dict(cols=90, rows=66, cell=8, frame=FRAME, channels='b'), dict(cols=60, rows=44, cell=12, frame=FRAME, channels='br')]   # the reader is not told the shape: it tries these first
    got = decode(shotphoto, cfg, 'real', extra=others + [preset_of(cfg)])
    same = bool(got.get('ok')) and bytes.fromhex(got['bytes']) == payload; opened = False
    if same:   # and the bytes that came back really are the app: unpack them the way the reader would
        opened = subprocess.run(['node', '-e', r"""
const { write, unpack } = require('./pack'), fs = require('fs');
const page = unpack('miniapp:' + write(Buffer.from(process.argv[1], 'hex')));
console.log(page === fs.readFileSync('../apps/' + process.argv[2], 'utf8').trim() ? 'same' : 'different');
""", got['bytes'], app['file']], cwd=HERE, capture_output=True, text=True).stdout.strip() == 'same'
    result = dict(app='apps/' + app['file'], packed_bytes=len(payload), cover=f'apps/previews/{ident}.jpg, twice its size, a {W} x {H} piece', setting=name, room=room, photo=f'{level}, {scale:g} camera pixels per screen pixel',
                  **visibility(plain, out), bytes_came_back_the_same=same, unpacked_to_the_same_page=opened, cells_wrong_before_correction=got.get('wrongCells'), error=got.get('error'))
    print(json.dumps(result, indent=1)); print('\n'.join(files + [os.path.join(folder, f'pic-real-{ident}-photo.jpg')]))
    path = os.path.join(HERE, 'pic-tests.json'); report = json.load(open(path)) if os.path.exists(path) else {}
    report['real'] = result; json.dump(report, open(path, 'w'), indent=1)

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'try'
    args = dict(a.split('=') for a in sys.argv[2:] if '=' in a)
    if mode == 'try':
        job = dict(cover='shots', cell=8, channels='b', strength=4, rate=1, bytes=None, level='medium', scale=2, trials=8)
        for k, v in args.items(): job[k] = v if k in ('cover', 'channels', 'level') else float(v) if k in ('scale', 'strength') else int(v)
        covers = job['cover'].split(','); levels = job['level'].split(',')
        res = many([j for c in covers for l in levels for j in split(dict(job, cover=c, level=l))])
        print(); [show(r) for r in merged(res)]
    elif mode == 'sweep':   # sweep covers levels trials scale cell:channels:strength:rate[:bytes[:cap]] ...
        covers, levels, trials, scale = sys.argv[2].split(','), sys.argv[3].split(','), int(sys.argv[4]), float(sys.argv[5]); jobs = []
        for spec in sys.argv[6:]:
            cell, ch, st, rate, *extra = spec.split(':')
            for c in covers:
                for l in levels:
                    jobs.append(dict(cover=c, cell=int(cell), channels=ch, strength=strengths(ch, st), rate=int(rate), bytes=int(extra[0]) if extra and extra[0] else None, level=l, scale=scale, trials=trials, **({'cap': float(extra[1])} if len(extra) > 1 else {})))
        many(jobs)
    elif mode == 'look':   # look cover cell:channels:strength:rate folder   saves the cover, the picture and a close-up of both, to judge by eye
        cell, ch, st, rate = sys.argv[3].split(':'); cfg = dict(cell=int(cell), channels=ch, strength=strengths(ch, st), rate=int(rate)); name = f"{sys.argv[2]}-{cell}{ch}{st}"
        out, plain, info = embed(COVERS[sys.argv[2]](), bytes(random.Random(1).randrange(256) for _ in range(capacity(cfg))), cfg, 'look')
        print(name, visibility(plain, out), save_look(plain, out, os.path.join(sys.argv[4], name)))
    elif mode == 'covers':
        for name, make in COVERS.items(): Image.fromarray(make()).save(os.path.join(SCRATCH, f'cover-{name}.png'))
        print(SCRATCH)
    elif mode == 'full': full(args)
    elif mode == 'real': real(args)
    else: print(__doc__)

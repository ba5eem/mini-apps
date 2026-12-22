"""Tests nested codes (tools/nest.js) against pretend phone photos, and writes what it finds to tools/nest-tests.json.
It is research, not part of `npm test`. Nothing here has met a real camera or a real printer.

    pip install zxing-cpp pillow numpy
    python3 tools/nest-sim.py            the full run (about an hour on four processors)
    python3 tools/nest-sim.py --quick    a few photos of everything, to see that it works

The outer code is always Orbit (apps/orbit.html, packed). The inner payload is random bytes that fill the room
exactly, which is the hardest case. Each pretend photo is made the way tools/color-sim.py makes them: the code is
resampled to a chosen size, tilted, turned, blurred, dimmed on one side, given grain and saved as a JPEG.

Two readers look at every photo:
  - ZXing, an ordinary QR reader that knows nothing about nesting. It must read the outer text.
  - tools/nest.js, which finds the outer code itself and then reads the inner payload.
A photo's inner read counts as "wrong" only if nest.js hands back bytes that are not the bytes that went in.
That must never happen: when it cannot read, it has to say so.
"""
import atexit, base64, io, json, os, random, shutil, subprocess, sys, tempfile, time
from multiprocessing import Pool
import numpy as np, zxingcpp
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
QUICK = '--quick' in sys.argv
TMP = tempfile.mkdtemp(prefix='nest-sim-')
MAIN = os.getpid()
atexit.register(lambda: os.getpid() == MAIN and shutil.rmtree(TMP, ignore_errors=True))

# How squares are filled: k cells across, a fixed middle keep x keep, w cells flipped. 'plain' is an ordinary QR code.
MODES = [(3, 1, 1), (3, 1, 2), (4, 2, 1), (4, 2, 2), (4, 2, 3), (5, 1, 2), (5, 1, 3), (5, 1, 4), (5, 3, 2), (5, 3, 3)]
PARITY = 32
name = lambda mode: 'plain' if mode is None else 'k%d-keep%d-w%d' % mode

# How rough a photo is. 'medium' is what tools/color-sim.py uses.
LEVELS = {
    'mild':   dict(nudge=.02, turn=4,  blur=.6,  dim=(.85, .95), grain=.015, jpeg=95),
    'medium': dict(nudge=.04, turn=8,  blur=1.0, dim=(.70, .90), grain=.025, jpeg=95),
    'harsh':  dict(nudge=.06, turn=12, blur=1.5, dim=(.55, .80), grain=.040, jpeg=80),
}

def make_codes():
    """Has tools/nest.js make every code once. Cells are written as raw bytes, one per cell, 1 = dark."""
    out = subprocess.run(['node', '-e', r"""
const N = require('./nest.js'), { pack, packBeam, read } = require('./pack'), QR = require('qrcode'), fs = require('fs'), [dir, parity, modes] = process.argv.slice(1);
const outer = pack(fs.readFileSync('../apps/orbit.html', 'utf8')), all = {};
let seed = 11; const rnd = len => Buffer.from(Array.from({ length: len }, () => (seed = seed * 1103515245 + 12345 >>> 0) >>> 16 & 255));
const q = QR.create(outer, { errorCorrectionLevel: 'L' });
fs.writeFileSync(dir + '/plain.raw', Buffer.from(q.modules.data));
all.plain = { n: q.modules.size, k: 1, side: q.modules.size, version: q.version, room: 0, outer, inner: '' };
for (const [k, keep, w] of JSON.parse(modes)) {
  const opt = { k, keep, w, parity: +parity }, room = N.capacity(q.version, opt).room, inner = rnd(room), code = N.encode(outer, inner, opt), id = `k${k}-keep${keep}-w${w}`;
  fs.writeFileSync(dir + '/' + id + '.raw', Buffer.from(code.cells));
  all[id] = { n: code.n, k, keep, w, parity: +parity, side: code.side, version: code.version, room, bits: code.bitsPerSquare, squares: code.squares, contrast: 1 - 2 * w / (k * k), outer, inner: inner.toString('base64') };
}
// The real pair: Orbit outside, Orbit Plus inside.
const plus = read(packBeam(fs.readFileSync('../apps/color/orbit-plus.html', 'utf8')).slice(8));
const real = N.encode(outer, plus, { k: 3, keep: 1, w: 1, parity: +parity });
fs.writeFileSync(dir + '/real.raw', Buffer.from(real.cells));
all.real = { n: real.n, k: 3, keep: 1, w: 1, parity: +parity, side: real.side, version: real.version, room: real.room, outer, inner: plus.toString('base64'), innerHtmlBytes: fs.statSync('../apps/color/orbit-plus.html').size, outerHtmlBytes: fs.statSync('../apps/orbit.html').size, outerBytes: require('./pack').size(outer) };
console.log(JSON.stringify(all));
""", TMP, str(PARITY), json.dumps(MODES)], cwd=HERE, capture_output=True, text=True, check=True).stdout
    return json.loads(out)

CODES = None
def cells(code_id):
    c = CODES[code_id]
    return np.frombuffer(open(os.path.join(TMP, code_id + '.raw'), 'rb').read(), dtype=np.uint8).reshape(c['side'], c['side'])

_sources = {}
def source(code_id, px, gain=0.0, margin=4):
    """The code as it would look on a perfect screen, `px` pixels to a cell, as a grey picture.
    `gain` is ink spread: how far dark grows into light at every edge, as a share of one cell."""
    key = (code_id, px, gain)
    if key not in _sources:
        _sources.clear()                                   # one at a time is plenty; they are big
        c = CODES[code_id]; ink = np.kron(np.pad(cells(code_id), margin * c['k']), np.ones((px, px), dtype=np.uint8)).astype(np.float32)
        if gain:
            # Every dark edge moves out by gain x px pixels: a dark cell alone gets bigger, a light cell alone gets smaller.
            ink = np.asarray(Image.fromarray((ink * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(2 * round(gain * px) + 1))).astype(np.float32) / 255
        _sources[key] = Image.fromarray(((.04 + .90 * (1 - ink)) * 255).astype(np.uint8))
    return _sources[key]

def warp(to, size):
    rows = []
    for (x, y), (u, v) in zip(to, [(0, 0), (size, 0), (size, size), (0, size)]):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
    return np.linalg.solve(np.array(rows, float), np.array([0, 0, size, 0, size, size, 0, size], float))

def photo(code_id, per_square, level, rng, gain=0.0):
    """A pretend photo in which one outer square is `per_square` camera pixels wide."""
    c, lv = CODES[code_id], LEVELS[level]
    width = round((c['n'] + 8) * per_square)
    px = 10 if gain else max(2, int(np.ceil(2 * per_square / c['k'])))
    flat = source(code_id, px, gain).resize((width, width), Image.LANCZOS)
    room = int(width * 1.5); edge = (room - width) / 2; nudge = lambda: rng.uniform(-lv['nudge'], lv['nudge']) * width
    corners = [(edge + nudge(), edge + nudge()), (edge + width + nudge(), edge + nudge()), (edge + width + nudge(), edge + width + nudge()), (edge + nudge(), edge + width + nudge())]
    how = warp(corners, width); desk = 200
    out = Image.new('L', (room, room), desk)
    out.paste(flat.transform((room, room), Image.PERSPECTIVE, how, Image.BICUBIC), (0, 0), Image.new('L', (width, width), 255).transform((room, room), Image.PERSPECTIVE, how, Image.BICUBIC))
    out = out.rotate(rng.uniform(-lv['turn'], lv['turn']), Image.BICUBIC, fillcolor=desk).filter(ImageFilter.GaussianBlur(lv['blur']))
    light = np.asarray(out).astype(np.float32) / 255 * np.linspace(1, rng.uniform(*lv['dim']), room, dtype=np.float32)[None, :]
    light = np.clip(light + np.random.default_rng(rng.randrange(1 << 30)).normal(0, lv['grain'], light.shape).astype(np.float32), 0, 1)
    file = io.BytesIO()
    Image.fromarray((light * 255).astype(np.uint8)).save(file, 'JPEG', quality=lv['jpeg'])
    return np.asarray(Image.open(file).convert('L'))

_node = None
def nest_read(picture, mode):
    """Hands a photo to tools/nest.js. Returns (outer text or None, inner bytes or None, the rest)."""
    global _node
    if _node is None: _node = subprocess.Popen(['node', os.path.join(HERE, 'nest.js'), 'serve'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    path = os.path.join(TMP, 'photo-%d.raw' % os.getpid())
    open(path, 'wb').write(np.ascontiguousarray(picture).tobytes())
    ask = dict(file=path, width=picture.shape[1], height=picture.shape[0])
    if mode: ask['modes'] = [dict(k=mode[0], keep=mode[1], w=mode[2], parity=PARITY)]
    _node.stdin.write(json.dumps(ask) + '\n'); _node.stdin.flush()
    r = json.loads(_node.stdout.readline())
    return r.get('outer'), (base64.b64decode(r['inner']) if r.get('inner') else None), r

def zxing_reads(picture, text):
    return text in [f.text for f in zxingcpp.read_barcodes(Image.fromarray(picture), formats=zxingcpp.BarcodeFormat.QRCode)]

def trial_batch(job):
    """One setting, several photos. Returns counts."""
    global CODES
    codes, code_id, mode, per_square, level, gain, photos, want_inner, salt = job
    CODES = codes
    c = CODES[code_id]; rng = random.Random('%s/%s/%s/%s/%s' % (code_id, per_square, level, gain, salt))
    inner = base64.b64decode(c['inner'])
    got = dict(photos=photos, zxing=0, nest_outer=0, inner=0, inner_wrong=0, fixed_worst=0, margin=0.0)
    for _ in range(photos):
        p = photo(code_id, per_square, level, rng, gain)
        got['zxing'] += zxing_reads(p, c['outer'])
        if want_inner:
            outer, bytes_, more = nest_read(p, mode)
            got['nest_outer'] += outer == c['outer']
            if bytes_ is not None:
                if bytes_ == inner: got['inner'] += 1; got['fixed_worst'] = max(got['fixed_worst'], more.get('innerWorst', 0))
                else: got['inner_wrong'] += 1
            got['margin'] += (more.get('margin') or 0) / photos
    return job[1:6], got

def run(jobs, label):
    """Runs jobs on every processor but one, splitting big ones so the progress line keeps moving."""
    started, results = time.time(), {}
    with Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        for done, (key, got) in enumerate(pool.imap_unordered(trial_batch, [(CODES,) + j for j in jobs]), 1):
            key = tuple(key)
            if key in results:
                for f in ('photos', 'zxing', 'nest_outer', 'inner', 'inner_wrong'): results[key][f] += got[f]
                results[key]['fixed_worst'] = max(results[key]['fixed_worst'], got['fixed_worst'])
            else: results[key] = got
            print('  %s %d/%d  %s  %s  (%.0fs)' % (label, done, len(jobs), key, {k: v for k, v in got.items() if k != 'margin'}, time.time() - started), flush=True)
    return results

def split(code_id, mode, per_square, level, gain, photos, want_inner, chunk=10, salt=''):
    """Cuts a job into pieces. Each piece gets its own run of random photos."""
    return [(code_id, mode, per_square, level, gain, min(chunk, photos - i), want_inner, '%s%d' % (salt, i)) for i in range(0, photos, chunk)]

def main():
    global CODES
    CODES = make_codes()
    far_sizes = [2.5, 3, 3.5, 4, 5] if not QUICK else [3, 4]
    near_sizes = [6, 8, 10, 12, 14, 16, 20] if not QUICK else [8, 12, 16]
    level_sizes = [8, 12, 16, 20] if not QUICK else [12, 16]
    n_far, n_first, n_confirm, n_level, n_ink = (200, 20, 100, 30, 30) if not QUICK else (6, 3, 6, 3, 3)
    report = {
        'what': 'Simulated photos only. No real camera, no printer. Outer code is Orbit; inner payload is random bytes filling the room.',
        'outer': {'app': 'apps/orbit.html', 'bytes': CODES['real']['outerBytes'], 'version': CODES['plain']['version'], 'squares': CODES['plain']['n'], 'level': 'L'},
        'parity': PARITY, 'levels': LEVELS, 'sizes_are': 'camera pixels across one outer square', 'modes': {},
    }
    ids = [None] + MODES
    pick = lambda table, mode, s, level, gain=0.0: table.get((name(mode), mode, s, level, gain))

    # 1. Far: the code is small in the frame. Does an ordinary reader still read the outer text? Does the inner reader refuse?
    jobs = []
    for mode in ids:
        for s in far_sizes: jobs += split(name(mode), mode, s, 'medium', 0.0, n_far, mode is not None and s in (3, 4), 25)
    far = run(jobs, 'far')
    # 2. Near, medium roughness: a first pass at every size, then many more photos at the smallest size that passed
    #    cleanly, moving up a size if that one turns out not to reach 99 in 100.
    jobs = []
    for mode in ids:
        for s in near_sizes: jobs += split(name(mode), mode, s, 'medium', 0.0, n_first, mode is not None)
    near = run(jobs, 'near')
    confirmed = {}
    for start in range(len(near_sizes)):
        jobs = []
        for mode in MODES:
            if name(mode) in confirmed: continue
            clean = [s for s in near_sizes if all(pick(near, mode, t, 'medium')['inner'] == pick(near, mode, t, 'medium')['photos'] for t in near_sizes if t >= s)]
            if not clean: confirmed[name(mode)] = None; continue
            jobs += split(name(mode), mode, min(clean), 'medium', 0.0, n_confirm, True, salt='confirm')
        if not jobs: break
        for key, got in run(jobs, 'confirm').items():
            had = near[key]
            for f in ('photos', 'zxing', 'nest_outer', 'inner', 'inner_wrong'): had[f] += got[f]
            had['fixed_worst'] = max(had['fixed_worst'], got['fixed_worst'])
            if had['inner'] >= .99 * had['photos']: confirmed[key[0]] = key[2]
    # 3. Near, mild and harsh.
    jobs = []
    for mode in ids:
        for level in ('mild', 'harsh'):
            for s in level_sizes: jobs += split(name(mode), mode, s, level, 0.0, n_level, mode is not None)
    near.update(run(jobs, 'levels'))
    # 4. Ink spread, as on paper: dark grows by a share of a cell at every edge. 16 pixels a square, medium.
    jobs = []
    for mode in MODES:
        for gain in (.1, .2, .3): jobs += split(name(mode), mode, 16, 'medium', gain, n_ink, True)
    jobs += split('plain', None, 16, 'medium', .1, n_ink, False)    # an ordinary code for comparison: a tenth of a square, which is 0.3 to 0.5 of a cell
    spread = run(jobs, 'ink')
    # 5. The same ink spread seen from far away (4 pixels a square), ordinary reader only.
    jobs = []
    for mode in MODES:
        for gain in (.1, .2, .3): jobs += split(name(mode), mode, 4, 'medium', gain, n_ink * 2, False, 30)
    jobs += split('plain', None, 4, 'medium', .1, n_ink * 2, False, 30)
    spread_far = run(jobs, 'ink far')

    for mode in ids:
        c, row = CODES[name(mode)], {}
        if mode: row.update(k=mode[0], keep=mode[1], flipped=mode[2], bits_per_square=c['bits'], inner_bytes=c['room'], contrast=round(c['contrast'], 3), cells_across=c['side'])
        row['far'] = {}
        for s in far_sizes:
            got = pick(far, mode, s, 'medium'); row['far'][str(s)] = {'photos': got['photos'], 'zxing_outer': got['zxing']}
            if mode and s in (3, 4): row['far'][str(s)].update(nest_outer=got['nest_outer'], inner_read=got['inner'], inner_wrong=got['inner_wrong'])
        row['near'] = {}
        for (cid, m, s, level, gain), got in sorted(near.items(), key=lambda kv: (kv[0][3], kv[0][2])):
            if cid != name(mode): continue
            entry = {'photos': got['photos'], 'zxing_outer': got['zxing']}
            if mode: entry.update(nest_outer=got['nest_outer'], inner_read=got['inner'], inner_wrong=got['inner_wrong'], most_bytes_mended_in_a_block=got['fixed_worst'], of=PARITY // 2)
            row['near'].setdefault(level, {})[str(s)] = entry
        if mode:
            row['ink_spread_at_16'] = {str(g): {'photos': pick(spread, mode, 16, 'medium', g)['photos'], 'zxing_outer': pick(spread, mode, 16, 'medium', g)['zxing'], 'inner_read': pick(spread, mode, 16, 'medium', g)['inner'], 'inner_wrong': pick(spread, mode, 16, 'medium', g)['inner_wrong']} for g in (.1, .2, .3)}
            row['ink_spread_at_4'] = {str(g): {'photos': pick(spread_far, mode, 4, 'medium', g)['photos'], 'zxing_outer': pick(spread_far, mode, 4, 'medium', g)['zxing']} for g in (.1, .2, .3)}
            row['smallest_size_for_inner_medium'] = confirmed.get(name(mode))
        else:
            row['ink_spread_at_16'] = {'0.1 of a square': {'photos': pick(spread, None, 16, 'medium', .1)['photos'], 'zxing_outer': pick(spread, None, 16, 'medium', .1)['zxing']}}
            row['ink_spread_at_4'] = {'0.1 of a square': {'photos': pick(spread_far, None, 4, 'medium', .1)['photos'], 'zxing_outer': pick(spread_far, None, 4, 'medium', .1)['zxing']}}
        report['modes'][name(mode)] = row

    # 6. The real pair, once, end to end: Orbit outside, Orbit Plus inside, and the reader is not told the setting.
    c = CODES['real']; rng = random.Random('real'); p = photo('real', 12, 'medium', rng)
    outer, inner, more = nest_read(p, None)
    report['real'] = {'outer': 'apps/orbit.html', 'inner': 'apps/color/orbit-plus.html', 'inner_packed_bytes': len(base64.b64decode(c['inner'])), 'room': c['room'], 'photo': 'medium, 12 pixels per square',
                      'zxing_outer': bool(zxing_reads(p, c['outer'])), 'nest_outer': outer == c['outer'], 'inner_exact': inner == base64.b64decode(c['inner']), 'setting_found': more.get('mode')}

    # The headline: the most inner bytes with the outer read by ZXing in 99 of 100 far photos (4 pixels a square, where a
    # plain code also reads) and the inner read in 99 of 100 near photos at medium, at some size tested.
    best = None
    for mode in MODES:
        row = report['modes'][name(mode)]; f = row['far']['4']
        if f['zxing_outer'] >= .99 * f['photos'] and row['smallest_size_for_inner_medium'] and (not best or row['inner_bytes'] > report['modes'][best]['inner_bytes']): best = name(mode)
    report['headline'] = best and {'mode': best, 'inner_bytes': report['modes'][best]['inner_bytes'], 'needs_pixels_per_square': report['modes'][best]['smallest_size_for_inner_medium']}
    # The same, but also asking that every pretend ink-spread photo read, outer (far and near) and inner.
    best = None
    for mode in MODES:
        row = report['modes'][name(mode)]; f = row['far']['4']
        inked = all(e['zxing_outer'] == e['photos'] and e['inner_read'] >= .99 * e['photos'] for e in row['ink_spread_at_16'].values()) and all(e['zxing_outer'] >= .99 * e['photos'] for e in row['ink_spread_at_4'].values())
        if inked and f['zxing_outer'] >= .99 * f['photos'] and row['smallest_size_for_inner_medium'] and (not best or row['inner_bytes'] > report['modes'][best]['inner_bytes']): best = name(mode)
    report['headline_with_ink_spread'] = best and {'mode': best, 'inner_bytes': report['modes'][best]['inner_bytes'], 'needs_pixels_per_square': report['modes'][best]['smallest_size_for_inner_medium']}
    wrong = sum(e.get('inner_wrong', 0) for row in report['modes'].values() for part in ('far', 'ink_spread_at_16') for e in row.get(part, {}).values()) + sum(e.get('inner_wrong', 0) for row in report['modes'].values() for lv in row['near'].values() for e in lv.values())
    report['inner_reads_that_were_wrong'] = wrong
    if not QUICK: json.dump(report, open(os.path.join(HERE, 'nest-tests.json'), 'w'), indent=1)
    else: print(json.dumps(report)[:3000])
    print(json.dumps({'headline': report['headline'], 'headline_with_ink_spread': report['headline_with_ink_spread'], 'real': report['real'], 'wrong': wrong}, indent=1))

if __name__ == '__main__':
    main()

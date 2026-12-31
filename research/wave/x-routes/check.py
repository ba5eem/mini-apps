"""Rows of the routes table checked by a wave code that really has to return its bytes.  SIMULATION ONLY.

routes.py's "realistic" column is a ceiling times a ratio borrowed from E24.  This script takes a row, makes a
wave code for it (../wave.py, unchanged), photographs it with a pretend camera that matches the row, and finds
the most bytes that come back whole and pass their SHA-256.

The pretend camera is ../../sim/sim.py's, copied here and widened to do what the rows need:
  - a cell that is 2 x 2 real screen pixels (a page pixel on a Mac at its exact 2x setting)
  - a 48 MP quad-Bayer sensor: photosites half as wide, colours in 2 x 2 clumps, each with twice the noise
  - several photos of the same picture, each at its own position and angle, averaged cell by cell by the reader
The reader is ../wave.py's and is still told where the cells are.  Nothing was tuned for these cases.

    python3 check.py A        (cases are listed in CASES)  -> results/check-A.txt, check-A.json
"""
import hashlib, json, os, sys, time
os.environ.setdefault('OMP_NUM_THREADS', '2')
os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')
import numpy as np
from scipy import ndimage as ndi

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'sim'))
sys.path.insert(0, os.path.join(HERE, '..'))
import sim, waves, wave, ldpc
import routes

RESULTS = os.path.join(HERE, 'results')
SS = sim.SS

# cells: across the picture.  s: real pixels across a cell.  m: 12 MP camera pixels a cell.
CASES = {
    'A': dict(cells=375, s=2, m=3.3, sensor='bayer', blur=1.0, noise=0.01, photos=1, G=6,
              what='12 MP raw at 20 cm, exact 2x setting, blur 1.0, noise 1%, one photo'),
    'B': dict(cells=375, s=2, m=3.3, sensor='bayer', blur=1.5, noise=0.02, photos=4, G=6,
              what='the same camera at blur 1.5 and noise 2%, four photos averaged'),
    'B1': dict(cells=375, s=2, m=3.3, sensor='bayer', blur=1.5, noise=0.02, photos=1, G=6,
               what='the same camera at blur 1.5 and noise 2%, one photo (to set beside B)'),
    'C': dict(cells=375, s=2, m=3.3, sensor='quad', blur=1.0, noise=0.01, photos=1, G=6,
              what='48 MP quad Bayer, unprocessed (which iOS does not give), blur 1.0, noise 1%'),
    'D': dict(cells=750, s=1, m=1.65, sensor='bayer', blur=1.0, noise=0.01, photos=1, G=12,
              what='one cell to a real screen pixel (750 across), 12 MP raw, blur 1.0, noise 1%'),
    'E': dict(cells=375, s=2, m=3.3, sensor='bayer', blur=3.5, noise=0.02, photos=1, G=6,
              what='12 MP raw, a soft photo: blur 3.5, noise 2%'),
    'F': dict(cells=750, s=1, m=1.65, sensor='quad', blur=1.0, noise=0.01, photos=1, G=12,
              what='one cell to a real screen pixel (750 across), 48 MP quad Bayer unprocessed, blur 1.0, noise 1%'),
}


def show(levels, case, rng, uneven=0.02):
    """Cells (n, n, 3) in light -> the blurred fine picture of the screen, and how many real pixels across."""
    s = case['s']
    lv = np.kron(levels, np.ones((s, s, 1)))
    if uneven:
        lv = lv * (1 + rng.normal(0, uneven, lv.shape))
    fine = sim.screen(lv)
    w = routes.SENSORS[case['sensor']]['w']
    sig = np.sqrt(case['blur'] ** 2 + w * w / 12.0) * SS / (case['m'] / s)
    for c in range(3):
        fine[:, :, c] = ndi.gaussian_filter(fine[:, :, c], sig, mode='nearest')
    return fine, lv.shape[0]


def snap(fine, Ns, case, rng, theta, off, scale):
    """One raw photo of the blurred screen.  Like sim.photo after its blur."""
    sn = routes.SENSORS[case['sensor']]
    mp = case['m'] / case['s'] / sn['w'] * scale                   # photosites to a real screen pixel
    W = int(np.ceil(Ns * mp * 1.06)) + 8
    W += (-W) % 4
    geo = dict(m=mp, th=np.deg2rad(theta), c0=(W - 1) / 2.0, N=Ns, off=off)
    ii, jj = np.mgrid[0:W, 0:W].astype(np.float64)
    x, y = (jj - geo['c0']) / mp, (ii - geo['c0']) / mp
    u = np.cos(geo['th']) * x - np.sin(geo['th']) * y + Ns / 2.0 + off[0]
    v = np.sin(geo['th']) * x + np.cos(geo['th']) * y + Ns / 2.0 + off[1]
    at = np.stack([v * SS - 0.5, u * SS - 0.5])
    seen = np.stack([ndi.map_coordinates(fine[:, :, c], at, order=1, mode='nearest') for c in range(3)], -1) @ sim.XT.T
    q = 2 if sn['quad'] else 1
    a, b = np.mgrid[0:W, 0:W]
    ra, rb = (a // q) % 2, (b // q) % 2
    masks = np.stack([(ra == 0) & (rb == 0), ra != rb, (ra == 1) & (rb == 1)], -1)
    raw = (seen * masks).sum(-1)
    gain = (sim.NOISE_GAIN[None, None, :] * masks).sum(-1) / sn['w']
    n = case['noise']
    sd = gain * np.sqrt((0.2 * n) ** 2 + (n ** 2 - (0.2 * n) ** 2) * np.clip(raw, 0, None))
    return raw + rng.normal(0, 1, raw.shape) * sd, masks, geo


def demosaic(raw, masks, quad):
    if not quad:
        return sim.demosaic(raw, masks)
    t = np.array([1, 2, 3, 2, 1], float)
    k = np.outer(t, t)
    return np.stack([ndi.convolve(raw * masks[:, :, c], k, mode='mirror') / ndi.convolve(masks[:, :, c].astype(float), k, mode='mirror') for c in range(3)], -1)


def cells_seen(rgb, geo, N, G, s, box):
    sm = np.stack([ndi.uniform_filter(rgb[:, :, c], box, mode='nearest') for c in range(3)], -1)
    ci, cj = np.mgrid[0:N, 0:N]
    r, c = sim.to_camera(geo, s * (cj + G) + s / 2.0, s * (ci + G) + s / 2.0)
    return np.stack([ndi.map_coordinates(sm[:, :, p], np.stack([r, c]), order=1, mode='nearest') for p in range(3)], -1)


def shoot(pic, case, seed):
    """The picture with its margin (cells, in light) -> what the reader has of each cell inside the margin,
    averaged over the case's photos."""
    rng = np.random.default_rng(seed)
    fine, Ns = show(pic, case, rng)
    sn = routes.SENSORS[case['sensor']]
    N = pic.shape[0] - 2 * case['G']
    box = max(1, int(round(case['m'] / sn['w'])))
    ys = []
    for theta, off, scale in routes.poses(case['photos'], seed=seed + 7):
        theta = float(np.clip(theta, -2.5, 2.5))
        raw, masks, geo = snap(fine, Ns, case, rng, theta, off, scale)
        ys.append(cells_seen(demosaic(raw, masks, sn['quad']), geo, N, case['G'], case['s'], box))
    return np.mean(ys, 0)


def design(case, back_db=3.0, r0=0.8, clip=2.5, n=128):
    """../trial.py's design, sounding this case's camera instead of sim.py's."""
    G = case['G']
    rng = np.random.default_rng(1)
    s_, X, P = waves.make(n, 0.71, rng)
    span, mid = sim.HI - sim.LO, (sim.HI + sim.LO) / 2
    sigma = span / (2 * clip)
    big = np.pad(np.clip(mid + sigma * s_, sim.LO, sim.HI), ((G, G), (G, G), (0, 0)), mode='wrap')
    y = shoot(big, case, 1)
    Y = np.fft.fft2(y - y.mean((0, 1)), axes=(0, 1))
    Xs = X * sigma
    H = waves.learn(Y, Xs, P > 0)
    resid = Y - np.einsum('abij,abj->abi', H, Xs)
    Rn = np.stack([ndi.uniform_filter(np.abs(resid[:, :, i]) ** 2, 9, mode='wrap') for i in range(3)], -1)
    f = np.fft.fftfreq(n)
    fr = np.hypot(*np.meshgrid(f, f, indexing='ij'))
    A = np.einsum('abki,abk,abkj->abij', H.conj(), 1 / Rn, H).real
    nb = int(0.75 * wave.Plan.BINS) + 1
    bins = np.minimum((fr * wave.Plan.BINS).astype(int), nb - 1)
    table = np.zeros((nb, 3), int)
    share = 0.3
    for _ in range(6):
        Pw = sigma ** 2 * n ** 4 / (share * n * n)
        M = np.linalg.inv(np.eye(3)[None, None] + Pw * A)
        e = np.clip(np.einsum('abii->abi', M), 1e-12, 1 - 1e-12)
        cap = 0.5 * np.log2(1 + (1 - e) / e * 10 ** (-back_db / 10))
        for c in range(3):
            mean = np.bincount(bins.ravel(), cap[:, :, c].ravel(), nb) / np.maximum(1, np.bincount(bins.ravel(), None, nb))
            table[:, c] = np.clip(np.floor(mean / r0 + 0.5), 0, wave.MAXB)
        table[0] = 0
        share = max((table[bins] > 0).mean(), 1e-3)
    return table


def trial(case, plan, nbytes, seed, clip=2.5, iters=80):
    data = np.random.default_rng(seed).integers(0, 256, nbytes, dtype=np.uint8).tobytes()
    pic, k = wave.encode(data, plan, sim.LO, sim.HI, clip, case['G'])
    y = shoot(pic, case, seed + 100)
    out, f = wave.decode(y, plan, nbytes, iters)
    body = np.unpackbits(np.frombuffer(hashlib.sha256(data).digest() + data, np.uint8))
    coded = ldpc.Code(len(body), plan.nbits).encode(body)
    llr = f['llr'] * (1 - 2.0 * coded)
    carried = float(1 - np.mean(np.log2(1 + np.exp(-np.clip(llr, -50, 50)))))
    return out == data, carried, f['passes']


def predicted(case):
    """The row of routes.py's table for this case: shaped ceiling for the whole picture, and the realistic figure."""
    cal = json.load(open(os.path.join(RESULTS, 'calib.json')))
    N = 32 if case['cells'] == 750 else 24
    G = 0
    for theta, off, scale in routes.poses(case['photos']):
        G = G + routes.gram(N, case['m'] * scale, case['blur'], s=case['s'], theta=theta, off=off, **routes.SENSORS[case['sensor']])[0]
    r = routes.rates(G, N, case['noise'], 0.02, case['s'])
    whole = case['cells'] ** 2 * r['shaped'] / 8000
    return dict(shaped_bits=r['shaped'], ceiling_kb=whole, realistic_kb=whole * cal['ratio_mid'],
                realistic_low=whole * cal['ratio_low'], realistic_high=whole * cal['ratio_high'])


RATES = tuple(round(0.94 - 0.02 * i, 2) for i in range(33))       # sizes 2 to 4% apart, 0.94 down to 0.30
FRESH = (11, 12, 13, 14, 15, 16)


def main(name, backs=(3.0,)):
    case = CASES[name]
    N = case['cells'] - 2 * case['G']
    pred = predicted(case)
    txt = os.path.join(RESULTS, f'check-{name}.txt')
    lines = []

    def say(line):                                                 # written as it goes, so a cut-off run keeps what it had
        lines.append(line)
        print(line, flush=True)
        open(txt, 'w').write('\n'.join(lines) + '\n')

    say(f"Check {name}: {case['what']}.  SIMULATION ONLY (the ceiling is COMPUTED).")
    say(f"A wave code {case['cells']} cells wide with a margin of {case['G']}, screen unevenness 2%, the reader told where the cells are,")
    say("how many bytes to expect and the loading table.")
    say(f"routes.py: shaped ceiling {pred['shaped_bits']:.2f} bits a cell = {pred['ceiling_kb']:.1f} KB for the whole picture; "
        f"realistic (x {pred['realistic_kb'] / pred['ceiling_kb']:.3f}) {pred['realistic_kb']:.1f} KB (from {pred['realistic_low']:.1f} to {pred['realistic_high']:.1f}).")
    say('')
    out = dict(case=case, predicted=pred, runs=[], fresh=[])
    best, best_plan, best_rate = 0, None, None
    for back in backs:
        t0 = time.time()
        plan = wave.Plan(N, design(case, back_db=back))
        first = trial(case, plan, int(plan.nbits * 0.8 / 8) - 32, 1, iters=1)[1]
        say(f"design with {back:.0f} dB of safety: {plan.nbits} coded bits ({plan.nbits / 8000:.1f} KB before the code); the soft guesses hold "
            f"{first:.3f} of a bit each = {plan.nbits * first / 8000:.1f} KB  ({time.time() - t0:.0f} s)")
        for rate in RATES:
            nbytes = int(plan.nbits * rate / 8) - 32
            if rate > 0.97 * first:
                continue
            if nbytes <= best:
                break
            res = []
            for seed in (1, 2):
                t0 = time.time()
                ok, carried, passes = trial(case, plan, nbytes, seed)
                res.append(dict(seed=seed, whole=bool(ok), carried=carried, passes=passes))
                say(f"   {nbytes:7d} bytes (code {rate:.2f} data), bytes and noise {seed}: whole {ok}; {passes} passes; {time.time() - t0:.0f} s")
                if not ok:
                    break
            out['runs'].append(dict(back=back, coded_bits=plan.nbits, rate=rate, bytes=nbytes, tries=res))
            if len(res) == 2 and all(r['whole'] for r in res):
                best, best_plan, best_rate = nbytes, plan, rate
                break
    # the same size on six sets of bytes and noise it has not seen; if any fails, two sizes further down
    say('')
    for rate in [r for r in RATES if best_plan is not None and best_rate - 0.045 < r <= best_rate]:
        nbytes = int(best_plan.nbits * rate / 8) - 32
        oks = []
        for seed in FRESH:
            oks.append(bool(trial(case, best_plan, nbytes, seed)[0]))
        out['fresh'].append(dict(rate=rate, bytes=nbytes, seeds=FRESH, whole=oks))
        say(f"fresh bytes and noise {FRESH[0]} to {FRESH[-1]}: {nbytes} bytes came back whole {sum(oks)} times of {len(oks)}")
        json.dump(out, open(os.path.join(RESULTS, f'check-{name}.json'), 'w'), indent=1)
        if all(oks):
            break
    done = [f['bytes'] for f in out['fresh'] if all(f['whole'])]
    out['best_bytes'] = max(done) if done else 0
    say('')
    say(f"Most bytes that came back whole 6 times of 6: {out['best_bytes']}  ({out['best_bytes'] / 1000 / pred['ceiling_kb']:.3f} of the shaped ceiling; "
        f"routes.py expected {pred['realistic_kb'] * 1000:.0f}).")
    json.dump(out, open(os.path.join(RESULTS, f'check-{name}.json'), 'w'), indent=1)


if __name__ == '__main__':
    os.makedirs(RESULTS, exist_ok=True)
    main(sys.argv[1], backs=tuple(float(x) for x in sys.argv[2:]) or (3.0,))

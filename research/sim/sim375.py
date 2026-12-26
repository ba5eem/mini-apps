"""What a 375 x 375 pixel still code can carry.  SIMULATION ONLY - not a measurement.

Each screen pixel shows one of M brightness levels in each of red, green and blue.  The photo is a 12 MP Bayer raw
picture with `m` camera pixels per screen pixel.  Added to the earlier model: every coloured light on the screen is
a little brighter or dimmer than it should be (`uneven`, the screen's own unevenness and sparkle), which matters
once there are many levels.

    python3 sim375.py one     one quick case, printed
    python3 sim375.py main    the sweep -> results/out375_main.json (about ten minutes on four cores)

Print the table with tables.py.
"""
import os
RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
import json, sys
from multiprocessing import Pool
import numpy as np
from scipy import ndimage as ndi
import sim

SIDE = 375


def levels_for(M, gamma):
    """M levels between the darkest and brightest, spaced evenly after a power curve (gamma 1 = even steps of light)."""
    return sim.LO + (sim.HI - sim.LO) * (np.arange(M) / (M - 1)) ** gamma


def run(M, m, blur, noise, uneven=0.0, slip_rms=0.0, gamma=1.5, N=128, seed=1, K=9, reach=1.5, levels=None):
    """`levels`, if given, are the M levels of light (0 to 1) to use instead of the power curve `gamma`."""
    rng = np.random.default_rng(seed)
    sym = rng.integers(0, M, (N, N, 3))
    lev = (levels_for(M, gamma) if levels is None else sim.LO + (sim.HI - sim.LO) * np.asarray(levels, float))[sym]
    shown = lev * (1 + rng.normal(0, uneven, lev.shape)) if uneven else lev
    raw, masks, geo = sim.photo(shown, m, blur, noise, rng)
    rgb = sim.demosaic(raw, masks)
    box = max(1, int(round(m / 3)))                 # average the photosites inside each sample
    if box > 1:
        for c in range(3):
            rgb[:, :, c] = ndi.uniform_filter(rgb[:, :, c], box, mode='nearest')
    ci, cj = np.mgrid[0:N, 0:N]
    keep = (ci >= 3) & (cj >= 3) & (ci < N - 3) & (cj < N - 3)
    slip = sim.slip_field(N, slip_rms, rng)
    slip = None if slip is None else (slip[0][keep], slip[1][keep])
    X = sim.features(rgb, geo, cj[keep] + 0.5, ci[keep] + 0.5, reach=reach, K=K, slip=slip)
    S, L = sym[keep], lev[keep]
    tr = rng.random(len(X)) < 0.45
    bits, err, sd = [], [], []
    for c in range(3):
        pred = sim.fit(X[tr], L[tr, c])
        ytr, yte = pred(X[tr]), pred(X[~tr])
        mi, er = sim.info(ytr, S[tr, c], yte, S[~tr, c], M)
        bits.append(mi); err.append(er); sd.append(float(np.std(yte - L[~tr, c]) / (sim.HI - sim.LO)))
    return {'M': M, 'bits': bits, 'total': float(sum(bits)), 'err': err, 'sd': sd}


def kb(bits_per_px, side=SIDE, overhead=0.08, code=0.85):
    return side * side * (1 - overhead) * bits_per_px * code / 8 / 1000


def best(args):
    m, blur, noise, uneven, slip = args
    out = []
    for M in (2, 4, 6, 8, 12, 16):
        r = max((run(M, m, blur, noise, uneven, slip, gamma=g) for g in (1.0, 1.6)), key=lambda r: r['total'])
        out.append(r)
    return (args, out)


if __name__ == '__main__':
    which = sys.argv[1]
    if which == 'one':
        print(json.dumps(run(8, 7.2, 1.2, 0.02, 0.02, 0.05), indent=1)); sys.exit()
    jobs = []
    if which == 'main':
        for m in (7.2, 4.5):
            for blur in (1.2, 2.0):
                for uneven in (0.0, 0.02, 0.04):
                    for slip in (0.0, 0.05, 0.1):
                        jobs.append((m, blur, 0.02, uneven, slip))
    with Pool(4) as p:
        res = p.map(best, jobs, chunksize=1)
    json.dump(res, open(os.path.join(RESULTS, f'out375_{which}.json'), 'w'))
    print('done', len(res))

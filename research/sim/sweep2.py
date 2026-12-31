"""Two more cases for a code 375 CSS pixels wide.  SIMULATION ONLY - not a measurement.

hidpi: on a 2x ("Retina") screen 375 pixels are really 750 small pixels.  One cell per small pixel, few levels,
       photographed with only 2.3 to 3.6 camera pixels per cell (the phone cannot get close enough for more).
tall:  a code taller than it is wide, photographed from further back so that it still fits the picture.

    python3 sweep2.py > results/sweep2.txt    also writes results/out_sweep2.json
"""
import os
RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
import json, sys
from multiprocessing import Pool
import numpy as np
from scipy import ndimage as ndi
import sim, sim375


def run(args):
    tag, M, m, blur, noise, uneven, slip_cam, gamma = args
    rng = np.random.default_rng(5)
    N = 160
    reach = max(1.5, (2.5 * blur + 1) / m)
    K = 9 if reach <= 1.6 else 11
    sym = rng.integers(0, M, (N, N, 3))
    lev = sim375.levels_for(M, gamma)[sym]
    shown = lev * (1 + rng.normal(0, uneven, lev.shape)) if uneven else lev
    raw, masks, geo = sim.photo(shown, m, blur, noise, rng)
    rgb = sim.demosaic(raw, masks)
    box = max(1, int(round(m / 3)))
    if box > 1:
        for c in range(3):
            rgb[:, :, c] = ndi.uniform_filter(rgb[:, :, c], box, mode='nearest')
    ci, cj = np.mgrid[0:N, 0:N]
    keep = (ci >= 4) & (cj >= 4) & (ci < N - 4) & (cj < N - 4)
    slip = sim.slip_field(N, slip_cam / m, rng)
    slip = None if slip is None else (slip[0][keep], slip[1][keep])
    X = sim.features(rgb, geo, cj[keep] + 0.5, ci[keep] + 0.5, reach=reach, K=K, slip=slip)
    S, L = sym[keep], lev[keep]
    tr = rng.random(len(X)) < 0.45
    bits, sd = [], []
    for c in range(3):
        pred = sim.fit(X[tr], L[tr, c])
        ytr, yte = pred(X[tr]), pred(X[~tr])
        mi, er = sim.info(ytr, S[tr, c], yte, S[~tr, c], M)
        bits.append(mi); sd.append(float(np.std(yte - L[~tr, c]) / (sim.HI - sim.LO)))
    return dict(tag=tag, M=M, m=m, blur=blur, slip=slip_cam, gamma=gamma, total=float(sum(bits)), sd=float(np.mean(sd)))


if __name__ == '__main__':
    jobs = []
    for m in (2.3, 2.9, 3.6):
        for blur in (1.0, 1.5, 2.0):
            for slip in (0.2, 0.4):
                for M in (2, 3, 4):
                    for g in (1.0, 1.6):
                        jobs.append(('hidpi', M, m, blur, 0.02, 0.02, slip, g))
    for m in (5.4, 3.4):
        for blur in (1.2, 2.0):
            for slip in (0.2, 0.4):
                for M in (2, 4, 6, 8):
                    for g in (1.0, 1.6):
                        jobs.append(('tall', M, m, blur, 0.02, 0.02, slip, g))
    with Pool(4) as p:
        res = p.map(run, jobs, chunksize=1)
    json.dump(res, open(os.path.join(RESULTS, 'out_sweep2.json'), 'w'))
    def pick(tag, m, blur, slip, M):
        return max((r for r in res if (r['tag'], r['m'], r['blur'], r['slip'], r['M']) == (tag, m, blur, slip, M)), key=lambda r: r['total'])
    print('2x screen: 750 x 750 small pixels in 375 CSS px.  100 KB needs 1.82 bits per small pixel.')
    for m in (2.3, 2.9, 3.6):
        for blur in (1.0, 1.5, 2.0):
            for slip in (0.2, 0.4):
                row = [pick('hidpi', m, blur, slip, M) for M in (2, 3, 4)]
                b = max(row, key=lambda r: r['total'])
                print(f"  m={m} blur={blur} align={slip} camera px: " + '  '.join(f"M{r['M']}:{r['total']:.2f}" for r in row) + f"   best {sim375.kb(b['total'], side=750):4.0f} KB (M={b['M']}, error {b['sd']*100:.1f}%)")
    print('tall code, 375 wide: bits per pixel carried; KB for 375x667 (100 KB needs 4.09 bits per pixel)')
    for m in (5.4, 3.4):
        for blur in (1.2, 2.0):
            for slip in (0.2, 0.4):
                row = [pick('tall', m, blur, slip, M) for M in (2, 4, 6, 8)]
                b = max(row, key=lambda r: r['total'])
                print(f"  m={m} blur={blur} align={slip} camera px: " + '  '.join(f"M{r['M']}:{r['total']:.2f}" for r in row) + f"   best {sim375.kb(b['total']) * 667 / 375:4.0f} KB (M={b['M']}, error {b['sd']*100:.1f}%)")

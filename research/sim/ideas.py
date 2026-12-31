"""Tests of ideas beyond a plain grid, for a 375-pixel-wide still code.  SIMULATION ONLY - not a measurement.

layers: how much each bit of a pixel's brightness carries (coarse bit first), in a good, a poor and a bad photo.
burst:  several photos of the same still code, taken by a hand that moves a little, added together.

    python3 ideas.py > results/ideas.txt      also writes results/out_ideas.json
"""
import os
RESULTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results')
import json, sys
from multiprocessing import Pool
import numpy as np
from scipy import ndimage as ndi
from scipy.special import logsumexp
import sim, sim375


def capture(sym, lev, m, blur, noise, shown, slip_rms, rng, K=9, reach=1.5):
    """One photo of a picture whose true levels are `lev` and which the screen shows as `shown`.
    Returns the equaliser's features for every kept pixel."""
    N = sym.shape[0]
    raw, masks, geo = sim.photo(shown, m, blur, noise, rng, theta=rng.uniform(-3, 3), off=(rng.uniform(0, 1), rng.uniform(0, 1)))
    rgb = sim.demosaic(raw, masks)
    box = max(1, int(round(m / 3)))
    if box > 1:
        for c in range(3):
            rgb[:, :, c] = ndi.uniform_filter(rgb[:, :, c], box, mode='nearest')
    ci, cj = np.mgrid[0:N, 0:N]
    keep = (ci >= 3) & (cj >= 3) & (ci < N - 3) & (cj < N - 3)
    slip = sim.slip_field(N, slip_rms, rng)
    slip = None if slip is None else (slip[0][keep], slip[1][keep])
    return sim.features(rgb, geo, cj[keep] + 0.5, ci[keep] + 0.5, reach=reach, K=K, slip=slip), keep


def loglik(y_tr, s_tr, y_te, M):
    mus = np.array([y_tr[s_tr == k].mean() for k in range(M)])
    var = np.array([y_tr[s_tr == k].var() for k in range(M)]) + 1e-12
    return -(y_te[:, None] - mus[None, :]) ** 2 / (2 * var[None, :]) - 0.5 * np.log(var[None, :])


def layer_bits(ll, s, M):
    """Bits carried by each binary digit of the level number, coarsest first, each decoded knowing the coarser ones."""
    nb = int(np.log2(M)); out = []
    ks = np.arange(M)
    for b in range(nb - 1, -1, -1):
        known = (ks[None, :] >> (b + 1)) == (s[:, None] >> (b + 1))          # levels that agree on the coarser digits
        bit = (ks >> b) & 1
        l1 = logsumexp(np.where(known & (bit[None, :] == 1), ll, -np.inf), axis=1)
        l0 = logsumexp(np.where(known & (bit[None, :] == 0), ll, -np.inf), axis=1)
        sgn = np.where((s >> b) & 1, 1.0, -1.0)
        out.append(float(1 - np.mean(np.logaddexp(0, -sgn * (l1 - l0))) / np.log(2)))
    return out


def run(args):
    name, M, m, blur, noise, static, sparkle, slip, frames, gamma = args
    rng = np.random.default_rng(3)
    N = 128
    sym = rng.integers(0, M, (N, N, 3))
    lev = sim375.levels_for(M, gamma)[sym]
    fixed = 1 + rng.normal(0, static, lev.shape) if static else 1.0      # the screen's own unevenness: the same in every photo
    preds = None
    for f in range(frames):
        shown = lev * fixed * (1 + rng.normal(0, sparkle, lev.shape) if sparkle else 1.0)   # sparkle changes as the phone moves
        X, keep = capture(sym, lev, m, blur, noise, shown, slip, rng)
        if f == 0:
            S, L = sym[keep], lev[keep]
            tr = rng.random(len(X)) < 0.45
        P = np.stack([sim.fit(X[tr], L[tr, c])(X) for c in range(3)], 1)
        preds = P if preds is None else preds + P
    preds /= frames
    total, layers, sds = 0.0, [], []
    for c in range(3):
        ll = loglik(preds[tr, c], S[tr, c], preds[~tr, c], M)
        lb = layer_bits(ll, S[~tr, c], M)
        layers.append(lb); total += sum(lb)
        sds.append(float(np.std(preds[~tr, c] - L[~tr, c]) / (sim.HI - sim.LO)))
    return dict(name=name, M=M, frames=frames, total=total, layers=np.mean(layers, 0).tolist(), sd=float(np.mean(sds)))


PHOTOS = {   # name: camera px per screen px, blur, noise, screen unevenness, sparkle, alignment error
    'good photo (desk monitor, sharp)':   (7.2, 1.2, 0.02, 0.01, 0.02, 0.05),
    'fair photo (laptop, softer)':        (4.5, 2.0, 0.02, 0.01, 0.03, 0.10),
    'poor photo (far, blurred, noisy)':   (3.0, 2.5, 0.04, 0.01, 0.04, 0.20),
}

if __name__ == '__main__':
    jobs = []
    for name, (m, blur, noise, static, sparkle, slip) in PHOTOS.items():
        for frames in (1, 4, 8):
            for M in (4, 8, 16):
                jobs.append((name, M, m, blur, noise, static, sparkle, slip, frames, 1.6))
    with Pool(4) as p:
        res = p.map(run, jobs, chunksize=1)
    json.dump(res, open(os.path.join(RESULTS, 'out_ideas.json'), 'w'))
    for name in PHOTOS:
        print(name)
        for frames in (1, 4, 8):
            for M in (4, 8, 16):
                r = next(r for r in res if r['name'] == name and r['frames'] == frames and r['M'] == M)
                print(f"  photos {frames}  levels {M:2d}: {r['total']:5.2f} bits/px  per bit, coarse to fine: {' '.join(f'{b:.2f}' for b in r['layers'])}   error {r['sd']*100:.1f}%   square {sim375.kb(r['total']):4.0f} KB   375x500 {sim375.kb(r['total']) * 500 / 375:4.0f} KB")

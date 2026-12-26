#!/usr/bin/env python3
"""Step 2b.  The straight filter again, but with the part of the colour detail that brightness brings along taken out, place by place.

    python3 local.py results-file FOLDER-OF-TILES name [name ...]

Why: in ordinary pictures a dark leaf on a pale sky changes in R - Y just because it changes in brightness.  A phone that smears only its colour signal still gets such an edge right, since
it multiplies a smeared colour by a sharp brightness.  fir.py's straight filter takes that for sharp colour (sim.py's made-up photos show it).  In a code red, green and blue change on their
own, so what counts is the colour detail that brightness does not foretell.

How: round every place (every 4 pixels) a small least-squares fit is made with a soft window (Gaussian of 10 pixels):
     y = a + b.(Y blurred as the photo's brightness is, and its two slopes) + sum over bands of h x (x in that band)
y is the photo's RY (or BY), x the shown one.  a and the three b are free at every place, the h are the same for the whole photo.  For y = Y there is only a.  Solved exactly by taking the
free parts out of the sums first.  12 bands from .02 to .30 cycles a pixel.  Colour detail finer than that is not in the shown files.

Read off:  H = h / (gain at the coarse end from the Gaussian fit);  sigma: a x Gaussian in place of the 12 h, same sums;  sure: how far sigma goes when each fifth of the tiles is left out;
--coded (before the other words): the same on coded values (the sRGB curve put back on), where phones smear colour, with no other change.
part: the share of the shown colour detail (.05 to .2 cycles) that brightness did not foretell, which is all that this uses.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import minimize_scalar
import lib as L

T = L.T
C = np.array([.02, .035, .05, .07, .09, .11, .135, .16, .19, .22, .26, .30])
NB = len(C)
edge = np.r_[0, C]
BANDS = []
for i in range(NB):
    lo, c, hi = edge[i], C[i], C[i + 1] if i + 1 < NB else .36
    a = np.clip((L.FR - lo) / (c - lo), 0, 1) if i else (L.FR > 0) * 1.
    BANDS.append(np.where(L.FR <= c, a, np.clip((hi - L.FR) / (hi - c), 0, 1)))
TOP = np.clip((.36 - L.FR) / .06, 0, 1)
r = np.arange(T)
ramp = np.clip(np.minimum(r + .5, T - r - .5) / 24, 0, 1)
TAPER = np.outer(np.sin(np.pi / 2 * ramp) ** 2, np.sin(np.pi / 2 * ramp) ** 2)
B, WIDE = 4, 10
IN = slice(7, T // B - 7)


def moments(F, G):
    """Windowed means of products of the maps F with the maps G at every fourth place inside."""
    out = np.empty((len(F), len(G), T // B - 14, T // B - 14))
    for i, f in enumerate(F):
        for j, g in enumerate(G):
            if F is G and j < i:
                out[i, j] = out[j, i]
                continue
            q = (f * g).reshape(T // B, B, T // B, B).mean((1, 3))
            out[i, j] = ndi.gaussian_filter(q, WIDE / B, mode='nearest')[IN, IN]
    return out


CODED = False


def sums(P, X, k, sy, shift):
    """One tile: matrix (bands), vector and square of what is left after the free parts are taken out, and the shown square before."""
    f = lambda q: np.fft.rfft2((q - q.mean()) * TAPER)
    P, X = P.astype(np.float32), X.astype(np.float32)
    if CODED:
        P, X = L.number(P), L.number(X)
    P, X = P @ L.TO.T, X @ L.TO.T
    back = lambda q: np.fft.irfft2(q, (T, T))
    y = back(f(P[..., k]) * TOP)
    fx = f(X[..., k]) * np.exp(-2j * np.pi * (L.fy * shift[0] + L.fx * shift[1]))
    x = [back(fx * b) for b in BANDS]
    one = np.ones((T, T))
    Z = [one]
    if k:
        g = f(X[..., 0]) * np.exp(-2 * (np.pi * sy * L.FR) ** 2)
        Z += [back(g), back(g * 2j * np.pi * L.fy), back(g * 2j * np.pi * L.fx)]
    F = x + [y]
    FF, FZ, ZZ = moments(F, F), moments(F, Z), moments(Z, Z)
    zz = np.moveaxis(ZZ, (0, 1), (2, 3))
    d = np.einsum('...ii->...i', zz)
    zz = zz + 1e-4 * d[..., None] * np.eye(len(Z)) + 1e-12 * np.eye(len(Z))
    fz = np.moveaxis(FZ, (0, 1), (3, 2))                                  # places, z, f
    got = np.linalg.solve(zz, fz)
    left = np.moveaxis(FF, (0, 1), (2, 3)) - np.swapaxes(fz, 2, 3) @ got
    before = FF - FZ[:, 0][:, None] * FZ[:, 0][None]                      # only the mean taken out
    left, before = left.sum((0, 1)), before.sum((2, 3))
    return left, before


def gauss(M, only=None):
    """a x Gaussian on the bands."""
    A, b, c = M[:NB, :NB], M[:NB, NB], M[NB, NB]

    def f(ls, full=False):
        g = np.exp(-2 * (np.pi * np.exp(ls) * C) ** 2)
        t, u = g @ A @ g, g @ b
        return (u / t, 1 - u * u / t / c) if full else -u * abs(u) / t / c
    ls = np.linspace(np.log(.2), np.log(6), 40)
    i = int(np.argmin([f(v) for v in ls]))
    r = minimize_scalar(f, bounds=(ls[max(0, i - 1)], ls[min(39, i + 1)]), method='bounded', options=dict(xatol=1e-4))
    a, left = f(r.x, True)
    return float(np.exp(r.x)), float(a), float(left)


def work(path, before):
    z = np.load(path)
    kinds = z['kinds']
    use = [i for i in range(len(kinds)) if 'colour' in kinds[i] or 'edges' in kinds[i]]
    out = dict(name=before['name'], tiles=len(use))
    sy = before['Y']['tight']
    keep = []
    for k, nm in enumerate(('Y', 'RY', 'BY')):
        S = [sums(z['P'][i], z['X'][i], k, sy, before[nm]['tight_shift']) for i in use]
        keep.append(np.stack([q[0] for q in S]))
        # every tile counts by its own leftover, so that a tile full of moire does not rule
        first = sum(q[0] / q[0][NB, NB] for q in S)
        s0, a0, _ = gauss(first)
        g = a0 * np.exp(-2 * (np.pi * s0 * C) ** 2)
        left = [max(q[0][NB, NB] - 2 * g @ q[0][:NB, NB] + g @ q[0][:NB, :NB] @ g, 1e-3 * q[0][NB, NB]) for q in S]
        w = 1 / np.array(left)
        w = np.minimum(w, 20 * np.median(w))
        tot = lambda idx: sum(w[i] * S[i][0] for i in idx)
        n = range(len(S))
        M = tot(n)
        s, a, rest = gauss(M)
        A = M[:NB, :NB]
        h = np.linalg.solve(A + 1e-3 * np.diag(np.diag(A)) + 1e-12 * np.eye(NB), M[:NB, NB])
        parts = [gauss(tot([i for i in n if i % 5 != p]))[0] for p in range(5)] if len(S) >= 10 else []
        own = np.array([[gauss(q[0])[0], q[0][NB, NB] / l] for q, l in zip(S, left)])
        b = slice(2, 9)
        out[nm] = dict(sigma=round(s, 3), sure=round(float(np.sqrt(.8 * np.var(parts) * 5)), 3) if parts else None, gain=round(a, 3), left=round(rest, 4), H=[round(float(v), 3) for v in h / a],
                       part=round(float(np.trace(sum(q[0] for q in S)[b, b]) / np.trace(sum(q[1] for q in S)[b, b])), 3),
                       tiles_sigma=[round(float(v), 2) for v in np.percentile(own[own[:, 1] >= np.median(own[:, 1]), 0], [25, 50, 75])])
    if os.path.isdir(os.path.dirname(path) + '-sums'):                         # for kinds.py
        np.savez(f"{os.path.dirname(path)}-sums/{before['name']}{'-coded' if CODED else ''}.npz", S=np.stack(keep), tiles=np.array(use), detail=z['detail'][use])
    return out


if __name__ == '__main__':
    if sys.argv[1] == '--coded':
        CODED = True
        sys.argv.pop(1)
    fir = {}
    for l in open(os.path.join(os.path.dirname(sys.argv[1]), os.path.basename(sys.argv[1]).replace('local', 'fir').replace('-coded', ''))):
        q = json.loads(l); fir[q['name']] = q
    o = open(sys.argv[1], 'a')
    for n in sys.argv[3:]:
        r = work(f'{sys.argv[2]}/{n}.npz', fir[n])
        o.write(json.dumps(r) + '\n'); o.flush()
        print(f"{n:<30}{r['tiles']:3d} | " + ' | '.join(f"{k} {v['sigma']:.2f} +-{v['sure'] or 0:.2f} gain {v['gain']:.2f} left {v['left']:.2f} part {v['part']:.2f} H {v['H'][2]:.2f} {v['H'][4]:.2f} {v['H'][6]:.2f} {v['H'][8]:.2f} {v['H'][9]:.2f}" for k, v in r.items() if isinstance(v, dict)), flush=True)

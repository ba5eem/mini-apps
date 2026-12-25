#!/usr/bin/env python3
"""Step 3, method (ii).  Straight edges, found in the shown picture only, and how wide each comes out in the photo.

    python3 edges.py results-file FOLDER-OF-TILES name [name ...]

On the tiles of step 1 (colour mix and tone curve undone, the shown picture laid on the photo).  For Y, RY and BY by themselves:
  1. Where the shown picture (softened by 1 pixel) changes fastest across its own direction, a strip is cut out of it: 13 pixels along the edge, 8 to each side.
  2. The strip is squeezed to a profile across the edge.  It must be a step: a + b Phi((u - c) / s) + d u must fit it with a leftover under 5% of the step b (Phi: the step a Gaussian
     blur of sigma s makes of a sharp edge).  The edge must be straight: the two ends of the strip and its middle, squeezed by themselves, may lie at most .35 pixels apart.
  3. The same strip is cut out of the photo and the same form fitted.  Thrown away only if the step has less than .3 or over 3 times its size there, or the wrong sign, or the leftover is
     over 35% of it.  The width of the photo plays no part in choosing.
  4. The width the camera added:  added = s(photo)^2 - s(shown)^2, kept with its sign.  A photo's figure is the middle of its edges' `added`, and then its root.
Kinds:  brightness   Y changes by .08 of white or more and each colour difference by under a quarter of that
        colour only  RY (or BY) changes by .05 or more and Y by under a quarter of that
        Edges where both change are left out: there the photo's colour edge is sharp because its brightness edge is (sim.py showed .9 to 1.3 for a true 2.5).
And with no form asked of the edge ("one blur"): on every place found under 1, step or line, sharp or not, the photo's profile is fitted as a + d u + g x (the shown tile blurred by sigma, cut
out the same way) + its slope (a shift), for 16 sigmas from 0 to 6.  g is held near 1 (spread .25).  The little brightness change of a colour edge, blurred by .9, and its slope may help as well, held near 0.  The sigma
that suits all the places of a photo together (each with its own unknown noise) is the photo's figure; `sure` is how far it goes when each fifth of the tiles is left out.
--coded before the other words: the same on coded values (the sRGB curve put back on) instead of light.
10 to 90 percent: 2.563 x sigma for a Gaussian edge; `stack` is the same width read straight off the middle profile of all the photo's edges of that kind, with no form fitted.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
from scipy.special import ndtr
import lib as L

HALF, ALONG = 8, 6
u = np.arange(-HALF, HALF + .01, .5)
t = np.arange(-ALONG, ALONG + .5, 1.)
SG = np.exp(np.linspace(np.log(.25), np.log(6), 44))
CE = np.arange(-2.6, 2.61, .1)
Q = np.empty((len(SG), len(CE), 3, len(u)))
for i, s in enumerate(SG):
    for j, c in enumerate(CE):
        Q[i, j] = np.linalg.qr(np.stack([np.ones_like(u), u, ndtr((u - c) / s)], -1))[0].T


def step(y):
    """Profiles (n x across) -> sigma, centre, step, leftover (root mean square)."""
    y = np.atleast_2d(y)
    e = (y ** 2).sum(1)[:, None, None] - (np.einsum('ijkl,nl->nijk', Q, y, optimize=True) ** 2).sum(-1)
    k = e.reshape(len(y), -1).argmin(1)
    i, j = np.unravel_index(k, e.shape[1:])
    n = np.arange(len(y))

    def between(a, b, c):
        d = a - 2 * b + c
        return np.where(d > 0, .5 * (a - c) / np.where(d > 0, d, 1), 0).clip(-.5, .5)
    ii, jj = i.clip(1, len(SG) - 2), j.clip(1, len(CE) - 2)
    di = np.where(i == ii, between(e[n, ii - 1, j], e[n, ii, j], e[n, ii + 1, j]), 0)
    dj = np.where(j == jj, between(e[n, i, jj - 1], e[n, i, jj], e[n, i, jj + 1]), 0)
    s, c = np.exp(np.log(SG[i]) + di * np.log(SG[1] / SG[0])), CE[j] + dj * .1
    b, rest = np.empty(len(y)), np.empty(len(y))
    lev = np.empty(len(y)); tilt = np.empty(len(y))
    for m in n:
        A = np.stack([np.ones_like(u), u, ndtr((u - c[m]) / s[m])], -1)
        w, *_ = np.linalg.lstsq(A, y[m], rcond=None)
        lev[m], tilt[m], b[m] = w
        rest[m] = np.sqrt(((y[m] - A @ w) ** 2).mean())
    return s, c, b, rest, lev, tilt


def strips(img, y, x, dy, dx):
    """img: h x w x 3; edges at y, x with direction across dy, dx -> n x along x across x 3."""
    Y = y[:, None, None] + u[None, None] * dy[:, None, None] - t[None, :, None] * dx[:, None, None]
    X = x[:, None, None] + u[None, None] * dx[:, None, None] + t[None, :, None] * dy[:, None, None]
    return np.stack([ndi.map_coordinates(img[..., k], [Y, X], order=3, prefilter=False) for k in range(3)], -1)


def find(X, k, least, most=80):
    """Places of the fastest change of channel k in the shown tile."""
    f = lambda o: ndi.gaussian_filter(X[..., k], 1, order=o)
    gy, gx = f((1, 0)), f((0, 1))
    g = np.hypot(gy, gx)
    m = HALF + ALONG
    ok = np.zeros_like(g, bool)
    ok[m:-m, m:-m] = True
    ok &= g > least
    y, x = np.nonzero(ok)
    if len(y) == 0:
        return None
    dy, dx = gy[y, x] / g[y, x], gx[y, x] / g[y, x]
    a, b = [ndi.map_coordinates(g, [y + s * dy, x + s * dx], order=1) for s in (-1, 1)]
    k2 = (g[y, x] >= a) & (g[y, x] > b)
    y, x, dy, dx = y[k2], x[k2], dy[k2], dx[k2]
    # strongest first, none within 9 pixels of another
    got, used = [], np.zeros_like(ok)
    for i in np.argsort(-g[y, x]):
        if not used[y[i], x[i]]:
            got.append(i)
            used[max(0, y[i] - 9):y[i] + 10, max(0, x[i] - 9):x[i] + 10] = True
            if len(got) == most * 4:
                break
    i = np.array(got)
    return y[i].astype(float), x[i].astype(float), dy[i], dx[i]


SS = np.r_[0, np.exp(np.linspace(np.log(.45), np.log(6), 15))]


def fitted(p, x, y=None):
    """p: n x across; x: sigmas x n x across; y: n x across or none -> sigmas x n leftover."""
    m = len(u)
    full = lambda q: np.broadcast_to(q, x.shape)
    c = [full(np.ones(m)), full(u / HALF), x, np.gradient(x, .5, axis=-1)]
    held = [(2, 1., .25), (3, 0., 1.)]                                  # column, near what, how near
    if y is not None:
        c += [full(y - y.mean(1, keepdims=True)), full(np.gradient(y, .5, axis=-1))]
        held += [(4, 0., .3), (5, 0., .3)]
    A = np.zeros(x.shape[:2] + (m + len(held), len(c)))
    A[:, :, :m] = np.stack(c, -1)
    r = np.zeros(x.shape[:2] + (m + len(held), 1))
    r[:, :, :m, 0] = p
    for q, (col, near, how) in enumerate(held):                          # each as if one more sample, .01 of white of noise
        A[:, :, m + q, col], r[:, :, m + q, 0] = .01 / how, near * .01 / how
    At = np.swapaxes(A, -1, -2)
    N = At @ A
    w = np.linalg.solve(N + 1e-9 * np.eye(len(c)), At @ r)
    return ((r - A @ w) ** 2).mean((2, 3))


def places(P, X, most=30):
    """Loss of every sigma on every edge place: kind -> places x sigmas."""
    P, X = [q.astype(np.float32) @ L.TO.T for q in (P, X)]
    sp = np.stack([ndi.spline_filter(P[..., k], order=3) for k in range(3)], -1)
    out = {}
    blurred = {}
    for k, least in ((0, .012), (1, .006), (2, .006)):
        f = find(X, k, least)
        if f is None:
            continue
        S = strips(X, *f).mean(1)
        ptp = np.ptp(S, 1)
        if k == 0:
            sets = {'Y': (ptp[:, 0] > .08) & (ptp[:, 1:].max(1) < .35 * ptp[:, 0])}
        else:
            nm = 'RY' if k == 1 else 'BY'
            big = ptp[:, k] > .05
            sets = {nm + ' only': big & (ptp[:, 0] < .25 * ptp[:, k])}
        for kind, m in sets.items():
            i = np.nonzero(m)[0][:most]
            if not len(i):
                continue
            g = [q[i] for q in f]
            p = strips(sp, *g).mean(1)[..., k]
            if k not in blurred:
                blurred[k] = [ndi.spline_filter(ndi.gaussian_filter(X[..., k], s) if s else X[..., k], order=3) for s in SS]
            x = np.stack([one(b, *g) for b in blurred[k]])
            y = one(ndi.spline_filter(ndi.gaussian_filter(X[..., 0], .9), order=3), *g) if k else None
            out[kind] = fitted(p, x, y).T
    return out


def one(img, y, x, dy, dx):
    Y = y[:, None, None] + u[None, None] * dy[:, None, None] - t[None, :, None] * dx[:, None, None]
    X = x[:, None, None] + u[None, None] * dx[:, None, None] + t[None, :, None] * dy[:, None, None]
    return ndi.map_coordinates(img, [Y, X], order=3, prefilter=False).mean(1)


def together(E):
    """places x sigmas -> the sigma that suits them all."""
    loss = (len(u) / 6 * np.log(E + 3e-6)).sum(0)                                            # 6: neighbours are not independent
    i = int(loss.argmin())
    if 0 < i < len(SS) - 1 and SS[i - 1] > 0:
        a, b, c = loss[i - 1:i + 2]
        return float(np.exp(np.log(SS[i]) + .5 * (a - c) / (a - 2 * b + c) * np.log(SS[-1] / SS[-2])))
    return float(SS[i])


def edges(P, X):
    P, X = [q.astype(np.float32) @ L.TO.T for q in (P, X)]
    sp, sx = [np.stack([ndi.spline_filter(q[..., k], order=3) for k in range(3)], -1) for q in (P, X)]
    out = []
    for k, least in ((0, .012), (1, .006), (2, .006)):
        f = find(X, k, least)
        if f is None:
            continue
        S = strips(sx, *f)
        prof = S.mean(1)
        s, c, b, rest, *_ = step(prof[..., k])
        ends = [step(S[:, a:z, :, k].mean(1))[1] for a, z in ((0, 4), (4, 9), (9, 13))]
        bend = np.ptp(np.stack(ends), 0)
        size = np.abs(np.stack([prof[:, -5:, q].mean(1) - prof[:, :5, q].mean(1) for q in range(3)], -1))
        good = (rest < .05 * np.abs(b)) & (np.abs(c) < 1.5) & (np.abs(b) > (.08 if k == 0 else .05)) & (bend < .35) & (s < 4)
        if k == 0:
            good &= np.maximum(size[:, 1], size[:, 2]) < .25 * np.abs(b)
        else:
            good &= size[:, 0] < .25 * np.abs(b)
        if not good.any():
            continue
        i = np.nonzero(good)[0]
        F = strips(sp, *[q[i] for q in f])
        pp = F.mean(1)
        s2, c2, b2, rest2, lev, tilt = step(pp[..., k])
        for n, j in enumerate(i):
            r = b2[n] / b[j]
            fine = .3 < r < 3 and rest2[n] < .35 * abs(b2[n])
            kind = 'Y' if k == 0 else ('RY' if k == 1 else 'BY') + ' only'
            out.append(dict(kind=kind, ok=bool(fine), s=float(s[j]), S=float(s2[n]), b=float(b[j]), B=float(b2[n]), c=float(c2[n] - c[j]), rest=float(rest2[n] / abs(b2[n] + 1e-9)),
                            angle=float(np.degrees(np.arctan2(f[2][j], f[3][j]))), profile=((pp[n, :, k] - lev[n] - tilt[n] * u) / b2[n]) if fine else None, centre=float(c2[n]),
                            shown=((prof[j, :, k] - prof[j, :, k][0]) / b[j])))
    return out


def width(p):
    """10 to 90 percent of a middle profile."""
    x = np.linspace(-6, 6, 241)
    p = np.maximum.accumulate(np.interp(x, u, p))
    return float(np.interp(.9, p + 1e-9 * np.arange(len(p)), x) - np.interp(.1, p + 1e-9 * np.arange(len(p)), x))


def work(path):
    z = np.load(path)
    z = {k: z[k] for k in ('P', 'X', 'kinds')}
    if CODED:
        z['P'], z['X'] = [L.number(z[k].astype(np.float32)) for k in 'PX']
    E = [dict(e, tile=i) for i in range(len(z['kinds'])) for e in edges(z['P'][i], z['X'][i])]
    A2 = [places(z['P'][i], z['X'][i]) for i in range(len(z['kinds']))]
    out = dict(name=os.path.basename(path)[:-4], tiles=len(z['kinds']))
    for kind in ('Y', 'RY only', 'BY only'):
        A = [e for e in E if e['kind'] == kind]
        e = [q for q in A if q['ok']]
        r = dict(found=len(A), used=len(e))
        if e:
            add = np.array([q['S'] ** 2 - q['s'] ** 2 for q in e])
            r.update(shown=float(np.median([q['s'] for q in e])), photo=float(np.median([q['S'] for q in e])), added=float(np.median(add)), spread=[float(np.percentile(add, p)) for p in (25, 75)],
                     sharp=[float(np.median(add[np.array([q['s'] for q in e]) < v])) if (np.array([q['s'] for q in e]) < v).sum() >= 5 else None for v in (1.3,)][0],
                     rest=float(np.median([q['rest'] for q in e])), shift=float(np.median([q['c'] for q in e])), tiles=len({q['tile'] for q in e}))
            if len(e) >= 5:
                r['stack'] = width(np.median([np.interp(u + q['centre'], u, q['profile']) for q in e], 0))
        have = [(i, q[kind]) for i, q in enumerate(A2) if kind in q]
        n = sum(len(q) for _, q in have)
        r['places'] = n
        if n >= 8:
            r['one'] = together(np.concatenate([q for _, q in have]))
            p = [np.concatenate([q for i, q in have if i % 5 != v]) for v in range(5) if any(i % 5 != v for i, _ in have)]
            p = np.array([together(q) for q in p])
            r['sure'] = float(np.sqrt(.8 * ((p - p.mean()) ** 2).sum())) if len(p) == 5 else None
        out[kind] = r
    return out


CODED = False
root = lambda v: float(np.sign(v) * np.sqrt(abs(v)))
if __name__ == '__main__':
    if sys.argv[1] == '--coded':
        CODED = True
        sys.argv.pop(1)
    o = open(sys.argv[1], 'a')
    for n in sys.argv[3:]:
        r = work(f'{sys.argv[2]}/{n}.npz')
        o.write(json.dumps(r) + '\n'); o.flush()
        print(f"{r['name']:<30}" + ' | '.join(f"{k} ONE {v.get('one', -1):.2f} +-{v.get('sure') or 0:.2f} of {v['places']}; steps {v['used']}/{v['found']}" + (f" shown {v['shown']:.2f} photo {v['photo']:.2f} added {root(v['added']):.2f} ({root(v['spread'][0]):.2f} to {root(v['spread'][1]):.2f}) stack {v.get('stack', 0):.1f}" if v['used'] else '') for k, v in r.items() if isinstance(v, dict)), flush=True)

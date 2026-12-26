#!/usr/bin/env python3
"""How sharp is a bare raw photo at its red, its green and its blue photosites, and do the colours lie on top of each other?

    python3 -I edge3.py OUT.jsonl photo.dng [...]          measures every clean edge it finds, one line of numbers for each
    (as a module: measure(v, c) for a picture v with light from 0 to 1 and c = which colour each photosite sees, 0 1 2 for red green blue)

A bare raw photo has ONE number at each place, behind a red, a green or a blue filter.  Nothing is filled in here: one straight or
slightly curved edge is fitted to the bare numbers of all three colours at once.  They share the line itself.  Each colour has its own
dark side, bright side, slopes, width and place:

    number = dark + step x bell((distance from the line - shift) / width) + slopes

width ("sigma") is the spread of a bell curve in photosites and holds everything: lens, focus, shake, the thing itself, and the photosite's
own width.  blur = root(sigma^2 - 1/12) takes the photosite's width out, and is what close.py calls mid, side and so on.
shift is how far the red or the blue edge lies from the green one, across the edge, in photosites, towards the bright side.

Because the thing in front of the lens is the same for all three colours, sigma_red^2 - sigma_green^2 says how much softer red is even
where the thing itself is soft.  That difference is the number to trust; the green width alone is only a "no worse than".
"""
import json, os, sys, warnings
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
from scipy.special import ndtr

N, BAND, MOST = 48, 11, 240                                  # window, how far from the line numbers count, edges tried in one photo


def load(path):
    """-> light 0..1, colour of each photosite, the file's own notes; or None if the colours are filled in already."""
    import rawpy
    with rawpy.imread(path) as r:
        if r.raw_image_visible is None or r.raw_image_visible.ndim != 2:
            return None
        c = r.raw_colors_visible.copy().astype(np.int8)
        black = np.array(r.black_level_per_channel, np.float32)
        v = (r.raw_image_visible.astype(np.float32) - black[c]) / (float(r.white_level) - black[c])
        c[c == 3] = 1
        return v, c


def grids(n):
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    return y - (n - 1) / 2, x - (n - 1) / 2


YY, XX = grids(N)


def basis(e, sig):
    up = ndtr(e / sig)
    lo, hi = np.minimum(e, 0) * .1, np.maximum(e, 0) * .1
    return np.stack([np.ones_like(e), up, lo, hi], 1)


def fit(t, c, th, d0):
    """t: the bare numbers in the window.  -> dict or None."""
    use = np.abs(XX * np.cos(th) + YY * np.sin(th) - d0) < BAND
    x, y, v, k = XX[use], YY[use], t[use], c[use]
    idx = [np.nonzero(k == p)[0] for p in range(3)]
    if min(map(len, idx)) < 60:
        return None
    scale = [max(1e-4, np.percentile(v[i], 90) - np.percentile(v[i], 10)) for i in idx]

    def parts(q, full=False):
        a, d, bend = q[0], q[1], q[2] * .001
        along = -x * np.sin(a) + y * np.cos(a)
        e = x * np.cos(a) + y * np.sin(a) - d - bend * along ** 2
        res, lin = np.empty(len(v)), []
        for p, i in enumerate(idx):
            sh = (q[6], 0., q[7])[p]
            A = basis(e[i] - sh, max(.12, abs(q[3 + p])))
            A = np.vstack([A, np.diag([0, 0, 3., 3.])])           # flat sides unless the numbers say otherwise
            b = np.append(v[i] / scale[p], np.zeros(4))
            s = np.linalg.lstsq(A, b, rcond=None)[0]
            res[i] = (A @ s - b)[:-4]
            lin.append(s)
        return (res, lin, e) if full else res
    best = None
    for s0 in (.8, 1.8):
        try:
            r = least_squares(parts, [th, d0, 0, s0, s0, s0, 0, 0], loss='soft_l1', f_scale=.05, x_scale=[.02, .3, 2, .3, .3, .3, .2, .2], max_nfev=40, diff_step=1e-4)
        except Exception:
            continue
        if best is None or r.cost < best.cost:
            best = r
    if best is None:
        return None
    q = best.x
    res, lin, e = parts(q, True)
    out = dict(angle=float(q[0]), d=float(q[1]), bend=float(q[2] * .001), sig=[float(max(.12, abs(s))) for s in q[3:6]], shift=[float(q[6]), float(q[7])],
               lo=[float(l[0] * s) for l, s in zip(lin, scale)], step=[float(l[1] * s) for l, s in zip(lin, scale)],
               miss=[float(np.sqrt(np.mean(res[i] ** 2)) / abs(l[1])) for i, l in zip(idx, lin)], slope=[float(max(abs(l[2]), abs(l[3])) / abs(l[1])) for l in lin])
    # what is left over near the line against away from it: a wrong shape shows up here
    near = np.abs(e) < 2.5
    out['near'] = [float(np.sqrt(np.mean(res[i][near[i]] ** 2)) / max(1e-6, np.sqrt(np.mean(res[i][~near[i]] ** 2)))) for i in idx]
    # how sure: from the Jacobian and what is left over
    try:
        cov = np.linalg.inv(best.jac.T @ best.jac) * (res @ res) / max(1, len(res) - 20)
        out['sure'] = [float(np.sqrt(cov[j, j])) for j in (3, 4, 5, 6, 7)]
    except np.linalg.LinAlgError:
        out['sure'] = [9.] * 5
    return out


def good(r, top=.9):
    """One clean edge, seen well by all three colours.  How sure the width must be is a share of the width: with one fixed limit (the first try) hardly
    any edge softer than 1.8 passed, and the corners would have looked sharper than they are."""
    hi = [l + max(0, s) for l, s in zip(r['lo'], r['step'])]
    return (max(hi) < top and min(r['step']) > 0 and all(s > .12 * h for s, h in zip(r['step'], hi)) and max(r['miss']) < .08 and max(r['slope']) < .35 and max(r['sig']) < 5
            and abs(r['d']) < 9 and all(u < max(.12, .2 * q) for u, q in zip(r['sure'], r['sig'])) and max(r['sure'][3:]) < .25 * max(.5, max(r['sig'])) and max(r['near']) < 1.8 and abs(r['bend']) < .02)


def look(v, c, step, most, seed=0):
    """Places with one straight strong edge, from the green photosites.  -> list of (row, column, angle, place, strength)"""
    g = np.where(c == 1, v, 0)
    k = np.array([[0, 1, 0], [1, 4, 1], [0, 1, 0]], np.float32)
    f = ndi.convolve(g, k) / np.maximum(ndi.convolve((c == 1).astype(np.float32), k), 1e-3)
    s = ndi.gaussian_filter(f, 1.5)
    gy, gx = np.gradient(s)
    H, W = v.shape
    e2 = gx * gx + gy * gy
    out = []
    for y in range(8, H - N - 8, step):
        for x in range(8, W - N - 8, step):
            sl = np.s_[y:y + N, x:x + N]
            m = s[y + N // 2 - 8:y + N // 2 + 8, x + N // 2 - 8:x + N // 2 + 8]
            if m.max() - m.min() < .03 or m.max() - m.min() < .15 * m.max():
                continue
            a, b = gx[sl], gy[sl]
            J = np.array([[(a * a).sum(), (a * b).sum()], [0, (b * b).sum()]])
            J[1, 0] = J[0, 1]
            w, V = np.linalg.eigh(J)
            if w[1] <= 0 or w[0] / w[1] > .05:
                continue
            n = V[:, 1]
            if (a * n[0] + b * n[1]).sum() < 0:
                n = -n                                                    # points to the bright side
            th = np.arctan2(n[1], n[0])
            q = e2[sl]
            d = float((q * (XX * n[0] + YY * n[1])).sum() / q.sum())
            if abs(d) > 7:
                continue
            out.append((y, x, th, d, float(w[1])))
    if len(out) > most:                                                   # drawn at random, not the strongest, so that no kind of edge is favoured
        pick = np.random.default_rng(seed).choice(len(out), most, replace=False)
        out = [out[i] for i in sorted(pick)]
    return out


def measure(v, c, step=24, most=MOST, middle=None, top=.9):
    """-> list of clean edges.  x, y: the edge's place from the middle of the photo, right and down, in photosites.  r: as a share of the half diagonal."""
    H, W = v.shape
    cy, cx = middle or ((H - 1) / 2, (W - 1) / 2)
    half, found = np.hypot(H, W) / 2, []
    for y, x, th, d, _ in look(v, c, step, most):
        # keep edges off the photosites' own rows, columns and diagonals, where the few red and blue ones see only a few distances
        a = np.degrees(th) % 90
        if a < 2.5 or a > 87.5 or abs(a - 45) < 1.5:
            continue
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            r = fit(v[y:y + N, x:x + N].astype(np.float64), c[y:y + N, x:x + N], th, d)
        if r is None or not good(r, top):
            continue
        n = np.array([np.cos(r['angle']), np.sin(r['angle'])])
        px, py = x + (N - 1) / 2 + r['d'] * n[0] - cx, y + (N - 1) / 2 + r['d'] * n[1] - cy
        rad = np.hypot(px, py)
        r.update(x=float(px), y=float(py), r=float(rad / half), out=float((px * n[0] + py * n[1]) / max(rad, 1)))       # out: 1 if the edge lies across the way out from the middle, 0 along it
        found.append(r)
    return found


def main():
    out = sys.argv[1]
    done = {json.loads(l)['file'] for l in open(out)} if os.path.exists(out) else set()
    for p in sys.argv[2:]:
        n = os.path.basename(p)
        if n in done:
            continue
        w = load(p)
        if w is None:
            print(n, 'colours filled in already, not measured'); continue
        e = measure(*w)
        with open(out, 'a') as f:
            f.write(json.dumps(dict(file=n, shape=w[0].shape, edges=[{k: ([round(z, 4) for z in x] if isinstance(x, list) else round(x, 5)) for k, x in r.items()} for r in e])) + '\n')
        print(n, len(e), 'clean edges', flush=True)


if __name__ == '__main__':
    main()

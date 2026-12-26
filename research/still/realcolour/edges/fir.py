#!/usr/bin/env python3
"""Step 2, method (i).  A straight linear filter from the shown picture to the photo, by least squares.

    python3 fir.py results-file FOLDER-OF-TILES name [name ...]

y = Y, RY, BY of the photo (colour mix and curve undone); x = Y, RY, BY of the shown picture, both in light.  Each y is fitted as the sum of three filters of 17 x 17 taps, one on each x.
Written in Y RY BY instead of R G B: the same family of filters, turned.  Both sides first go through the same weighting, which makes the leftover equally strong at every fineness (found in
a first round) and drops all that is coarser than .012 cycles a pixel, where light, moire and the phone's local contrast rule, and all finer than .38,
where the screen shows nothing of the picture, only its own pixels.  A little ridge (1e-3 of the mean strength of that x).

Read off:
  H(f)    the filter from x to the same y (Y to Y, RY to RY, BY to BY), as a wave response, its shift taken out, averaged over directions, 1 at the coarse end (.02 to .04)
  sigma   the Gaussian that fits: a x (Gaussian of that sigma, shifted) in place of the diagonal filter, the two cross filters left free, by least squares on the same weighted data
  held    the share of the weighted photo that the filters explain in tiles they were not fitted to (five parts), against the share the tiles' own noise would allow is not known; and how
          much of it a Gaussian does
--coded before the other words: the same on coded values (the sRGB curve put back on) instead of light.  Phones smear colour on coded values.
  noise   what is left in tiles of middling detail, as strength at each fineness: the spread a pixel would have if it were that rough at all finenesses, share of white
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy.optimize import minimize
import lib as L

R = 8
N = 2 * R + 1
T = L.T
FB = np.array([.02, .03, .04, .05, .06, .08, .10, .12, .14, .16, .18, .20, .22, .25, .28, .30])
EDGE = np.array([.015, .025, .035, .045, .055, .07, .09, .11, .13, .15, .17, .19, .21, .235, .265, .29, .31])
BIN = np.digitize(L.FR, EDGE) - 1
BIN[BIN >= len(FB)] = -1
TWICE = np.where((np.arange(T // 2 + 1) == 0) | (np.arange(T // 2 + 1) == T // 2), 1, 2)[None, :] * np.ones((T, 1))
FULL = float((L.WIN ** 2).sum())
ly, lx = np.mgrid[-R:R + 1, -R:R + 1]
SOFT = (1 - np.exp(-2 * (np.pi * 13 * L.FR) ** 2)) * np.clip((.38 - L.FR) / .08, 0, 1)            # drops the coarsest, and what is finer than a screen pixel of two photo pixels can show


CODED = False


def spectra(P, X):
    P, X = P.astype(np.float32), X.astype(np.float32)
    if CODED:
        P, X = L.number(P), L.number(X)
    f = lambda q: np.stack([np.fft.rfft2((q[..., k] - q[..., k].mean()) * L.WIN) for k in range(3)])
    return f(P @ L.TO.T) * SOFT, f(X @ L.TO.T) * SOFT


def ring(v, count=np.bincount(BIN[BIN >= 0], weights=TWICE[BIN >= 0], minlength=len(FB))):
    k = BIN >= 0
    return np.bincount(BIN[k], weights=(v * TWICE)[k], minlength=len(FB)) / count


def normal(FX, FY, w):
    """Sums for the least squares, tile by tile: A (3N^2 square) and b (3N^2 x 3), c (3)."""
    a = np.empty((3, 3, 4 * R + 1, 4 * R + 1))
    b = np.empty((3, 3, N, N))
    i4, i2 = np.arange(-2 * R, 2 * R + 1), np.arange(-R, R + 1)
    for i in range(3):
        for j in range(3):
            if j >= i:
                q = np.fft.irfft2(w * np.conj(FX[i]) * FX[j], (T, T))       # sum over places of x_i(p) x_j(p + d)
                a[i, j] = q[np.ix_(i4, i4)]
                a[j, i] = a[i, j][::-1, ::-1]
            q = np.fft.irfft2(w * np.conj(FX[i]) * FY[j], (T, T))           # x_i(p) y_j(p + d): the tap of x_i at shift d
            b[i, j] = q[np.ix_(i2, i2)]
    c = np.array([(w * np.abs(FY[j]) ** 2 * TWICE).sum() / T ** 2 for j in range(3)])
    return a, b, c


Yi, Xi = ly.ravel(), lx.ravel()
DY, DX = Yi[:, None] - Yi[None], Xi[:, None] - Xi[None]


def matrix(a):
    n = N * N
    A = np.empty((3 * n, 3 * n))
    for i in range(3):
        for j in range(3):
            A[i * n:(i + 1) * n, j * n:(j + 1) * n] = a[i, j][DY + 2 * R, DX + 2 * R]     # sum x_i(p - d1) x_j(p - d2) = r_ij(d1 - d2)
    return A


def solve(a, b, ridge=1e-3):
    n = N * N
    A = matrix(a)
    lam = np.concatenate([np.full(n, ridge * a[i, i, 2 * R, 2 * R]) for i in range(3)])
    B = np.concatenate([b[i].reshape(3, n) for i in range(3)], 1).T
    return np.linalg.solve(A + np.diag(lam), B), A, B                        # columns: Y RY BY of the photo


def response(h):
    """Taps (N x N) -> complex response on the tile's own waves."""
    e1, e2 = np.exp(-2j * np.pi * np.outer(L.fy[:, 0], np.arange(-R, R + 1))), np.exp(-2j * np.pi * np.outer(L.fx[0], np.arange(-R, R + 1)))
    return e1 @ h.reshape(N, N) @ e2.T


def bump(s, dy, dx):
    g = lambda d: np.exp(-(np.arange(-R, R + 1) - d) ** 2 / (2 * s * s))
    q = np.outer(g(dy), g(dx))
    return (q / q.sum()).ravel()


def gaussian(A, B, c, k, ridge=1e-3):
    """Best Gaussian for output k in place of its own filter, cross filters free.  -> sigma, shift, gain, leftover."""
    n = N * N
    own = np.arange(k * n, (k + 1) * n)
    oth = np.setdiff1d(np.arange(3 * n), own)
    d = np.diag(A)
    K = A[np.ix_(oth, oth)] + np.diag(ridge * d[oth])
    S1, s2 = np.linalg.solve(K, np.c_[A[np.ix_(oth, own)], B[oth, k]]), None
    Q = A[np.ix_(own, own)] - A[np.ix_(own, oth)] @ S1[:, :-1]
    q = B[own, k] - A[np.ix_(own, oth)] @ S1[:, -1]
    c0 = c[k] - B[oth, k] @ S1[:, -1]

    def left(p):
        g = bump(np.exp(p[0]), p[1], p[2])
        t, u = g @ Q @ g, g @ q
        return (c0 - u * u / t) / c[k]
    best = min((minimize(left, [np.log(s), 0, 0], method='Nelder-Mead', options=dict(xatol=1e-3, fatol=1e-8, maxiter=400)) for s in (.8, 1.8)), key=lambda r: r.fun)
    s, dy, dx = np.exp(best.x[0]), best.x[1], best.x[2]
    g = bump(s, dy, dx)
    return float(s), (float(dy), float(dx)), float(g @ q / (g @ Q @ g)), float(best.fun)


def slopes(s):
    """Taps of a Gaussian and of its two slopes: what a mix, a shift of one colour against another, or both, leak from one x into another y."""
    g = bump(s, 0, 0)
    return [g, g * Yi / s ** 2, g * Xi / s ** 2]


def tight(total, rounds=3):
    """The same with little freedom: each y is the Gaussian of its own x, plus from each other x that x's own Gaussian and its slopes.  -> per y: sigma, shift, leftover; and the 3 x 3 gains."""
    n = N * N
    sg = [1., 1.5, 1.5]
    AB = [(matrix(total[k][0]), np.concatenate([total[k][1][i].reshape(3, n) for i in range(3)], 1).T[:, k], total[k][2][k]) for k in range(3)]
    res = [None] * 3
    for _ in range(rounds):
        for k in range(3):
            A, B, c = AB[k]
            V = []
            for j in range(3):
                if j != k:
                    for q in slopes(sg[j]):
                        v = np.zeros(3 * n); v[j * n:(j + 1) * n] = q; V.append(v)
            V = np.array(V).T
            own = slice(k * n, (k + 1) * n)
            AV = A @ V
            VV, VB, VO = V.T @ AV, V.T @ B, AV[own]
            Ao, Bo = A[own, own], B[own]

            def fit(p):
                g = bump(np.exp(p[0]), p[1], p[2])
                M = np.empty((7, 7)); M[:6, :6] = VV; M[6, :6] = M[:6, 6] = g @ VO; M[6, 6] = g @ Ao @ g
                r = np.r_[VB, g @ Bo]
                b = np.linalg.solve(M + 1e-9 * np.diag(np.diag(M)), r)
                return b, (c - b @ r) / c
            best = min((minimize(lambda p: fit(p)[1], [np.log(s0), 0, 0], method='Nelder-Mead', options=dict(xatol=1e-3, fatol=1e-9, maxiter=300)) for s0 in ((sg[k],) if res[k] else (.7, 1.5, 2.5))), key=lambda r: r.fun)
            sg[k] = float(np.clip(np.exp(best.x[0]), .2, 6))
            res[k] = (sg[k], best.x[1:].tolist(), fit(best.x))
    G = np.zeros((3, 3))
    for k in range(3):
        b = res[k][2][0]
        o = [j for j in range(3) if j != k]
        G[k, k], G[k, o[0]], G[k, o[1]] = b[6], b[0], b[3]
    return [dict(sigma=res[k][0], shift=res[k][1], left=float(res[k][2][1])) for k in range(3)], G


def curve(h, Sxx):
    """The filter's response, shift out, rings averaged with the shown detail as weight."""
    H = response(h)
    k = (L.FR < .12) & (L.FR > .012)
    w = (Sxx * np.abs(H) * TWICE)[k]
    ang = np.angle(H)[k]
    A = -2 * np.pi * np.stack([L.fy[k], L.fx[k]], -1)
    d = np.linalg.lstsq(A * np.sqrt(w)[:, None], ang * np.sqrt(w), rcond=None)[0]
    G = np.real(H * np.exp(2j * np.pi * (L.fy * d[0] + L.fx * d[1])))
    v = ring(G * Sxx) / ring(Sxx)
    return v / v[:3].mean(), d


def work(path):
    z = np.load(path)
    kinds = z['kinds']
    F = [spectra(z['P'][i], z['X'][i]) for i in range(len(kinds))]
    fitting = [i for i in range(len(kinds)) if 'colour' in kinds[i] or 'edges' in kinds[i]]
    mid = [i for i in range(len(kinds)) if 'middling' in kinds[i]]
    w = [np.ones_like(L.FR) for _ in range(3)]
    H, W = z['size']
    # round 1 finds how strong the leftover is at each fineness, round 2 weighs by it.  Tiles with much detail do not drown the others: each is divided by its own leftover.
    own = np.ones((len(kinds), 3))
    for turn in range(2):
        sums = {}
        for k in range(3):
            sums[k] = {i: normal(*F[i][::-1], w[k] / own[i, k]) for i in fitting}
        total = {k: [sum(sums[k][i][j] for i in fitting) for j in range(3)] for k in range(3)}
        fit = {k: solve(total[k][0], total[k][1]) for k in range(3)}
        res = [[response(fit[k][0][i * N * N:(i + 1) * N * N, k]) for i in range(3)] for k in range(3)]
        miss = {i: [F[i][0][k] - sum(res[k][j] * F[i][1][j] for j in range(3)) for k in range(3)] for i in range(len(kinds))}
        left = {i: [np.abs(q) ** 2 for q in miss[i]] for i in miss}
        for k in range(3):
            r = np.array([ring(left[i][k] / own[i, k]) for i in fitting])
            med = np.exp(np.log(np.median(r, 0) + 1e-12))
            sm = np.interp(L.FR, FB, med)
            w[k] = 1 / sm
            for i in range(len(kinds)):
                own[i, k] = np.median(ring(left[i][k]) / med)
    main, G = tight(total)
    # how sure: the same without each fifth of the tiles
    parts = []
    if len(fitting) >= 10:
        for part in range(5):
            tr = [i for i in fitting if i not in fitting[part::5]]
            parts.append([q['sigma'] for q in tight({k: [sum(sums[k][i][j] for i in tr) for j in range(3)] for k in range(3)}, 2)[0]])
    parts = np.array(parts)
    out = dict(name=os.path.basename(path)[:-4], tiles=len(fitting), middling=len(mid), size=[int(H), int(W)])
    out['gains'] = np.round(G, 3).tolist()
    names = ('Y', 'RY', 'BY')
    # how the leftovers of the three go together, for the sum of bits: correlation at each fineness, middle of the middling tiles; and every tile's strength of shown detail and leftover
    out['together'] = {f'{names[a]} {names[b]}': [round(float(v), 2) for v in np.median([ring(np.real(miss[i][a] * np.conj(miss[i][b]))) / np.sqrt(ring(left[i][a]) * ring(left[i][b])) for i in (mid or fitting)], 0)]
                       for a, b in ((0, 1), (0, 2), (1, 2))}
    out['by_tile'] = [dict(kind=str(kinds[i]), Y=round(float(z['detail'][i][3]), 3), shown=[[float(f'{v:.3g}') for v in np.sqrt(ring(np.abs(F[i][1][k]) ** 2) / FULL)[[3, 6, 9, 11]]] for k in range(3)],
                           left=[[float(f'{v:.3g}') for v in np.sqrt(ring(left[i][k]) / FULL)[[3, 6, 9, 11]]] for k in range(3)]) for i in range(len(kinds))]
    for k, nm in enumerate(names):
        a, b, c = total[k]
        h, A, B = fit[k]
        Sxx = sum(np.abs(F[i][1][k]) ** 2 * w[k] / own[i, k] for i in fitting)
        cur, d = curve(h[k * N * N:(k + 1) * N * N, k], Sxx)
        sg = gaussian(A, B, c, k)
        # tiles it was not fitted to: five parts
        ex = eg = tot = 0.
        for part in range(5):
            test = fitting[part::5]
            if not test or len(fitting) < 10:
                continue
            tr = [sum(sums[k][i][j] for i in fitting if i not in test) for j in range(3)]
            hh, A2, B2 = solve(tr[0], tr[1])
            te = [sum(sums[k][i][j] for i in test) for j in range(3)]
            At = matrix(te[0]); Bt = np.concatenate([te[1][i].reshape(3, -1) for i in range(3)], 1).T
            q = hh[:, k]
            ex += 2 * q @ Bt[:, k] - q @ At @ q
            tot += te[2][k]
        # each tile by itself, the cross filters and the shift of the whole held: only sigma and gain
        out[nm] = dict(tight=round(main[k]['sigma'], 3), sure=round(float(np.sqrt(.8 * ((parts[:, k] - parts[:, k].mean()) ** 2).sum())), 3) if len(parts) else None, tight_shift=[round(v, 2) for v in main[k]['shift']], tight_left=round(main[k]['left'], 4), H=[round(float(v), 3) for v in cur], shift=[round(float(v), 2) for v in d], sigma=round(sg[0], 3), gain=round(sg[2], 3), taps_left=round(1 - float(h[:, k] @ (2 * B[:, k] - A @ h[:, k]) / c[k]), 4),
                       gauss_left=round(sg[3], 4), unseen_explained=round(float(ex / tot), 4) if tot else None,
                       shown=[round(float(v), 6) for v in np.sqrt(np.median([ring(np.abs(F[i][1][k]) ** 2) for i in fitting], 0) / FULL)],
                       noise=[round(float(v), 5) for v in np.sqrt(np.median([ring(left[i][k]) for i in (mid or fitting)], 0) / FULL)],
                       noise_colour_tiles=[round(float(v), 5) for v in np.sqrt(np.median([ring(left[i][k]) for i in fitting], 0) / FULL)])
    return out


if __name__ == '__main__':
    if sys.argv[1] == '--coded':
        CODED = True
        sys.argv.pop(1)
    o = open(sys.argv[1], 'a')
    for n in sys.argv[3:]:
        r = work(f'{sys.argv[2]}/{n}.npz')
        o.write(json.dumps(r) + '\n'); o.flush()
        print(f"{r['name']:<24} {r['tiles']:2d} {r['middling']:2d} | " + ' | '.join(f"{k} TIGHT {r[k]['tight']:.2f}+-{r[k]['sure'] or 0:.2f} free {r[k]['sigma']:.2f} g {r[k]['gain']:.2f} sh {r[k]['shift']} H {r[k]['H'][6]:.2f} {r[k]['H'][9]:.2f} {r[k]['H'][11]:.2f} left {r[k]['taps_left']:.3f}/{r[k]['gauss_left']:.3f} unseen {r[k]['unseen_explained']} noise {r[k]['noise'][3]:.3f} {r[k]['noise'][6]:.3f} {r[k]['noise'][11]:.3f}" for k in ('Y', 'RY', 'BY')), flush=True)

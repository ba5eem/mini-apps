#!/usr/bin/env python3
"""How much fine COLOUR detail does a photo of a screen keep?  Wave by wave, against the picture that was shown.

    python3 -I waves.py --out result.jsonl [--most 60] [--tile 256] photo.jpg shown.jpg [photo.jpg shown.jpg ...]

The photo is never resampled: every number is in the photo's own pixels.  Everything is in linear light, white = 1.
Y = .25 R + .6 G + .15 B.  Colour differences: R - Y and B - Y.

For each photo
  1. Tiles of 256 x 256, every 192 pixels.  Those whose SHOWN picture has own colour detail (choose.py) are taken, the
     strongest first; and as many with middling detail for the noise.
  2. The shown picture is moved, turned and stretched (six numbers) until it lies on the tile, on brightness.
  3. One curve for each colour of the photo and one 3 x 3 mix for the whole photo, from both pictures smoothed by 5
     pixels.  The photo is put through the curves.
  4. The fit is done again on all three colours at once, and the shown red and blue may each lie a little beside the
     green (stripes of the screen, colour fringes of the lens): two numbers each.
  5. For each ring of finenesses (cycles a pixel) the photo's red, green and blue are written as a sum of the shown
     red, green and blue, each times a number (H, 3 x 3), plus terms that let it differ across, down and slantwise.
     Least squares over all tiles together.  So detail of a colour difference that only follows the brightness is
     told apart from its own.  What is left over is "not explained".
  6. The mix is taken out: G(f) = H(coarsest)^-1 H(f), then written in Y, R - Y, B - Y.  G_YY, G_RR, G_BB are the share
     of each that comes through, the others are leaks.
Written out for each photo: H(f), what is left over in each tile, the curves, the shifts.  table.py makes the answers.
"""
import importlib.util, json, os, sys, time
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name):
    s = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


C, J, ST = load('choose'), load('jpeg'), load('steps')

EDGES = np.array([.012, .024, .036, .05, .065, .08, .10, .12, .14, .16, .18, .20, .225, .25, .28, .32, .36, .42])
MID = np.sqrt((EDGES[1:] ** 2 + EDGES[:-1] ** 2) / 2)
NR = len(MID)
YW = np.array([.25, .60, .15])
OPP = np.array([YW, [1 - .25, -.60, -.15], [-.25, -.60, 1 - .15]])             # R G B -> Y, R - Y, B - Y
UNOPP = np.linalg.inv(OPP)


class Grid:
    """What depends on the tile's size alone."""
    def __init__(s, T):
        s.T = T
        fy, fx = np.meshgrid(np.fft.fftfreq(T), np.fft.rfftfreq(T), indexing='ij')
        s.FR = np.hypot(fx, fy)
        s.ring = np.digitize(s.FR, EDGES) - 1
        s.ring[(s.FR < EDGES[0]) | (s.FR >= EDGES[-1])] = -1
        s.ring[:, 0][fy[:, 0] < 0] = -1                                      # waves that rfft lists twice
        t = np.arctan2(fy, fx)
        s.ang = np.stack([np.ones_like(t), 1j * np.cos(t), 1j * np.sin(t), np.cos(2 * t), np.sin(2 * t)])
        s.win = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
        s.norm = 1 / (s.win.astype(float) ** 2).sum()                        # |F|^2 x norm = power for each (cycle a pixel)^2
        w = np.hanning(T)
        s.few = (T * (w ** 4).sum() / (w ** 2).sum() ** 2) ** 2               # neighbours in the list are not independent: so many count as one
        s.at = [np.flatnonzero(s.ring.ravel() == k) for k in range(NR)]
        s.count = np.array([len(a) for a in s.at])
        s.yy, s.xx = np.mgrid[0:T, 0:T].astype(np.float64)
        s.U, s.V = (s.xx - T / 2 + .5) / (T / 2), (s.yy - T / 2 + .5) / (T / 2)


def shift_of(g, a, b):
    A, B = np.fft.rfft2((a - a.mean()) * g.win), np.fft.rfft2((b - b.mean()) * g.win)
    X = A * np.conj(B)
    X /= np.abs(X) + 1e-3 * np.abs(X).max() + 1e-12
    c = np.fft.irfft2(X * np.exp(-2 * (np.pi * 1.5 * g.FR) ** 2), (g.T, g.T))
    k = np.unravel_index(c.argmax(), c.shape)
    return [(q + g.T // 2) % g.T - g.T // 2 for q in k]


class Laid:
    """The shown picture round one tile, ready to be sampled between its pixels (spline, fifth order)."""
    PAD = 26

    def __init__(s, g, shown, y0, x0, dy, dx):
        s.g, T = g, g.T
        H, W, _ = shown.shape
        s.a, s.c = y0 - dy - s.PAD, x0 - dx - s.PAD
        b, d = s.a + T + 2 * s.PAD, s.c + T + 2 * s.PAD
        s.ok = s.a >= 0 and s.c >= 0 and b <= H and d <= W
        if s.ok:
            crop = shown[s.a:b, s.c:d]
            s.spl = [ndi.spline_filter(crop[..., k], order=5, output=np.float32, mode='mirror') for k in range(3)]
            s.sy = sum(w * q for w, q in zip(YW.astype(np.float32), s.spl))

    def where(s, p, e=(0, 0)):
        g = s.g
        return s.PAD + g.yy + p[0] + p[1] * g.U + p[2] * g.V + e[0], s.PAD + g.xx + p[3] + p[4] * g.U + p[5] * g.V + e[1]

    def y(s, p):
        return ndi.map_coordinates(s.sy, s.where(p), order=5, prefilter=False, mode='nearest').astype(np.float32)

    def rgb(s, p, er=(0, 0), eb=(0, 0)):
        return [ndi.map_coordinates(q, s.where(p, e), order=5, prefilter=False, mode='nearest').astype(np.float32) for q, e in zip(s.spl, (er, (0, 0), eb))]


def solve(J, r):
    A = J.T @ J
    return np.linalg.lstsq(A + 1e-9 * np.eye(len(A)) * np.trace(A) / len(A), J.T @ r, rcond=None)[0]


def lie_on_brightness(g, Y, laid, p, soft, rounds=12):
    y = ndi.gaussian_filter(Y, soft)[8:-8, 8:-8].ravel()
    U, V = g.U, g.V
    for _ in range(rounds):
        x = ndi.gaussian_filter(laid.y(p), soft)
        gy, gx = np.gradient(x)
        J = np.stack([gy, gy * U, gy * V, gx, gx * U, gx * V, x, np.ones_like(x), U, V], -1)[8:-8, 8:-8].reshape(-1, 10)
        s = solve(J, y)
        step = s[:6] / (s[6] if abs(s[6]) > 1e-3 else 1e-3)
        p = p + np.clip(step, -3, 3)
        if np.abs(p).max() > 20:
            return None
        if np.abs(step).max() < 3e-3:
            break
    return p


def lie_on_colours(g, P, laid, p, er, eb, M, soft=1.3, rounds=8):
    """All three colours at once; M is the photo's mix.  Free as well: a gain for the tile and an offset and slope for each colour."""
    U, V = g.U, g.V
    cut = (slice(8, -8, 2), slice(8, -8, 2))                                 # smoothed by 3 pixels: every second one says it all
    y = [ndi.gaussian_filter(P[..., c], soft)[cut].ravel() for c in range(3)]
    n = len(y[0]); one = np.ones(n); u, v = U[cut].ravel(), V[cut].ravel()
    w = np.array([.7, 1, .5])
    for _ in range(rounds):
        x = [ndi.gaussian_filter(q, soft) for q in laid.rgb(p, er, eb)]
        gr = [np.gradient(q) for q in x]
        x = [q[cut].ravel() for q in x]; gr = [(a[cut].ravel(), b[cut].ravel()) for a, b in gr]
        A = np.zeros((20, 20)); B = np.zeros(20)
        for c in range(3):
            gy, gx = [sum(M[c, k] * gr[k][i] for k in range(3)) for i in (0, 1)]
            J = np.zeros((n, 20))
            J[:, 0], J[:, 1], J[:, 2], J[:, 3], J[:, 4], J[:, 5] = gy, gy * u, gy * v, gx, gx * u, gx * v
            J[:, 6], J[:, 7] = M[c, 0] * gr[0][0], M[c, 0] * gr[0][1]
            J[:, 8], J[:, 9] = M[c, 2] * gr[2][0], M[c, 2] * gr[2][1]
            J[:, 10] = sum(M[c, k] * x[k] for k in range(3))
            J[:, 11 + 3 * c], J[:, 12 + 3 * c], J[:, 13 + 3 * c] = one, u, v
            A += w[c] * J.T @ J; B += w[c] * J.T @ y[c]
        s = np.linalg.lstsq(A + 1e-9 * np.eye(20) * np.trace(A) / 20, B, rcond=None)[0]
        q = np.clip(s[:10] / (s[10] if abs(s[10]) > 1e-3 else 1e-3), -1, 1)
        p, er, eb = p + q[:6], er + q[6:8], eb + q[8:10]
        if np.abs(p).max() > 22 or max(np.abs(er).max(), np.abs(eb).max()) > 4:
            return None
        if np.abs(q).max() < 3e-3:
            break
    return p, er, eb


def curves(pp, ss):
    """The photo's tone curve for each colour and its 3 x 3 mix, from smoothed pairs.  pp, ss: n x 3.
    -> for each colour the two numbers of g(v) = v^e (1 + a v) / (1 + a), and M so that g(photo) = M shown + offset."""
    X = np.concatenate([ss, np.ones((len(ss), 1))], 1)
    Q, _ = np.linalg.qr(X)
    out = []
    for c in range(3):
        v = np.clip(pp[:, c], 1e-5, None)
        best = None
        for e in np.arange(.5, 1.81, .05):
            ve = v ** e
            for a in np.arange(-.6, 3.01, .15):
                q = ve * (1 + a * v) / (1 + a)
                q = q - q.mean()
                m = 1 - ((Q.T @ q) ** 2).sum() / (q @ q) + 2e-4 * (a * a + (e - 1) ** 2)
                if best is None or m < best[0]:
                    best = (m, float(e), float(a))
        out.append(best)
    G = np.stack([bend(pp[:, c], out[c][1:]) for c in range(3)], -1)
    M = np.linalg.lstsq(X, G, rcond=None)[0]
    return [o[1:] for o in out], M[:3].T, M[3], [float(1 - o[0]) for o in out]


def bend(v, ea):
    e, a = ea
    return np.clip(v, 1e-6, None) ** e * (1 + a * v) / (1 + a)


NREG = 21                                                                     # Y, R - Y, B - Y, each with five ways to depend on the direction, and six helpers
YS, OS = [0, 3, 6, 9, 12, 15, 16, 17, 18, 19, 20], [1, 2, 4, 5, 7, 8, 10, 11, 13, 14]


def equations(g, P, X):
    """The sums least squares needs, ring by ring.  P: photo tile (T, T, 3), X: list of 3 shown colours.
    The six helpers are the fine detail of the brightness times the local colour (Y, R - Y and B - Y smoothed by 5 and by 2 pixels).  A tone curve that is a little wrong, and a phone that
    smooths colour in numbers and not in light, both make fine colour detail that is only brightness detail times the local colour.  The helpers take it off both pictures."""
    O = [sum(OPP[i, k] * X[k] for k in range(3)) for i in range(3)]
    X = list(O)
    for s in (5, 2):
        low = [ndi.gaussian_filter(q, s) for q in O]
        X += [(O[0] - low[0]) * (q - q.mean()) for q in low]
    FP = [np.fft.rfft2((P[..., c] - P[..., c].mean()) * g.win).ravel() for c in range(3)]
    FX = [np.fft.rfft2((q - q.mean()) * g.win).ravel() for q in X]
    ang = g.ang.reshape(5, -1)
    A, B, D = np.zeros((NR, NREG, NREG)), np.zeros((NR, NREG, 3)), np.zeros((NR, 3, 3))
    for k, at in enumerate(g.at):
        u = np.concatenate([np.concatenate([a[at] * f[at] for a in ang for f in FX[:3]]), np.concatenate([f[at] for f in FX[3:]])]).reshape(NREG, -1)
        f = np.stack([q[at] for q in FP])
        A[k] = np.real(u.conj() @ u.T) * g.norm
        B[k] = np.real(u.conj() @ f.T) * g.norm
        D[k] = np.real(f.conj() @ f.T) * g.norm
    return A, B, D


def unbender(ab):
    v = np.linspace(0, 1.3, 4001) ** 2
    tab = [bend(v, q) for q in ab]
    return lambda c, y: np.interp(y, tab[c], v)


def ls(a, b, tiny=1e-6):
    """Least squares with each regressor brought to the same size first."""
    d = 1 / np.sqrt(np.maximum(np.diag(a), 1e-30))
    n = len(a)
    return d[:, None] * np.linalg.solve(a * d[:, None] * d[None] + tiny * np.eye(n), d[:, None] * b)


def left(g, A, B, D):
    """What the shown picture does not explain, as a 3 x 3 table of power for each ring: for each (cycle a pixel)^2."""
    N = np.full((NR, 3, 3), np.nan)
    for k in range(NR):
        free = 2 * g.count[k] / g.few
        use = list(range(NREG)) if free > 3 * NREG else [0, 1, 2]
        a, b = A[k][np.ix_(use, use)], B[k][use]
        h = ls(a, b)
        r = D[k] - b.T @ h - h.T @ b + h.T @ a @ h
        N[k] = r / g.count[k] / max(.2, 1 - len(use) / free)
    return N


def measure(photo, shown, T=256, step=192, most=60, planes=None):
    g = Grid(T)
    H, W, _ = photo.shape
    s = C.spots(shown, step) if T == 256 else [r[:4] + (r[4], r[5]) for r in C.spots(shown, step) if r[4] + T <= H and r[5] + T <= W]
    s = np.array(s)
    own = np.sqrt(s[:, 0] * s[:, 1])
    free = s[:, 3] < .10
    colour = [i for i in np.argsort(-own) if own[i] >= .01 and free[i]][:most]
    if len(colour) < 20:
        colour = [i for i in np.argsort(-own) if free[i]][:20]
    middling = [i for i in np.flatnonzero(free & (s[:, 2] >= .02) & (s[:, 2] <= .08))]
    middling = [middling[i] for i in np.random.default_rng(1).permutation(len(middling))][:most // 2]
    todo = {i: 'c' for i in colour}
    for i in middling:
        todo[i] = todo.get(i, '') + 'm'
    tiles = []
    for i, kind in todo.items():
        y0, x0 = int(s[i, 4]), int(s[i, 5])
        P = photo[y0:y0 + T, x0:x0 + T]
        Y, X = P @ YW.astype(np.float32), shown[y0:y0 + T, x0:x0 + T] @ YW.astype(np.float32)
        if Y.std() < .005:
            continue
        dy, dx = shift_of(g, Y, X)
        if abs(dy) > 60 or abs(dx) > 60:
            continue
        laid = Laid(g, shown, y0, x0, dy, dx)
        if not laid.ok:
            continue
        p = np.zeros(6)
        for soft in (4, 2, 1.2):
            p = lie_on_brightness(g, Y, laid, p, soft)
            if p is None:
                break
        if p is None:
            continue
        x = laid.y(p)
        FY, FX = np.fft.rfft2((Y - Y.mean()) * g.win), np.fft.rfft2((x - x.mean()) * g.win)
        co = []
        for lo, hi in ((.03, .11), (.11, .21)):
            v = []
            for k in range(NR):
                if lo <= MID[k] < hi:
                    a, b = FY.ravel()[g.at[k]], FX.ravel()[g.at[k]]
                    v.append(np.real((a * b.conj()).sum()) ** 2 / ((np.abs(a) ** 2).sum() * (np.abs(b) ** 2).sum()))
            co.append(np.mean(v))
        if co[0] < .80 or co[1] < .20:                                       # brightness alone decides whether a tile is used, as in ../../real/softness.py
            continue
        rgb = laid.rgb(p)
        sm = lambda q: ndi.gaussian_filter(q, 5)[16:-16:12, 16:-16:12].ravel()
        tiles.append(dict(kind=kind, y=y0, x=x0, p=p, laid=laid, own=float(own[i]), detail=float(s[i, 2]), co=co,
                          pp=np.stack([sm(P[..., c]) for c in range(3)], -1), ss=np.stack([sm(q) for q in rgb], -1)))
    if len(tiles) < 8:
        return dict(tiles=len(tiles), tried=len(todo))
    pp, ss = [np.concatenate([t[k] for t in tiles]) for k in ('pp', 'ss')]
    ab, M, off, r2 = curves(pp, ss)
    out = []
    for t in tiles:
        P = photo[t['y']:t['y'] + T, t['x']:t['x'] + T]
        P = np.stack([bend(P[..., c], ab[c]) for c in range(3)], -1).astype(np.float32)
        r = lie_on_colours(g, P, t['laid'], t['p'], np.zeros(2), np.zeros(2), M, soft=3)
        t['laid_ok'] = r is not None
        if r is None:
            continue
        p, er, eb = r
        X = t['laid'].rgb(p, er, eb)
        t['laid'] = None
        A, B, D = equations(g, P, X)
        t.update(A=A, B=B, D=D, N=left(g, A, B, D), er=er, eb=eb, p=p, level=float(np.mean(P @ YW)))
        if planes and T == 256:
            t.update(P=P, X=X)
        out.append(t)
    steps = None
    if planes:
        cs, ms = [[t for t in out if k in t['kind']] for k in 'cm']
        steps = ST.run(cs, ST.whole(*planes), unbender(ab), M, planes[1], quiet=ms)
        for t in out:
            del t['P'], t['X']
    return dict(tiles=len(out), tried=len(todo), curve=[list(map(float, q)) for q in ab], M=M.tolist(), fit=r2, data=out, grid=g, steps=steps)


def pool(ts, g):
    """H(f) over tiles, from shown Y, R - Y, B - Y to the photo's red, green, blue.
    Each tile counts by how little is left over in it (all three colours, 0.05 to 0.25).
    What the colour differences do is taken from INSIDE each tile, after everything that follows from that tile's own brightness (and brightness times local colour) is taken off.
    What the brightness does is taken after that."""
    band = (MID > .05) & (MID < .25)
    w = np.array([1 / np.trace(t['N'][band].mean(0)) for t in ts])
    w = np.minimum(w, np.median(w) * 4)
    Hs, ny = np.zeros((NR, 3, 3)), len(YS)
    for k in range(NR):
        Aoo, Bo, Ayy, By = np.zeros((10, 10)), np.zeros((10, 3)), np.zeros((5, 5)), np.zeros((5, 3))
        for c, t in zip(w, ts):
            A, B = t['A'][k], t['B'][k]
            yo = A[np.ix_(YS, OS)]
            K = ls(A[np.ix_(YS, YS)], np.concatenate([yo, B[YS]], 1))
            Aoo += c * (A[np.ix_(OS, OS)] - yo.T @ K[:, :10]); Bo += c * (B[OS] - yo.T @ K[:, 10:])
        ho = ls(Aoo, Bo)
        for c, t in zip(w, ts):
            A, B = t['A'][k], t['B'][k]
            Ayy += c * A[np.ix_(YS[:5], YS[:5])]; By += c * (B[YS[:5]] - A[np.ix_(YS[:5], OS)] @ ho)
        hy = ls(Ayy, By)
        Hs[k] = np.stack([hy[0], ho[0], ho[1]], -1)
    return Hs, w


def unmixed(Hs, coarse=2):
    """G(f) in Y, R - Y, B - Y after taking out the mix found in the coarsest rings.  Also the mix, shown red green blue -> photo's."""
    M = Hs[:coarse].mean(0)
    return np.stack([np.linalg.solve(M, h) for h in Hs]), M @ OPP


TOP = (.30, .20, .20)


def gauss(f, s):
    return np.exp(-2 * (np.pi * s * f) ** 2)


def sigma(h, top=.30, low=.015, err=None):                                  # colour is fitted to .20 only: the sets' files keep colour at half size
    """The Gaussian that fits best, its height free.  err: how unsure each ring is."""
    use = (MID > low) & (MID < top)
    f, h = MID[use], h[use]
    w = 1 / (.03 ** 2 + (err[use] ** 2 if err is not None else 0))
    best = None
    for s in np.arange(0, 6.001, .02):
        m = gauss(f, s)
        a = (w * m * h).sum() / (w * m * m).sum()
        e = (w * (h - a * m) ** 2).sum()
        if best is None or e < best[0]:
            best = (e, s, a)
    return float(best[1]), float(best[2])


def summary(r, n_boot=24, seed=0):
    """Numbers for one photo, with how unsure they are from drawing its tiles again."""
    ts = [t for t in r['data'] if 'c' in t['kind']]
    g = r['grid']
    Hs, _ = pool(ts, g)
    G, M = unmixed(Hs)
    rng = np.random.default_rng(seed)
    many = np.stack([unmixed(pool([ts[i] for i in rng.integers(0, len(ts), len(ts))], g)[0])[0] for _ in range(n_boot)])
    err = many.std(0)
    s = {n: sigma(G[:, k, k], TOP[k], err=err[:, k, k])[0] for k, n in enumerate(('Y', 'RY', 'BY'))}
    serr = {n: float(np.std([sigma(m[:, k, k], TOP[k], err=err[:, k, k])[0] for m in many])) for k, n in enumerate(('Y', 'RY', 'BY'))}
    rel = {}
    for k, n in ((1, 'RY'), (2, 'BY')):                                       # the extra smoothing of colour over brightness
        q = G[:, k, k] / np.maximum(G[:, 0, 0], .05)
        e = np.std(many[:, :, k, k] / np.maximum(many[:, :, 0, 0], .05), 0)
        rel[n] = sigma(q, TOP[k], err=e)[0]
    mid = [t for t in r['data'] if 'm' in t['kind']] or r['data']
    Minv = np.linalg.inv(M)
    def seen(ts):
        N = np.median([[OPP @ Minv @ n @ Minv.T @ OPP.T for n in t['N']] for t in ts], 0)
        return N
    return dict(tiles=len(ts), middling=len(mid), G=np.round(G, 4).tolist(), err=np.round([[e[k, k] for k in range(3)] for e in err], 4).tolist(), sigma=s, sigma_err=serr, extra=rel,
            N=[[[float(f'{v:.3e}') for v in row] for row in m] for m in seen(mid)], steps=r['steps'], H=np.round(Hs, 5).tolist(), M=np.round(M, 4).tolist(), curve=r['curve'], fit=r['fit'],
                red_beside=np.median([t['er'] for t in ts], 0).tolist(), blue_beside=np.median([t['eb'] for t in ts], 0).tolist(),
                each=[dict(y=t['y'], x=t['x'], kind=t['kind'], own=t['own'], detail=t['detail'], level=t['level'], er=t['er'].tolist(), eb=t['eb'].tolist(),
                           N=[[float(f'{v:.2e}') for v in np.diag(OPP @ Minv @ n @ Minv.T @ OPP.T)] for n in t['N']],
                           S=[[float(f'{v:.2e}') for v in np.diag(a[:3, :3] / c)] for a, c in zip(t['A'], g.count)]) for t in r['data']])


def steps_line(s):
    if not s:
        return ''
    return '  in steps: ' + ' '.join(f"{n} {s[n]['sigma']:.2f} (+-{s[n]['sigma_err']:.2f})" for n in ('Cb', 'Cr')) + ' h ' + ' | '.join(' '.join(f'{v:.2f}' for v in s[n]['h']) for n in ('Cb', 'Cr'))


def line(q):
    at = lambda k: ' '.join(f'{np.interp(f, MID, np.array(q["G"])[:, k, k]):.2f}' for f in (.05, .1, .15, .2, .25, .3))
    return (f"{q['photo']:<16} tiles {q['tiles']:3d}  sigma Y {q['sigma']['Y']:.2f} R-Y {q['sigma']['RY']:.2f} (+-{q['sigma_err']['RY']:.2f}) B-Y {q['sigma']['BY']:.2f} (+-{q['sigma_err']['BY']:.2f})  extra {q['extra']['RY']:.2f} {q['extra']['BY']:.2f}"
            + steps_line(q['steps']) + f" | Y {at(0)} | R-Y {at(1)} | B-Y {at(2)} | red beside {np.round(q['red_beside'], 2)} blue {np.round(q['blue_beside'], 2)} | fit {np.round(q['fit'], 3)}")


if __name__ == '__main__':
    a, out, most, T, files = sys.argv[1:], None, 60, 256, []
    while a:
        k = a.pop(0)
        if k == '--out': out = a.pop(0)
        elif k == '--most': most = int(a.pop(0))
        elif k == '--tile': T = int(a.pop(0))
        else: files.append(k)
    for ph, sh in zip(files[::2], files[1::2]):
        t0 = time.time()
        r = measure(J.light(ph), J.light(sh, True), T=T, most=most, planes=J.planes(ph))
        name = ph.split('/')[-1].replace('train_train_', '').replace('_moire.jpg', '').replace('_m.jpg', '')
        if 'data' not in r:
            print(f"{name}: only {r['tiles']} of {r['tried']} tiles agree", flush=True); q = dict(photo=name, tiles=r['tiles'], tried=r['tried'])
        else:
            q = dict(photo=name, tried=r['tried'], **summary(r))
            print(line(q) + f' | {time.time() - t0:.0f} s', flush=True)
        if out:
            open(out, 'a').write(json.dumps(q) + '\n')

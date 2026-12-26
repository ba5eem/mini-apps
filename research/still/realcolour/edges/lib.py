#!/usr/bin/env python3
"""Shared parts: loading, laying the shown picture on the photo tile by tile, and undoing the photo's colour mix and tone curve.

Words used here.  "Photo": the phone's photo of the screen.  "Shown": the picture that was on the screen, as its makers laid it over the photo.  All lengths are pixels of the photo.
Light: sRGB undone.  Y = .25 R + .6 G + .15 B.  RY = R - Y, BY = B - Y.  1 is white of the shown picture.
"""
import numpy as np
from scipy import ndimage as ndi

T = 256
W3 = np.array([.25, .6, .15], np.float32)
TO = np.array([W3, np.array([1, 0, 0]) - W3, np.array([0, 0, 1]) - W3], np.float32)      # R G B -> Y RY BY
BACK = np.linalg.inv(TO)
fy, fx = np.meshgrid(np.fft.fftfreq(T), np.fft.rfftfreq(T), indexing='ij')
FR = np.hypot(fx, fy)
WIN = np.outer(np.hanning(T), np.hanning(T)).astype(np.float32)
yy, xx = np.mgrid[0:T, 0:T].astype(np.float64)
U, V = (xx - T / 2 + .5) / (T / 2), (yy - T / 2 + .5) / (T / 2)
TERMS = [np.ones_like(U), U, V, U * U, U * V, V * V]
PAD = 72


def light(path):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    v = np.asarray(Image.open(path).convert('RGB'))
    t = np.arange(256) / 255
    t = np.where(t <= .04045, t / 12.92, ((t + .055) / 1.055) ** 2.4).astype(np.float32)
    return t[v]


def number(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)


class Bed:
    """The shown picture round one tile, ready to be sampled between its pixels."""
    def __init__(s, shown, y0, x0):
        H, W = shown.shape[:2]
        s.a, s.c = max(0, y0 - PAD), max(0, x0 - PAD)
        b, d = min(H, y0 + T + PAD), min(W, x0 + T + PAD)
        s.y0, s.x0 = y0, x0
        crop = shown[s.a:b, s.c:d]
        s.size = crop.shape[:2]
        s.rgb = [ndi.spline_filter(crop[..., k], order=5, output=np.float32) for k in range(3)]
        s.y = ndi.spline_filter(crop @ W3, order=3, output=np.float32)           # third order is enough for laying

    def where(s, p, more=None):
        Y = s.y0 - s.a + yy + sum(q * t for q, t in zip(p[:6], TERMS))
        X = s.x0 - s.c + xx + sum(q * t for q, t in zip(p[6:], TERMS))
        if more is not None:
            Y, X = Y + more[0], X + more[1]
        if Y.min() < 3 or X.min() < 3 or Y.max() > s.size[0] - 4 or X.max() > s.size[1] - 4:
            return None
        return [Y, X]

    def lay(s, p, what='y', more=None):
        at = s.where(p, more)
        if at is None:
            return None
        f = lambda q, o: ndi.map_coordinates(q, at, order=o, prefilter=False, mode='nearest', output=np.float32)
        return f(s.y, 3) if what == 'y' else np.stack([f(q, 5) for q in s.rgb], -1)


def whole_shift(a, b):
    """Whole-pixel shift that lays b on a."""
    A, B = np.fft.rfft2((a - a.mean()) * WIN), np.fft.rfft2((b - b.mean()) * WIN)
    C = A * np.conj(B)
    C /= np.abs(C) + 1e-3 * np.abs(C).max() + 1e-12
    c = np.fft.irfft2(C * np.exp(-2 * (np.pi * 1.5 * FR) ** 2), (T, T))
    k = np.unravel_index(c.argmax(), c.shape)
    return [(q + T // 2) % T - T // 2 for q in k]


def lie(P, bed, p, soft, extra, terms, rounds=10, enough=3e-3):
    """Moves, turns, stretches (terms = 3) and bends (terms = 6) the shown picture until it lies on the photo's tile P (brightness).  A plane of light added and one gain are fitted along with it."""
    y = ndi.gaussian_filter(P, soft)[8:-8, 8:-8].ravel()
    n = terms
    for _ in range(rounds):
        X = bed.lay(p)
        if X is None:
            return None
        x = ndi.gaussian_filter(X, np.hypot(soft, extra))
        gy, gx = np.gradient(x)
        J = np.stack([gy * t for t in TERMS[:n]] + [gx * t for t in TERMS[:n]] + [x, x * U, x * V, np.ones_like(x), U, V], -1)[8:-8, 8:-8].reshape(-1, 2 * n + 6)
        J = J.astype(np.float32)
        A = (J.T @ J).astype(np.float64)
        s = np.linalg.solve(A + 1e-7 * np.diag(np.diag(A)) + 1e-9 * np.eye(len(A)), J.T @ y)
        g = s[2 * n] if s[2 * n] > .05 else .05
        step = np.clip(s[:2 * n] / g, -2, 2)
        p = p.copy()
        p[:n] += step[:n]
        p[6:6 + n] += step[n:]
        if np.abs(step).max() < enough:
            break
    return p


def ripple(P, bed, p, width=16, rounds=4, soft=1.5, extra=.8, loose=.5):
    """What is left of the misfit, place by place: a smooth field of small shifts (the makers laid the picture with a dense flow, which ripples).  Lucas and Kanade's way, with a
    window of sigma `width`.  loose: how far (pixels) a shift is believed to go when the tile says nothing about it."""
    y = ndi.gaussian_filter(P, soft)
    B = 4                                                                              # the slow parts are worked out on blocks of 4 x 4
    small = lambda q: q.reshape(T // B, B, T // B, B).mean((1, 3))
    g = lambda q: ndi.gaussian_filter(q, width / B, mode='nearest')
    h = lambda q: ndi.gaussian_filter(q, 2 * width / B, mode='nearest')                # gain and level, place by place, twice as wide
    at = np.clip((np.arange(T) + .5) / B - .5, 0, T // B - 1)
    k0, f = np.floor(at).astype(int), at - np.floor(at)
    k1 = np.minimum(k0 + 1, T // B - 1)

    def big(q):
        q = q[k0] * (1 - f)[:, None] + q[k1] * f[:, None]
        return q[:, k0] * (1 - f) + q[:, k1] * f
    field = np.zeros((2, T // B, T // B))
    for _ in range(rounds):
        X = bed.lay(p, more=[big(q) for q in field])
        if X is None:
            return None
        x = ndi.gaussian_filter(X, np.hypot(soft, extra))
        mx, my = h(small(x)), h(small(y))
        k = np.clip((h(small(x * y)) - mx * my) / (h(small(x * x)) - mx * mx + 1e-6), .1, 10)
        gy, gx = np.gradient(x)
        e = y - big(my) - big(k) * (x - big(mx))
        n = g(small(e * e))
        a, b, c = [k * k * g(small(q)) for q in (gy * gy, gy * gx, gx * gx)]
        r = n / (4 * np.pi * width ** 2 / 20) / loose ** 2 + 1e-9                       # 20: neighbouring pixels of the softened tile are not independent
        a, c = a + r, c + r
        u, v = k * g(small(gy * e)) - r * field[0], k * g(small(gx * e)) - r * field[1]
        D = a * c - b * b
        step = [(c * u - b * v) / D, (a * v - b * u) / D]
        field = np.clip(field + np.stack([ndi.gaussian_filter(np.clip(q, -1, 1), width / 2 / B, mode='nearest') for q in step]), -3, 3)
    return np.stack([big(q) for q in field])


def agree(a, b):
    a, b = [np.fft.rfft2((q - q.mean()) * WIN) for q in (a, b)]
    return [float(np.real(a * np.conj(b))[k].sum() / np.sqrt((np.abs(a[k]) ** 2).sum() * (np.abs(b[k]) ** 2).sum() + 1e-30)) for k in ((FR > .02) & (FR < .08), (FR > .08) & (FR < .18))]


def spots(shown, step=128):
    """Every tile's detail in the shown picture between .04 and .2 cycles a pixel: (y0, x0, Y, RY, BY, mean of Y), as shares of white (root mean square)."""
    H, W = shown.shape[:2]
    out = []
    band = (FR > .04) & (FR < .2)
    full = (WIN ** 2).mean()
    for y0 in range(16, H - T - 15, step):
        for x0 in range(16, W - T - 15, step):
            q = shown[y0:y0 + T, x0:x0 + T] @ TO.T
            m = q.mean((0, 1))
            e = [np.sqrt(2 * (np.abs(np.fft.rfft2((q[..., k] - m[k]) * WIN)) ** 2)[band].sum() / full) / T ** 2 for k in range(3)]
            out.append((y0, x0, *e, m[0]))
    return np.array(out)


def pick(S, by, most, apart=192):
    """The tiles with the highest `by`, none nearer to another than `apart` both ways."""
    got = []
    for i in np.argsort(-by):
        if not np.isfinite(by[i]):
            break
        if all(max(abs(S[i, 0] - S[j, 0]), abs(S[i, 1] - S[j, 1])) >= apart for j in got):
            got.append(i)
            if len(got) == most:
                break
    return got


def tile(photo, shown, y0, x0, width=16):
    """-> the photo's tile and the shown picture laid on it, both R G B in light, and how well they agree in brightness (coarse, fine), and the bend that was needed."""
    P = photo[y0:y0 + T, x0:x0 + T]
    Py = P @ W3
    bed = Bed(shown, y0, x0)
    flat = bed.lay(np.zeros(12))
    if flat is None or Py.std() < .003:
        return None
    dy, dx = whole_shift(Py, flat)
    if max(abs(dy), abs(dx)) > 45:
        return None
    p = np.zeros(12)
    p[0], p[6] = -dy, -dx
    for soft, extra, terms, r, enough in ((4, 0, 3, 12, .05), (2, .5, 3, 8, .02), (1.5, .8, 6, 10, .005)):
        p = lie(Py, bed, p, soft, extra, terms, r, enough)
        if p is None or np.abs(p).max() > 60:
            return None
    X = bed.lay(p, 'rgb')
    if X is None:
        return None
    c, size = agree(Py, X @ W3), 0.
    if width:                                                   # the small shifts are used only where they clearly help
        more = ripple(Py, bed, p, width)
        Z = None if more is None else bed.lay(p, 'rgb', more)
        if Z is not None:
            d = agree(Py, Z @ W3)
            if d[1] > c[1] + .015:
                X, c, size = Z, d, float(np.sqrt((more ** 2).sum(0).mean()))
    return P, X, c, size


class Mix:
    """The photo's own colours and tone curve, undone.  Found on softened samples (Gaussian of 8 pixels) of the tiles:
         curve^-1(photo) = M shown + o       one curve for the three colours, M 3 x 3
    in turns: the curve as medians in bins made to rise, then M and o by least squares with the far-off samples let go, M held a little to "no mix".  use() gives the photo in the shown picture's terms."""
    def __init__(s, tiles, sigma=8, step=16):
        soft = lambda q: np.stack([ndi.gaussian_filter(q[..., k], sigma)[8:-8:step, 8:-8:step].ravel() for k in range(3)], -1)
        p, x = [np.concatenate([soft(t[i]) for t in tiles]).astype(np.float64) for i in (0, 1)]
        one = np.c_[x, np.ones(len(x))]
        w = np.ones(len(x))
        z = p.copy()
        s.at, s.to = np.array([0., 1.]), np.array([0., 1.])
        for r in range(12):
            A = one * w[:, None]
            n = 1e-3 * (w ** 2).sum()                       # as strong as colours that differ by .03 of white: in a grey picture the mix cannot be seen
            B = np.linalg.solve(A.T @ A + n * np.diag([1, 1, 1, 0]), A.T @ (z * w[:, None]) + n * np.vstack([np.eye(3), np.zeros(3)]) * (z.std() / x.std()))
            u = one @ B
            e = np.sqrt(((z - u) ** 2).sum(1))
            w = 1 / (1 + (e / (1.5 * np.median(e) + 1e-9)) ** 2)
            if r == 11:
                break
            a, b = u.ravel(), p.ravel()
            q = np.unique(np.quantile(b, np.linspace(.005, .995, 14)))
            k = np.digitize(b, q)
            at = np.array([np.median(b[k == i]) for i in range(len(q) + 1) if (k == i).sum() > 20])
            to = np.array([np.median(a[k == i]) for i in range(len(q) + 1) if (k == i).sum() > 20])
            to = np.maximum.accumulate(to + 1e-4 * np.arange(len(to)))
            to = .5 * to + .5 * np.interp(at, s.at, s.to, )
            # the scale is free between curve and M: hold it so that the curve is the identity on average
            g = np.polyfit(at, to, 1)
            to = (to - g[1]) / max(g[0], 1e-3)
            s.at, s.to = at, to
            z = s.curve(p)
        s.M, s.o = B[:3].T, B[3]
        s.left = float(np.sqrt(np.average(((z - u) ** 2).sum(1) / 3, weights=w)))
        s.inv = np.linalg.inv(s.M)

    def curve(s, v):
        a, t = s.at, s.to
        out = np.interp(v, a, t)
        lo, hi = (t[1] - t[0]) / (a[1] - a[0] + 1e-9), (t[-1] - t[-2]) / (a[-1] - a[-2] + 1e-9)
        lo, hi = np.clip(lo, .2, 3), np.clip(hi, .3, 6)
        return np.where(v < a[0], t[0] + lo * (v - a[0]), np.where(v > a[-1], t[-1] + hi * (v - a[-1]), out))

    def use(s, P):
        return ((s.curve(P) - s.o) @ s.inv.T).astype(np.float32)

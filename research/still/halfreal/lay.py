#!/usr/bin/env python3
"""Lays the shown picture exactly on the photo.

The sets' makers have laid it there already, to within a pixel or two.  What is left is found here:
  shifts()   the shift of every window of the photo against the shown picture (windows of 64 x 64, every 32 pixels), by the slopes of the picture (Lucas and Kanade), with a gain and a level of its own for
             each window, in brightness
  Field      a map made of cubic B-splines on a net of knots, fitted to those shifts, each trusted as far as its window can tell.  `knots` says how fine it may change
  put()      the shown picture where the map says, taken between its pixels with splines of the fifth order

All lengths are pixels of the photo.  Light: the sRGB curve undone.  Brightness Y = .25 R + .6 G + .15 B.
"""
import os
for _v in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'):
    os.environ.setdefault(_v, '1')
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import BSpline
W3 = np.array([.25, .6, .15], np.float32)
_t = np.arange(256) / 255
LIGHT = np.where(_t <= .04045, _t / 12.92, ((_t + .055) / 1.055) ** 2.4).astype(np.float32)


def opened(path):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    return np.asarray(Image.open(path).convert('RGB'))


def light(path):
    return LIGHT[opened(path)]


def number(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)


def shifts(P, X, win=64, step=32, soft=1.2, rounds=1, sharper=0.0):
    """P: the photo's brightness, X: the shown one where the map so far puts it -> middles (n, 2), shifts (n, 2) as (down, across): the photo shows at p what X has at p + shift,
    and for each window the 2 x 2 matrix that says how well it can tell.  The gain and the level of each window are its own."""
    p, x = ndi.gaussian_filter(P, soft), ndi.gaussian_filter(X, np.hypot(soft, sharper))
    gy, gx = np.gradient(x)
    B = step // 4                                                                   # sums are made on blocks of B x B first
    H, W = [q // B * B for q in P.shape]
    n = win // B
    w1 = np.hanning(n + 2)[1:-1]
    w1 = w1 / w1.sum()
    ty, tx = np.arange(0, H - win + 1, step), np.arange(0, W - win + 1, step)

    def m(a):                                                                       # weighted mean of every window
        a = np.add.reduceat(np.add.reduceat(a[:H, :W], np.arange(0, H, B), 0), np.arange(0, W, B), 1).astype(np.float64) / B ** 2
        a = np.lib.stride_tricks.sliding_window_view(a, n, 0)[::4] @ w1
        return np.lib.stride_tricks.sliding_window_view(a, n, 1)[:, ::4] @ w1
    one = np.ones_like(x)
    f = [gy, gx, x, one]
    A = np.empty(m(one).shape + (4, 4)); b = np.empty(A.shape[:-1])
    for i in range(4):
        for j in range(i, 4):
            A[..., i, j] = A[..., j, i] = m(f[i] * f[j])
        b[..., i] = m(f[i] * p)
    pp = m(p * p)
    A += 1e-9 * np.eye(4)
    s = np.linalg.solve(A, b[..., None])[..., 0]
    gain = np.where(np.abs(s[..., 2]) > .05, s[..., 2], np.nan)
    left = np.maximum(pp - (s * b).sum(-1), 1e-10)                                  # what is left, mean square
    # how well the two slopes can be told, with gain and level taken off
    S = A[..., :2, :2] - A[..., :2, 2:] @ np.linalg.solve(A[..., 2:, 2:], A[..., 2:, :2])
    tell = S * gain[..., None, None] ** 2 / left[..., None, None] * (win ** 2 * .44 / (4 * np.pi * soft ** 2))          # so many readings that stand by themselves
    Y, Xm = np.meshgrid(ty + win / 2 - .5, tx + win / 2 - .5, indexing='ij')
    good = np.isfinite(gain) & (left / np.maximum(pp - m(p) ** 2, 1e-10) < .7)
    return np.stack([Y[good], Xm[good]], 1), (s[..., :2] / gain[..., None])[good], tell[good]


class Field:
    """A smooth map of shifts over the photo: cubic B-splines on a net with `gap` pixels between knots, held a little towards smooth."""
    def __init__(s, size, gap):
        s.size, s.n = size, [max(1, int(round(q / gap))) for q in size]
        s.c = np.zeros((2, s.n[0] + 3, s.n[1] + 3))

    def row(s, at, axis):
        n = s.n[axis]
        t = np.arange(-3, n + 4, dtype=float)
        u = np.clip(np.asarray(at, float) / (s.size[axis] - 1) * n, 0, n - 1e-9)
        return BSpline.design_matrix(u, t, 3).toarray()

    def fit(s, at, d, tell, hold=1e-3, robust=5):
        R, C = s.row(at[:, 0], 0), s.row(at[:, 1], 1)
        B = np.einsum('ni,nj->nij', R, C).reshape(len(at), -1)
        n0, n1 = R.shape[1], C.shape[1]
        D = lambda n: np.diff(np.eye(n), 2, axis=0)
        L = np.kron(D(n0).T @ D(n0), np.eye(n1)) + np.kron(np.eye(n0), D(n1).T @ D(n1))
        k = B.shape[1]
        w = np.ones(len(at))
        for _ in range(robust):
            G, T = np.zeros((2 * k, 2 * k)), np.zeros(2 * k)
            for a in (0, 1):
                T[a * k:a * k + k] = B.T @ (w * (tell[:, a, 0] * d[:, 0] + tell[:, a, 1] * d[:, 1]))
                for b in (0, 1):
                    G[a * k:a * k + k, b * k:b * k + k] = B.T @ (B * (w * tell[:, a, b])[:, None])
            h = hold * np.trace(G) / (2 * k)
            for a in (0, 1):
                G[a * k:a * k + k, a * k:a * k + k] += h * L + 1e-6 * h * np.eye(k)
            c = np.linalg.solve(G, T).reshape(2, k)
            e = d - (B @ c.T)
            q = np.sqrt(np.maximum(np.einsum('na,nab,nb->n', e, tell, e), 0))
            w = 1 / (1 + (q / (3 * np.median(q) + 1e-9)) ** 2)
        s.c += c.reshape(s.c.shape)
        return e, w

    def map(s, rows=None, cols=None):
        R = s.row(np.arange(s.size[0]) if rows is None else rows, 0)
        C = s.row(np.arange(s.size[1]) if cols is None else cols, 1)
        return [(R @ c @ C.T).astype(np.float32) for c in s.c]


BASE = (1.0, 0.0, 0.0)                                                              # scale, down, across: where the shown picture lies before any map


def put(shown, field, order=5, base=None):
    """The shown picture where the map says."""
    k, y0, x0 = base or BASE
    dy, dx = field.map()
    H, W = dy.shape
    at = [(np.arange(H, dtype=np.float32)[:, None] + dy - y0) / k, (np.arange(W, dtype=np.float32)[None] + dx - x0) / k]
    q = shown[..., None] if shown.ndim == 2 else shown
    out = np.stack([ndi.map_coordinates(q[..., k], at, order=order, mode='nearest', output=np.float32) for k in range(q.shape[-1])], -1)
    return out[..., 0] if shown.ndim == 2 else out


FAR = ((900, 14, 512), (900, 8, 256), (500, 4, 128), (400, 2, 64), (400, 1.5, 64))       # for the 0.5x photos, which start farther off
COARSE = ((600, 8, 256), (600, 4, 128), (600, 2, 64), (600, 1.5, 64))                   # knots, softening, window


def finer(f, gap):
    """The same map on a finer net."""
    g = Field(f.size, gap)
    r, c = [np.linspace(0, n - 1, 4 * m + 1) for n, m in zip(f.size, g.n)]
    R, C = g.row(r, 0), g.row(c, 1)
    for a, v in enumerate(f.map(r, c)):
        g.c[a] = np.linalg.lstsq(R, np.linalg.lstsq(C, v.T.astype(float), rcond=None)[0].T, rcond=None)[0]
    return g


def lay(photo, shown, steps=((600, 1.2, 64),), say=None, first=None, base=None, coarse=COARSE):
    """-> the map.  photo, shown: brightness.  steps, after COARSE: (how far the knots are apart, how much both are softened, window)."""
    f = first or Field(photo.shape, coarse[0][0])
    gap = None
    for g, soft, win in tuple(coarse) + tuple(steps):
        if gap not in (None, g):
            f = finer(f, g)
        gap = g
        small = 2 if soft >= 4 else 1                                               # the coarse steps on every second pixel
        X = put(shown, f, 1 if small > 1 else 3, base)
        A, B = [ndi.uniform_filter(q, 2)[1::2, 1::2] if small > 1 else q for q in (photo, X)]
        at, d, tell = shifts(A, B, win // small, win // small // 2, soft / small, sharper=.8)
        e, w = f.fit(at * small, d * small, tell / small ** 2)
        if say:
            size = lambda q: np.sqrt(np.median((q ** 2).sum(1)))
            say(f'knots {g:4d}  softened {soft}  window {win}  windows {len(at)}  shift found {size(d * small):.3f}  left after the fit {size(e * small):.3f}, that of the sure half '
                f'{size(e[(t := np.trace(tell, axis1=1, axis2=2)) > np.median(t)] * small):.3f}, expected of noise {np.sqrt(np.median(2 / (t[t > np.median(t)] / 2))) * small:.3f}')
    return f


class Fine:
    """A map with small ripples on top of a smooth one: a shift for every block of 8 x 8 pixels, from the slopes in a bell-shaped window of `width` pixels round it.  Needed for DCID, whose makers pulled the
    shown picture into place with a dense flow; UHDM's was only turned and slanted, and does without."""
    def __init__(s, smooth):
        s.smooth, s.size, s.add = smooth, smooth.size, np.zeros((2, smooth.size[0] // 8, smooth.size[1] // 8))

    def map(s):
        return [a + big(b, s.size) for a, b in zip(s.smooth.map(), s.add)]


def big(b, size, B=8):
    """A map of blocks, drawn at full size by straight lines."""
    for ax in (0, 1):
        n = b.shape[ax]
        at = np.clip((np.arange(size[ax]) + .5) / B - .5, 0, n - 1)
        k = np.minimum(np.floor(at).astype(int), n - 2)
        f = (at - k).astype(np.float32).reshape((-1, 1) if ax == 0 else (1, -1))
        b = np.take(b, k, ax).astype(np.float32) * (1 - f) + np.take(b, k + 1, ax).astype(np.float32) * f
    return b


def blocks(a, B=8):
    H, W = [q // B * B for q in a.shape]
    return np.add.reduceat(np.add.reduceat(a[:H, :W], np.arange(0, H, B), 0), np.arange(0, W, B), 1).astype(np.float64) / B ** 2


def ripple(photo, shown, smooth, width=20, rounds=3, soft=1.2, sharper=.8, loose=.3, say=None, pixels=None, base=None):
    """loose: how big (pixels) a ripple is held to be where the picture says nothing about it.  pixels: a mask of what may be learnt from (None: all)."""
    f = Fine(smooth)
    y = ndi.gaussian_filter(photo, soft)
    M = None if pixels is None else blocks(pixels.astype(np.float32))
    m = (lambda a: blocks(a)) if pixels is None else (lambda a: blocks(a * pixels))
    g = lambda q, s: ndi.gaussian_filter(q, s / 8, mode='nearest')
    for _ in range(rounds):
        x = ndi.gaussian_filter(put(shown, f, 3, base), np.hypot(soft, sharper))
        gy, gx = np.gradient(x)
        W = 2 * width
        n = g(np.ones(f.add.shape[1:]) if M is None else M, W) + 1e-9
        mx, my = g(m(x), W) / n, g(m(y), W) / n
        k = np.clip((g(m(x * y), W) / n - mx * my) / (g(m(x * x), W) / n - mx * mx + 1e-7), .1, 10)
        e = y - big(my, y.shape) - big(k, y.shape) * (x - big(mx, y.shape))
        noise = g(m(e * e), W) / n
        A = [k * k * g(m(q), width) for q in (gy * gy, gy * gx, gx * gx)]
        r = noise / (4 * np.pi * width ** 2 / (4 * np.pi * soft ** 2)) / loose ** 2 + 1e-12
        u, v = [k * g(m(q * e), width) - r * a for q, a in zip((gy, gx), f.add)]
        a, b, c = A[0] + r, A[1], A[2] + r
        D = a * c - b * b
        step = np.stack([(c * u - b * v) / D, (a * v - b * u) / D])
        f.add = np.clip(f.add + np.clip(step, -1, 1), -3, 3)
        if say:
            say(f'ripple, window {width}: moved by {np.sqrt(np.median((step ** 2).sum(0))):.3f}, now {np.sqrt(np.median((f.add ** 2).sum(0))):.3f}, unsure by {np.sqrt(np.median((A[0] + A[2]) / (A[0] * A[2] - A[1] ** 2 + 1e-30) * noise / (width / soft) ** 2)):.3f}')
    return f


def whereabouts(photo, shown, scales=np.arange(.36, .72, .02), small=8, turns=(-3, -1.5, 0, 1.5, 3)):
    """For the 0.5x photo, which sees the whole room: how big, how turned and where the shown picture lies in it.  By trying, on pictures made `small` times smaller.
    -> (scale, turn in degrees, down, across, how alike): photo pixel p shows shown pixel (p - place) / scale, turned."""
    hp = lambda a: ndi.gaussian_filter(a, 1) - ndi.gaussian_filter(a, 6)
    q = lambda a: a[:a.shape[0] // small * small, :a.shape[1] // small * small].reshape(a.shape[0] // small, small, a.shape[1] // small, small).mean((1, 3))
    A, S = np.sqrt(np.maximum(q(photo), 0)), np.sqrt(np.maximum(shown, 0))
    a = hp(A); H, W = a.shape
    best = (0,)
    for sc in scales:
        n = [int(k * sc / small) for k in S.shape]
        base = ndi.zoom(ndi.gaussian_filter(S, .45 * small / sc)[::2, ::2], [2 * n[0] / S.shape[0], 2 * n[1] / S.shape[1]], order=1)
        for tu in turns:
            b = ndi.rotate(base, tu, reshape=False, order=1, mode='nearest') if tu else base
            b = hp(b)[:H, :W]
            m = b.shape
            if m[0] < 20 or m[1] < 20:
                continue
            pad = [H + m[0], W + m[1]]
            c = np.fft.irfft2(np.fft.rfft2(a, pad) * np.conj(np.fft.rfft2(b - b.mean(), pad)), pad)
            e = np.fft.irfft2(np.fft.rfft2(a * a, pad) * np.conj(np.fft.rfft2(np.ones(m), pad)), pad)
            r = (c / np.sqrt(np.maximum(e, 1e-3 * e.max()) * ((b - b.mean()) ** 2).sum()))[:max(1, H - m[0] // 2), :max(1, W - m[1] // 2)]
            k = np.unravel_index(r.argmax(), r.shape)
            if r[k] > best[0]:
                best = (float(r[k]), float(sc), float(tu), k[0] * small, k[1] * small)
    return best


def lay_wide(photo, shown, steps=((300, 1.0, 64), (150, 1.0, 64)), say=None):
    """The 0.5x photo.  -> (first row, first column, rows, columns of the part of the photo that shows the picture), base, map of that part."""
    like, k, turn, y0, x0 = whereabouts(photo, shown, turns=(0,))
    if say:
        say(f'0.5x: alike {like:.3f}, scale {k:.2f}, at {y0}, {x0}')
    for t in range(2):                                                              # first with half a guess at the scale, then with the scale that the map found
        a, b = max(0, int(y0) + 24), max(0, int(x0) + 24)
        h, w = min(photo.shape[0], int(y0 + shown.shape[0] * k) - 24) - a, min(photo.shape[1], int(x0 + shown.shape[1] * k) - 24) - b
        h, w = h // 16 * 16, w // 16 * 16
        base = (k, y0 - a, x0 - b)
        f = lay(photo[a:a + h, b:b + w], shown, () if t == 0 else steps, say if t else None, base=base, coarse=FAR[:3] if t == 0 else FAR)
        if t == 0:
            dy, dx = f.map(np.linspace(0, h - 1, 9), np.linspace(0, w - 1, 9))
            Y, X = np.meshgrid(np.linspace(0, h - 1, 9), np.linspace(0, w - 1, 9), indexing='ij')
            uy, ux = (Y + dy - base[1]) / k, (X + dx - base[2]) / k                  # shown pixels
            A = np.zeros((162, 3)); A[:81, 0], A[81:, 0], A[:81, 1], A[81:, 2] = uy.ravel(), ux.ravel(), 1, 1
            k2, y2, x2 = np.linalg.lstsq(A, np.r_[Y.ravel(), X.ravel()], rcond=None)[0]
            k, y0, x0 = float(k2), float(y2 + a), float(x2 + b)
    return (a, b, h, w), base, f

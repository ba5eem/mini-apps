"""The colour differences once more, in the photo file's own numbers, with the file's rounding taken into account.

Why: every file of both sets is JPEG 95 with colour at half size.  Above about 0.1 cycles a pixel it keeps colour only in steps of 10 (of 255), and anything fainter than 5 is written as 0.
A plain least-squares fit then finds too little fine colour: made-up photos whose colour is as sharp as their brightness come out at 0.3 to 0.4 in place of 0.7 at 0.15 (results/test.txt).

What is done: the shown tile, already laid on the photo, is put through the photo's mix and tone curve and written as Cb and Cr, averaged 2 x 2 and cut into the file's own 8 x 8 blocks.
It is split by fineness into bands.  The photo's numbers are known only as "between this half step and the next".  The strengths h of the bands, and the noise, are those that make these
numbers most likely (Gaussian noise, its own size for each tile and each of the 63 waves of a block; found by Newton steps).  Whatever follows the tile's own brightness, or brightness times local colour, is taken off first, separately in each tile and wave.
"""
import numpy as np
from scipy import fft, ndimage as ndi, special

BANDS = np.array([0, .035, .055, .075, .095, .115, .135, .16, .19, .80])      # cycles a photo pixel
CENTRE = np.array([.024, .046, .066, .086, .105, .125, .147, .174, .21])
K = len(CENTRE)
BASE = np.array([[17, 18, 24, 47, 99, 99, 99, 99], [18, 21, 26, 66, 99, 99, 99, 99], [24, 26, 56, 99, 99, 99, 99, 99], [47, 66, 99, 99, 99, 99, 99, 99]] + [[99] * 8] * 4)
SIDE = np.pi * np.hypot(*np.meshgrid(np.fft.fftfreq(128), np.fft.fftfreq(128), indexing='ij'))


def whole(planes, table):
    """The photo file's colour planes at half size -> its whole numbers, blocks down x blocks across x 8 x 8, for Cb and Cr."""
    out = []
    for p in planes:
        H, W = p.shape
        a = np.pad(p.astype(np.float32) - 128, ((0, -H % 8), (0, -W % 8)), mode='edge')
        b = a.reshape(a.shape[0] // 8, 8, a.shape[1] // 8, 8).transpose(0, 2, 1, 3)
        out.append(np.round(fft.dctn(b, axes=(2, 3), norm='ortho') / table).astype(np.int16))
    return out


def encode(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055)


def half(a):
    return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4


def cut(a):
    n = a.shape[0] // 8
    return fft.dctn(a.reshape(n, 8, n, 8).transpose(0, 2, 1, 3).reshape(n * n, 8, 8), axes=(1, 2), norm='ortho').reshape(n * n, 64)


def predict(P, X, M, unbend):
    """What the photo's numbers would be if nothing were blurred.  P: photo tile in light after the curves; X: shown tile (3 colours).  -> Y, Cb, Cr at half size, 0 to 255."""
    T = P.shape[0]
    yy, xx = np.mgrid[0:T, 0:T] / T - .5
    m = [sum(M[c, k] * X[k] for k in range(3)) for c in range(3)]
    s = lambda q: ndi.gaussian_filter(q, 5)[12:-12:8, 12:-12:8].ravel()
    n = len(s(yy)); A, b = [], []
    for c in range(3):
        J = np.zeros((n, 10)); J[:, 0] = s(m[c]); J[:, 1 + 3 * c:4 + 3 * c] = np.stack([np.ones(n), s(yy), s(xx)], -1)
        A.append(J); b.append(s(P[..., c]))
    q = np.linalg.lstsq(np.concatenate(A), np.concatenate(b), rcond=None)[0]
    num = [255 * encode(unbend(c, q[0] * m[c] + q[1 + 3 * c] + q[2 + 3 * c] * yy + q[3 + 3 * c] * xx)) for c in range(3)]
    Y = .299 * num[0] + .587 * num[1] + .114 * num[2]
    return half(Y), half((num[2] - Y) / 1.772), half((num[0] - Y) / 1.402)


_f = np.hypot(*np.meshgrid(np.fft.fftfreq(128) / 2, np.fft.rfftfreq(128) / 2, indexing='ij'))


def bands(a):
    """Splits a half-size tile by fineness.  The tile is made to join up at its rim first (a slope is taken off and given back to the coarsest band)."""
    y, x = np.mgrid[0:128, 0:128] / 127 - .5
    A = np.stack([np.ones(128 * 128), y.ravel(), x.ravel()], -1)
    plane = (A @ np.linalg.lstsq(A, a.ravel(), rcond=None)[0]).reshape(128, 128)
    F = np.fft.rfft2(a - plane)
    out = [np.fft.irfft2(F * ((_f >= lo) & (_f < hi)), (128, 128)) for lo, hi in zip(BANDS[:-1], BANDS[1:])]
    out[0] = out[0] + plane
    return out


def setup(tiles, photo, q, unbend, M):
    """tiles: dicts with y, x (corner in the photo, multiples of 16) and X (three shown colours).  -> arrays for solve()."""
    rows = []
    for t in tiles:
        y0, x0 = t['y'], t['x']
        Yh, Cb, Cr = predict(t['P'], t['X'], M, unbend)
        lo = [ndi.gaussian_filter(v, 1.5) for v in (Cb, Cr)]
        hp = Yh - ndi.gaussian_filter(Yh, 1.5)
        Z = np.stack([cut(v) for v in (Yh, hp * (lo[0] - lo[0].mean()), hp * (lo[1] - lo[1].mean()))], -1)              # blocks x 64 x 3
        k = [np.stack([cut(b) for b in bands(v)], -1) for v in (Cb, Cr)]                                                # blocks x 64 x K
        by, bx = y0 // 16, x0 // 16
        num = [a[by:by + 16, bx:bx + 16].reshape(256, 64) for a in q]
        inner = np.zeros((16, 16), bool); inner[1:-1, 1:-1] = True                                                      # the rim blocks feel what the bands do at the rim
        inner = inner.ravel()
        rows.append((Z[inner], [v[inner] for v in k], [v[inner] for v in num]))
    Z = np.stack([r[0] for r in rows]).astype(np.float64)                                                               # tiles x blocks x 64 x 3
    return Z, [np.stack([r[1][c] for r in rows]).astype(np.float64) for c in (0, 1)], [np.stack([r[2][c] for r in rows]) for c in (0, 1)]


def chance(a, z):
    """Numbers known to lie between a and z (in sigmas from what is expected): slopes of the log chance.
    -> first and minus second derivative in the place, first and minus second in the log of sigma (all for sigma 1)."""
    flip = a > 0                                                              # work on the side where the numbers are exact
    a, z = np.where(flip, -z, a), np.where(flip, -a, z)
    p = special.ndtr(z) - special.ndtr(a)
    far = p < 1e-13
    p = np.where(far, 1, p)
    pa, pz = np.exp(-a * a / 2) / 2.5066283, np.exp(-z * z / 2) / 2.5066283
    g = (pa - pz) / p
    w = g * g + (z * pz - a * pa) / p
    t = (a * pa - z * pz) / p
    q = t * t - ((a ** 3 - a) * pa - (z ** 3 - z) * pz) / p
    near = np.where(np.abs(a) < np.abs(z), a, z)
    g, w, t, q = np.where(far, near, g), np.where(far, 1, np.clip(w, 1e-6, 1)), np.where(far, near ** 2 - 1, t), np.where(far, 2 * near ** 2, q)
    return np.where(flip, -g, g), w, t, q


def solve(Z, X, num, table, rounds=25, weight=None, start=None, pick=None, mask=None):
    """One colour difference.  Z: tiles x blocks x 64 x 3, X: tiles x blocks x 64 x K, num: tiles x blocks x 64.
    -> h of each band, its covariance, noise tiles x waves (before rounding, in levels), the waves."""
    step = table.reshape(64)
    use = np.arange(1, 64)
    use = use[np.hypot(use // 8, use % 8) <= 7.2]
    if pick is not None:
        use = use[pick(use // 8, use % 8)]
    Z = np.concatenate([Z, np.ones(Z.shape[:3] + (1,))], -1)[:, :, use].transpose(0, 2, 1, 3)                            # tiles x waves x blocks x 4
    Z = Z / np.maximum(np.sqrt((Z ** 2).mean(2, keepdims=True)), 1e-6)
    X = X[:, :, use].transpose(0, 2, 1, 3)
    nz, J = Z.shape[-1], np.concatenate([Z, X], -1)
    keep = np.ones((len(Z), 1, Z.shape[2])) if mask is None else mask[:, None, :].astype(float)                         # mask: tiles x blocks, which blocks count
    much = np.maximum(keep.sum(2), 1)
    d = step[use][None, :, None]
    c = num[:, :, use].transpose(0, 2, 1) * d
    lo, hi = c - d / 2, c + d / 2
    h = np.full(K, .7) if start is None else start.copy()
    n = np.zeros(J.shape[:2] + (nz,))
    r = c - X @ h
    s = np.sqrt(((r - r.mean(2, keepdims=True)) ** 2 * keep).sum(2) / much).clip(.35 * d[..., 0])
    w0 = np.ones(len(J)) if weight is None else weight
    floor = .12 * d[..., 0]
    for k in range(rounds):
        mu = np.einsum('twbi,twi->twb', Z, n) + X @ h
        g, w, _, _ = chance((lo - mu) / s[..., None], (hi - mu) / s[..., None])
        g, w = keep * g * (w0[:, None] / s)[..., None], keep * w * (w0[:, None] / s ** 2)[..., None]
        A = np.einsum('twbi,twbj->twij', J * w[..., None], J, optimize=True)
        b = np.einsum('twbi,twb->twi', J, g)
        Azz = A[..., :nz, :nz] + 1e-3 * np.eye(nz) * (np.trace(A[..., :nz, :nz], axis1=2, axis2=3) / nz + 1e-9)[..., None, None]
        Azx = A[..., :nz, nz:]
        Kz = np.linalg.solve(Azz, np.concatenate([Azx, b[..., :nz, None]], -1))
        S = (A[..., nz:, nz:] - np.einsum('twki,twkj->twij', Azx, Kz[..., :K])).sum((0, 1))
        dh = np.linalg.solve(S + 1e-9 * np.eye(K) * np.trace(S), (b[..., nz:] - np.einsum('twki,twk->twi', Azx, Kz[..., K])).sum((0, 1)))
        dh = np.clip(dh, -.4, .4)
        dn = Kz[..., K] - Kz[..., :K] @ dh
        h, n = h + dh, n + np.clip(dn, -3 * s[..., None], 3 * s[..., None])
        mu = np.einsum('twbi,twi->twb', Z, n) + X @ h
        for _ in range(2):
            _, _, t, q = chance((lo - mu) / s[..., None], (hi - mu) / s[..., None])
            t, q = (t * keep).sum(2), (q * keep).sum(2)
            s = np.maximum(s * np.exp(np.clip(t / np.maximum(q, .05 * much), -.4, .4)), floor)
        if k > 5 and np.abs(dh).max() < 1e-3:
            break
    return h, np.linalg.inv(S + 1e-9 * np.eye(K) * np.trace(S)), s * np.sqrt(much / np.maximum(much - 4, 1)), use


def smooth_box(f):
    """The shown file averaged its colour 2 x 2 once more than the photo did: what that leaves, middle over all directions."""
    a = np.linspace(0, np.pi / 2, 19)
    return np.array([np.mean(np.cos(np.pi * q * np.cos(a)) * np.cos(np.pi * q * np.sin(a))) for q in np.atleast_1d(f)])


def gaussian_through(h, cov, top=.20, low=.03):
    """Sigma of the Gaussian, height free, that fits the bands best."""
    k = np.flatnonzero((CENTRE > low) & (CENTRE < top))
    W = np.linalg.inv(cov[np.ix_(k, k)] + .02 ** 2 * np.eye(len(k)))
    best = None
    for s in np.arange(0, 6.001, .02):
        m = np.exp(-2 * (np.pi * s * CENTRE[k]) ** 2)
        a = m @ W @ h[k] / (m @ W @ m)
        r = h[k] - a * m
        q = r @ W @ r
        if best is None or q < best[0]:
            best = (q, float(s), float(a))
    return best[1], best[2]


def run(tiles, q, unbend, M, table, n_boot=8, seed=0, quiet=()):
    """quiet: tiles of middling detail, for the noise."""
    Z, X, num = setup(tiles, None, q, unbend, M)
    if len(quiet) > 4:
        Zq, Xq, numq = setup(quiet, None, q, unbend, M)
    box = smooth_box(CENTRE)
    out = {}
    for c, name in enumerate(('Cb', 'Cr')):
        h, cov, s, use = solve(Z, X[c], num[c], table)
        h0 = h
        h, cov = h * box, cov * np.outer(box, box)
        rng = np.random.default_rng(seed)
        many = []
        for _ in range(n_boot):                                                                                         # tiles drawn again
            i = rng.integers(0, len(tiles), len(tiles))
            hb, _, _, _ = solve(Z[i], X[c][i], num[c][i], table, rounds=7, start=h0)
            many.append(hb * box)
        many = np.array(many)
        cov = cov + np.cov(many.T)
        sg, a = gaussian_through(h, cov)
        own = np.array([t['own'] for t in tiles])
        third = {}
        for word, i in (('strong', np.argsort(-own)[:len(own) // 3]), ('weak', np.argsort(own)[:len(own) // 3])):          # is faint colour detail smoothed more than strong?
            ht, ct, _, _ = solve(Z[i], X[c][i], num[c][i], table, rounds=10, start=h0)
            third[word] = dict(own=float(np.median(own[i])), h=np.round(ht * box, 4).tolist(), sigma=gaussian_through(ht * box, ct * np.outer(box, box))[0])
        sq = np.median(solve(Zq, Xq[c], numq[c], table, rounds=12, start=h0)[2], 0) if len(quiet) > 4 else np.median(s, 0)
        ways = {}
        for word, pick in (('across', lambda u, v: v > 2 * u), ('down', lambda u, v: u > 2 * v)):                         # the same from waves that run across the photo alone, and down
            ht, ct, _, _ = solve(Z, X[c], num[c], table, rounds=10, start=h0, pick=pick)
            ways[word] = dict(h=np.round(ht * box, 4).tolist(), sigma=gaussian_through(ht * box, ct * np.outer(box, box))[0])
        out[name] = dict(ways=ways, thirds=third, noise_middling=np.round(sq, 3).tolist(), h=[round(float(v), 4) for v in h], err=[round(float(v), 4) for v in np.sqrt(np.diag(cov))], sigma=sg, height=a,
                         sigma_err=float(np.std([gaussian_through(m, cov)[0] for m in many])) if n_boot else None,
                         noise=np.round(np.median(s, 0), 3).tolist(), waves=use.tolist())
    return out

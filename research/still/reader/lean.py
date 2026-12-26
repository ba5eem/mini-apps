"""The same sums as in ../final/ with less memory.  Nothing here changes what is worked out, but for the last digits.

Big things that were held whole are worked out in parts, thrown away sooner, or kept as the file has them (one byte a number in place of four).
A photo has 12 million pixels in three colours: 146 MB each time all of it is held as numbers of four bytes, and ../final/ held it three times.
"""
import sys
import numpy as np
from scipy import ndimage as ndi
import frame, glass, pixels
import read as base                                                    # ../final/read.py
from cellcode import SIDE

around_, N = base.around, SIDE * SIDE
ROWS = 256


class Numbers:
    """The numbers of an ordinary photo as the file has them, given out as 0 to 1."""

    def __init__(self, a):
        self.a, self.shape = a, a.shape

    def __getitem__(self, k):
        return self.a[k] / np.float32(255)


def open_photo(path):
    if path.lower().endswith('.dng'):
        return base.open_photo(path)
    from PIL import Image
    if path.lower().endswith(('.heic', '.heif')):
        import pillow_heif
        pillow_heif.register_heif_opener()
    return Numbers(np.asarray(Image.open(path).convert('RGB'))), True, None


class Even:
    """How bright the light is at every camera pixel: known at every 16th or so, straight lines between.  Worked out where it is asked for."""

    def __init__(self, coarse, shape):
        H, W = shape
        xs = np.linspace(0, W - 1, coarse.shape[1])
        self.a = np.stack([np.stack([np.interp(np.arange(W), xs, row) for row in coarse[:, :, p]]) for p in range(3)], -1).astype(np.float32)
        yy = np.arange(H) * (len(coarse) - 1) / (H - 1)
        self.i = np.minimum(yy.astype(int), len(coarse) - 2)
        self.f = (yy - self.i).astype(np.float32)[:, None, None]

    def __getitem__(self, cut):
        i, f = self.i[cut[0]], self.f[cut[0]]
        return self.a[i, cut[1]] * (1 - f) + self.a[i + 1, cut[1]] * f


def around(img, pl, u, v, reach=base.REACH, K=base.K, slope=None, chunk=20000):
    """../final/read.py's, for some cells at a time."""
    if len(u) <= chunk:
        return around_(img, pl, u, v, reach, K, slope)
    out = None
    for s in range(0, len(u), chunk):
        got = around_(img, pl, u[s:s + chunk], v[s:s + chunk], reach, K, slope)
        got = got if slope is not None else (got,)
        if out is None:
            out = [np.empty((len(u),) + g.shape[1:], np.float32) for g in got]
        for o, g in zip(out, got):
            o[s:s + chunk] = g
    return tuple(out) if slope is not None else out[0]


def solve(X, T, weight=None, lam=1e-3, prior=None, chunk=16384):
    """The same: straight-line fit X -> T with a constant."""
    w = np.ones(len(X)) if weight is None else weight
    parts, all_ = [np.s_[s:s + chunk] for s in range(0, len(X), chunk)], w.sum()
    mx, mt = sum(w[k] @ X[k] for k in parts) / all_, np.average(T, 0, w)
    G, F = 0, 0
    for k in parts:
        r = np.sqrt(w[k])[:, None]
        A = (X[k] - mx) * r
        G, F = G + A.T @ A, F + A.T @ ((T[k] - mt) * r)
    G[np.diag_indices(len(G))] += lam * np.trace(G) / len(G)
    return np.linalg.solve(G, F), mx, mt


def use(f, X, chunk=16384):
    W, mx, mt = f[0].astype(np.float32), f[1].astype(np.float32), f[2]
    return np.concatenate([(X[s:s + chunk] - mx) @ W for s in range(0, max(1, len(X)), chunk)]) + mt


def repeat(rd, T):
    """../final/glass.py's: what the photo shows round each cell is made in parts, and only its 130 directions that vary most are kept."""
    u, v = base.middles(np.ones((SIDE, SIDE), bool))
    on = (np.minimum(glass.I, glass.J) >= 2) & (np.maximum(glass.I, glass.J) < SIDE - 2)
    some = np.flatnonzero(on)[::5]
    X = around(rd.img, rd.pl, u[some], v[some], reach=2.0, K=11)
    mx = X.mean(0)
    V = np.linalg.eigh(np.cov((X - mx).T))[1][:, -130:].astype(np.float32)
    del X
    Z = np.concatenate([(around_(rd.img, rd.pl, u[s:s + 10000], v[s:s + 10000], 2.0, 11) - mx) @ V for s in range(0, N, 10000)])
    Z /= Z[on].std(0)
    T, part, left = T.reshape(-1, 3), np.random.default_rng(1).integers(0, 2, N), np.zeros((N, 3))
    for h in (0, 1):
        l, q = on & (part != h), part == h
        left[q] = T[q] - use(solve(Z[l], T[l], lam=1e-4), Z[q])
    size = 4096
    f = np.arange(size // 2 + 1) / size
    total = np.zeros((2, len(f)))
    for c in range(3):
        for d in range(1, 41):
            q = (left[:, c] * Z[:, -d] * on).reshape(SIDE, SIDE)
            for axis in (0, 1):
                s = q.sum(axis)
                total[axis] += np.abs(np.fft.rfft(s - s.mean(), size)) ** 2 / (s.var() * SIDE)
    both = np.minimum(total[0], total[1])
    both[f < 0.02] = 0
    k = int(np.argmax(both))
    return f[k], both[k] / 120


class Joint(pixels.Joint):
    """The sums over all the pixels take 220 MB, and only those of the last look are ever used."""
    last = None

    def look(self, *a, **k):
        if Joint.last is not None:
            Joint.last.G = Joint.last.Z = None
        self.G = self.Z = None
        Joint.last = self
        super().look(*a, **k)
        self.G = self.G.view(Wide)


class Shot(pixels.Shot):
    """The weights of 243 numbers for each of three colours of each pixel: 60,000 or 100,000 pixels at a time took 175 and 290 MB."""

    def __init__(self, rd):
        super().__init__(rd)
        for p in self.parts:
            p['u'], p['v'] = p['u'].astype(np.float32), p['v'].astype(np.float32)

    def gather(self, G, z, chunk=15000):
        super().gather(G, z, chunk)

    def noise(self, X, E, many=100000, chunk=15000):
        off, V = [], self.src.V
        r = np.arange(-(V // 2), V // 2 + 1)
        around = (r[:, None] * self.src.across + r).ravel()
        for p in self.parts:
            picked = np.sort(self.rng.permutation(len(p['home']))[:many])
            puts, bad = np.empty((len(picked), p['many'])), np.empty((len(picked), p['many']))
            for s in range(0, len(picked), chunk):
                at = picked[s:s + chunk]
                H, rest_ = self.weights(p, at, p['W'])
                near = p['seat'][at][:, None] + around
                x, e = (a[near].reshape(len(at), -1) for a in (X, E))
                for c, h in enumerate(H):
                    put = np.einsum('na,na->n', h, x) + rest_[:, c]
                    puts[s:s + chunk, c] = put
                    bad[s:s + chunk, c] = (p['Y'][at, c] - put - np.einsum('na,na->n', h, e)) ** 2
            p['seen'] = []
            for put, o in zip(puts.T, bad.T):
                g = put if p['many'] == 1 else p['Y'][picked, :3] @ pixels.LIGHT          # how bright it should be, or is
                off.append((len(picked) / len(self.parts), np.log(o.mean())))
                o = np.minimum(o, 12 * o.mean())
                b = np.clip(np.searchsorted(np.quantile(g, np.linspace(0, 1, 9)), g) - 1, 0, 7)
                p['seen'].append((np.bincount(b, g, 8) / np.bincount(b, minlength=8), np.maximum(np.bincount(b, o, 8) / np.bincount(b, minlength=8), 0.05 * o.mean())))
        return sum(a * b for a, b in off) / sum(a for a, _ in off) / 2


class Wide(np.ndarray):
    """The sums of all cells.  judge() takes out all cells and then three numbers of 123: here the three first, which spares a copy of 200 MB."""

    def __getitem__(self, k):
        if isinstance(k, np.ndarray) and k.ndim == 1 and len(k) > 20000:
            whole = np.asarray(self)

            class Rows:
                def __getitem__(self, q):
                    return whole[q][k]
            return Rows()
        return np.asarray(self)[k]


def memory():
    """-> MB held now, and the most so far."""
    import resource
    now = int(open('/proc/self/statm').read().split()[1]) // 256 if sys.platform == 'linux' else 0
    return now, resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // (1024 if sys.platform == 'linux' else 1 << 20)


base.around, base.solve, base.use, glass.repeat, pixels.Joint, pixels.Shot = around, solve, use, repeat, Joint, Shot

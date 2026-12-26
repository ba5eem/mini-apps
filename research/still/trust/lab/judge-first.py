"""TRYING THINGS (lab)."""
import os, sys
import numpy as np
from scipy import ndimage as ndi
import frame, pixels, read
from cellcode import SIDE
lean = sys.modules['lean']
OPT = dict((c.split('=') + ['1'])[:2] for c in os.environ.get('TRUST', '').split())
opt = lambda k, d: type(d)(float(OPT.get(k, d))) if not isinstance(d, str) else OPT.get(k, d)
I, J, N = pixels.I, pixels.J, pixels.N
BLOCKS = opt('blocks', 12)


def spot(grid, u, v):
    """A grid of numbers over the picture, read off at places, straight lines between."""
    n = len(grid)
    return ndi.map_coordinates(grid, [np.clip(v, 0, SIDE) / SIDE * n - .5, np.clip(u, 0, SIDE) / SIDE * n - .5], order=1, mode='nearest')


class Shot(lean.Shot):
    def noise(self, X, E, many=100000, chunk=15000):
        off, V = [], self.src.V
        r = np.arange(-(V // 2), V // 2 + 1)
        around = (r[:, None] * self.src.across + r).ravel()
        for p in self.parts:
            picked = np.sort(self.rng.permutation(len(p['home']))[:many])
            C = p['many']
            puts, bad = np.empty((len(picked), C)), np.empty((len(picked), C))
            for s in range(0, len(picked), chunk):
                at = picked[s:s + chunk]
                H, rest_ = self.weights(p, at, p['W'])
                near = p['seat'][at][:, None] + around
                x, e = (a[near].reshape(len(at), -1) for a in (X, E))
                for c, h in enumerate(H):
                    put = np.einsum('na,na->n', h, x) + rest_[:, c]
                    puts[s:s + chunk, c] = put
                    bad[s:s + chunk, c] = p['Y'][at, c] - put - np.einsum('na,na->n', h, e)
            p['seen'], p['where'] = [], []
            u, v = p['u'][picked], p['v'][picked]
            wide = np.ptp(u) > SIDE / 2
            n = BLOCKS if wide and opt('noise', 1) else 1
            block = np.clip((v / SIDE * n).astype(int), 0, n - 1) * n + np.clip((u / SIDE * n).astype(int), 0, n - 1)
            many_b = np.bincount(block, minlength=n * n) + 20
            for c, (put, o) in enumerate(zip(puts.T, bad.T)):
                o = o ** 2
                g = put if C == 1 else p['Y'][picked, :3] @ pixels.LIGHT
                off.append((len(picked) / len(self.parts), np.log(o.mean())))
                b = np.clip(np.searchsorted(np.quantile(g, np.linspace(0, 1, 9)), g) - 1, 0, 7)
                mid, nb = np.bincount(b, g, 8) / np.bincount(b, minlength=8), np.bincount(b, minlength=8)
                grid, f = np.ones((n, n)), np.full(8, o.mean())
                for _ in range(1 if n == 1 else 4):
                    there = spot(grid, u, v)
                    q = o / there
                    q = np.minimum(q, 12 * (q.mean() if n == 1 else np.interp(g, mid, f)))
                    f = np.maximum(np.bincount(b, q, 8) / nb, .05 * q.mean())
                    if n > 1:
                        q = np.minimum(o / (np.interp(g, mid, f) * there), 12)
                        grid = grid * ((np.bincount(block, q, n * n) + 20) / many_b).reshape(n, n)
                        grid /= grid.mean()
                p['seen'].append((mid, f))
                p['where'].append(grid.astype(np.float32))
            if C == 3 and opt('colour', 0):
                r = np.stack([bad[:, c] / np.sqrt(self.var(p, picked, c, None)) for c in range(3)], 1)
                r = np.clip(r, -3.5, 3.5)
                R = r.T @ r / len(r)
                d = 1 / np.sqrt(np.diag(R))
                R = R * d[:, None] * d
                p['mix'] = np.linalg.inv(np.linalg.cholesky(R)).astype(np.float32)
        return sum(a * b for a, b in off) / sum(a for a, _ in off) / 2

    band = shake = None

    def var(self, p, at, c, put):
        va = np.interp(put if p['many'] == 1 else p['Y'][at, :3] @ pixels.LIGHT, *p['seen'][c])
        g = p['where'][c]
        if len(g) > 1:
            va = va * spot(g, p['u'][at], p['v'][at])
        if self.band is not None:
            va = va * np.exp(surface(p['u'][at], p['v'][at]) @ self.band[:, c if p['many'] == 3 else self.parts.index(p) if self.raw else 1])
        return va

    def gather(self, G, z, chunk=15000):
        src = self.src
        for p in self.parts:
            n, C = len(p['home']), p['many']
            for s in range(0, n, chunk):
                at = np.arange(s, min(n, s + chunk))
                home = p['home'][at]
                H, rest_ = self.weights(p, at, p['W'])
                near = src.X[home[:, None] + pixels.OFFS].reshape(len(at), 75) if src.grid is None and C == 1 else None
                h, w, y = H if src.grid is None else np.empty((C, len(at), 75), np.float32), np.empty((C, len(at)), np.float32), np.empty((C, len(at)), np.float32)
                for c in range(C):
                    if src.grid is None:
                        less, more, put = 0, 0, np.einsum('na,na->n', H[c], near) if C == 1 else 0
                    else:
                        h[c], put, less, more = src.through(home, p['seat'][at], H[c])
                    va = self.var(p, at, c, put + rest_[:, c] if C == 1 else None) + more
                    p['var'][at, c] = va
                    w[c], y[c] = 1 / va, p['Y'][at, c] - rest_[:, c] - less
                if C == 3 and 'mix' in p:
                    sd = np.sqrt(w)
                    M = p['mix']
                    h2, y2 = np.zeros_like(h), np.zeros_like(y)
                    for a in range(3):
                        for b in range(a + 1):
                            h2[a] += M[a, b] * sd[b][:, None] * h[b]
                            y2[a] += M[a, b] * sd[b] * y[b]
                    h, y, w = h2, y2, np.ones_like(w)
                pixels.gather(home, h, w, y, G, z)
                if self.shake is not None:                             # the same sums once more with nothing but made-up noise in the pixels
                    t = np.einsum('cna,cn->na', h, np.sqrt(w) * self.rng.normal(size=w.shape).astype(np.float32), optimize=True)
                    first = np.flatnonzero(np.r_[True, np.diff(home) > 0])
                    t, k = np.add.reduceat(t, first), home[first]
                    for a in range(25):
                        self.shake[k + pixels.OFFS[a]] += t[:, a * 3:a * 3 + 3]


def surface(u, v):
    a, b = (u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2)
    r2 = a * a + b * b
    return np.stack([np.ones_like(a), a, b, r2 - .67, a * a - b * b, a * b, (r2 - .67) ** 2 - .18][:opt('terms', 7)], -1)


FLAT = surface(J + .5, I + .5)


def strength(q, P, hold=8.0):
    """q: how far off each answer was, squared, against what was expected (1 on average if that was right) -> how much more it is than expected, as
    the logarithm of a smooth surface: P @ this.  hold: as if so many answers more had been just as expected everywhere, against following chance."""
    w, K = np.zeros(P.shape[1]), hold * np.eye(P.shape[1])
    K[0, 0] = 1e-3
    w[0] = np.log(max(q.mean(), 1e-3))
    for _ in range(12):
        m = q * np.exp(-P @ w)                                    # the likeliest surface if q is a square of a normal number: Newton's steps
        d = np.linalg.solve((P * m[:, None]).T @ P / 2 + K, P.T @ (m - 1) / 2 - K @ np.r_[0, w[1:]])
        w += np.clip(d, -1, 1)
        if np.abs(d).max() < 1e-3:
            break
    return w


class Joint(lean.Joint):
    band = None

    def __init__(self, lay, shots, x, v, p, src, hold=None, only=None):
        super().__init__(lay, shots, x, v, p, src, hold or (opt('hold', 2) if only is None else 2), only)

    def look(self, eager=1.0, learn=True, most=80000):
        if most == 80000 and self.fixed.mean() < .5:                  # over the whole picture, not the patch
            most = int(most * opt('most', 1.))
            eager = min(eager, opt('eager', 9.))
        if opt('band', 0) and self.band is None:
            self.band = np.zeros((FLAT.shape[1], 3)) if INHERIT[0] is None else INHERIT[0].copy()
        for s in self.shots:
            s.band = self.band
        self.used = None if self.band is None else self.band.copy()
        self.drawn = self.draw() if opt('draw', 0) and self.shake is not None and learn else None
        self.shake = np.zeros((pixels.NW, 3), np.float32)
        for s in self.shots:
            s.shake = self.shake
        super().look(eager, learn, most)

    shake = drawn = None

    def draw(self, passes=60, close=1e-2):
        """Errors as the guesses may really have them, all over the picture at once: what the likeliest levels do when the pixels and what is known apart from
        them are shaken by as much as they are unsure.  So the errors of neighbours go together as they do at that place."""
        P, free, k = self.P, self.wide(~self.fixed[:, None], 0), pixels.AT[self.on]
        B = np.linalg.inv(self.G[k][:, :, :3] + P[k][:, :, None] * np.eye(3, dtype=np.float32))
        idea = lambda r: self.put(np.einsum('kab,kb->ka', B, r[k]))
        r = (self.shake + np.sqrt(P) * self.rng.normal(size=P.shape).astype(np.float32)) * free
        m = np.zeros_like(r)
        d = h = idea(r)
        rh = np.vdot(r, h)
        for _ in range(passes):
            Ad = (pixels.times(self.G, d) + P * d) * free
            a = rh / np.vdot(d, Ad)
            m, r = m + a * d, r - a * Ad
            h = idea(r)
            rh, was = np.vdot(r, h), rh
            if rh < close ** 2 * len(k):
                break
            d = h + rh / was * d
        e, own = m[pixels.AT].astype(float), 1 / (1 / np.maximum(self.raw, 1e-9) + P[pixels.AT])
        # what became known of a cell since then goes into its own error, and its share in the others' shrinks as much
        g = np.minimum(self.v / own, 1)
        return e * g + np.sqrt(np.maximum(self.v - g * g * own, 0)) * self.rng.normal(size=e.shape)

    def errors(self):
        if self.drawn is None:
            return super().errors()
        return self.drawn

    def around(self):
        """What mend() is given beside a cell's own answer: the guesses at the 24 cells round about, added up by how far away they are, by themselves and
        by how far the cell is from the picture's middle."""
        x = self.x.reshape(SIDE, SIDE, 3)
        rings = [ndi.correlate(x, k[:, :, None], mode='constant') for k in RINGS]
        near = np.concatenate(rings, 2).reshape(N, -1)
        return np.concatenate([near, near * FLAT[:, 3:4]] + ([near * FLAT[:, 1:2], near * FLAT[:, 2:3]] if opt('mend', 0) > 1 else []) + ([near * FLAT[:, 6:7]] if opt('mend', 0) > 2 else []) + [FLAT[:, 1:6]], 1)

    def mend(self, k, lam=3e-3):
        """What the known cells say is wrong with the answers."""
        near, own = self.around(), np.zeros((N, 0))
        own = np.concatenate([self.c] + [self.c * FLAT[:, q:q + 1] for q in range(1, 6)], 1)
        F = np.concatenate([own, near], 1)
        sd = F[k].std(0) + 1e-9
        F = F / sd
        part = np.random.default_rng(4).integers(0, 5, len(k))
        for c in range(3):
            w, t = 1 / self.s[k, c], self.truth[k, c] - self.c[k, c]

            def fit(l):
                A, m, tm = F[k[l]], np.average(F[k[l]], 0, w[l]), np.average(t[l], 0, w[l])
                A = A - m
                G = (A * w[l, None]).T @ A
                G[np.diag_indices(len(G))] += lam * np.trace(G) / len(G)
                g = np.linalg.solve(G, (A * w[l, None]).T @ (t[l] - tm))
                return g, tm - m @ g
            g, g0 = fit(slice(None))
            new = self.c[:, c] + F @ g + g0
            for h in range(5):                                          # no known cell helps to answer itself
                q = part == h
                g, g0 = fit(~q)
                new[k[q]] = self.c[k[q], c] + F[k[q]] @ g + g0
            self.new[:, c] = new
        slope = [np.polyfit(self.truth[k, c], self.new[k, c], 1) for c in range(3)]         # a fit to levels pulls towards the middle: undo that
        self.c = np.stack([(self.new[:, c] - b) / a for c, (a, b) in enumerate(slope)], 1)
        self.c[self.told] = self.truth[self.told]

    def tune(self):
        k = np.flatnonzero(self.held)
        if opt('mend', 0) and len(k) > 1000:
            self.new = np.empty((N, 3))
            self.mend(k)
        if self.band is not None and len(k) > 100:
            whole = len(k) > 1000
            for c in range(3):
                w = 1 / self.s[k, c]
                A = np.stack([self.truth[k, c], np.ones(len(k))], 1)
                slope, at0 = np.linalg.lstsq(A * np.sqrt(w)[:, None], self.c[k, c] * np.sqrt(w), rcond=None)[0]
                q = (self.c[k, c] - at0 - slope * self.truth[k, c]) ** 2 / self.s[k, c]
                q = np.minimum(q, 9 * max(1, np.median(q) / .45))
                w = strength(q, FLAT[k] if whole and opt('bandplace', 1) else FLAT[k, :1])
                w = np.r_[w, np.zeros(FLAT.shape[1] - len(w))]
                self.band = self.band.copy()
                self.band[:, c] = self.used[:, c] + opt('band', 1.) * w
            INHERIT[0] = self.band
            if whole:
                self.said = np.exp(FLAT[[187 * 375 + 187, 187 * 375 + 372, 372 * 375 + 372, 2 * 375 + 372]] @ self.band).round(1).tolist()
        super().tune()

    said = None

    def say(self):
        return super().say() + (f', band {self.said}' if self.said else '')


INHERIT = [None]
_far = np.abs(np.arange(-2, 3))
_far = np.sort(np.stack(np.broadcast_arrays(_far[:, None], _far[None]), -1), -1) @ [1, 10]
RINGS = [(_far == f).astype(float) for f in np.unique(_far) if f]            # 1 or 2 away, straight, slanted and between: five kinds


if opt('noise', 1) or opt('colour', 0):
    pixels.Shot = Shot
pixels.Joint = Joint

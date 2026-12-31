"""A screen that does not draw the page exactly, seen as what it is: a grid of real pixels, each a blend of the cells under it.

A Mac at its usual setting draws the page big and shrinks it, and then a cell is 1.74 real pixels wide and falls somewhere else on
them every time.  Between the cells and the photo this puts the real pixels: what they show follows from the cells and three numbers
for the whole picture, and the photo sees one smooth blur of them (pixels.py learns that blur, over real pixels in place of cells).
Taken from ../mac/glass.py, where the same idea was joined to the older reader.  What is here is only the screen:

  repeat   does something repeat across the cells in what a plain fit leaves over?  If so the screen may be one of these.
  Grid     how many real pixels there are to a cell, and where on a pixel the picture starts, down and across.
  rule     how a real pixel is made of the cells it lies on.  Nobody has published what a Mac does (../mac/sources.txt), so some shapes
           of blending are tried, of the numbers and of the light, and the photo decides.
  search   the grids that fit the photo best, given the first guesses.
  draw     what every real pixel shows, given how likely each level is in each cell, and how much it changes with each cell.
"""
import numpy as np
import read
from cellcode import SIDE, decode_srgb, encode_srgb

N = SIDE * SIDE
I, J = np.divmod(np.arange(N), SIDE)
PAD = 10                                                    # cells of white kept round the picture
C = SIDE + 2 * PAD
DRAWN = 2                                                   # a Mac draws a page pixel as 2 x 2, before it shrinks it
KERNELS = ('linear', 'area', 'cubic', 'lanczos')
TOP = 8192


class Grid:
    """s: real pixels to a cell.  down, across: how far into real pixel 0 the picture's corner lies, in pixels."""

    def __init__(self, s, down, across, rule=('linear', 'numbers')):
        self.s, self.down, self.across, self.rule = s, down % 1, across % 1, rule

    def __repr__(self):
        return f'{self.s:.5f} real pixels to a cell, starting {self.down:.3f} down and {self.across:.3f} across, {" of ".join(self.rule)}'

    def but(self, **k):
        return Grid(**dict(dict(s=self.s, down=self.down, across=self.across, rule=self.rule), **k))

    def middle(self, n, start):
        """Middle of real pixel n, in cells from the picture's corner."""
        return (n + 0.5 - start) / self.s

    def first(self):
        """The first pixel kept (6 cells outside the picture) and how many."""
        a = int(np.floor(-6 * self.s))
        return a, int(np.ceil((SIDE + 6) * self.s)) - a

    def shares(self, start):
        """For every kept pixel, one way: the first cell it touches (counted in the padded picture) and its share of each cell."""
        a, H = self.first()
        at = self.middle(np.arange(a, a + H), start)
        d = np.abs(at[:, None] * DRAWN - 0.5 - np.arange(-PAD * DRAWN, (SIDE + PAD) * DRAWN)[None])
        w = shape(self.rule[0], d, self.s / DRAWN)
        w = (w / w.sum(1, keepdims=True)).reshape(H, C, DRAWN).sum(2)
        used = np.abs(w) > 1e-4
        fst, lst = used.argmax(1), C - 1 - used[:, ::-1].argmax(1)
        return fst.astype(np.int32), w, int((lst - fst).max()) + 1

    def both(self):
        fd, wd, a = self.shares(self.down)
        fa, wa, b = self.shares(self.across)
        L = max(a, b)
        cut = lambda f, w: np.ascontiguousarray(np.take_along_axis(w, np.minimum(f[:, None] + np.arange(L), C - 1), 1), np.float32)
        return fd, cut(fd, wd), fa, cut(fa, wa), L


def shape(kernel, d, shrink):
    """How much a real pixel takes of a drawn one d drawn pixels away.  (The same shapes as in ../mac/screen.py.)"""
    if kernel == 'linear':
        return np.clip(1 - d, 0, None)
    if kernel == 'cubic':
        return np.where(d < 1, 1.5 * d ** 3 - 2.5 * d ** 2 + 1, np.where(d < 2, -0.5 * d ** 3 + 2.5 * d ** 2 - 4 * d + 2, 0))
    if kernel == 'lanczos':
        x = d * min(shrink, 1)
        return np.where(x < 3, np.sinc(x) * np.sinc(x / 3), 0)
    return np.clip((1 / shrink + 1) / 2 - d, 0, min(1, 1 / shrink))


def tables(domain, level):
    """The levels as what is blended, and the curve from a blend back to light (8192 steps from -0.25 to 1.25)."""
    u = np.clip(np.linspace(-0.25, 1.25, TOP + 1), 0, 1)
    num, t = (np.asarray(level), u) if domain == 'light' else (encode_srgb(np.asarray(level)), decode_srgb(u))
    return num.astype(np.float32), t.astype(np.float32)


def curve(t, u):
    x = np.clip((u + 0.25) * (TOP / 1.5), 0, TOP - 1.001)
    i = x.astype(np.int32)
    return t[i] + (x - i).astype(np.float32) * (t[i + 1] - t[i])


def padded(P, lay):
    """Chances of the levels for each colour, (N, M) -> (C, C, M) with white outside and black rings."""
    out = []
    for c, m in enumerate(lay.M):
        q = np.zeros((C, C, m), np.float32)
        q[:, :, m - 1] = 1
        q[PAD:-PAD, PAD:-PAD] = P[c].reshape(SIDE, SIDE, m)
        out.append(q)
    return out


def doubt(q, much=0.02):
    """The same, never quite sure: a little of each level is given to the two beside it."""
    n = np.zeros_like(q)
    n[:, :, 1:] += q[:, :, :-1]
    n[:, :, :-1] += q[:, :, 1:]
    q = q + much * n
    return (q / q.sum(2, keepdims=True)).astype(np.float32)


def draw(grid, P, lay, fast=None):
    """What every kept real pixel shows: mean and leftover spread (H, H, 3), slopes (H, H, LL, 3), and the cells they belong to."""
    fd, wd, fa, wa, L = grid.both()
    H = len(fd)
    mean, rest, slope = np.empty((H, H, 3), np.float32), np.empty((H, H, 3), np.float32), np.empty((H, H, L * L, 3), np.float32)
    for c, q in enumerate(padded(P, lay)):
        num, t = tables(grid.rule[1], lay.level[c])
        lev = lay.level[c].astype(np.float32)
        if fast:
            a, b, s = np.empty((H, H), np.float32), np.empty((H, H), np.float32), np.empty((H, H, L * L), np.float32)
            fast.screen(C, lay.M[c], H, L, lev, num, t, q, doubt(q), fd, wd, fa, wa, a, b, s)
        else:
            a, b, s = by_hand(q, doubt(q), lev, num, t, fd, wd, fa, wa, L)
        mean[:, :, c], rest[:, :, c], slope[:, :, :, c] = a, b, s
    return mean, rest, slope, fd, fa, L


def by_hand(p, q, lev, num, t, fd, wd, fa, wa, L):
    """pixels.c's screen() in numpy."""
    H = len(fd)
    m, m2, lm = p @ num, p @ num ** 2, q @ lev
    v, lv, pv = np.maximum(m2 - m ** 2, 0), np.maximum(q @ lev ** 2 - lm ** 2, 1e-6), np.maximum(p @ lev ** 2 - (p @ lev) ** 2, 0)
    at = [(np.minimum(fd + i, C - 1)[:, None], np.minimum(fa + j, C - 1)[None]) for i in range(L) for j in range(L)]
    w = [np.outer(wd[:, i], wa[:, j]) for i in range(L) for j in range(L)]
    u, V = sum(a * m[k] for a, k in zip(w, at)), sum(a * a * v[k] for a, k in zip(w, at))
    big = np.argmax([a * a * (v[k] + 1e-6) for a, k in zip(w, at)], 0)
    first, second, told, slope = np.zeros((H, H), np.float32), np.zeros((H, H), np.float32), np.zeros((H, H), np.float32), np.zeros((H, H, L * L), np.float32)
    for k, (a, n) in enumerate(zip(w, at)):
        mid, sd, cov, here = u - a * m[n], np.sqrt(3 * np.maximum(V - a * a * v[n], 0)), 0, big == k
        for l in range(len(lev)):
            z = mid + a * num[l]
            x, y, e = curve(t, z), curve(t, z - sd), curve(t, z + sd)
            g = x * (2 / 3) + (y + e) / 6
            cov = cov + q[..., l][n] * (lev[l] - lm[n]) * g
            first += np.where(here, p[..., l][n] * g, 0)
            second += np.where(here, p[..., l][n] * (x * x * (2 / 3) + (y * y + e * e) / 6), 0)
        slope[:, :, k] = np.where(np.abs(a) < 0.004, 0, cov / lv[n])
        told += slope[:, :, k] ** 2 * pv[n]
    return first, np.maximum(second - first ** 2 - told, 0), slope


def plain(grid, P, lay):
    """Only the mean, quickly: the spread of the guesses is taken in through the first two terms of the curve."""
    fd, wd, _ = grid.shares(grid.down)
    fa, wa, _ = grid.shares(grid.across)
    out = []
    wd, wa = wd.astype(np.float32), wa.astype(np.float32)
    for c, q in enumerate(P):
        num, t = tables(grid.rule[1], lay.level[c])
        m = q @ num
        v = q @ num ** 2 - m ** 2
        f = lambda x: t[np.clip((x + 0.25) * (TOP / 1.5) + 0.5, 0, TOP).astype(np.int32)]
        u, v = wd @ m.astype(np.float32) @ wa.T, wd ** 2 @ v.astype(np.float32) @ (wa ** 2).T
        s = np.sqrt(3 * np.maximum(v, 0))
        out.append(f(u) * (2 / 3) + (f(u - s) + f(u + s)) / 6)
    return np.stack(out, -1).astype(np.float32)


# ------------------------------------------------------------------------------------------------ which screen is it

def repeat(rd, T):
    """How often what a plain fit leaves over repeats across the cells (cycles a cell, 0 to 0.5), and how far that stands out."""
    u, v = read.middles(np.ones((SIDE, SIDE), bool))
    on = (np.minimum(I, J) >= 2) & (np.maximum(I, J) < SIDE - 2)
    X = read.around(rd.img, rd.pl, u, v, reach=2.0, K=11)
    mx = X[on].mean(0)
    w, V = np.linalg.eigh(np.cov((X[on][::5] - mx).T))
    Z = ((X - mx) @ V[:, -130:].astype(np.float32)).astype(np.float32)
    del X
    Z /= Z[on].std(0)
    T, part, left = T.reshape(-1, 3), np.random.default_rng(1).integers(0, 2, N), np.zeros((N, 3))
    for h in (0, 1):                                            # every cell from a fit that was not learnt from it
        l, q = on & (part != h), part == h
        left[q] = T[q] - read.use(read.solve(Z[l], T[l], lam=1e-4), Z[q])
    size = 4096
    f = np.arange(size // 2 + 1) / size
    total = np.zeros((2, len(f)))
    for c in range(3):
        for d in range(1, 41):
            q = (left[:, c] * Z[:, -d] * on).reshape(SIDE, SIDE)
            for axis in (0, 1):
                s = q.sum(axis)
                total[axis] += np.abs(np.fft.rfft(s - s.mean(), size)) ** 2 / (s.var() * SIDE)
    both = np.minimum(total[0], total[1])                       # a shrunken screen repeats the same both ways
    both[f < 0.02] = 0
    k = int(np.argmax(both))
    return f[k], both[k] / 120


class Look:
    """How well a grid explains the photo: how much is left over of the photo at 5 places round some real pixels.  A guess that
    is unsure has taken on some of the photo's own noise, and explains it whatever the grid.  So the doubt is put back in: the
    cells are also drawn by lot, as likely as the guesses say, and what that changes counts as left over too."""

    def __init__(self, rds, P, lay, n=16000, seed=2):
        self.rds, self.lay = rds, lay
        g = np.random.default_rng(seed)
        self.u, self.v = g.uniform(4, SIDE - 4, (2, n))                 # near these places; each grid takes its nearest pixel
        lot = [np.eye(p.shape[1])[np.minimum((p.cumsum(1) < g.random((len(p), 1))).sum(1), p.shape[1] - 1)] for p in P]
        self.P, self.lot = padded(P, lay), padded(lot, lay)

    def left(self, grid, reach=2):
        s, n = grid.s, len(self.u)
        a, H = grid.first()
        nd, na = np.floor(self.v * s + grid.down).astype(int), np.floor(self.u * s + grid.across).astype(int)
        v, u = grid.middle(nd, grid.down), grid.middle(na, grid.across)
        r = np.arange(-reach, reach + 1)
        dy, dx = (x.ravel() for x in np.meshgrid(r, r, indexing='ij'))
        X, D = (plain(grid, P, self.lay)[(nd - a)[:, None] + dy, (na - a)[:, None] + dx].reshape(n, -1) for P in (self.P, self.lot))
        far = np.stack([u, v, u * u, v * v, u * v], 1).astype(np.float32) / SIDE ** 2
        D = np.concatenate([D - X, 0 * far], 1)
        X = np.concatenate([X, far], 1)
        X = X - X.mean(0)
        V, G = (D.T @ D).astype(np.float64), (X.T @ X).astype(np.float64)
        A, bad = G + V + 1e-6 * np.trace(G) / len(G) * np.eye(len(G)), 0
        for rd in self.rds:
            Y = read.around(rd.img, rd.pl, u, v, reach=0.3, K=3)[:, [q * 9 + k for q in range(3) for k in (0, 2, 4, 6, 8)]]
            Y = Y - Y.mean(0)
            W = np.linalg.solve(A, (X.T @ Y).astype(np.float64))
            res = Y - X @ W.astype(np.float32)
            bad += 0.5 * np.linalg.slogdet((res.T @ res + W.T @ V @ W) / n)[1] / Y.shape[1]
        return bad / len(self.rds)                                      # the smaller the better: a log of what is left over


def search(rds, P, lay, often, say=lambda *a: 0):
    """Grids that may be the screen's, the likeliest first, each with what it leaves over.  often: the repeat found above, in cycles
    a cell.  A repeat of 0.26 can be 1.26, 1.74, 2.26 or 2.74 pixels to a cell."""
    look = Look(rds[:1], P, lay, 6000)
    start, best = np.arange(0, 1, 0.25), []
    for s in sorted({round(k + d, 6) for k in (1, 2) for d in (often, -often) if 1.1 < k + d < 2.9}):
        g = Grid(*min((look.left(Grid(s, d, a)), s, d, a) for d in start for a in start)[1:])
        g = finer(look, g, 0.12, 0.0004, 2)
        best.append((look.left(g), g.s, g))
    best.sort()
    say('grids tried: ' + ', '.join(f'{b[1]:.4f} leaves {b[0]:.4f}' for b in best))
    return [b[2] for b in best]


def finer(look, g, step, ds, rounds=3):
    """Goes to the lowest point of a parabola through three tries, for each of the three numbers in turn, with ever smaller steps.
    s turns about the middle of the picture, so that it does not pull the starts along."""
    def moved(g, q, by):
        if q == 's':
            shift = (SIDE / 2) * by
            return g.but(s=g.s + by, down=g.down - shift, across=g.across - shift)
        return g.but(**{q: getattr(g, q) + by})
    now = look.left(g)
    for _ in range(rounds):
        for q, h in (('down', step), ('across', step), ('s', ds)):
            lo, hi = look.left(moved(g, q, -h)), look.left(moved(g, q, h))
            bend = lo + hi - 2 * now
            by = np.clip(0.5 * h * (lo - hi) / bend, -1.5 * h, 1.5 * h) if bend > 0 else (h if hi < lo else -h)
            t = moved(g, q, by)
            new = look.left(t)
            if new < now:
                g, now = t, new
        step, ds = step / 2.5, ds / 2.5
    return g

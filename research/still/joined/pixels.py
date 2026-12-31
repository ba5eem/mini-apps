"""The cells as every single pixel of every photo saw them.

read.py and talk.py look at a photo through a grid of places round each cell, and draw straight lines between pixels to get
there.  That mixes neighbouring pixels by an amount that differs from cell to cell, and a raw photo has had its missing
colours filled in before that.  Both look like noise to a fit that is the same for every cell.  Here nothing is drawn between
pixels.  Each pixel (of a raw photo: each photosite, which sees one colour) is one equation:

    what it shows  =  the 5 x 5 cells round it, each times a weight that depends on how far off it lies  +  noise

  learn    the weights are smooth surfaces over the distance from the cell's middle (splines), and they may change slowly
           over the picture (focus, light).  They are learnt from the reader's own guesses at all the cells.  A guess that is
           unsure counts as unsure, and so do errors that neighbours share.
  noise    how much a pixel is trusted goes with how bright it should be.  In an ordinary photo the noise of pixels beside each
           other goes together (missing colours filled in, sharpening, saving with loss).  WHITEN=1, 3 or 4 takes off first what
           earlier pixels say of a pixel's noise, which ought to help and did harm (results/tries.txt), so it is off.
  gather   the equations are added up: for every two cells near each other, how strongly the same pixels see both.  Photos
           of the same code just add up, each with its own weights, noise and places.  After this no photo is looked at.
  judge    the likeliest levels of all cells at once, each with what is known of it apart from the pixels (conjugate
           gradients); how unsure each answer is comes from the 3 x 3 cells round it, set right by some hundred cells worked out
           with 7 x 7.
  pass on  as in ../focus/field.py: a cell tells its neighbours only what follows from its having one of a few levels and what the
           error-correcting code says of it, never what the pixels said.

The known cells are treated as unknown all the way, so that they can stand in for the others.
"""
import ctypes, hashlib, os, subprocess, tempfile
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import BSpline
from scipy.special import logsumexp
import read
from cellcode import SIDE, gray

N = SIDE * SIDE
I, J = np.divmod(np.arange(N), SIDE)
EDGE = 5                                                            # white cells kept round the picture
WIDE = SIDE + 2 * EDGE
NW = WIDE * WIDE
AT = (I + EDGE) * WIDE + J + EDGE                                     # where the picture's cells are among those
OFFS = (np.arange(-2, 3)[:, None] * WIDE + np.arange(-2, 3)).ravel()  # the 5 x 5 round one
GW = 123


def compiled():
    """pixels.c as functions, or None if there is no compiler here."""
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pixels.c')
    try:
        name = os.path.join(tempfile.gettempdir(), f'still-{os.getuid()}-{hashlib.sha256(open(src, "rb").read()).hexdigest()[:12]}.so')
        if not os.path.exists(name):
            subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', src, '-o', f'{name}.{os.getpid()}', '-lm'], check=True, capture_output=True)
            os.rename(f'{name}.{os.getpid()}', name)
        lib = ctypes.CDLL(name)
    except (OSError, subprocess.CalledProcessError):
        return None
    f, i, n, k = np.ctypeslib.ndpointer(np.float32, flags='C'), np.ctypeslib.ndpointer(np.int32, flags='C'), ctypes.c_long, ctypes.c_int
    lib.gather.argtypes = [n, i, f, f, f, k, f, f]
    lib.times.argtypes = [n, k, f, f, f]
    lib.window.argtypes = [n, i, k, f, f, f]
    lib.gather.restype = lib.times.restype = lib.window.restype = None
    return lib


FAST = None if os.environ.get('NO_FAST') else compiled()
f32 = lambda a: np.ascontiguousarray(a, np.float32)
TURNED = None, None


def gather(home, h, w, y, G, z):
    """Adds the pixels to G and z (pixels.c says what those are)."""
    if FAST:
        return FAST.gather(len(home), np.ascontiguousarray(home, np.int32), f32(h), f32(w), f32(y), WIDE, G, z)
    order = np.argsort(home, kind='stable')
    cells, first, count = np.unique(home[order], return_index=True, return_counts=True)
    for t in range(0, len(cells), 4000):                             # the pixels of a cell side by side, empty places filled with nothing
        k, n = cells[t:t + 4000], count[t:t + 4000]
        at = first[t:t + 4000, None] + np.arange(n.max())
        there = np.arange(n.max()) < n[:, None]
        at = order[np.where(there, at, 0)]
        A = h[at] * there[:, :, None]
        W = (A * w[at][:, :, None]).transpose(0, 2, 1)
        z_, G_ = np.matmul(W, y[at][:, :, None])[:, :, 0], np.matmul(W, A)
        for a in range(25):
            z[k + OFFS[a]] += z_[:, a * 3:a * 3 + 3]
            for r in range(a // 5, 5):
                b = r * 5 + (a % 5 if r == a // 5 else 0)              # this cell and those after it in the row
                o = (9 * (r - a // 5) + b % 5 - a % 5) * 3
                to = (r * 5 + 5 - b) * 3
                G[k + OFFS[a], :, o:o + to] += G_[:, a * 3:a * 3 + 3, b * 3:b * 3 + to]


def times(G, m):
    """G m"""
    m = f32(m)
    if FAST:
        q = np.empty_like(m)
        FAST.times(NW, WIDE, G, m, q)
        return q
    global TURNED
    if TURNED[0] is not G:                                         # numpy is ten times quicker with the numbers of a kind side by side
        TURNED = G, np.ascontiguousarray(G.reshape(NW, 3, 41, 3).transpose(2, 1, 3, 0))
    m, q = f32(m.T), np.zeros((3, NW), np.float32)
    for o, g in enumerate(TURNED[1]):
        di = (o + 4) // 9
        step = di * WIDE + o - 9 * di
        for c in range(3):
            for d in range(3):
                q[c, :NW - step] += g[c, d, :NW - step] * m[d, step:]
                if o:
                    q[d, step:] += g[c, d, :NW - step] * m[c, :NW - step]
    return f32(q.T)


def tables(cells, G, pi, R):
    """For each cell: the part of G between the cells up to R away (the lower half), with pi on the diagonal."""
    W = 2 * R + 1
    i, j = np.divmod(np.arange(W * W), W)
    A = np.zeros((len(cells), W * W * 3, W * W * 3), np.float32)
    near = cells[:, None] + (i - R) * WIDE + j - R
    for a in range(W * W):
        for b in range(a, W * W):
            if i[b] - i[a] < 5 and abs(j[b] - j[a]) < 5:
                o = 9 * (i[b] - i[a]) + j[b] - j[a]
                A[:, b * 3:b * 3 + 3, a * 3:a * 3 + 3] = G[near[:, a], :, o * 3:o * 3 + 3].transpose(0, 2, 1)
    k = np.arange(W * W * 3)
    A[:, k, k] += pi[near].reshape(len(cells), -1)
    return A


def alone(S, pi):
    """S: how the errors of a cell's three numbers go together (n, 3, 3) -> how far off each is without its own pi."""
    B = np.linalg.inv(S.astype(np.float64))
    out = np.empty(S.shape[:2])
    for c in range(3):
        q = [k for k in range(3) if k != c]
        out[:, c] = 1 / np.maximum(B[:, c, c] - pi[:, c] - np.einsum('na,nab,nb->n', B[:, c][:, q], np.linalg.inv(B[:, q][:, :, q]), B[:, q, c]), 1e-3)
    return out


def exact(cells, G, pi, R=3):
    """For each cell: how far off each of its three numbers may be, if the cells up to R away are as unsure as pi says and all others are
    known, leaving out what was known of the number itself."""
    from scipy.linalg import cho_factor, cho_solve                  # needs the lower half only
    A = tables(cells, G, pi, R)
    n = A.shape[1]
    E, own = np.zeros((n, 3)), n // 2 - 1 + np.arange(3)
    E[own, np.arange(3)] = 1
    return alone(np.stack([cho_solve(cho_factor(a.astype(np.float64), lower=True, check_finite=False), E, check_finite=False)[own] for a in A]), pi[cells])


def window(cells, G, pi):
    """The same with the 3 x 3 cells round each cell, quickly."""
    if FAST:
        s = np.empty((len(cells), 3), np.float32)
        FAST.window(len(cells), np.ascontiguousarray(cells, np.int32), WIDE, G, f32(pi), s)
        return s
    out = []
    for k in np.array_split(cells, max(1, len(cells) // 10000)):
        A = tables(k, G, pi, 1).astype(np.float64)
        A = np.tril(A) + np.tril(A, -1).transpose(0, 2, 1)
        out.append(alone(np.linalg.solve(A, np.broadcast_to(np.eye(27)[:, 12:15], (len(k), 27, 3)))[:, 12:15], pi[k]))
    return np.concatenate(out)


# ------------------------------------------------------------------------------------------------ weights by distance

FINE = np.array([-2.5, -1.7, -1.2, -.8, -.4, 0, .4, .8, 1.2, 1.7, 2.5])
COARSE = np.array([-2.5, -1.2, -.4, .4, 1.2, 2.5])
STEPS = 5000
LIGHT = np.array([0.25, 0.6, 0.15], np.float32)
GAIN = int(os.environ.get('GAIN', 0))


def splines(breaks, drop=0):
    """Smooth bumps over the distance: a table (STEPS + 1, how many)."""
    t = np.concatenate([[breaks[0]] * 3, breaks, [breaks[-1]] * 3])
    n = len(t) - 4
    x = np.linspace(breaks[0], breaks[-1] - 1e-9, STEPS + 1)
    B = np.stack([BSpline(t, np.eye(n)[k], 3)(x) for k in range(n)], 1)
    return B[:, drop:n - drop].astype(np.float32)


TF = splines(FINE)
TC = splines(COARSE, 1)                                               # these are 0 at the far ends
NF, NC = TF.shape[1], TC.shape[1]
WHITEN = int(os.environ.get('WHITEN', 0))
BEFORE = {0: (), 1: ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, -2), (-2, 0)), 2: (), 3: ((-1, 0), (0, -1)), 4: ((-1, -1), (-1, 0), (-1, 1), (0, -1))}[WHITEN]
DOWN = np.linalg.lstsq(TF, TC, rcond=None)[0].astype(np.float32)      # the coarse ones as sums of the fine ones (exactly: the breaks are shared)


def slow(u, v):
    """How the weights may change over the picture: smooth surfaces, the last because a lens softens faster than a parabola."""
    a, b = (u - SIDE / 2) / (SIDE / 2), (v - SIDE / 2) / (SIDE / 2)
    return np.stack([a, b, a * a, a * b, b * b, (a * a + b * b - 0.67) ** 2], -1).astype(np.float32)


class Shot:
    """One photo as pixels: for each class of pixels (raw: the three colours of photosite; ordinary: the four places in a 2 x 2
    block, because the phone filled in each one's missing colours differently) where on the picture they lie."""

    def __init__(self, rd, say=None):
        self.raw = rd.sites is not None
        pl = rd.pl
        H, W = (rd.sites[0] if self.raw else rd.v).shape[:2]
        c = np.array([[-1.5, -1.5], [SIDE + 1.5, -1.5], [SIDE + 1.5, SIDE + 1.5], [-1.5, SIDE + 1.5]])
        x, y = pl(c[:, 0], c[:, 1], 1)
        x0, x1, y0, y1 = max(0, int(x.min())) // 2 * 2, min(W, int(x.max()) + 2), max(0, int(y.min())) // 2 * 2, min(H, int(y.max()) + 2)
        self.cut = np.s_[y0:y1, x0:x1]
        maps = [self.back(pl, p, x0, x1, y0, y1) for p in ((0, 1, 2) if self.raw else (1,))]
        yy, xx = np.mgrid[y0:y1, x0:x1]
        self.parts = []
        if self.raw:
            seen, colour = rd.sites[0][self.cut], rd.sites[1][self.cut]
            for p in range(3):
                self.add(maps[p], colour == p, seen[:, :, None])
        else:
            soften, rd.soften = rd.soften, 0                          # every pixel for itself
            light, rd.soften = rd.light(rd.v[self.cut]), soften
            for k in range(4):
                self.add(maps[0], (yy % 2 == k // 2) & (xx % 2 == k % 2), light, BEFORE)
        self.rng = np.random.default_rng(3)

    @staticmethod
    def back(pl, p, x0, x1, y0, y1, step=8):
        """Places in the photo -> places on the picture, for camera colour p."""
        ys, xs = np.arange(y0 - step, y1 + 2 * step, step), np.arange(x0 - step, x1 + 2 * step, step)
        X, Y = [a.astype(float) for a in np.meshgrid(xs, ys)]
        c = np.array([[20., 20.], [SIDE - 20, 20], [SIDE - 20, SIDE - 20], [20, SIDE - 20]])
        px, py = pl(c[:, 0], c[:, 1], p)
        M = read.homography(np.stack([px, py], 1), c)
        q = np.stack([X, Y, np.ones_like(X)], -1) @ M.T
        u, v = q[..., 0] / q[..., 2], q[..., 1] / q[..., 2]
        keep = lambda a: np.clip(a, -6, SIDE + 6)                     # the surfaces mean nothing far outside the picture
        for _ in range(8):
            uu, vv = keep(u), keep(v)
            fx, fy = pl(uu, vv, p)
            ax, ay = pl(uu + 0.5, vv, p)
            bx, by = pl(uu, vv + 0.5, p)
            ax, ay, bx, by = 2 * (ax - fx), 2 * (ay - fy), 2 * (bx - fx), 2 * (by - fy)
            det = ax * by - ay * bx
            ex, ey = X - fx, Y - fy
            u, v = uu + (by * ex - bx * ey) / det, vv + (ax * ey - ay * ex) / det
        at = np.mgrid[y0:y1, x0:x1].astype(float)
        at[0], at[1] = (at[0] - ys[0]) / step, (at[1] - xs[0]) / step
        return [ndi.map_coordinates(a, at, order=3, mode='nearest') for a in (u, v)]

    def add(self, uv, mask, values, before=()):
        """before: pixels already gone by, whose numbers come after the pixel's own in Y."""
        u, v = uv
        i, j = np.nonzero(mask & (u > -1) & (v > -1) & (u < SIDE + 1) & (v < SIDE + 1))
        Y = [values[i, j]] + [values[np.maximum(i + a, 0), np.clip(j + b, 0, values.shape[1] - 1)] for a, b in before]
        u, v = u[i, j], v[i, j]
        ju, iv = np.floor(u).astype(int), np.floor(v).astype(int)
        k = lambda d: np.clip(np.round((d[:, None] - 0.5 - np.arange(-2, 3) + 2.5) / 5 * STEPS), 0, STEPS).astype(np.int32)
        self.parts.append(dict(home=((iv + EDGE) * WIDE + ju + EDGE).astype(np.int32), ku=k(u - ju), kv=k(v - iv), P=slow(u, v),
                               Y=np.concatenate(Y, 1).astype(np.float32), many=values.shape[2], y=None, var=None, All=None))

    def middle(self, cells):
        """The same photo, but only the pixels that lie in some of the cells, and weights that are the same for all of them."""
        s = Shot.__new__(Shot)
        s.raw, s.rng, s.parts = self.raw, self.rng, []
        for p in self.parts:
            q = np.isin(p['home'], cells)
            s.parts.append(dict(p, home=p['home'][q], ku=p['ku'][q], kv=p['kv'][q], Y=p['Y'][q], P=None, var=None, All=None))
        return s

    def begin(self, s):
        """Takes over the weights another one has learnt from the middle."""
        for p, q in zip(self.parts, s.parts):
            W = np.zeros((NF * NF * 3 + 6 * NC * NC * 3 + 7, q['W'].shape[1]), np.float32)
            W[:NF * NF * 3], W[-7] = q['W'][:-1], q['W'][-1]
            p['W'], p['A'], p['gain'], p['seen'] = W, q['A'], q['gain'], q['seen']
            p['y'], p['var'] = p['Y'] @ q['A'], np.ones((len(p['home']), p['many']), np.float32)

    # -------------------------------------------------------------------------------- learning

    @staticmethod
    def features(p, at, X, far=None):
        """The cells round each pixel, times each bump: (pixels, NF NF 3 + 6 NC NC 3 + 7).  X: a number for each colour of every cell."""
        n = len(at)
        Bu, Bv = TF[p['ku'][at]], TF[p['kv'][at]]
        near = X[p['home'][at][:, None] + OFFS].reshape(n, 5, 15)
        t = np.matmul(Bv.transpose(0, 2, 1), near).reshape(n, NF, 5, 3).transpose(0, 1, 3, 2).reshape(n, NF * 3, 5)
        F = np.matmul(t, Bu).reshape(n, NF, 3, NF)
        if p['P'] is None:
            return np.concatenate([F.reshape(n, -1), np.full((n, 1), far or 0, np.float32)], 1)
        c = np.matmul(np.tensordot(F, DOWN, (3, 0)).transpose(0, 2, 3, 1), DOWN)          # (n, 3, NC, NC)
        P = p['P'][at]
        out = [F.reshape(n, -1)] + [c.reshape(n, -1) * P[:, q:q + 1] for q in range(P.shape[1])]
        if far is not None:
            out += [np.full((n, 1), far, np.float32), far * P]
        return np.concatenate(out, 1)

    @staticmethod
    def weights(p, at, W):
        """The weights learnt, W (features, channels) -> what each of the 75 numbers round each pixel puts into it, and the rest."""
        n, C = len(at), W.shape[1]
        P = np.zeros((n, 6), np.float32) if p['P'] is None else p['P'][at]
        Bu, Bv, Cu, Cv = TF[p['ku'][at]], TF[p['kv'][at]], TC[p['ku'][at]], TC[p['kv'][at]]
        H = np.empty((C, n, 75), np.float32)
        a, b = NF * NF * 3, NC * NC * 3
        for c in range(C):
            w = W[:a, c].reshape(NF, 3, NF).transpose(0, 2, 1).reshape(NF, NF * 3).astype(np.float32)
            t = np.matmul(Bv, w).reshape(n, 5, NF, 3).transpose(0, 1, 3, 2).reshape(n, 15, NF)
            h = np.matmul(t, Bu.transpose(0, 2, 1))                      # (n, down and colour, across)
            if p['P'] is None:
                H[c] = h.reshape(n, 5, 3, 5).transpose(0, 1, 3, 2).reshape(n, 75)
                continue
            w = W[a:a + 6 * b, c].reshape(6, 3, NC, NC).transpose(0, 3, 2, 1).astype(np.float32)    # what features() called (colour, across, down)
            w = (P @ w.reshape(6, -1)).reshape(n, NC, NC * 3)
            t = np.matmul(Cv, w).reshape(n, 5, NC, 3).transpose(0, 1, 3, 2).reshape(n, 15, NC)
            h += np.matmul(t, Cu.transpose(0, 2, 1))
            H[c] = h.reshape(n, 5, 3, 5).transpose(0, 1, 3, 2).reshape(n, 75)
        return H, np.tile(W[-1], (n, 1)) if p['P'] is None else W[-7] + P @ W[-6:]

    def learn(self, X, E, most=80000, lam=1e-6, eager=1.0):
        """X: the guesses, E: made-up errors as big as the guesses are unsure.  eager: how far to go from the weights there were
        (each time only part of what the guesses lack is made up for, so more than all the way gets there sooner)."""
        for p in self.parts:
            n = len(p['home'])
            pick = np.sort(self.rng.permutation(n)[:most])
            if p['var'] is None:
                p['var'] = np.ones((n, p['many']), np.float32)
            w = np.sqrt(1 / p['var'].mean(1))
            G = Fy = Ge = YY = 0
            for s in range(0, len(pick), 20000):
                at = pick[s:s + 20000]
                F = self.features(p, at, X, 1.0) * w[at, None]
                y = p['Y'][at] * w[at, None]
                G, Fy, YY = G + F.T @ F, Fy + F.T @ y, YY + y.T @ y
            some = pick[::3]
            for s in range(0, len(some), 20000):
                at = some[s:s + 20000]
                F = self.features(p, at, E, 0.0) * w[at, None]
                Ge = Ge + F.T @ F
            G = G.astype(np.float64) + Ge.astype(np.float64) * len(pick) / len(some)
            G[np.diag_indices(len(G))] += lam * np.trace(G) / len(G)
            Fy = Fy.astype(np.float64)
            W = np.linalg.solve(G, Fy)
            p['All'] = W = W if p['All'] is None else p['All'] + eager * (W - p['All'])
            # What the noise of the pixels before says of this one's, and of its later colours what the earlier ones say
            m = p['many']
            A = np.zeros((W.shape[1], m), np.float32)
            A[np.arange(m), np.arange(m)] = 1
            if W.shape[1] > 1 and WHITEN:
                C = YY.astype(np.float64) - W.T @ Fy - Fy.T @ W + W.T @ G @ W
                C[np.diag_indices(len(C))] *= 1 + 1e-4
                for c in range(m):
                    q = list(range(c)) + list(range(m, len(C)))
                    A[q, c] = -np.linalg.solve(C[np.ix_(q, q)], C[q, c])
            p['W'], p['y'], p['A'] = W @ A, p['Y'] @ A, A

    def noise(self, X, E, Xk, many=100000):
        """How far off the pixels are, by how bright they should be.  Leaves what is needed in p['seen'].
        Learnt from guesses, the weights come out too weak where the guesses are poor.  Xk holds the known cells alone (less the
        middle level, 0 elsewhere): how much the pixels follow those, which nothing was guessed about, says by how much."""
        for p in self.parts:
            at = np.sort(self.rng.permutation(len(p['home']))[:many])
            H, rest_ = self.weights(p, at, p['W'])
            near = p['home'][at][:, None] + OFFS
            x, e, k = (a[near].reshape(len(at), 25, 3) for a in (X, E, Xk))
            p['seen'], p['gain'] = [], np.ones((len(H), 3))
            for c, h in enumerate(H):
                h = h.reshape(-1, 25, 3)
                put, by = np.einsum('nac,nac->nc', h, x), np.einsum('nac,nac->nc', h, k)
                left, y = np.einsum('nac,nac->n', h, e), p['y'][at, c] - rest_[:, c]
                if GAIN:
                    off = y - put.sum(1)
                    by = by - by.mean(0)
                    M = by.T @ put + np.diag(np.full(3, np.mean((off - left) ** 2) / 0.15 ** 2))
                    p['gain'][c] = np.clip(1 + np.linalg.solve(M, by.T @ off), 0.7, 1.6)
                    put, left = put * p['gain'][c], np.einsum('nac,nac,c->n', h, e, p['gain'][c])
                g = put.sum(1) + rest_[:, c] if p['many'] == 1 else p['Y'][at, :3] @ LIGHT          # how bright it should be, or is
                o = (y - put.sum(1) - left) ** 2
                o = np.minimum(o, 12 * o.mean())
                knots = np.quantile(g, np.linspace(0, 1, 9))
                b = np.clip(np.searchsorted(knots, g) - 1, 0, 7)
                p['seen'].append((np.bincount(b, g, 8) / np.bincount(b, minlength=8), np.maximum(np.bincount(b, o, 8) / np.bincount(b, minlength=8), 0.05 * o.mean())))

    def gather(self, X, G, z, chunk=60000):
        for p in self.parts:
            n, C = len(p['home']), p['many']
            for s in range(0, n, chunk):
                at = np.arange(s, min(n, s + chunk))
                H, rest_ = self.weights(p, at, p['W'])
                near = X[p['home'][at][:, None] + OFFS].reshape(len(at), 75)
                for c in range(C):
                    H[c] *= np.tile(p['gain'][c], 25)
                    bright = np.einsum('na,na->n', H[c], near) + rest_[:, c] if C == 1 else p['Y'][at, :3] @ LIGHT
                    va = np.interp(bright, *p['seen'][c])
                    p['var'][at, c] = va
                    gather(p['home'][at], H[c], 1 / va, p['y'][at, c] - rest_[:, c], G, z)


# ------------------------------------------------------------------------------------------------ judging

class Joint:
    """All photos of one code, and what is thought of every cell."""

    def __init__(self, lay, shots, x, v, hold=2, only=None):
        """x, v: first guesses at the level of every cell (N, 3) and how unsure they are, as a variance.  hold: one known cell in
        this many is treated as unknown, to stand in for the others when the reader asks how good it is.  only: these cells are judged, the rest stay as they are."""
        self.lay, self.shots = lay, shots
        self.fixed = lay.frame.ravel() if only is None else lay.frame.ravel() | ~only
        self.on = np.flatnonzero(~self.fixed)
        self.known = lay.known.ravel()
        self.sym = lay.known_sym.reshape(-1, 3)
        self.truth = np.stack([lay.level[c][self.sym[:, c]] for c in range(3)], -1)
        self.truth[~lay.known.ravel()] = 0
        kn = np.flatnonzero(self.known)
        self.held = np.zeros(N, bool)
        self.held[kn[np.random.default_rng(9).permutation(len(kn))[:len(kn) // hold]]] = True
        self.told = self.known & ~self.held
        self.held &= ~self.fixed
        self.rng = np.random.default_rng(5)
        self.x, self.v = x.copy(), v.copy()
        self.x[lay.frame.ravel()], self.v[lay.frame.ravel()] = 0, 0
        self.pi, self.tau = np.empty((N, 3)), np.empty((N, 3))
        for c in range(3):
            va = lay.level[c].var()
            self.pi[:, c], self.tau[:, c] = 1 / va, 0.5 / va
        self.at = [l.copy() for l in lay.level]
        self.prior = [np.zeros((N, m)) for m in lay.M]
        self.slope, self.floor = np.ones(3), np.zeros(3)
        self.scale, self.each = np.ones(3), [np.ones(m) for m in lay.M]
        self.bits, self.like = None, None
        self.tell()

    def wide(self, a, outside):
        """The picture's cells among the white ones round it."""
        out = np.full((NW, 3), outside, np.float32)
        out[AT] = a
        return out

    def tell(self):
        """The cells whose level is simply known."""
        self.pi[self.told], self.tau[self.told] = 1e4, 1e4 * self.truth[self.told]
        fixed = self.lay.frame.ravel()
        self.x[fixed], self.v[fixed] = 0, 0

    def give(self, bits):
        """bits: for each colour (N, b), above 0 when 0 is likelier: what the error-correcting code adds."""
        self.bits = bits
        for c, b in enumerate(self.lay.b):
            side = 1 - 2.0 * ((gray(b)[0][:, None] >> np.arange(b - 1, -1, -1)) & 1)
            self.prior[c] = 0.5 * bits[c] @ side.T

    def errors(self):
        """Made-up errors at every cell, as big as the guesses are unsure, and going together with the neighbours' as they should."""
        e = self.rng.normal(size=(SIDE, SIDE, 3))
        if self.like is not None:
            # self.like: (5, 5, 3, 3), how the errors of a cell go with those of the cells round it
            K = np.zeros((SIDE, SIDE, 3, 3))
            for a in range(-2, 3):
                for b in range(-2, 3):
                    K[a % SIDE, b % SIDE] = self.like[a + 2, b + 2]
            S = np.fft.fft2(K, axes=(0, 1))
            S = (S + S.conj().transpose(0, 1, 3, 2)) / 2
            w, V = np.linalg.eigh(S)
            root = V * np.sqrt(np.maximum(w, 0))[:, :, None] @ V.conj().transpose(0, 1, 3, 2)
            e = np.fft.ifft2(np.einsum('ijab,ijb->ija', root, np.fft.fft2(e, axes=(0, 1))), axes=(0, 1)).real
            e /= e.std((0, 1))
        return e.reshape(-1, 3) * np.sqrt(self.v)

    def look(self, eager=1.0, learn=True):
        """Learns the weights and the noise from the guesses there are, and adds up all the pixels."""
        x, e, k = self.x.copy(), self.errors(), self.known
        x[k], e[k] = self.truth[k], 0
        X, E = self.wide(x, 1), self.wide(e, 0)
        Xk = self.wide(np.where(k[:, None], self.truth - 0.5, 0), 0)
        self.G, self.Z = np.zeros((NW, 3, GW), np.float32), np.zeros((NW, 3), np.float32)
        for s in self.shots:
            if learn:
                s.learn(X, E, eager=eager)
            s.noise(X, E, Xk)
            s.gather(X, self.G, self.Z)

    def judge(self, who=None, passes=80, close=2e-3):
        """For every cell: what the pixels and the other cells say of each of its three numbers: middle and spread.  who: only for
        these cells is the spread worked out again.
        The middles come from all cells at once (conjugate gradients).  The spreads come from the 3 x 3 cells round each cell, which
        makes them a little too small; how much is learnt from some hundred cells for which it is worked out properly."""
        fixed = self.fixed
        pi, tau = self.pi.copy(), self.tau.copy()
        pi[fixed], tau[fixed] = 1e6, 1e6 * self.x[fixed]
        P, T, free = self.wide(pi, 1e6), self.wide(tau, 1e6), self.wide(~fixed[:, None], 0)
        m = self.wide(self.x if self.mu is None else self.mu, 1)
        k = AT[self.on]
        B = np.linalg.inv(self.G[k][:, :, :3] + P[k][:, :, None] * np.eye(3, dtype=np.float32))            # each cell by itself, as a first idea
        r = (self.Z - times(self.G, m) + T - P * m) * free
        idea = lambda r: self.put(np.einsum('kab,kb->ka', B, r[k]))
        h = idea(r)
        d, rh = h, np.vdot(r, h)
        for self.steps in range(passes):
            Ad = (times(self.G, d) + P * d) * free
            a = rh / np.vdot(d, Ad)
            m, r = m + a * d, r - a * Ad
            h = idea(r)
            rh, was = np.vdot(r, h), rh
            if rh < close ** 2 * len(k):
                break
            d = h + rh / was * d
        self.mu = m[AT]
        now = self.on if who is None or self.fix is None else self.on[who[self.on]]
        s = np.log(np.maximum(window(AT[now], self.G, P), 1e-9).astype(np.float64))
        if who is None or self.fix is None:
            self.raw, self.fix = np.ones((N, 3)), []
            some = self.rng.permutation(len(now))[:500 if self.fixed.mean() < 0.5 else 200]
            true = np.log(exact(AT[now[some]], self.G, P))
            for c in range(3):
                A = np.stack([s[some, c], s[some, c] ** 2, np.ones(len(some))], 1)
                self.fix.append(np.linalg.lstsq(A, true[:, c] - s[some, c], rcond=None)[0])
        for c, w in enumerate(self.fix):
            self.raw[now, c] = np.exp(s[:, c] + np.clip(np.stack([s[:, c], s[:, c] ** 2, np.ones(len(s))], 1) @ w, -0.2, 3))
        self.c = self.mu + (self.pi * self.mu - self.tau) * self.raw
        self.s = self.raw.copy()
        self.m, self.P = m, P

    fix = None

    def say(self):
        d = self.lay.data.ravel()
        return f"spreads off by {self.scale.round(2).tolist()} and {np.sqrt(self.floor).round(3).tolist()}, levels by {self.slope.round(2).tolist()}, {self.steps + 1} steps, unsure {np.sqrt(self.v[d].mean(0)).round(3).tolist()}"

    mu = None

    def put(self, a):
        out = np.zeros((NW, 3), np.float32)
        out[AT[self.on]] = a
        return out

    def together(self, most=1500):
        """How the errors of a cell go with those of the cells round it, from some of the cells."""
        v = np.maximum(self.v, 1e-9).max(1)
        cells = self.on[v[self.on] > np.median(v[self.on]) * 0.5]
        i, j = I[cells], J[cells]
        cells = cells[(i > 6) & (j > 6) & (i < SIDE - 7) & (j < SIDE - 7)]
        if len(cells) < 500:
            return
        cells = self.rng.permutation(cells)[:most]
        A, k = tables(AT[cells], self.G, self.P, 2).astype(np.float64), np.arange(75)
        S = np.linalg.inv(np.tril(A) + np.tril(A, -1).transpose(0, 2, 1))
        d = 1 / np.sqrt(S[:, k, k])
        like = (S * d[:, :, None] * d[:, None]).mean(0)[:, 36:39]        # (75, 3): with the cell itself, which is the 13th of 25
        self.like = like.reshape(5, 5, 3, 3).transpose(0, 1, 3, 2)

    def tune(self):
        """From the known cells: where each level's answers sit, how far they spread, place by place, and how far to trust them."""
        k = self.held
        for c in range(3):
            s, sym = self.s[k, c], self.sym[k, c]
            w = 1 / s
            A = np.stack([self.truth[k, c], np.ones(k.sum())], 1)
            slope, at0 = np.linalg.lstsq(A * np.sqrt(w)[:, None], self.c[k, c] * np.sqrt(w), rcond=None)[0]
            self.slope[c] = slope
            self.at[c] = at0 + slope * self.lay.level[c]
            # the spread there really is: a part that goes with the one worked out, and a floor (the screen's own unevenness, the
            # model's own errors)
            o = np.minimum((self.c[k, c] - self.at[c][sym]) ** 2, 9 * s + 0.01)
            A = np.stack([np.ones(len(s)), 1 / s], 1)
            y = o / s
            (a, b) = np.linalg.lstsq(A, y, rcond=None)[0]
            if b < 0:
                a, b = y.mean(), 0.0
            if a < 0.5:
                a, b = 0.5, max(0.0, np.mean((y - 0.5) / s) / np.mean(1 / s ** 2))
            self.floor[c] = b
            self.s[:, c] = a * self.s[:, c] + b
            s = self.s[k, c]
            off = np.minimum((self.c[k, c] - self.at[c][sym]) ** 2 / s, 9)
            each = np.array([off[sym == j].mean() for j in range(self.lay.M[c])])
            self.each[c] = 0.7 * each / each.mean() + 0.3
            best = (9,)
            for t in np.geomspace(0.5, 6, 26):
                self.scale[c] = t
                d = self.chances(c, False, at=k)
                best = min(best, (-np.mean(d[np.arange(len(d)), sym]), t))
            self.scale[c] = best[1]


    def chances(self, c, prior=True, tail=True, at=slice(None)):
        """(N, levels): how likely each level is, as logarithms, from the pixels and (or not) the code.  at: only these cells."""
        t = self.each[c]
        d = -(self.c[at, c:c + 1] - self.at[c]) ** 2 / (self.s[at, c:c + 1] * self.scale[c] * t)
        d = np.logaddexp(d / 2, np.log(0.03) + d / 16 - 0.5 * np.log(8)) if tail else d / 2
        d = d - 0.5 * np.log(t)
        if prior:
            d = d + self.prior[c][at]
        return d - logsumexp(d, axis=1, keepdims=True)

    def pass_on(self, much=0.7):
        """Every cell's guess and spread, and what it tells its neighbours."""
        for c in range(3):
            p, lev = np.exp(self.chances(c)), self.lay.level[c]
            mu = p @ lev
            va = np.maximum(p @ lev ** 2 - mu ** 2, 1e-7)
            h = self.held
            o = self.on
            self.x[o, c], self.v[o, c] = mu[o], va[o] * np.clip(np.sum((mu[h] - self.truth[h, c]) ** 2) / np.sum(va[h]), 0.5, 1.5)
            s = self.s[:, c] * self.scale[c]
            pi = np.clip(1 / va - 1 / s, 0.02 / lev.var(), 1e4)
            tau = mu * (1 / s + pi) - (self.c[:, c] - p @ (self.at[c] - lev)) / s
            self.pi[:, c] += much * (pi - self.pi[:, c])
            self.tau[:, c] += much * (tau - self.tau[:, c])
        self.tell()

    def out(self):
        """Soft guesses at every bit from the pixels and the neighbours, and what the code says of the cell's other bits."""
        res = []
        for c, b in enumerate(self.lay.b):
            d, G = self.chances(c), gray(b)[0]
            own = self.bits[c] if self.bits is not None else 0
            l = np.stack([logsumexp(d[:, (G >> (b - 1 - q)) & 1 == 0], axis=1) - logsumexp(d[:, (G >> (b - 1 - q)) & 1 == 1], axis=1) for q in range(b)], 1)
            res.append(np.clip(l - own, -read.CLIP, read.CLIP))
        return res

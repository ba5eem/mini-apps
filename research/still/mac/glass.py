"""A screen that does not draw the page exactly, seen as what it is: a grid of real pixels, each a blend of the cells under it.

The readers in ../ and ../focus/ look at the photo round each CELL.  On a Mac at its usual setting that never looks the
same twice, because a cell is 1.74 real pixels wide and falls somewhere else on them every time.  This part looks at the
photo round each real PIXEL.  There the screen is the same everywhere, and all that is left to learn is one smooth blur.

  grid     how many real pixels there are to a cell, and where on a pixel the picture starts, down and across: three numbers
           for the whole picture.  The repeat that talk.py finds gives the first, up to a few possible answers.  Each is
           tried, and the one that lets the pixels explain the photo best is taken and made finer.
  rule     how a real pixel is made of the cells it lies on.  Nobody has published what a Mac does (sources.txt), so some
           shapes of blending are tried, of the numbers and of the light, and the photo decides.
  learn    pixels -> photo: one straight-line fit that changes slowly over the picture.  Learnt from the reader's guesses
           at all the cells, with their doubt counted.
  judge    for each cell, the 25 cells round it are solved for together.  What they do to the pixels is not a straight line
           when numbers are blended: a pixel half black and half white is much darker than half.  So for every pixel and cell
           the slope is worked out again from the guesses in each round.
The rest (mending by the known cells, passing guesses on, the rounds) is field.py of ../focus/, unchanged.
"""
import ctypes, hashlib, os, subprocess, sys, tempfile
import numpy as np
import read, talk                                           # talk.py says where field.py is
import field
from cellcode import SIDE, decode_srgb, encode_srgb, gray
from screen import weights

N = SIDE * SIDE
I, J = np.divmod(np.arange(N), SIDE)
PAD = 10                                                    # cells of white kept round the picture
C = SIDE + 2 * PAD
DRAWN = 2                                                   # a Mac draws a page pixel as 2 x 2, before it shrinks it
KERNELS = ('linear', 'cubic', 'lanczos', 'area')


def compiled():
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'glass.c')
    name = os.path.join(tempfile.gettempdir(), f'still-mac-{os.getuid()}-{hashlib.sha256(open(src, "rb").read()).hexdigest()[:12]}.so')
    if not os.path.exists(name):
        subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', src, '-o', f'{name}.{os.getpid()}', '-lm'], check=True, capture_output=True)
        os.rename(f'{name}.{os.getpid()}', name)
    lib = ctypes.CDLL(name)
    f, i, d = (np.ctypeslib.ndpointer(t, flags='C') for t in (np.float32, np.int32, np.float64))
    lib.pixels.argtypes, lib.pixels.restype = [ctypes.c_int] * 4 + [f] * 5 + [i, f, i, f] + [f] * 3, None
    lib.cavity.argtypes, lib.cavity.restype = [ctypes.c_int] * 6 + [i] * 5 + [f] * 5 + [i] * 2 + [f] * 4 + [i] + [f] * 2 + [d], None
    return lib


LIB = compiled()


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
        """The first pixel kept (4 cells outside the picture) and how many."""
        a = int(np.floor(-6 * self.s))
        return a, int(np.ceil((SIDE + 6) * self.s)) - a

    def shares(self, start):
        """For every kept pixel, one way: the first cell it touches (counted in the padded picture) and its share of each of L."""
        a, H = self.first()
        at = self.middle(np.arange(a, a + H), start)
        shrink = self.s / DRAWN
        d = np.abs(at[:, None] * DRAWN - 0.5 - np.arange(-PAD * DRAWN, (SIDE + PAD) * DRAWN)[None])
        w = shape(self.rule[0], d, shrink)
        w = (w / w.sum(1, keepdims=True)).reshape(H, C, DRAWN).sum(2)
        used = np.abs(w) > 1e-4
        fst, lst = used.argmax(1), C - 1 - used[:, ::-1].argmax(1)
        return fst.astype(np.int32), w, int((lst - fst).max()) + 1

    def both(self):
        fd, wd, a = self.shares(self.down)
        fa, wa, b = self.shares(self.across)
        L = max(a, b)
        cut = lambda f, w: np.take_along_axis(w, np.minimum(f[:, None] + np.arange(L), C - 1), 1).astype(np.float32)
        return fd, cut(fd, wd), fa, cut(fa, wa), L


def shape(kernel, d, shrink):
    """How much a real pixel takes of a drawn one d drawn pixels away.  (The same shapes as in screen.py.)"""
    if kernel == 'linear':
        return np.clip(1 - d, 0, None)
    if kernel == 'cubic':
        return np.where(d < 1, 1.5 * d ** 3 - 2.5 * d ** 2 + 1, np.where(d < 2, -0.5 * d ** 3 + 2.5 * d ** 2 - 4 * d + 2, 0))
    if kernel == 'lanczos':
        x = d * min(shrink, 1)
        return np.where(x < 3, np.sinc(x) * np.sinc(x / 3), 0)
    if kernel == 'area':
        return np.clip((1 / shrink + 1) / 2 - d, 0, min(1, 1 / shrink))
    raise ValueError(kernel)


def tables(domain, level):
    """The levels as what is blended, and the curve from a blend back to light (for glass.c: 8192 steps from -0.25 to 1.25)."""
    u = np.clip(np.linspace(-0.25, 1.25, 8193), 0, 1)
    return ((np.asarray(level), u) if domain == 'light' else (encode_srgb(np.asarray(level)), decode_srgb(u)))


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
    return q / q.sum(2, keepdims=True)


def draw(grid, P, lay):
    """What every kept real pixel shows: mean and leftover spread (H, H, 3), slopes (H, H, LL, 3), and the cells they belong to."""
    fd, wd, fa, wa, L = grid.both()
    H = len(fd)
    mean, rest, slope = np.empty((H, H, 3), np.float32), np.empty((H, H, 3), np.float32), np.empty((H, H, L * L, 3), np.float32)
    for c, q in enumerate(padded(P, lay)):
        num, t = tables(grid.rule[1], lay.level[c])
        a, b, s = np.empty((H, H), np.float32), np.empty((H, H), np.float32), np.empty((H, H, L * L), np.float32)
        LIB.pixels(C, lay.M[c], H, L, lay.level[c].astype(np.float32), num.astype(np.float32), t.astype(np.float32), q, doubt(q).astype(np.float32), fd, wd, fa, wa, a, b, s)
        mean[:, :, c], rest[:, :, c], slope[:, :, :, c] = a, b, s
    return mean, rest, slope, fd, fa, L


def plain(grid, P, lay):
    """Only the mean, quickly: the spread of the guesses is taken in through the first two terms of the curve."""
    fd, wd, _ = grid.shares(grid.down)
    fa, wa, _ = grid.shares(grid.across)
    out = []
    for c, q in enumerate(padded(P, lay)):
        num, t = tables(grid.rule[1], lay.level[c])
        m = q @ num
        v = q @ num ** 2 - m ** 2
        wd, wa, t = wd.astype(np.float32), wa.astype(np.float32), t.astype(np.float32)
        f = lambda x: t[np.clip((x + 0.25) * (8192 / 1.5) + 0.5, 0, 8192).astype(np.int32)]
        u, v = wd @ m.astype(np.float32) @ wa.T, wd ** 2 @ v.astype(np.float32) @ (wa ** 2).T
        s = np.sqrt(3 * np.maximum(v, 0))
        out.append(f(u) * (2 / 3) + (f(u - s) + f(u + s)) / 6)
    return np.stack(out, -1).astype(np.float32)


class Look:
    """How well a grid explains the photo: how much is left over of the photo at 5 places round some real pixels.  A guess that
    is unsure has taken on some of the photo's own noise, and explains it whatever the grid.  So the doubt is put back in: the
    cells are also drawn by lot, as likely as the guesses say, and what that changes counts as left over too."""

    def __init__(self, rd, P, lay, n=16000, seed=2):
        self.rd, self.P, self.lay = rd, P, lay
        g = np.random.default_rng(seed)
        self.u, self.v = g.uniform(4, SIDE - 4, (2, n))                 # near these places; each grid takes its nearest pixel
        self.lot = [np.eye(p.shape[1])[np.minimum((p.cumsum(1) < g.random((len(p), 1))).sum(1), p.shape[1] - 1)] for p in P]

    def left(self, grid, reach=2):
        rd, s, n = self.rd, grid.s, len(self.u)
        a, H = grid.first()
        nd, na = np.floor(self.v * s + grid.down).astype(int), np.floor(self.u * s + grid.across).astype(int)
        v, u = grid.middle(nd, grid.down), grid.middle(na, grid.across)
        Y = read.around(rd.img, rd.pl, u, v, reach=0.3, K=3)[:, [q * 9 + k for q in range(3) for k in (0, 2, 4, 6, 8)]]
        r = np.arange(-reach, reach + 1)
        dy, dx = (x.ravel() for x in np.meshgrid(r, r, indexing='ij'))
        X, D = (plain(grid, P, self.lay)[(nd - a)[:, None] + dy, (na - a)[:, None] + dx].reshape(n, -1) for P in (self.P, self.lot))
        far = np.stack([u, v, u * u, v * v, u * v], 1).astype(np.float32) / SIDE ** 2
        D = np.concatenate([D - X, 0 * far], 1)
        X = np.concatenate([X, far], 1)
        X, Y = X - X.mean(0), Y - Y.mean(0)
        V, G = (D.T @ D).astype(np.float64), (X.T @ X).astype(np.float64)
        W = np.linalg.solve(G + V + 1e-6 * np.trace(G) / len(G) * np.eye(len(G)), (X.T @ Y).astype(np.float64))
        res = Y - X @ W.astype(np.float32)
        return 0.5 * np.linalg.slogdet((res.T @ res + W.T @ V @ W) / n)[1] / Y.shape[1]   # the smaller the better: a log of what is left over


def search(rd, P, lay, often, say=lambda *a: 0):
    """Grids that may be the screen's, the likeliest first, each with what it leaves over.  often: the repeat found by talk.py,
    in cycles a cell.  A repeat of 0.26 can be 1.26, 1.74, 2.26 or 2.74 pixels to a cell."""
    look = Look(rd, P, lay, 6000)
    start, best = np.arange(0, 1, 0.25), []
    for s in sorted({round(k + d, 6) for k in (1, 2) for d in (often, -often) if 1.1 < k + d < 2.9}):
        g = Grid(*min((look.left(Grid(s, d, a)), s, d, a) for d in start for a in start)[1:])
        g = finer(look, g, 0.12, 0.0004, 2)
        best.append((look.left(g), g.s, g))
    best.sort()
    say('grids tried: ' + ', '.join(f'{b[1]:.4f} leaves {b[0]:.4f}' for b in best))
    return [b[2] for b in best]


def prove(photos, lay, Z, x, v, p, grid, score):
    """An honest trial of one grid: the blur is learnt from some of the cells, and the known cells are judged with it.  Returns the
    share of the known cells' bits that comes back.  What is left over of the photo (Look) can mislead when the guesses are poor,
    for they have taken on the photo's own noise."""
    k = np.flatnonzero(lay.known.ravel())
    more = np.random.default_rng(8).permutation(np.flatnonzero(lay.data.ravel()))[:16000]
    f = Glass(lay, Z, photos, grid, cells=np.sort(np.concatenate([k, more])), blocks=4, kept=100)
    f.start(x, v, p)
    f.learn()
    f.cavity(np.flatnonzero(np.isin(f.on, k)))
    f.check()
    return score(f.out())


def choose(photos, lay, Z, x, v, p, often, score, say=lambda *a: 0, most=2):
    """The screen: grid and rule, chosen by the known cells.  All the photos are of one screen."""
    look, best = Look(photos[0], p, lay), []
    trial = lambda g: prove(photos, lay, Z, x, v, p, g, score)
    for g in search(photos[0], p, lay, often, say)[:most]:
        g = finer(look, g, 0.05, 0.0002, 2)
        best.append((trial(g), g.s, g))
    say('the known cells say: ' + ', '.join(f'{b[1]:.4f} carries {b[0]:.4f}' for b in best))
    top, _, g = max(best)
    said = {g.rule: top, ('linear', 'light'): trial(g.but(rule=('linear', 'light')))}
    domain = max(said, key=said.get)[1]
    for k in KERNELS[1:]:
        said[k, domain] = trial(g.but(rule=(k, domain)))
    say('rules: ' + ', '.join(f'{" of ".join(r)} {q:.4f}' for r, q in sorted(said.items(), key=lambda t: -t[1])))
    g = finer(look, g.but(rule=max(said, key=said.get)), 0.03, 0.0001)
    say(f'the screen: {g}')
    return g, max(said.values())


def again(photos, lay, Z, f, score, say=lambda *a: 0):
    """Looks for the grid and the rule once more, with the better guesses of f (a Glass).  None: they stay."""
    look, now = Look(photos[0], f.p, lay), f.grid
    trial = lambda g: prove(photos, lay, Z, f.x, f.v, f.p, g, score)
    said = {now: trial(now)}
    near = finer(look, now, 0.03, 0.0001)
    said[near] = trial(near)
    g = max(said, key=said.get)
    for k in KERNELS:
        if k != g.rule[0]:
            t = finer(look, g.but(rule=(k, g.rule[1])), 0.02, 0.0001, 1)
            said[t] = trial(t)
    best = max(said, key=said.get)
    say('looked again: ' + ', '.join(f'{g} {q:.4f}' for g, q in sorted(said.items(), key=lambda t: -t[1])[:3]))
    return best if best is not now else None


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


def chances_of(cells, lay):
    """Soft guesses at the bits -> chances of each level, for each colour (N, M), with the frame known to be black."""
    from scipy.special import logsumexp
    out = []
    for c, b in enumerate(lay.b):
        p = 0.5 * cells[c] @ (1 - 2.0 * ((gray(b)[0][:, None] >> np.arange(b - 1, -1, -1)) & 1)).T
        p = np.exp(p - logsumexp(p, axis=1, keepdims=True))
        p[lay.frame.ravel()] = np.eye(1, lay.M[c])
        out.append(p)
    return out


def squeeze(X, n):
    """The n directions in which some patches of photo vary most, each with spread 1, and the turn that gives them."""
    X = np.concatenate(X, 1)
    mx = X.mean(0)
    w, V = np.linalg.eigh(np.cov((X[::5] - mx).T))
    turn = (V[:, -n:] / np.sqrt(w[-n:])).astype(np.float32)
    return (X - mx) @ turn, turn


def bumps(dy, dx):
    """What a blur can be made of: round bumps of six widths, and slopes and stretches of two of them (distances in real pixels)."""
    r2, out = dy ** 2 + dx ** 2, []
    for w in (0.4, 0.55, 0.75, 1.0, 1.4, 2.0):
        g = np.exp(-r2 / (2 * w * w)) / w ** 2
        out.append(g)
        if w in (0.55, 1.0):
            out += [g * dx / w, g * dy / w, g * (dx ** 2 - dy ** 2) / w ** 2, g * dx * dy / w ** 2]
    return np.stack(out, -1)


class Glass(field.Field):
    """field.py's rounds, with the real pixels between the cells and the photo."""
    LOOSE = float(os.environ.get('LOOSE', 0))            # how far the blur may stray from the tied one, in spreads of the noise
    VIEW = 9                                                # real pixels across that are taken to matter to the photo round a cell
    BLOCKS = 12                                             # places over the picture with a blur of their own when cells are judged

    def __init__(self, lay, Z, photos, grid, cells=None, blocks=12, kept=int(os.environ.get('KEPT', 130))):
        """Z: the photo round every cell, as field.py has it (used for mending).  photos: readers.  grid: the screen.
        cells: learn from these cells alone, to try a grid quickly."""
        super().__init__(lay, Z, phase=(grid.s % 1) or None)
        self.BLOCKS, self.photos, self.kept = blocks, photos, kept
        if cells is not None:
            row = np.searchsorted(self.on, cells)
            self.on, self.Z, self.P, self.Q, self.nb = cells, self.Z[row], self.P[row], self.Q[row], self.nb[row]
            self.rough = self.rough[row]
        self.move(grid)

    def move(self, grid):
        """Looks at the photos at the pixels of another grid."""
        self.grid, photos, kept, self.cov, self.white, self.first_ = grid, self.photos, self.kept, None, None, True
        a, self.H = grid.first()
        i, j = I[self.on], J[self.on]
        nd, na = np.floor((i + 0.5) * grid.s + grid.down).astype(int), np.floor((j + 0.5) * grid.s + grid.across).astype(int)
        v, u = grid.middle(nd, grid.down), grid.middle(na, grid.across)
        self.Zp, self.turn_ = squeeze([read.around(rd.img, rd.pl, u, v, reach=2.0, K=11) for rd in photos], kept if len(photos) == 1 else kept + 30)
        o = np.linspace(-2, 2, 11) * grid.s
        self.places_, self.photos_ = np.stack([x.ravel() for x in np.meshgrid(o, o, indexing='ij')]), len(photos)
        r = self.VIEW // 2
        self.py, self.px = (nd - a - r).astype(np.int32), (na - a - r).astype(np.int32)
        q = np.arange(self.VIEW ** 2)
        self.view = (q // self.VIEW, q % self.VIEW)
        near = np.maximum(abs(self.view[0] - r), abs(self.view[1] - r)) <= 2
        self.near, self.K = np.flatnonzero(np.repeat(near, 3)), 3 * self.VIEW ** 2
        b = self.BLOCKS
        self.where = ((i * b // SIDE) * b + j * b // SIDE).astype(np.int32)
        self.size = np.bincount(self.where, minlength=b * b)
        self.Pb = np.stack([np.bincount(self.where, self.P[:, k], b * b) / np.maximum(self.size, 1) for k in range(self.P.shape[1])], 1).astype(np.float32)
        self.some = (np.random.default_rng(5).random(len(self.on)) < 1 / 16).astype(np.int32)

    def start(self, x, v, p):
        super().start(x, v)
        self.p = p

    def pad(self, x, outside):
        out = np.full((C, C, 3), outside, np.float32)
        out[PAD:-PAD, PAD:-PAD] = x.reshape(SIDE, SIDE, 3)
        return out

    def seen(self, at):
        """The pixels in view of some cells: (n, 3 VV)."""
        return self.mean[self.py[at, None] + self.view[0], self.px[at, None] + self.view[1]].reshape(-1, self.K)

    def ask(self, G, r, pi, tau, all, at=None):
        """glass.c's cavity, for the way things stand.  at: only these rows."""
        at = np.arange(len(self.on)) if at is None else at
        n, i32 = len(at), lambda x: np.ascontiguousarray(x[at], np.int32)
        mu, var, cov = np.empty((n, 3), np.float32), np.empty((n, 3), np.float32), np.zeros((self.BLOCKS ** 2, self.K, self.K))
        LIB.cavity(n, C, self.H, self.L_, self.VIEW, self.R, i32(I[self.on] + PAD), i32(J[self.on] + PAD), i32(self.py), i32(self.px), i32(self.where),
                   (1 / self.rough[at]).astype(np.float32), G, r, self.rest, self.slope, self.fd, self.fa, self.pad(self.x, 1.0), self.pad(self.v, 0.0),
                   self.pad(pi, 1e5), self.pad(tau, 1e5), i32(all), mu, var, cov)
        full = np.bincount(self.where[at], all[at], self.BLOCKS ** 2)
        if full.any():
            cov = np.triu(cov) + np.triu(cov, 1).transpose(0, 2, 1)
            self.cov = cov * (self.size / np.maximum(full, 1))[:, None, None]
        return mu, var

    def draw(self):
        self.mean, self.rest, self.slope, self.fd, self.fa, self.L_ = draw(self.grid, self.p, self.lay)

    def again(self):
        """What the pixels as guessed now do not explain, with the blur learnt before."""
        self.draw()
        self.e = self.Zp @ self.white - self.P @ self.W0
        for k in range(self.BLOCKS ** 2):
            at = np.flatnonzero(self.where == k)
            X = self.seen(at)
            self.e[at] -= sum((X * self.P[at, b:b + 1]) @ self.W[b] for b in range(len(self.W)))

    def learn(self, lam=1e-6):
        """Pixels -> photo.  self.W: (terms, 3VV, D) after whitening."""
        self.draw()
        n, B, K = len(self.on), self.P.shape[1], self.K
        if self.cov is None:                                            # errors of cells taken as separate, for the first time
            v, at = np.maximum(self.v, 1e-6), np.flatnonzero(self.some)
            self.ask(np.zeros((self.BLOCKS ** 2, K, K), np.float32), np.zeros((len(at), K), np.float32), 1 / v, self.x / v, self.some, at)
        parts = [(b, np.arange(K) if b < 3 else self.near) for b in range(B)]
        starts = np.cumsum([0] + [len(at) for _, at in parts] + [B])
        T, D = starts[-1], self.Zp.shape[1]
        def rows(at):
            X = self.seen(at)
            return np.concatenate([X[:, c] * self.P[at, b:b + 1] if len(c) < K else X * self.P[at, b:b + 1] for b, c in parts] + [self.P[at]], 1)
        G, FZ, chunks = np.zeros((T, T)), np.zeros((T, D)), [np.arange(a, min(n, a + 20000)) for a in range(0, n, 20000)]
        for at in chunks:
            F = rows(at)
            G += F.T @ F
            FZ += F.T @ self.Zp[at]
        extra = np.zeros((T, T))
        flat = self.cov.reshape(len(self.cov), -1)
        for i, (a, ca) in enumerate(parts):
            for j, (b, cb) in enumerate(parts[i:], i):
                M = ((self.Pb[:, a] * self.Pb[:, b]) @ flat).reshape(K, K)[np.ix_(ca, cb)]
                extra[starts[i]:starts[i + 1], starts[j]:starts[j + 1]] = M
                extra[starts[j]:starts[j + 1], starts[i]:starts[i + 1]] = M.T
        G += extra
        G[np.diag_indices(T)] += lam * np.trace(G) / T
        if self.white is None:
            W = np.linalg.solve(G, FZ)
            self.white, _ = self.whiten(W, extra, rows, chunks)
        for _ in range(2 if self.first_ else 1):
            W = self.tied(G, FZ, parts, starts)
            if self.LOOSE:
                pull = np.full(T, 1 / self.LOOSE ** 2)
                pull[starts[-2]:] = 1e-3
                W = W + np.linalg.solve(G + np.diag(pull), FZ - G @ W)
            self.white, left = self.whiten(W, extra, rows, chunks)
        self.first_ = False
        self.e = left @ self.white                                      # what the pixels as guessed do not explain
        W = W @ self.white
        self.W0 = W[starts[-2]:].astype(np.float32)
        self.W = np.zeros((B, K, D), np.float32)
        for i, (b, at) in enumerate(parts):
            self.W[b, at] = W[starts[i]:starts[i + 1]]
        spare = (self.e ** 2).mean(1)
        r = self.VIEW // 2
        X = self.mean[self.py[:, None] + r + np.array([-1, 0, 0, 0, 1]), self.px[:, None] + r + np.array([0, -1, 0, 1, 0])].reshape(n, -1)
        light = np.concatenate([X, X[:, :3] + X[:, 3:6] + X[:, 6:9], self.Q[:, -1:]], 1)
        guess = read.use(read.solve(light, np.minimum(spare, 6 * spare.mean())[:, None], lam=1e-6), light)[:, 0]
        self.rough = np.clip(guess / guess.mean(), 0.25, 4).astype(np.float32)

    def whiten(self, W, extra, rows, chunks):
        """What W leaves over, and the turn that makes it noise of spread 1 every way."""
        n, D, W32 = len(self.on), self.Zp.shape[1], W.astype(np.float32)
        left = np.concatenate([self.Zp[at] - rows(at) @ W32 for at in chunks])
        Cn = ((left / self.rough[:, None]).T @ left).astype(np.float64) / n + W.T @ (extra / n) @ W
        Cn[np.diag_indices(D)] += 1e-6 * np.trace(Cn) / D
        return np.linalg.inv(np.linalg.cholesky(Cn)).T.astype(np.float32), left

    def tied(self, G, FZ, parts, starts):
        """The best blur that is the same bump round every pixel, whichever pixel and whichever place in the photo.  It has a few
        hundred numbers to learn where a free fit has a hundred thousand, so what the guesses got wrong bends it far less."""
        white, r = self.white.astype(np.float64), self.VIEW // 2
        dy, dx = (self.places_[q][None] - (self.view[q] - r)[:, None] for q in (0, 1))
        f = bumps(dy, dx)                                               # (pixels, places in the patch, bumps)
        turn = (self.turn_ @ white).reshape(self.photos_, 3, f.shape[1], -1)
        B = np.einsum('kdq,ipdj->kjipq', f, turn).reshape(len(f), white.shape[0], -1)      # (pixels, D, bumps of each photo and colour)
        m, blocks = B.shape[2], []
        for i, (b, at) in enumerate(parts):
            for c in range(3):
                q = np.flatnonzero(at % 3 == c)
                blocks.append((starts[i] + q, B[at[q] // 3]))
        last = np.arange(starts[-2], starts[-1])                        # the constants are free
        M, y = np.zeros((len(blocks) * m,) * 2), np.zeros(len(blocks) * m)
        free = np.linalg.inv(G[np.ix_(last, last)])
        G2 = G - G[:, last] @ free @ G[last]
        F2 = (FZ - G[:, last] @ free @ FZ[last]) @ white
        for i, (a, Ba) in enumerate(blocks):
            y[i * m:(i + 1) * m] = np.tensordot(Ba, F2[a], ((0, 1), (0, 1)))
            for j, (b, Bb) in enumerate(blocks[i:], i):
                GB = (G2[np.ix_(a, b)] @ Bb.reshape(len(b), -1)).reshape(-1, m)
                M[i * m:(i + 1) * m, j * m:(j + 1) * m] = Ba.reshape(-1, m).T @ GB
        M = np.triu(M) + np.triu(M, 1).T
        size = np.sqrt(np.diag(M)) + 1e-9
        M = M / size / size[:, None]
        M[np.diag_indices(len(M))] += 1e-5
        x = (np.linalg.solve(M, y / size) / size).reshape(len(blocks), m)
        W = np.zeros_like(FZ)
        for (a, Ba), t in zip(blocks, x):
            W[a] = Ba @ t
        W[last] = free @ (FZ[last] @ white - G[last] @ W)
        return W @ np.linalg.inv(white)

    def cavity(self, at=None):
        at = np.arange(len(self.on)) if at is None else at
        W = np.einsum('kb,bij->kij', self.Pb, self.W)                   # the blur of each place
        G = (W @ W.transpose(0, 2, 1)).astype(np.float32)
        r, where, on = np.empty((len(at), self.K), np.float32), self.where[at], self.on[at]
        for k in range(len(W)):
            q = where == k
            r[q] = self.e[at[q]] @ W[k].T
        mu, var = self.ask(G, r, self.pi, self.tau, self.some if len(at) == len(self.on) else 0 * self.some, at)
        var = var.astype(np.float64)
        pr = np.maximum(1 / var - self.pi[on], 1e-3)
        self.c, self.s = np.zeros((N, 3)), np.ones((N, 3))
        self.s[on] = 1 / pr
        self.c[on] = (mu / var - self.tau[on]) / pr

    def pass_on(self, much=0.6):
        self.p = []
        for c in range(3):
            p, lev = np.exp(self.chances(c, tail=False)), self.lay.level[c]
            mu = p @ lev
            va = np.maximum(p @ lev ** 2 - mu ** 2, 1e-6)
            self.x[:, c], self.v[:, c] = mu, va
            s = self.s[:, c] * self.scale[c]
            pi = np.clip(1 / va - 1 / s, 0.02 / lev.var(), 1e5)
            tau = mu * (1 / s + pi) - (self.c[:, c] - p @ (self.at[c] - lev)) / s
            self.pi[:, c] += much * (pi - self.pi[:, c])
            self.tau[:, c] += much * (tau - self.tau[:, c])
            p[self.sure] = np.eye(self.lay.M[c])[self.sym[self.sure, c]] if not self.lay.frame.ravel()[self.sure].all() else np.eye(1, self.lay.M[c])
            self.p.append(p)
        self.x[self.sure], self.v[self.sure] = self.truth[self.sure], 0
        self.fix()

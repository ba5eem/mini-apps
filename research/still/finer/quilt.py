"""The last part of the reader for pictures with many cells: the picture is cut into patches, and each is judged by itself.

../focus/field.py describes the whole picture by one model that changes smoothly.  For 750 x 750 cells that takes 5 GB, and from very near the
photo goes from sharp to soft and from bright to dark faster than a smooth model likes.  Here every patch has a model of its own (field.py as it
is, on a small square), and the patches only tell each other what they think of the cells along their borders.  The error-correcting code
still lies over the whole picture.

  first    the levels taken so far teach each patch a straight-line fit from the photo to the levels, better than one fit for all
  rounds   field.py judges every cell of a patch with its 24 neighbours; the code makes the guesses better; and so on
"""
import importlib.util, os, sys, types
import numpy as np
from scipy.special import logsumexp
import cellcode, read
from cellcode import gray
HERE = os.path.dirname(os.path.abspath(__file__))
SIDE, RING, DIM = cellcode.SIDE, 3, int(os.environ.get('DIM', 130))
CUT = int(os.environ.get('CUT', max(1, round(SIDE / 190))))              # patches across


def field_for(side):
    """../focus/field.py for a square of `side` cells."""
    real, cellcode.SIDE = cellcode.SIDE, side
    try:
        spec = importlib.util.spec_from_file_location(f'field{side}', os.path.join(HERE, '..', 'focus', 'field.py'))
        m = importlib.util.module_from_spec(spec)
        sys.modules[f'field{side}'] = m
        spec.loader.exec_module(m)
    finally:
        cellcode.SIDE = real
    return m


def zero(b):
    """(levels, bits): 1 where the bit of that level is 0, -1 where it is 1"""
    return 1 - 2.0 * ((gray(b)[0][:, None] >> np.arange(b - 1, -1, -1)) & 1)


class Quilt:
    def __init__(self, photos, lay, T, say):
        self.lay, self.say, self.photos = lay, say, photos
        self.rng = np.random.default_rng(6)
        n = SIDE + 2 * RING                                              # the picture with a little of the white page round it
        grow = lambda a, v: np.pad(a, [(RING, RING)] * 2 + [(0, 0)] * (a.ndim - 2), constant_values=v)
        self.white, self.black = grow(np.zeros((SIDE, SIDE), bool), True), grow(lay.frame, False)
        self.known, self.sym = grow(lay.known, False), grow(lay.known_sym, 0)
        T = np.where(lay.frame[:, :, None], 0, T)
        for c in range(3):
            T[:, :, c][lay.known] = lay.level[c][lay.known_sym[:, :, c]][lay.known]
        self.x, self.v = grow(T, 1.0), np.zeros((n, n, 3))                # guess at every level and how unsure it is
        self.pi, self.tau = np.full((n, n, 3), 1e5), 1e5 * self.x
        self.cells = [np.zeros((SIDE, SIDE, b)) for b in lay.b]            # soft guesses at the bits
        edge = np.round(np.linspace(0, SIDE, CUT + 1)).astype(int)
        self.size = int(np.diff(edge).max()) + 2 * RING
        self.F = field_for(self.size)
        starts = [(min(edge[i], n - self.size), min(edge[j], n - self.size)) for i in range(CUT) for j in range(CUT)]
        self.basis = [self.directions(rd) for rd in photos]
        self.repeat, self.sums = None, np.zeros((2, 3, 40, SIDE))         # of what the first fits leave over, by row and by column
        ready = [self.look(a, b) for a, b in starts]
        self.find_repeat()
        self.patches = [self.patch(p) for p in ready]
        for f in self.patches:
            self.tell(f)

    def directions(self, rd):
        """The DIM directions in which the photo round a cell varies most, the same for every patch: middle, directions, spread."""
        i, j = np.divmod(np.random.default_rng(1).choice(SIDE * SIDE, min(60000, SIDE * SIDE // 3), replace=False), SIDE)
        X = read.around(rd.img, rd.pl, j + .5, i + .5, reach=2.0, K=11)
        mx = X.mean(0)
        V = np.linalg.eigh(np.cov((X - mx).T))[1][:, -DIM:].astype(np.float32)
        return mx, V, ((X - mx) @ V).std(0)

    def look(self, a, b):
        """The patch whose first cell, border and all, is (a, b) of the grown picture: the photo round its cells, and a first fit."""
        n, lay, sl = self.size, self.lay, np.s_[a:a + self.size, b:b + self.size]
        ring = np.ones((n, n), bool)
        ring[RING:-RING, RING:-RING] = False
        fixed = self.white[sl] | self.black[sl]
        on = ~(fixed | ring)
        i, j = np.nonzero(on)
        i, j = i + a - RING, j + b - RING                                # rows and columns of the picture
        Z = np.concatenate([(read.around(rd.img, rd.pl, j + .5, i + .5, reach=2.0, K=11) - mx) @ V / sd for rd, (mx, V, sd) in zip(self.photos, self.basis)], 1)
        t, half = self.x[sl][on], self.rng.integers(0, 2, len(i))
        left = t - self.straight(Z, t, half)
        for c in range(3):
            for d in range(40):
                q = left[:, c] * Z[:, -1 - d]
                self.sums[0, c, d] += np.bincount(i, q, SIDE)
                self.sums[1, c, d] += np.bincount(j, q, SIDE)
        return types.SimpleNamespace(sl=sl, ring=ring, fixed=fixed, on=on, i=i, j=j, Z=Z, t=t, half=half)

    def straight(self, Z, t, half):
        """A straight-line fit from the photo to the levels taken so far.  No cell is answered by a fit that saw it."""
        y = np.empty((len(t), 3))
        for h in (0, 1):
            y[half == h] = read.use(read.solve(Z[half != h], t[half != h], lam=1e-4), Z[half == h])
        return y

    def find_repeat(self):
        """As find_phase() in ../focus/talk.py: a Mac that draws big and shrinks makes cells look different in a pattern that repeats."""
        size = 8192
        f = np.arange(size // 2 + 1) / size
        s = self.sums - self.sums.mean(-1, keepdims=True)
        power = (np.abs(np.fft.rfft(s, size, axis=-1)) ** 2 / (s.var(-1, keepdims=True) * SIDE)).sum((1, 2))
        both = np.minimum(power[0], power[1])
        both[f < 0.02] = 0
        k = int(np.argmax(both))
        self.repeat = f[k] if both[k] / 120 > 3 else None
        self.say(f'a repeat of {f[k]:.4f} cycles a cell stands out {both[k] / 120:.1f} times: {"used" if self.repeat else "left alone"}')

    def patch(self, p):
        """field.py's model of a patch, before the first round."""
        lay, n, sl, on = self.lay, self.size, p.sl, p.on
        part = types.SimpleNamespace(M=lay.M, b=lay.b, level=lay.level, frame=p.fixed | p.ring, known=self.known[sl] & ~p.ring, known_sym=self.sym[sl])
        whole = np.zeros((n * n, p.Z.shape[1]), np.float32)
        whole[on.ravel()] = p.Z
        f = self.F.Field(part, whole, phase=self.repeat)
        f.sl, f.ring, f.mine = sl, (p.ring & ~p.fixed), on
        f.sure = p.fixed.ravel()
        f.truth[self.white[sl].ravel()] = 1.0
        Z = p.Z
        if self.repeat:
            u, v = 2 * np.pi * p.j * self.repeat, 2 * np.pi * p.i * self.repeat
            Z = np.concatenate([Z] + [Z[:, -60:] * w[:, None].astype(np.float32) for w in (np.cos(u), np.sin(u), np.cos(v), np.sin(v))], 1)
        y = self.straight(Z, p.t, p.half)
        x, v = np.zeros((n * n, 3)), np.zeros((n * n, 3))
        at, kn = on.ravel(), part.known[on]
        sy = part.known_sym[on][kn]
        for c, m in enumerate(lay.M):
            mu = np.array([y[kn, c][sy[:, c] == k].mean() for k in range(m)])
            va = np.mean((y[kn, c] - mu[sy[:, c]]) ** 2)
            d = -(y[:, c:c + 1] - mu) ** 2 / (2 * va)
            q = np.exp(d - logsumexp(d, axis=1, keepdims=True))
            x[at, c] = q @ lay.level[c]
            v[at, c] = q @ lay.level[c] ** 2 - x[at, c] ** 2
            G = zero(lay.b[c])
            self.put(f, c, np.stack([np.log(q @ (G[:, k] > 0) + 1e-12) - np.log(q @ (G[:, k] < 0) + 1e-12) for k in range(lay.b[c])], 1), at)
        f.start(x, v)
        self.give_back(f)
        p.Z = None
        return f

    def put(self, f, c, l, at):
        """Soft guesses at the bits of colour c of the cells `at` of a patch -> where they belong in the picture."""
        i, j = np.divmod(np.flatnonzero(at), self.size)
        i, j = i + f.sl[0].start - RING, j + f.sl[1].start - RING
        self.cells[c][i, j] = np.clip(l, -read.CLIP, read.CLIP)

    def give_back(self, f):
        """What a patch thinks of its own cells -> the picture, where its neighbours can see it."""
        m = f.mine
        for whole, own in ((self.x, f.x), (self.v, f.v), (self.pi, f.pi), (self.tau, f.tau)):
            whole[f.sl][m] = own.reshape(self.size, self.size, 3)[m]

    def tell(self, f):
        """What the neighbours think of the cells along a patch's border -> the patch."""
        r = f.ring.ravel()
        for whole, own in ((self.x, f.x), (self.v, f.v), (self.pi, f.pi), (self.tau, f.tau)):
            own[r] = whole[f.sl][f.ring]

    def round(self):
        for f in self.patches:
            f.round_ = f.round()
            for c in range(3):
                self.put(f, c, f.round_[c][f.on], f.mine.ravel())
            del f.round_
        l = self.score()
        self.say(f'judged in {len(self.patches)} patches: the known cells carry {l:.3f} of their bits')
        return l

    def pass_on(self):
        for f in self.patches:
            f.pass_on()
            f.S = None
            self.give_back(f)
        for f in self.patches:
            self.tell(f)

    def give(self, llr):
        """What the code adds to each coded bit -> the patches.  The known cells are not in the code.  They are given made-up help, as strong
        and as often right as the help some data cell got, so that they go on standing in fairly for the others."""
        lay, at = self.lay, 0
        L = np.empty(lay.nbits)
        L[lay.perm] = np.clip(llr, -read.CLIP, read.CLIP) * (1 - 2.0 * lay.scramble)
        add = []
        for c, b in enumerate(lay.b):
            x = np.zeros((SIDE, SIDE, b))
            x[lay.data] = L[at:at + lay.nd * b].reshape(lay.nd, b)
            at += lay.nd * b
            size = np.abs(x[lay.data][self.rng.integers(0, lay.nd, lay.known.sum())])
            right = self.rng.random(size.shape) < 1 / (1 + np.exp(-size))
            x[lay.known] = size * np.where(right, 1, -1) * zero(b)[lay.known_sym[:, :, c][lay.known]]
            add.append(np.pad(x, ((RING, RING), (RING, RING), (0, 0))))
        for f in self.patches:
            f.give([x[f.sl].reshape(-1, x.shape[-1]) for x in add])

    def score(self):
        """The share of the known cells' bits that the guesses carry."""
        lay = self.lay
        l = np.concatenate([(self.cells[c][lay.known] * zero(b)[lay.known_sym[:, :, c][lay.known]]).ravel() for c, b in enumerate(lay.b)])
        return float(1 - np.mean(np.logaddexp(0, -l)) / np.log(2))

    def to_code(self):
        l = np.concatenate([x[self.lay.data].ravel() for x in self.cells])
        return (l[self.lay.perm] * (1 - 2.0 * self.lay.scramble)).astype(np.float32)

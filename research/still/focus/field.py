"""Judging every cell with all its neighbours at once, by a model of how the cells make the photo.

The second fit in talk.py goes from the photo to a cell.  It has one set of weights for the whole picture, however soft the
photo is there and however sure or unsure the neighbours of a cell are.  This part goes the other way, in rounds.

  learn    how the 25 cells round a place make the photo there: a straight-line fit from the guesses at the cells to the
           photo, whose numbers change smoothly over the picture (and with the screen's repeat, if there is one).  It is
           learnt from every cell.  A guess that is unsure counts as unsure, and so do errors that neighbours share.
  judge    for each cell, take the 75 numbers round it as unknown, each with what is known of it apart from the photo,
           and solve for them together.
  mend     the model is learnt from guesses, so it comes out a little wrong (about 7% too weak where it was measured).  A fit
           taught by the known cells alone, each answered by a fit that left it out, puts most of that right.  This is what
           keeps the rounds from learning to repeat their own guesses: without it they get worse from the third on.
  pass on  what a cell tells its neighbours is only what follows from its having one of a few levels, and what the
           error-correcting code says of it: never what the photo said, or that would be counted again and again.  (This is
           known as expectation propagation.)

The known cells are treated as unknown all the way, so that they can stand in for the others.  talk.py uses this file.
"""
import ctypes, hashlib, os, subprocess, tempfile
import numpy as np
from scipy.special import logsumexp
import read
from cellcode import SIDE, gray

N = SIDE * SIDE
I, J = np.divmod(np.arange(N), SIDE)


def compiled():
    """fast.c as a function, or None if there is no compiler here."""
    src = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fast.c')
    try:
        name = os.path.join(tempfile.gettempdir(), f'still-{os.getuid()}-{hashlib.sha256(open(src, "rb").read()).hexdigest()[:12]}.so')
        if not os.path.exists(name):
            subprocess.run(['cc', '-O3', '-march=native', '-ffast-math', '-shared', '-fPIC', src, '-o', f'{name}.{os.getpid()}', '-lm'], check=True, capture_output=True)
            os.rename(f'{name}.{os.getpid()}', name)
        f = ctypes.CDLL(name).cavity
    except (OSError, subprocess.CalledProcessError):
        return None
    p = np.ctypeslib.ndpointer(np.float32, flags='C')
    f.argtypes, f.restype = [ctypes.c_int] * 4 + [p] * 6, None
    return f


FAST = None if os.environ.get('NO_FAST') else compiled()


def inverse(weight, part, own, rhs, mid):
    """For each cell: three columns of the inverse of (parts by weight, plus own on the diagonal), and those times rhs."""
    n, J = own.shape
    if FAST:
        S, mu = np.empty((n, J, 3), np.float32), np.empty((n, 3), np.float32)
        FAST(n, J, len(part), mid, *(np.ascontiguousarray(a, np.float32) for a in (weight, part, own, rhs)), S, mu)
        return S, mu
    A = (weight @ part).reshape(-1, J, J)
    A[:, np.arange(J), np.arange(J)] += own
    E = np.zeros((J, 3), np.float32)
    E[mid + np.arange(3), np.arange(3)] = 1
    S = np.linalg.solve(A, np.broadcast_to(E, (n, J, 3)))
    return S, np.einsum('njc,nj->nc', S, rhs)


def by_known(F, T, known, lam, part):
    """Learnt from the known cells alone.  A known cell is answered by a fit that left it out.  (As in talk.py.)"""
    Y = np.zeros((N, 3))
    for h in np.unique(part):
        l, q = known & (part != h), part == h
        Y[q] = read.use(read.solve(F[l], T[l], lam=lam), F[q])
    return Y


def windows(blocks):
    """blocks x blocks places over the picture, each with a weight for every cell that fades towards the next.  (As in talk.py.)"""
    middle, wide = (np.arange(blocks) + 0.5) * SIDE / blocks, SIDE / blocks

    def one(x):
        t = np.clip(1 - np.abs(x[:, None] + 0.5 - middle) / wide, 0, None)
        t[x + 0.5 < middle[0], 0] = t[x + 0.5 > middle[-1], -1] = 1
        return t / t.sum(1, keepdims=True)
    down, across = one(I), one(J)
    return [down[:, p] * across[:, q] for p in range(blocks) for q in range(blocks)]


def shape(order=2, phase=None, soft=True):
    """How the fit may change over the picture: smooth surfaces, and the screen's repeat."""
    a, b = (J + 0.5 - SIDE / 2) / (SIDE / 2), (I + 0.5 - SIDE / 2) / (SIDE / 2)
    P = read.terms(a, b, order)
    if soft:                                                            # a lens goes softer towards the corners faster than a parabola
        P = np.concatenate([P, (a * a + b * b - 0.67)[:, None] ** 2], 1)
    if phase:
        a, b = 2 * np.pi * (J + 0.5) * phase, 2 * np.pi * (I + 0.5) * phase
        P = np.concatenate([P, np.stack([np.cos(a), np.sin(a), np.cos(b), np.sin(b)], 1)], 1)
    return P.astype(np.float32)


class Field:
    def __init__(self, lay, Z, phase=None, hold=1, R=2):
        """Z: the photo round every cell (N, D), the directions that vary most last.  phase: how often the screen repeats, in
        cycles a cell, or None.  hold: one known cell in this many is treated as unknown (1: all of them; a trial with 4 gave
        a little more before mend() was there, and less to mend with)."""
        self.lay, self.R = lay, R
        self.phase, P = phase, shape(phase=phase)
        self.on = np.flatnonzero(~lay.frame.ravel())
        self.known = lay.known.ravel()
        kn = np.flatnonzero(self.known)
        self.held = np.zeros(N, bool)
        self.held[kn[np.random.default_rng(9).permutation(len(kn))[:len(kn) // hold]]] = True
        self.sure = lay.frame.ravel() | (self.known & ~self.held)      # cells whose level is simply known
        self.sym = lay.known_sym.reshape(-1, 3)
        self.truth = np.zeros((N, 3))
        for c in range(3):
            self.truth[:, c] = lay.level[c][self.sym[:, c]]
        self.truth[lay.frame.ravel()] = 0
        self.Z, self.P = Z[self.on].astype(np.float32), P[self.on]
        r, w = np.arange(-R - 1, R + 2), 2 * R + 1
        pad = np.pad(np.arange(N).reshape(SIDE, SIDE), R + 1, constant_values=N).ravel()             # N: outside, white
        wide = SIDE + 2 * R + 2
        at = (I[self.on] + R + 1) * wide + J[self.on] + R + 1
        down, across = (x.ravel() for x in np.meshgrid(r, r, indexing='ij'))
        order = np.argsort(np.maximum(abs(down), abs(across)) > R, kind='stable')                    # the cells in view, then the ring round them
        self.down, self.across = down[order], across[order]
        self.nb = pad[at[:, None] + self.down * wide + self.across]
        self.mid = (w ** 2 // 2) * 3
        self.J = w ** 2 * 3
        far = ((J[self.on] + 0.5 - SIDE / 2) ** 2 + (I[self.on] + 0.5 - SIDE / 2) ** 2) / (SIDE / 2) ** 2
        self.Q = np.concatenate([self.P, np.ones((len(at), 1)), far[:, None]], 1).astype(np.float32)   # how the ring's part may change: hardly
        self.pairs = [(a, b) for a in range(self.Q.shape[1]) for b in range(a, self.Q.shape[1])]
        self.prior = [np.zeros((N, m)) for m in lay.M]                 # what the code says of each level, as logarithms
        self.scale = np.ones(3)                                        # how far the spreads are off
        self.shared, self.turn = None, 0
        self.at = [l.copy() for l in lay.level]                        # where each level's answers sit
        self.each = [np.ones(m) for m in lay.M]                        # how far each level's answers spread, against the others
        self.part = np.full(N, -1)                                     # five parts of the known cells; -1: not a known cell
        self.part[self.known] = np.random.default_rng(4).integers(0, 5, self.known.sum())
        self.places = windows(5)
        self.rough = np.ones(len(self.on), np.float32)

    def give(self, bits):
        """bits: for each colour (N, b), above 0 when 0 is likelier: what the code adds."""
        self.bits = bits
        for c, b in enumerate(self.lay.b):
            side = 1 - 2.0 * ((gray(b)[0][:, None] >> np.arange(b - 1, -1, -1)) & 1)
            self.prior[c] = 0.5 * bits[c] @ side.T

    def start(self, x, v):
        """First guesses at the level of every cell and their spread, from elsewhere.  Only used to learn from."""
        self.x, self.v = x.copy(), v.copy()
        self.x[self.sure], self.v[self.sure] = self.truth[self.sure], 0
        self.pi, self.tau = np.empty((N, 3)), np.empty((N, 3))
        for c, m in enumerate(self.lay.M):
            va = self.lay.level[c].var()
            self.pi[:, c], self.tau[:, c] = 1 / va, 0.5 / va
        self.fix()

    def fix(self):
        self.pi[self.sure], self.tau[self.sure] = 1e5, 1e5 * self.truth[self.sure]

    def round_about(self, x, outside):
        return np.concatenate([x, np.full((1, 3), outside)]).astype(np.float32)[self.nb].reshape(len(self.on), -1)

    def learn(self, lam=1e-5):
        """Cells -> photo.  self.W: (terms, 75, D) after whitening; what the ring outside and the place itself add is
        taken out of the photo, which leaves self.Zw."""
        X, V, P, Q = self.round_about(self.x, 1.0), self.round_about(self.v, 0.0), self.P, self.Q
        n, B, J, T = len(X), P.shape[1], self.J, X.shape[1]
        parts = [(b, np.arange(J)) for b in range(B)] + [(b, np.arange(J, T)) for b in (B, B + 1)]     # term, cells
        F = np.concatenate([X[:, at] * Q[:, b:b + 1] for b, at in parts] + [P], 1)
        self.turn += 1
        some = slice(None) if F.shape[1] < 750 else slice(self.turn % 2, None, 2)     # half the cells will do, the other half next time
        most = 1.0 if F.shape[1] < 750 else 0.5
        starts = np.cumsum([0] + [len(at) for _, at in parts])
        half = F[some]
        G = (half.T @ half).astype(np.float64)
        extra = np.zeros_like(G)
        for i, (a, ca) in enumerate(parts):
            for j, (b, cb) in enumerate(parts):
                if j < i:
                    continue
                M = np.zeros((T, T)) if self.shared is None else self.apart(self.shared[self.pairs.index((a, b))])
                M[np.arange(T), np.arange(T)] = (Q[:, a] * Q[:, b]) @ V
                M = M[np.ix_(ca, cb)]
                extra[starts[i]:starts[i + 1], starts[j]:starts[j + 1]] = M
                extra[starts[j]:starts[j + 1], starts[i]:starts[i + 1]] = M.T
        extra *= most
        G += extra
        FZ = (half.T @ self.Z[some]).astype(np.float64)
        G[np.diag_indices(len(G))] += lam * np.trace(G) / len(G)
        W = np.linalg.solve(G, FZ)
        left = self.Z - F @ W.astype(np.float32)
        w = 1 / self.rough
        C = ((left * w[:, None]).T @ left).astype(np.float64) / n + W.T @ (extra / (n * most)) @ W
        C[np.diag_indices(len(C))] += 1e-6 * np.trace(C) / len(C)
        L = np.linalg.inv(np.linalg.cholesky(C)).T                      # Z @ L has noise of spread 1 every way
        self.L = L.astype(np.float32)
        self.W = (W[:B * J] @ L).reshape(B, J, -1).astype(np.float32)
        self.Zw = (self.Z @ self.L - F[:, B * J:] @ (W[B * J:] @ L).astype(np.float32))
        # a bright place is noisier than a dark one, and a phone's curve makes it more so
        spare = ((self.Zw - sum(self.P[:, b:b + 1] * (X[:, :J] @ self.W[b]) for b in range(B))) ** 2).mean(1)
        light = np.concatenate([X[:, :J].reshape(n, -1, 3).mean(1), X[:, self.mid:self.mid + 3], Q[:, -1:]], 1)
        guess = read.use(read.solve(light, np.minimum(spare, 6 * spare.mean())[:, None], lam=1e-6), light)[:, 0]
        self.rough = np.clip(guess / guess.mean(), 0.25, 4).astype(np.float32)
        self.inner = [(q, a, b) for q, (a, b) in enumerate(self.pairs) if b < B]
        self.GG = np.stack([(self.W[a] @ self.W[b].T + (self.W[b] @ self.W[a].T if a != b else 0)).ravel() for _, a, b in self.inner])

    def apart(self, M):
        """How the errors of a cell go with those of the cells round it (summed over cells: J, 3) -> the same for every two
        of the cells in view and in the ring."""
        w, R = 2 * self.R + 1, self.R
        M = M.reshape(w, w, 3, 3)                                       # down, across, colour of the other, own colour
        r, c, k = np.repeat(self.down, 3), np.repeat(self.across, 3), np.tile(np.arange(3), len(self.down))
        dr, dc = r[None] - r[:, None] + R, c[None] - c[:, None] + R         # of the second from the first
        ok = (dr >= 0) & (dr < w) & (dc >= 0) & (dc < w)
        out = np.where(ok, M[np.clip(dr, 0, w - 1), np.clip(dc, 0, w - 1), k[None], k[:, None]], 0)
        return (out + out.T) / 2

    def cavity(self, chunk=6000):
        """For every cell: what the photo and the other cells say of each of its three numbers: middle and spread."""
        n, J, m = len(self.on), self.J, self.mid
        pi, tau = self.round_about(self.pi, 1e5)[:, :J], self.round_about(self.tau, 1e5)[:, :J]
        self.c, self.s = np.zeros((N, 3)), np.ones((N, 3))
        P2 = np.stack([self.Q[:, a] * self.Q[:, b] for a, b in self.pairs], 1)
        inner = [q for q, _, _ in self.inner]
        rhs = np.zeros((n, J), np.float32)
        for b in range(self.P.shape[1]):
            rhs += self.P[:, b:b + 1] * (self.Zw @ self.W[b].T)
        self.S, self.P2 = np.empty((n, J, 3), np.float32), P2
        for q in range(0, n, chunk):
            sl = slice(q, min(n, q + chunk))
            r = 1 / self.rough[sl]
            S, mu = inverse(P2[sl][:, inner] * r[:, None], self.GG, pi[sl], rhs[sl] * r[:, None] + tau[sl], m)
            self.S[sl] = S
            var = S[:, m + np.arange(3), np.arange(3)].astype(np.float64)
            own_p, own_t = pi[sl][:, m:m + 3], tau[sl][:, m:m + 3]
            pr = np.maximum(1 / var - own_p, 1e-3)
            at = self.on[sl]
            self.s[at] = 1 / pr
            self.c[at] = (mu / var - own_t) / pr

    def chances(self, c, prior=True, tail=True, at=slice(None)):
        """(N, levels): how likely each level is, as logarithms, from the photo and (or not) the code.  at: only these cells."""
        t = self.each[c]
        d = -(self.c[at, c:c + 1] - self.at[c]) ** 2 / (self.s[at, c:c + 1] * self.scale[c] * t)
        d = np.logaddexp(d / 2, np.log(0.03) + d / 16 - 0.5 * np.log(8)) if tail else d / 2
        d = d - 0.5 * np.log(t)
        if prior:
            d = d + self.prior[c][at]
        return d - logsumexp(d, axis=1, keepdims=True)

    def beside(self):
        """What mend() is given beside the answers: the guesses at the neighbours, the photo itself (its directions that vary
        most), and how both should count for more or less towards the corners.  If the screen repeats, a second set in
        which the photo may also count differently from place to place in the repeat."""
        on, m, Z = self.on, self.mid, self.Z
        X = self.round_about(self.x, 0.5)[:, :self.J] - 0.5
        X[:, m:m + 3] = 0
        close = [q * 3 + c for q in np.flatnonzero(np.maximum(abs(self.down), abs(self.across))[:self.J // 3] == 1) for c in range(3)]
        out = self.Q[:, -1:] - 0.67
        first = np.concatenate([X, 0.1 * Z[:, -100:], 0.07 * Z[:, -60:] * out, X[:, close] * out], 1)
        if self.phase is None:
            return [first]
        a, b = 2 * np.pi * (J[on] + 0.5) * self.phase, 2 * np.pi * (I[on] + 0.5) * self.phase
        return [first, np.concatenate([first] + [0.05 * Z[:, -40:] * w[:, None].astype(np.float32) for w in (np.cos(a), np.sin(a), np.cos(b), np.sin(b))], 1)]

    def mend(self, lam=1e-4):
        """What the known cells say is wrong with the answers.  The model is learnt from guesses, so it is a little off: too
        weak here, a neighbour not quite taken away there.  A straight-line fit from the answers, the guesses round about and
        the photo to the true levels, taught by the known cells alone, puts much of that right.  No known cell helps to
        answer itself."""
        k, on = self.held, self.on
        c = np.clip(self.c[on], -1, 2) - 0.5
        c = np.concatenate([c * 3] + [c * self.Q[:, b:b + 1] for b in range(1, self.P.shape[1])] + [np.minimum(self.s[on], 0.3)], 1)
        best = (np.inf,)
        for X in self.beside():
            A = np.zeros((N, X.shape[1] + c.shape[1]), np.float32)
            A[on, :X.shape[1]], A[on, X.shape[1]:] = X, c
            y = by_known(A, self.truth, k, lam, self.part)
            miss = np.log(np.mean((y[k] - self.truth[k]) ** 2, 0)).sum()
            if miss < best[0]:
                best = (miss, y)
        y = best[1]
        for c in range(3):
            slope, at0 = np.polyfit(self.truth[k, c], y[k, c], 1)                    # a fit to levels pulls towards the middle: undo that
            self.c[on, c] = (y[on, c] - at0) / slope
            self.at[c] = np.array([self.c[k, c][self.sym[k, c] == j].mean() for j in range(self.lay.M[c])])
            q = np.minimum((self.c[k, c] - self.at[c][self.sym[k, c]]) ** 2 / self.s[k, c], 9)
            each = np.array([q[self.sym[k, c] == j].mean() for j in range(self.lay.M[c])])
            self.each[c] = 0.7 * each / each.mean() + 0.3
            q = q / self.each[c][self.sym[k, c]]
            self.s[:, c] *= sum(w * np.average(q, weights=w[k] + 1e-9) for w in self.places)

    def check(self):
        """How far the spreads are off, from the known cells that were left out."""
        for c in range(3):
            best = (9,)
            for t in np.arange(0.6, 2.6, 0.1):
                self.scale[c] = t
                d = self.chances(c, False, at=self.held)
                best = min(best, (-np.mean(d[np.arange(len(d)), self.sym[self.held, c]]), t))
            self.scale[c] = best[1]

    def pass_on(self, much=0.6):
        """Every cell's guess and spread for learn(), and what it tells its neighbours for judging.  much: how far to go from
        what it told them last time."""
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
        # the known cells that were left out say how far the spreads really are off, and so the errors shared by neighbours
        h = self.held
        self.off = float(np.clip(np.sum((self.x[h] - self.truth[h]) ** 2) / np.sum(self.v[h]), 0.5, 1.5))
        self.v *= self.off
        self.x[self.sure], self.v[self.sure] = self.truth[self.sure], 0
        self.fix()
        # the errors of neighbours: a cell that has settled on a level no longer shares in them
        own = self.S[:, self.mid + np.arange(3), np.arange(3)]
        g = np.ones((N + 1, 3), np.float32)
        g[self.on] = np.minimum(self.v[self.on] / np.maximum(own, 1e-9), 1.5)
        g = g[self.nb[:, :self.J // 3]].reshape(len(self.on), -1)
        S = self.S * g[:, :, None] * g[:, None, self.mid:self.mid + 3]
        self.shared = (self.P2.T @ S.reshape(len(S), -1)).reshape(-1, self.J, 3)

    def round(self):
        """One round.  -> soft guesses at every bit, as out() gives them."""
        self.learn()
        self.cavity()
        self.mend()
        self.check()
        return self.out()

    def out(self):
        """Soft guesses at every bit from the photo and the neighbours, and what the code says of the cell's other bits."""
        res = []
        for c, b in enumerate(self.lay.b):
            d, G = self.chances(c), gray(b)[0]
            own = self.bits[c] if hasattr(self, 'bits') else 0
            l = np.stack([logsumexp(d[:, (G >> (b - 1 - q)) & 1 == 0], axis=1) - logsumexp(d[:, (G >> (b - 1 - q)) & 1 == 1], axis=1) for q in range(b)], 1)
            res.append(np.clip(l - own, -read.CLIP, read.CLIP))
        return res

"""How the photo makes a cell may change over the picture in finer ways than before.  A part of read.py.

../final/pixels.py lets the weights change over the picture, but only in bumps about one cell wide.  A lens that is softer at one side makes the middle of a cell's
picture lower and its rim higher, within half a cell.  Bumps one cell wide cannot follow that, and what they miss looks like noise.  Here the changes are made of the
shapes that such changes really have: the weights as they are in the middle, and how those change when they are moved a little (first slopes) and softened a little,
one way or the other (second slopes), and so on.  There are fewer numbers to learn than before, not more.
"""
import sys
import numpy as np
import pixels

judge = sys.modules['judge']
NF, TF, FT = pixels.NF, pixels.TF, pixels.FT
EVEN = NF * NF * 3
pixels.NC, pixels.TC, pixels.FC = NF, TF, FT                          # the slow part is kept on the fine bumps, so everything that uses the weights goes on as it did
SHAPES = 14
_x = np.linspace(-2.5, 2.5, 101)
_B = TF[np.round((_x + 2.5) / 5 * pixels.STEPS).astype(int)]          # the bumps on a grid of 1/20 cell
_back = np.linalg.solve(_B.T @ _B + 1e-6 * np.eye(NF), _B.T)


def shapes(W, many=SHAPES):
    """W: the weights that are the same everywhere (bumps down, colour, bumps across; channels) -> the shapes in which they may change, (NF * NF, many), on the fine bumps."""
    W = W.reshape(NF, 3, NF, -1)
    C = W.shape[-1]
    out = []
    for c in range(3):
        k = _B @ W[:, c, :, c if C == 3 else 0] @ _B.T                  # the weight of a cell in its own colour, by how far off it lies
        d = lambda a, ax: np.gradient(a, _x, axis=ax)
        x, y = d(k, 1), d(k, 0)
        xx, xy, yy = d(x, 1), d(x, 0), d(y, 0)
        lap = xx + yy
        out += [k, x, y, xx, xy, yy, d(lap, 1), d(lap, 0), d(d(lap, 0), 0) + d(d(lap, 1), 1)]
    A = np.stack([(_back @ (a / np.sqrt((a ** 2).mean())) @ _back.T).ravel() for a in out], 1)
    U, s, _ = np.linalg.svd(A, full_matrices=False)
    return U[:, :many]


def wide(W, S, C):
    """What the lesson found -> the weights as pixels.py keeps them."""
    M = S.shape[1]
    out = np.zeros((EVEN + 6 * EVEN + 7, C), np.float32)
    out[:EVEN], out[-7:] = W[:EVEN], W[-7:]
    q = np.einsum('qcmo,am->qcao', W[EVEN:-7].reshape(6, 3, M, C), S).reshape(6, 3, NF, NF, C)       # (term, colour, down, across, channel)
    out[EVEN:-7] = q.transpose(0, 1, 3, 2, 4).reshape(-1, C)
    return out


class Lesson:
    """The sums from which the weights of one class of pixels are learnt."""

    def __init__(self, shot, p, S):
        self.shot, self.p, self.S = shot, p, S.astype(np.float32)
        self.flat = dict(p, P=None)

    def rows(self, at, X, far):
        n, M = len(at), self.S.shape[1]
        F = self.shot.features(self.flat, at, X, far)
        P = self.p['P'][at]
        B = F[:, :EVEN].reshape(n, NF, 3, NF).transpose(0, 2, 1, 3).reshape(n * 3, NF * NF) @ self.S
        return np.concatenate([F[:, :EVEN], (P[:, :, None] * B.reshape(n, 1, 3 * M)).reshape(n, 18 * M), np.full((n, 1), far, np.float32), far * P], 1)


def learn(self, X, E, most=80000, lam=1e-6, eager=1.0):
    for p in self.parts:
        if p['P'] is None:
            continue
        n, C = len(p['home']), p['many']
        pick = np.sort(self.rng.permutation(n)[:most])
        if p['var'] is None:
            p['var'] = np.ones((n, C), np.float32)
        w = np.sqrt(1 / p['var'].mean(1))
        if p['W'] is None:                                              # the same everywhere first
            q = dict(p, P=None, W=None)
            one = pixels.Shot.__new__(type(self))
            one.src, one.raw, one.rng, one.parts = self.src, self.raw, np.random.default_rng(3), [q]
            old_learn(one, X, E, 40000, lam)
            even = q['W'][:EVEN]
        else:
            even = p['W'][:EVEN]
        les = Lesson(self, p, shapes(even))
        G = Fy = Ge = 0
        for s in range(0, len(pick), 10000):
            at = pick[s:s + 10000]
            F = les.rows(at, X, 1.0) * w[at, None]
            G, Fy = G + F.T @ F, Fy + F.T @ (p['Y'][at] * w[at, None])
            if s // 10000 % 3 == 0:
                F = les.rows(at, E, 0.0) * w[at, None]
                Ge = Ge + F.T @ F
        G = G.astype(np.float64) + Ge.astype(np.float64) * len(pick) / sum(len(pick[s:s + 10000]) for s in range(0, len(pick), 30000))
        G[np.diag_indices(len(G))] += lam * np.trace(G) / len(G)
        W = wide(np.linalg.solve(G, Fy.astype(np.float64)), les.S, C)
        p['W'] = W if p['W'] is None else p['W'] + eager * (W - p['W'])


old_learn = pixels.Shot.learn


def lesson(self, X, E, most=80000, lam=1e-6, eager=1.0):
    (old_learn if self.parts[0]['P'] is None else learn)(self, X, E, most, lam, eager)


pixels.Shot.learn = lesson

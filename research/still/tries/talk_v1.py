"""The last part of the still code's reader: judge each cell with its neighbours in view, and pass guesses back and forth
with the error-correcting code.  read.py calls it when a photo is not read the simple way.

  phase       a Mac at its usual display setting draws the page big and shrinks it, so what a cell looks like depends on
              where it falls on the screen's own pixels.  That repeats across the picture.  The reader looks for a
              repeat in what its plain fit leaves over, and if there is one lets the fit follow it.
  neighbours  blur mixes each cell with its neighbours.  Once there is a guess at every cell, a second fit is given the
              guesses at the 24 cells round about beside the photo, and learns from the known cells alone how much to
              take away.  (Taught by its own guesses it only learns to repeat them.)
  rounds      the error-correcting code makes the guesses better, better guesses make the second fit's answers better,
              and so on, until the code holds.
"""
import numpy as np
from scipy.special import logsumexp
import read
from cellcode import SIDE, gray

N = SIDE * SIDE
I, J = np.divmod(np.arange(N), SIDE)


def squeeze(X, on, n):
    """The n directions in which the photo round a cell varies most, each with spread 1."""
    mx = X[on].mean(0)
    w, V = np.linalg.eigh(np.cov((X[on][::5] - mx).T))
    Z = ((X - mx) @ V[:, -n:].astype(np.float32)).astype(np.float32)
    return Z / Z[on].std(0)


def find_phase(left, Z, on):
    """How often what is left over repeats across the cells (cycles a cell, 0 to 0.5), and how far that stands out."""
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


def with_phase(Z, f, n):
    if f is None:
        return Z
    a, b = 2 * np.pi * (J + 0.5) * f, 2 * np.pi * (I + 0.5) * f
    return np.concatenate([Z] + [Z[:, -n:] * p[:, None].astype(np.float32) for p in (np.cos(a), np.sin(a), np.cos(b), np.sin(b))], 1)


def two_halves(F, T, on, lam, seed=1):
    """Answer for every cell from a fit that was not learnt from it."""
    part = np.random.default_rng(seed).integers(0, 2, N)
    Y = np.zeros((N, 3))
    for h in (0, 1):
        l = on & (part != h)
        Y[part == h] = read.use(read.solve(F[l], T[l], lam=lam), F[part == h])
    return Y


def by_known(F, T, known, lam, folds=5):
    """Learnt from the known cells alone.  A known cell is answered by a fit that left it out."""
    Y = read.use(read.solve(F[known], T[known], lam=lam), F).astype(np.float64)
    k = np.flatnonzero(known)
    part = np.random.default_rng(4).integers(0, folds, len(k))
    for h in range(folds):
        l = k[part != h]
        Y[k[part == h]] = read.use(read.solve(F[l], T[l], lam=lam), F[k[part == h]])
    return Y


class Talk:
    REACH = 2

    def __init__(self, rd, lay, T, llr, say):
        self.lay, self.say = lay, say
        self.on = (~lay.frame).ravel()
        self.known = lay.known.ravel()
        self.truth = np.zeros((N, 3))
        for c in range(3):
            self.truth[:, c] = lay.level[c][lay.known_sym[:, :, c]].ravel()
        self.truth[~self.known] = 0
        u, v = read.middles(np.ones((SIDE, SIDE), bool))
        self.Z = squeeze(read.around(rd.img, rd.pl, u, v, reach=2.0, K=11), self.on, 130)
        T = T.reshape(-1, 3)
        Y = two_halves(self.Z, T, self.on, 1e-4)
        f, far = find_phase(T - Y, self.Z, self.on)
        self.phase = f if far > 3 else None
        say(f'a repeat of {f:.4f} cycles a cell stands out {far:.1f} times: {"used" if self.phase else "left alone"}')
        if self.phase:
            Y = two_halves(with_phase(self.Z, f, 100), T, self.on, 1e-4)
        self.Y1 = Y
        self.llr = self.judge(Y)

    def judge(self, Y):
        """Answers -> soft guesses at each coded bit.  Where each level's answers sit, how far they spread and how far to
        trust them are all taken from the known cells."""
        lay = self.lay
        Y = Y.reshape(SIDE, SIDE, 3)
        out, at = np.empty(lay.nbits, np.float32), 0
        for c, b in enumerate(lay.b):
            yk, s, y = Y[:, :, c][lay.known], lay.known_sym[:, :, c][lay.known], Y[:, :, c][lay.data]
            mu = np.array([yk[s == k].mean() for k in range(lay.M[c])])
            va = np.array([yk[s == k].var() for k in range(lay.M[c])])
            va = 0.7 * va + 0.3 * va.mean()
            G = gray(b)[0]
            ones = [(G >> (b - 1 - q)) & 1 == 1 for q in range(b)]

            def bits(y, t):
                d = -(y[:, None] - mu) ** 2
                d = np.logaddexp(d / (2 * va * t) - 0.5 * np.log(va * t), np.log(0.05) + d / (12 * va) - 0.5 * np.log(6 * va))
                return np.stack([logsumexp(d[:, ~o], axis=1) - logsumexp(d[:, o], axis=1) for o in ones], 1)
            sign = np.stack([1.0 - 2 * o[s] for o in ones], 1)
            best = (-9,)
            for t in (0.5, 0.7, 0.85, 1.0):
                l = bits(yk, t)
                for k in (0.6, 0.8, 1.0, 1.2):
                    best = max(best, (1 - np.mean(np.logaddexp(0, -np.clip(l * sign * k, -40, 40))) / np.log(2), t, k))
            out[at:at + lay.nd * b] = (bits(y, best[1]) * best[2]).ravel()
            at += lay.nd * b
        return np.clip(out[lay.perm] * (1 - 2.0 * lay.scramble), -read.CLIP, read.CLIP).astype(np.float32)

    def levels(self, llr):
        """Soft guesses at the bits -> the expected level of every cell."""
        lay = self.lay
        L = np.empty(lay.nbits)
        L[lay.perm] = np.clip(llr, -read.CLIP, read.CLIP) * (1 - 2.0 * lay.scramble)
        x, at, da = self.truth.copy(), 0, lay.data.ravel()
        for c, b in enumerate(lay.b):
            l = L[at:at + lay.nd * b].reshape(lay.nd, b)
            at += lay.nd * b
            side = 1 - 2.0 * ((gray(b)[0][:, None] >> np.arange(b - 1, -1, -1)) & 1)
            p = 0.5 * l @ side.T
            p = np.exp(p - logsumexp(p, axis=1, keepdims=True))
            x[da, c] = p @ lay.level[c]
        return x

    def around(self, x, own=False):
        R = self.REACH
        P = np.pad(x.reshape(SIDE, SIDE, 3), ((R, R), (R, R), (0, 0)))
        return np.stack([P[R + a:R + a + SIDE, R + b:R + b + SIDE, c] for a in range(-R, R + 1) for b in range(-R, R + 1) for c in range(3)
                         if own or (a, b) != (0, 0)], -1).reshape(N, -1).astype(np.float32)

    def again(self, llr, lam=3e-3, n=60):
        F = np.concatenate([self.Y1.astype(np.float32) / self.Y1[self.on].std(0).astype(np.float32) * 3, self.Z[:, -n:], self.around(self.levels(llr)) * 3], 1)
        return self.judge(by_known(F, self.truth, self.known, lam))

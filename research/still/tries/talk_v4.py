"""The last part of the still code's reader: judge each cell with its neighbours in view, and pass guesses back and forth
with the error-correcting code.  read.py calls it when a photo is not read the simple way.

  phase       a Mac at its usual display setting draws the page big and shrinks it, so what a cell looks like depends on
              where it falls on the screen's own pixels.  That repeats across the picture.  The reader looks for a
              repeat in what its plain fit leaves over, and if there is one lets the fit follow it.
  neighbours  blur mixes each cell with its neighbours.  Once there is a guess at every cell, a second fit is given the
              guesses at the 24 cells round about beside the photo, and learns from the known cells alone how much to
              take away.  (Taught by its own guesses it only learns to repeat them.)
  stand-ins   the known cells must stand in fairly for all the others, so as neighbours they are only guessed at too,
              and are given made-up help as good as the help the code gives the rest.  Without that the rounds below make
              the guesses worse instead of better.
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

    def __init__(self, photos, lay, T, say):
        self.lay, self.say = lay, say
        self.on = (~lay.frame).ravel()
        self.known = lay.known.ravel()
        self.data = lay.data.ravel()
        self.sym = lay.known_sym.reshape(-1, 3)
        self.rng = np.random.default_rng(6)
        self.truth = np.zeros((N, 3))              # right at the known cells only; never used elsewhere
        for c in range(3):
            self.truth[:, c] = lay.level[c][lay.known_sym[:, :, c]].ravel()
        u, v = read.middles(np.ones((SIDE, SIDE), bool))
        T, seen, first = T.reshape(-1, 3), [], []
        for rd in photos:
            Z = squeeze(read.around(rd.img, rd.pl, u, v, reach=2.0, K=11), self.on, 130)
            Y = two_halves(Z, T, self.on, 1e-4)
            f, far = find_phase(T - Y, Z, self.on)
            phase = f if far > 3 else None
            say(f'a repeat of {f:.4f} cycles a cell stands out {far:.1f} times: {"used" if phase else "left alone"}')
            if phase:
                Y = two_halves(with_phase(Z, f, 100), T, self.on, 1e-4)
            seen.append(Z)
            first.append(Y)
        if len(photos) > 1:
            Z = squeeze(np.concatenate(seen, 1), self.on, 130)
            Y = two_halves(np.concatenate([np.concatenate(first, 1).astype(np.float32), Z], 1), T, self.on, 1e-4)
        self.phase, self.Z, self.Y1 = phase, Z, Y
        self.first = self.judge(Y)

    def judge(self, Y):
        """Answers -> soft guesses at every bit of every cell, known ones too: for each colour (N, bits), above 0 when 0 is
        likelier.  Where each level's answers sit, how far they spread and how far to trust them come from the known cells."""
        lay, out = self.lay, []
        for c, b in enumerate(lay.b):
            y, yk, s = Y[:, c], Y[self.known, c], self.sym[self.known, c]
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
            out.append(np.clip(bits(y, best[1]) * best[2], -read.CLIP, read.CLIP))
        return out

    def to_code(self, cells):
        """Guesses by cell -> guesses in the order of the error-correcting code."""
        l = np.concatenate([x[self.data].ravel() for x in cells])
        return (l[self.lay.perm] * (1 - 2.0 * self.lay.scramble)).astype(np.float32)

    def from_code(self, llr):
        """What the code adds, by cell.  The known cells are not in the code.  They are given what cells like them were
        given: as strong a hint as some data cell got, and right as often as a hint that strong should be.  Without this
        the second fit, which learns from the known cells, learns to trust its neighbours by the wrong amount."""
        lay, out, at = self.lay, [], 0
        L = np.empty(lay.nbits)
        L[lay.perm] = np.clip(llr, -read.CLIP, read.CLIP) * (1 - 2.0 * lay.scramble)
        for c, b in enumerate(lay.b):
            x = np.zeros((N, b))
            x[self.data] = L[at:at + lay.nd * b].reshape(lay.nd, b)
            at += lay.nd * b
            k = np.flatnonzero(self.known)
            size = np.abs(x[self.data][self.rng.integers(0, lay.nd, len(k))])
            right = self.rng.random(size.shape) < 1 / (1 + np.exp(-size))
            zero = 1 - 2.0 * ((gray(b)[0][self.sym[k, c]][:, None] >> np.arange(b - 1, -1, -1)) & 1)
            x[k] = size * np.where(right, zero, -zero)
            out.append(x)
        return out

    def levels(self, cells):
        """Soft guesses at the bits -> the expected level of every cell."""
        x = np.zeros((N, 3))
        for c, b in enumerate(self.lay.b):
            side = 1 - 2.0 * ((gray(b)[0][:, None] >> np.arange(b - 1, -1, -1)) & 1)
            p = 0.5 * cells[c] @ side.T
            x[:, c] = np.exp(p - logsumexp(p, axis=1, keepdims=True)) @ self.lay.level[c]
        x[~self.on] = 0
        return x

    def around(self, x):
        R = self.REACH
        P = np.pad(x.reshape(SIDE, SIDE, 3), ((R, R), (R, R), (0, 0)))
        return np.stack([P[R + a:R + a + SIDE, R + b:R + b + SIDE, c] for a in range(-R, R + 1) for b in range(-R, R + 1) for c in range(3)
                         if (a, b) != (0, 0)], -1).reshape(N, -1).astype(np.float32)

    def again(self, cells, lam=1e-3, n=130):
        """The second fit: the photo round a cell, the first answers, and the guesses at its neighbours."""
        near = self.Y1 / self.Y1[self.on].std(0) * 3
        F = np.concatenate([near.astype(np.float32), self.Z[:, -n:], self.around(self.levels(cells)) * 3], 1)
        return self.judge(by_known(F, self.truth, self.known, lam))

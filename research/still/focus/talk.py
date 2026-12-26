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
  places      focus and light change over a photo.  The first fit is made again for sixteen places, if the known cells
              say that is better, and each cell is trusted as much as the known cells near it deserve.
  together    field.py: all the neighbours of a cell are judged with it at once, by a model of how the cells make the photo
              whose numbers change smoothly over the picture.  Used from then on, if the known cells say it is better.
  rounds      the error-correcting code makes the guesses better, better guesses make the second fit's answers better,
              and so on, until the code holds.
"""
import os
import numpy as np
from scipy.special import logsumexp
import read
import field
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


def two_halves(F, T, on, lam, part=None):
    """Answer for every cell from a fit that was not learnt from it."""
    part = np.random.default_rng(1).integers(0, 2, N) if part is None else part
    Y = np.zeros((N, 3))
    for h in (0, 1):
        l = on & (part != h)
        Y[part == h] = read.use(read.solve(F[l], T[l], lam=lam), F[part == h])
    return Y


def by_known(F, T, known, lam, part):
    """Learnt from the known cells alone.  A known cell is answered by a fit that left it out."""
    Y = np.zeros((N, 3))
    for h in np.unique(part):
        l, q = known & (part != h), part == h
        Y[q] = read.use(read.solve(F[l], T[l], lam=lam), F[q])
    return Y


def windows(blocks):
    """blocks x blocks places over the picture, each with a weight for every cell that fades towards the next place.  The
    weights of a cell add up to 1."""
    middle, wide = (np.arange(blocks) + 0.5) * SIDE / blocks, SIDE / blocks

    def one(x):
        t = np.clip(1 - np.abs(x[:, None] + 0.5 - middle) / wide, 0, None)
        t[x + 0.5 < middle[0], 0] = t[x + 0.5 > middle[-1], -1] = 1
        return t / t.sum(1, keepdims=True)
    down, across = one(I), one(J)
    return [down[:, p] * across[:, q] for p in range(blocks) for q in range(blocks)]


def by_place(F, T, Y, teach, part, blocks, lam):
    """What one fit for the whole picture leaves over, fitted again round each place, because focus and light are never
    the same all over a photo.  `part`: a cell is answered by a fit that did not see its own part (-1: by one that saw all)."""
    if blocks == 1:
        return Y
    out, left = Y.copy(), T - Y
    for w in windows(blocks):
        for h in np.unique(part):
            l, q = np.flatnonzero(teach & (part != h) & (w > 0)), np.flatnonzero((part == h) & (w > 0))
            if len(q):
                out[q] += w[q, None] * read.use(read.solve(F[l], left[l], w[l], lam=lam), F[q])
    return out


class Talk:
    REACH = 2
    TOP = 100
    JOINT = 130
    BEFORE = int(os.environ.get('BEFORE', 2))   # rounds of field.py before the error-correcting code is asked

    def __init__(self, photos, lay, T, say):
        self.lay, self.say = lay, say
        self.on = (~lay.frame).ravel()
        self.known = lay.known.ravel()
        self.data = lay.data.ravel()
        self.sym = lay.known_sym.reshape(-1, 3)
        self.rng = np.random.default_rng(6)
        self.places = windows(5)
        self.truth = np.zeros((N, 3))              # right at the known cells only; never used elsewhere
        self.zero = []                             # the known cells' bits: 1 for 0, -1 for 1
        for c, b in enumerate(lay.b):
            self.truth[:, c] = lay.level[c][lay.known_sym[:, :, c]].ravel()
            self.zero.append(1 - 2.0 * ((gray(b)[0][self.sym[self.known, c]][:, None] >> np.arange(b - 1, -1, -1)) & 1))
        u, v = read.middles(np.ones((SIDE, SIDE), bool))
        self.half = np.random.default_rng(1).integers(0, 2, N)
        self.part = np.full(N, -1)                 # five parts of the known cells; -1: not a known cell
        self.part[self.known] = np.random.default_rng(4).integers(0, 5, self.known.sum())
        self.photos = [squeeze(read.around(rd.img, rd.pl, u, v, reach=2.0, K=11), self.on, 130) for rd in photos]
        self.phase = [None] * len(photos)
        for i, Z in enumerate(self.photos):
            f, far = find_phase(T.reshape(-1, 3) - two_halves(Z, T.reshape(-1, 3), self.on, 1e-4), Z, self.on)
            self.phase[i] = f if far > 3 else None
            say(f'a repeat of {f:.4f} cycles a cell stands out {far:.1f} times: {"used" if far > 3 else "left alone"}')
        self.Z = self.photos[0] if len(photos) == 1 else squeeze(np.concatenate(self.photos, 1), self.on, self.JOINT)
        self.learn(T.reshape(-1, 3))
        cells = self.again(self.judge(self.Y1))
        T = self.levels(cells)
        T[self.known] = self.truth[self.known]
        self.learn(T)                              # once more, from better guesses.  A third time gains nothing.
        self.first = self.again(cells)
        self.together(say)

    def together(self, say):
        """Hands over to field.py, unless the known cells say it is clearly worse.  They can tell to about 0.005.  finish() in
        read.py goes back to the old way if this one does not get there."""
        same = sorted(p for p in self.phase if p)
        f = field.Field(self.lay, self.Z, same[len(same) // 2] if same else None)
        old = self.score(self.first)
        say(f'the known cells carry {old:.3f} of their bits, judged one by one')
        x = self.levels(self.first)
        f.start(x, self.spread(self.first, x))
        best = 0
        for r in range(self.BEFORE):
            cells = f.round()
            best = max(best, self.score(cells))
            say(f'judged together: {self.score(cells):.3f}, spreads off by {f.scale.round(1).tolist()}')
            if r < self.BEFORE - 1:
                f.pass_on()
        self.field = f if best > old - 0.01 else None
        self.alone = self.first
        self.first = cells if self.field else self.first

    def next(self, cells, add):
        """The next round: cells, the guesses so far; add, what the error-correcting code adds (as from_code gives it)."""
        if self.field:
            self.field.give(add)
            self.field.pass_on()
            return self.field.round()
        return self.again([a + b for a, b in zip(cells, add)])

    def spread(self, cells, x):
        """How unsure each level is, as a variance, from the soft guesses at the bits and the expected levels."""
        v = np.zeros((N, 3))
        for c, b in enumerate(self.lay.b):
            p = 0.5 * cells[c] @ (1 - 2.0 * ((gray(b)[0][:, None] >> np.arange(b - 1, -1, -1)) & 1)).T
            v[:, c] = np.exp(p - logsumexp(p, axis=1, keepdims=True)) @ self.lay.level[c] ** 2 - x[:, c] ** 2
        return np.maximum(v, 0)

    def learn(self, T):
        """The first fit, from the photo round a cell alone.  T: the levels to learn from."""
        Y = []
        for Z, phase in zip(self.photos, self.phase):
            y = two_halves(with_phase(Z, phase, 100), T, self.on, 1e-4, self.half)
            Y.append(self.better([y, by_place(Z, T, y, self.on, self.half, 4, 1e-3)]))
        self.Y1 = Y[0]
        if len(Y) > 1:
            # every photo shows the same screen, so the repeat is the same in all of them
            same = sorted(p for p in self.phase if p)
            F = with_phase(self.Z, same[len(same) // 2] if same else None, self.TOP)
            self.Y1 = two_halves(np.concatenate(Y + [F], 1).astype(np.float32), T, self.on, 1e-4, self.half)

    def better(self, answers):
        """The answers that do best on the known cells."""
        return max(answers, key=lambda Y: self.score(self.judge(Y)))

    def score(self, cells):
        """The share of the known cells' bits that the guesses carry.  This needs no truth but the known cells'."""
        l = np.concatenate([(x[self.known] * z).ravel() for x, z in zip(cells, self.zero)])
        return 1 - np.mean(np.logaddexp(0, -l)) / np.log(2)

    def judge(self, Y):
        """Answers -> soft guesses at every bit of every cell, known ones too: for each colour (N, bits), above 0 when 0 is
        likelier.  Where each level's answers sit, how far they spread and how far to trust them come from the known cells."""
        lay, out = self.lay, []
        for c, b in enumerate(lay.b):
            y, yk, s = Y[:, c], Y[self.known, c], self.sym[self.known, c]
            mu = np.array([yk[s == k].mean() for k in range(lay.M[c])])
            va = np.array([yk[s == k].var() for k in range(lay.M[c])])
            va = 0.7 * va + 0.3 * va.mean()
            # where the photo is softer or darker the answers spread more: how much more, place by place
            off = np.minimum((yk - mu[s]) ** 2 / va[s], 9)
            rough = sum(w * np.average(off, weights=w[self.known] + 1e-9) for w in self.places) / off.mean()
            G = gray(b)[0]
            ones = [(G >> (b - 1 - q)) & 1 == 1 for q in range(b)]

            def bits(y, t, r):
                d, v = -(y[:, None] - mu) ** 2, va * r[:, None]
                d = np.logaddexp(d / (2 * v * t) - 0.5 * np.log(v * t), np.log(0.05) + d / (12 * v) - 0.5 * np.log(6 * v))
                return np.stack([logsumexp(d[:, ~o], axis=1) - logsumexp(d[:, o], axis=1) for o in ones], 1)
            sign = self.zero[c]
            best = (-9,)
            for t in (0.5, 0.7, 0.85, 1.0):
                l = bits(yk, t, rough[self.known])
                for k in (0.6, 0.8, 1.0, 1.2):
                    best = max(best, (1 - np.mean(np.logaddexp(0, -np.clip(l * sign * k, -40, 40))) / np.log(2), t, k))
            out.append(np.clip(bits(y, best[1], rough) * best[2], -read.CLIP, read.CLIP))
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

    def again(self, cells, lam=1e-3, n=200):
        """The second fit: the photo round a cell, the first answers, and the guesses at its neighbours."""
        near = self.Y1 / self.Y1[self.on].std(0) * 3
        F = np.concatenate([near.astype(np.float32), self.Z[:, -n:], self.around(self.levels(cells)) * 3], 1)
        return self.judge(by_known(F, self.truth, self.known, lam, self.part))

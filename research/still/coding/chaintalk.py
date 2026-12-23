"""The rounds between the neighbour-cancelling fit and a chained code (chaincode.py).  Takes the place of the rounds in
read.py's finish() for the sizes whose code is chained; the first fits are talk.py's, unchanged.

The code comes out group by group, from the strengthened end of the chain (now and then from the other end too).  At any moment some groups are known, a few are being
worked on, and the rest wait.  Three things follow.

  who teaches   the fit has to learn how much to take away for the neighbours.  In talk.py only the known cells could teach
                it, one in sixteen.  Here every cell of a finished group is as good as a known cell.
  how sure      a cell whose neighbours are known should be judged by another fit than one whose neighbours are not.  So
                there is a fit for each of several degrees of knowing.  To learn them, the finished cells are given
                neighbours that are made as unsure as those of the cells being worked on.
  where         only the groups that are being worked on are judged again, so a round costs a fraction of one in talk.py.

One thing must not be done: judging a group twice in a round with the same hints.  The neighbours' new guesses already hold what
the code said about this very cell, so it would come back as if it were news.  The hints then claim far more than they know
(0.57 of a bit when they carried 0.13), and the reading goes wrong.  So every round starts from the first guesses.
"""
import os, sys
import numpy as np
from scipy.special import logsumexp
H = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [H, os.path.join(H, '..')]
import read, talk                                               # noqa: E402
from talk import N, SIDE, I, J                                  # noqa: E402
from cellcode import gray                                       # noqa: E402
import chaincode                                                # noqa: E402

GRID = np.array([0, .1, .2, .3, .4, .5, .6, .7, .8, .9, .97])    # degrees of knowing
_s = np.linspace(0, 12, 400)
_x = np.random.default_rng(0).normal(size=4000)
_carry = np.maximum.accumulate([1 - np.mean(np.logaddexp(0, -(s * s / 2 + s * _x))) / np.log(2) for s in _s])
_carry[0] = 0


def carried(add):
    """How much of a bit hints this strong carry, if they are right as often as they should be."""
    a = np.minimum(np.abs(add), 40.0)
    p = 1 / (1 + np.exp(-a))
    return 1 - (p * np.logaddexp(0, -a) + (1 - p) * np.logaddexp(0, a)) / np.log(2)


def solve(F, T, own, lam=1e-3):
    """read.solve.  own: the last three features are the guesses at this very cell's three colours; a colour must not be told
    about itself, so each has its own fit without that one."""
    if not own:
        return read.solve(F, T, lam=lam)
    mx, mt = F.mean(0), T.mean(0)
    A, B = F - mx, T - mt
    G, R = (A.T @ A).astype(np.float64), (A.T @ B).astype(np.float64)
    G[np.diag_indices(len(G))] += lam * np.trace(G) / len(G)
    W = np.zeros(R.shape)
    for c in range(3):
        q = np.arange(len(G)) != len(G) - 3 + c
        W[q, c] = np.linalg.solve(G[np.ix_(q, q)], R[q, c])
    return W, mx, mt


class Fit:
    """One straight-line fit and what its answers are worth."""

    def __init__(self, tk, F, cells, sym, F_all=None):
        """F: features of the teachers, cells: which they are, sym: their true levels (n, 3)"""
        lay = tk.lay
        T = np.stack([lay.level[c][sym[:, c]] for c in range(3)], -1)
        half = np.arange(len(cells)) % 2 if len(cells) > 12000 else np.arange(len(cells)) % 5
        Y, self.f = np.empty((len(cells), 3)), solve(F, T, tk.OWN)
        for h in np.unique(half):
            Y[half == h] = read.use(solve(F[half != h], T[half != h], tk.OWN), F[half == h])
        self.tk, self.how = tk, []
        for c, b in enumerate(lay.b):
            y, s = Y[:, c], sym[:, c]
            mu = np.array([y[s == k].mean() for k in range(lay.M[c])])
            va = np.array([y[s == k].var() for k in range(lay.M[c])])
            va = 0.7 * va + 0.3 * va.mean()
            sign = 1 - 2.0 * ((gray(b)[0][s][:, None] >> np.arange(b - 1, -1, -1)) & 1)
            best = (-9,)
            pick = slice(None, None, max(1, len(y) // 6000))
            for t in (0.5, 0.7, 0.85, 1.0):
                l = self.bits(c, y[pick], mu, va, t, tk.rough[cells[pick], c])
                for k in (0.6, 0.8, 1.0, 1.2):
                    best = max(best, (1 - np.mean(np.logaddexp(0, -np.clip(l * sign[pick] * k, -40, 40))) / np.log(2), t, k))
            self.how.append((mu, va, best[1], best[2]))
        self.worth = None

    def bits(self, c, y, mu, va, t, r):
        b = self.tk.lay.b[c]
        G = gray(b)[0]
        d, v = -(y[:, None] - mu) ** 2, va * r[:, None]
        d = np.logaddexp(d / (2 * v * t) - 0.5 * np.log(v * t), np.log(0.05) + d / (12 * v) - 0.5 * np.log(6 * v))
        ones = [(G >> (b - 1 - q)) & 1 == 1 for q in range(b)]
        return np.stack([logsumexp(d[:, ~o], axis=1) - logsumexp(d[:, o], axis=1) for o in ones], 1)

    def judge(self, F, cells):
        Y = read.use(self.f, F)
        out = []
        for c, (mu, va, t, k) in enumerate(self.how):
            out.append(np.clip(self.bits(c, Y[:, c], mu, va, t, self.tk.rough[cells, c]) * k, -read.CLIP, read.CLIP))
        return out


class ChainTalk(talk.Talk):
    TEACH = 24000
    OWN = True                                                  # a cell is told what the code says about its other two colours
    STEPS = 1                                                   # more than one counts a cell's own hint again, through its neighbours

    @property
    def work(self):
        return self.dec.work

    def prepare(self):
        """After talk.py's first fits: what does not change from round to round."""
        lay = self.lay
        self.near = (self.Y1 / self.Y1[self.on].std(0) * 3).astype(np.float32)
        self.rough = np.ones((N, 3))
        for c in range(3):                                      # as in talk.judge: how much more the answers spread, place by place
            yk, s = self.Y1[self.known, c], self.sym[self.known, c]
            mu = np.array([yk[s == k].mean() for k in range(lay.M[c])])
            va = np.array([yk[s == k].var() for k in range(lay.M[c])])
            va = 0.7 * va + 0.3 * va.mean()
            off = np.minimum((yk - mu[s]) ** 2 / va[s], 9)
            self.rough[:, c] = sum(w * np.average(off, weights=w[self.known] + 1e-9) for w in self.places) / off.mean()
        self.cell_group = np.full(N, -1)
        self.cell_group[lay.chain_cells] = np.repeat(np.arange(lay.L), np.diff(lay.chain_at))
        i, j = np.nonzero(lay.known)                            # a known cell goes with the group of a data cell beside it
        g = self.cell_group.reshape(SIDE, SIDE)
        for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            q = g[np.clip(i + a, 0, SIDE - 1), np.clip(j + b, 0, SIDE - 1)]
            now = self.cell_group[i * SIDE + j]
            self.cell_group[i * SIDE + j] = np.where(now < 0, q, now)
        self.data_no = np.full(N, -1)
        self.data_no[self.data] = np.arange(lay.nd)
        self.rand = np.random.default_rng(8)

    def neighbours(self, x, cells):
        R, i, j = self.REACH, I[cells], J[cells]
        P = np.pad(x.reshape(SIDE, SIDE, 3), ((R, R), (R, R), (0, 0)))
        return np.concatenate([P[i + R + a, j + R + b] for a in range(-R, R + 1) for b in range(-R, R + 1) if (a, b) != (0, 0)], 1).astype(np.float32)

    def features(self, x, cells):
        own = [3 * x[cells].astype(np.float32)] if self.OWN else []
        return np.concatenate([self.near[cells], self.Z[cells], 3 * self.neighbours(x, cells)] + own, 1)

    def levels_of(self, cells, hint, who):
        """talk.levels for some cells only."""
        x = np.empty((len(who), 3))
        for c, b in enumerate(self.lay.b):
            side = 1 - 2.0 * ((gray(b)[0][:, None] >> np.arange(b - 1, -1, -1)) & 1)
            p = 0.5 * (cells[c][who] + hint[c][who]) @ side.T
            p = np.exp(p - p.max(1, keepdims=True))
            x[:, c] = p @ self.lay.level[c] / p.sum(1)
        return x

    def hints(self, add):
        """What the code adds, by cell, with fair stand-ins for the known cells (talk.from_code), group by group."""
        lay, out, at = self.lay, [], 0
        L = np.empty(lay.nbits)
        L[lay.perm] = np.clip(add, -read.CLIP, read.CLIP) * (1 - 2.0 * lay.scramble)
        k = np.flatnonzero(self.known)
        first = lay.chain_at[np.maximum(self.cell_group[k], 0)]
        count = lay.chain_at[np.maximum(self.cell_group[k], 0) + 1] - first
        like = self.data_no[lay.chain_cells[first + (self.rng.random(len(k)) * count).astype(int)]]
        for c, b in enumerate(lay.b):
            x = np.zeros((N, b))
            d = L[at:at + lay.nd * b].reshape(lay.nd, b)
            x[self.data] = d
            at += lay.nd * b
            size = np.abs(d[like])
            right = self.rng.random(size.shape) < 1 / (1 + np.exp(-size))
            x[k] = size * np.where(right, self.zero[c], -self.zero[c])
            out.append(x)
        return out

    def made_up(self, told, sure, sym):
        """Hints of a chosen worth about the cells whose levels are known by now."""
        s = np.interp(told, _carry, _s)
        out = []
        for c, b in enumerate(self.lay.b):
            sign = 1 - 2.0 * ((gray(b)[0][sym[:, c]][:, None] >> np.arange(b - 1, -1, -1)) & 1)
            out.append(np.where(sure[:, None], np.clip(sign * (s * s / 2 + s * self.rand.normal(size=sign.shape)), -read.CLIP, read.CLIP), 0))
        return out

    def rounds(self, code, limit=400, passes=3, check=None, say=None):
        """-> the coded bits, whether all sums hold, rounds.  check(l): for experiments, the share the guesses carry."""
        say = say or self.say
        self.prepare()
        lay, L = self.lay, self.lay.L
        dec = self.dec = chaincode.Decoder(code)
        first = self.first
        cells = [x.copy() for x in first]
        known = np.flatnonzero(self.known)
        fits = {0.0: [Fit(self, self.features(self.levels(first), known), known, self.sym[self.known])]}
        llr = self.to_code(cells)
        told, judged = np.zeros(L), np.zeros(L)
        finished, taught, idle = np.zeros(L, bool), 0, 0
        n_of = np.bincount(code.group, minlength=L)
        best, since, x, peak = 0.0, 0, None, np.zeros(L)
        for r in range(1, limit + 1):
            stir = np.ones(L, bool) if r <= 6 or r % 25 == 0 else ~finished & (np.convolve(change > 1e-4, [1, 1, 1], 'same') > 0)
            groups = np.zeros(L + 2, bool)
            for t in range(3):
                groups[t:t + L] |= stir
            dec.run(llr, passes, groups)
            now = told.copy()
            for p in np.flatnonzero(np.convolve(stir, [1, 1, 1], 'same') > 0):
                now[p] = np.mean(np.concatenate([carried(dec.add[a:b]) for a, b in code.parts[p]]))
            change = np.abs(now - told)
            told = now
            finished = told > 0.9995
            total = told.mean()
            if finished.all() or r % 25 == 0:
                bits, odd = dec.holds(llr)
                if not odd.any():
                    say(f'round {r}: every sum holds, {dec.work:.0f} passes')
                    return bits, True, r
            peak = np.maximum(peak, told)                       # better taught fits claim less: that is no step back
            since = 0 if peak.mean() > best + 1e-4 else since + 1
            best = peak.mean() if since == 0 else best
            if r % 10 == 0 or since > 15:
                say(f'round {r}: {finished.sum()} of {L} groups finished, the code tells {total:.3f}, ' + ' '.join(f'{x:.2f}' for x in told[:8]) + ' .. ' + ' '.join(f'{x:.2f}' for x in told[-8:])
                    + (f' | guesses {check(llr, dec.add)}' if check else ''))
            if since > 15:
                break
            # judge again where the neighbours are better known than they were
            again = np.flatnonzero(~finished & (told > judged + 0.004) & (told > 0.01))
            if not len(again):
                continue
            hint = self.hints(dec.add)
            near, whole = np.convolve(np.isin(np.arange(L), again), [1, 1, 1, 1, 1], 'same') > 0, x is None or r <= 6 or r % 25 == 0
            solid = told > 0.97                                 # good enough to teach
            if solid.sum() * n_of[0] / sum(lay.b) > 2500 and solid.sum() >= max(1.4 * taught, taught + 1):
                self.teach(fits, self.levels([a + b for a, b in zip(cells, hint)]), first, solid)
                taught = solid.sum()
                judged[~finished] = -1                          # better fits: judge again whatever is being worked on
                again, whole = np.flatnonzero(~finished & (told > 0.01)), True
            grid = np.array(sorted(fits))
            use = grid[np.abs(told[again][:, None] - grid).argmin(1)]
            groups_of = [(g, np.flatnonzero(np.isin(self.cell_group, again[use == g]) & self.on)) for g in np.unique(use)]
            for _, who in groups_of:
                for c in range(3):
                    cells[c][who] = first[c][who]
            for step in range(len(fits[grid[-1]])):             # from the first guesses every time, so nothing is counted twice
                who = np.flatnonzero(self.on if whole else near[np.maximum(self.cell_group, 0)] & (self.cell_group >= 0))
                x = np.zeros((N, 3)) if x is None else x
                x[who] = self.levels_of(cells, hint, who)
                for g, who in groups_of:
                    for c, new in enumerate(fits[g][step].judge(self.features(x, who), who)):
                        cells[c][who] = new
            judged[again] = told[again]
            llr = self.to_code(cells)
        bits, odd = dec.holds(llr)
        return bits, not odd.any(), r

    def teach(self, fits, x, first, finished):
        """Fits for every degree of knowing, from the finished cells and the known ones."""
        lay = self.lay
        sym = self.sym.copy()
        for c in range(3):
            d = self.data
            sym[d, c] = np.abs(x[d, c][:, None] - lay.level[c]).argmin(1)
        inside = finished[np.maximum(self.cell_group, 0)] & self.on & (self.cell_group >= 0)
        pool = np.flatnonzero(inside)
        if len(pool) > self.TEACH:
            pool = self.rand.permutation(pool)[:self.TEACH]
        inside_ = np.flatnonzero(inside)
        for g in GRID:
            made = self.made_up(g, inside, sym)
            y = np.where(inside[:, None], self.levels([a + b for a, b in zip(first, made)]), x)
            fits[float(g)] = [Fit(self, self.features(y, pool), pool, sym[pool])]
            for _ in range(self.STEPS - 1):                     # and a second one, taught with neighbours judged by the first
                better = [a.copy() for a in first]
                for c, new in enumerate(fits[float(g)][-1].judge(self.features(y, inside_), inside_)):
                    better[c][inside_] = new
                y = np.where(inside[:, None], self.levels([a + b for a, b in zip(better, made)]), x)
                fits[float(g)].append(Fit(self, self.features(y, pool), pool, sym[pool]))

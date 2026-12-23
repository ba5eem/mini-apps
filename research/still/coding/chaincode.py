"""An error-correcting code that is read from one end to the other, tied to places in the picture.

Why.  The reader judges a cell better once its neighbours are known, and only the code can make them known.  A code
scattered over the whole picture has to be started from what the photo says with no neighbour known, which is little in a
soft photo; then it gains everywhere at once or nowhere.  Here the picture is cut into L groups of cells, and each
group's bits are tied only to its own group and the ones next to it.  The first groups are tied to extra sums, so they come
out first.  A cell of the next group then has neighbours that are nearly known,
in the code and in the picture both, and so on to the end.  (Known elsewhere as spatial coupling.)

  Chain       the code: a data bit of group p sits in q sums, spread evenly over the sums of groups p - 1, p and p + 1; a
              parity bit is the running total of the sums, as in ../../wave/ldpc.py, so encoding is still one pass.
  Decoder     the exact rule, only where something is still moving.
"""
import os, sys
import numpy as np
H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(H, '..', '..', 'wave'))
import ldpc                                                     # noqa: E402

ZONES, RIBBONS = 4, 3
WALKS = (0, 0, 4, 5, 4, 1, 1, 0, 5, 1, 2, 7, 4, 7, 7, 4)


def pieces(mask, L):
    """The cells of `mask`, group by group (as numbers into the whole picture), and where each group starts.

    The picture is cut in 4 x 4 zones and each zone in 3 ribbons 31 cells wide, walked to and fro.  Group p has the p-th stretch
    of every zone's walk: 16 slices of about 31 x 5 cells, all over the picture, each beside the slice that came out just before
    it.  So the photo's bad places are shared out, and few cells sit beside one that is not known when it is needed.  WALKS says
    from which corner of its zone each walk starts and which way it goes, chosen by python3 chaincode.py walks so that every
    group has about as much of the picture's corners, where photos are worst.
    Tried before: small patches strewn at random (too many cells sit on an edge, beside unknown ones), and 2 x 2 zones (one
    bad corner of the photo makes several groups in a row bad, and the reading stops there)."""
    side = mask.shape[0]
    i, j = np.nonzero(mask)
    half = side / ZONES
    zone = (i / half).astype(int) * ZONES + (j / half).astype(int)
    group = np.empty(len(i), int)
    last = np.empty(len(i))
    for z in range(ZONES ** 2):
        q = np.flatnonzero(zone == z)
        w = walk(i[q] % half, j[q] % half, half, WALKS[z])
        o = np.argsort(w, kind='stable')
        group[q[o]] = np.arange(len(q)) * L // len(q)
    order = np.argsort(group * ZONES ** 2 + zone, kind='stable')
    return (i * side + j)[order], np.searchsorted(group[order], np.arange(L + 1))


def walk(y, x, half, how):
    """How far along its zone's walk a cell comes.  how: 0 to 7, the eight ways to lay the walk in a square."""
    if how & 1:
        y, x = x, y
    if how & 2:
        y = half - y
    if how & 4:
        x = half - x
    r = np.clip((y / (half / RIBBONS)).astype(int), 0, RIBBONS - 1)
    return r * half + np.floor(np.where(r % 2 == 0, x, half - x)) + 0.5 * y / half


class Chain(ldpc.Code):
    def __init__(self, k, sizes, q=3, seed=(1.0, 1.0), tail=(0.34,), slope=0.0, rng_seed=7):
        """k data bits; sizes[p]: coded bits of group p.  seed: how many sums the first groups of sums have, against those in
        the middle; tail: the same from the other end.  More sums there make that end easier to start from.
        slope: 0.05 gives the first groups 5% more sums than the middle ones and the last 5% fewer.  Late groups are easier: more
        cells beside them are known, and more cells teach the reader."""
        sizes = np.asarray(sizes)
        L, n = len(sizes), int(sizes.sum())
        self.k, self.n, self.m, self.L, self.q = k, n, n - k, L, q
        rng = np.random.default_rng(rng_seed)
        share = np.ones(L + 2)
        share[:len(seed)] = seed
        share[L + 2 - len(tail):] = tail[::-1]
        share *= np.linspace(1 + slope, 1 - slope, L + 2)
        ends = np.round(np.cumsum(share) / share.sum() * self.m).astype(int)
        self.sums = np.concatenate([[0], ends])                 # sums of group t (0: before the first, L + 1: after the last)
        c = np.diff(self.sums)
        home = np.clip(np.arange(-1, L + 1), 0, L - 1)          # which group's cells hold their parity bits
        d = sizes - np.bincount(home, weights=c, minlength=L).astype(int)
        assert d.min() > 0 and d.sum() == k
        self.datas = np.concatenate([[0], np.cumsum(d)])
        # which three groups of sums, and how many of the q in each
        t = np.zeros((k, q), int)
        for p in range(L):
            a, b = self.datas[p:p + 2]
            for e in range(q):
                t[a:b, e] = p + (e if e < 3 else (np.arange(b - a) + e) % 3)
        slots = np.empty((k, q), np.int64)
        for g in range(L + 2):
            w = np.nonzero(t == g)
            pick = np.resize(rng.permutation(c[g]), len(w[0]))
            slots[w] = self.sums[g] + rng.permutation(pick)
        for _ in range(50):
            s = np.sort(slots, 1)
            bad = np.flatnonzero((s[:, 1:] == s[:, :-1]).any(1))
            if not len(bad):
                break
            g = t[bad]
            slots[bad] = self.sums[g] + (rng.random(g.shape) * c[g]).astype(int)
        self.slots = slots
        m = self.m
        chk = np.concatenate([slots.ravel(), np.arange(m), np.arange(1, m)])
        var = np.concatenate([np.repeat(np.arange(k), q), k + np.arange(m), k + np.arange(m - 1)])
        order = np.argsort(chk, kind='stable')
        self.chk, self.var = chk[order], var[order]
        self.starts = np.searchsorted(self.chk, np.arange(m))
        self.group = np.concatenate([np.repeat(np.arange(L), d), np.repeat(home, c)])       # of every coded bit
        self.edges = np.searchsorted(self.chk, self.sums)
        s = k + self.sums                                       # where group p's coded bits are: its data bits, its parity bits
        self.parts = [((self.datas[p], self.datas[p + 1]), (s[0 if p == 0 else p + 1], s[L + 2 if p == L - 1 else p + 2])) for p in range(L)]

    def places(self, sizes, rng):
        """coded bit -> its number among the coded bits' places, group by group, shuffled inside the group"""
        out, base = np.empty(self.n, np.int64), np.concatenate([[0], np.cumsum(sizes)])
        for p in range(self.L):
            out[self.group == p] = base[p] + rng.permutation(sizes[p])
        return out


class Decoder:
    def __init__(self, code):
        self.code = code
        self.back = np.zeros(len(code.chk), np.float32)
        self.add = np.zeros(code.n, np.float32)
        self.work = 0.0                                        # in whole passes

    def run(self, llr, passes, groups):
        """groups: which groups of sums (0 to L + 1) to work on, True or False."""
        code = self.code
        runs, t = [], 0
        while t < len(groups):
            if groups[t]:
                u = t
                while u < len(groups) and groups[u]:
                    u += 1
                runs.append((t, u))
                t = u
            else:
                t += 1
        for _ in range(passes):
            for t, u in runs:
                e0, e1, s0, s1 = code.edges[t], code.edges[u], code.sums[t], code.sums[u]
                var, chk, starts = code.var[e0:e1], code.chk[e0:e1] - s0, code.starts[s0:s1] - e0
                old = self.back[e0:e1]
                to = (llr + self.add)[var] - old
                neg = to < 0
                sign = 1 - 2 * ((np.add.reduceat(neg.astype(np.int32), starts) & 1)[chk] ^ neg).astype(np.float32)
                x = -np.log(np.tanh(np.clip(np.abs(to), 1e-4, 24) / 2))
                rest = np.add.reduceat(x, starts)[chk] - x
                new = (sign * -np.log(np.tanh(np.clip(rest, 1e-7, 12) / 2))).astype(np.float32)
                self.add += np.bincount(var, weights=new - old, minlength=code.n).astype(np.float32)
                self.back[e0:e1] = new
                self.work += (e1 - e0) / len(code.chk)

    def holds(self, llr):
        bits = llr + self.add < 0
        return bits, np.add.reduceat(bits[self.code.var].astype(np.int32), self.code.starts) & 1


def choose_walks(L=60, side=375):
    """The walks that spread the corners of the picture most evenly over the groups (the first five are strong anyway)."""
    i, j = np.mgrid[2:side - 2, 2:side - 2].reshape(2, -1)
    half = side / ZONES
    bad = (np.hypot(i - side / 2, j - side / 2) / (side / 2)) ** 4
    zone = (i / half).astype(int) * ZONES + (j / half).astype(int)
    mean = np.zeros((ZONES ** 2, 8, L))
    for z in range(ZONES ** 2):
        q = np.flatnonzero(zone == z)
        for how in range(8):
            g = np.empty(len(q), int)
            g[np.argsort(walk(i[q] % half, j[q] % half, half, how), kind='stable')] = np.arange(len(q)) * L // len(q)
            mean[z, how] = np.bincount(g, weights=bad[q]) / np.bincount(g) / ZONES ** 2
    rng, best = np.random.default_rng(1), (9,)
    uneven = lambda w: (lambda s: s.std() + 0.3 * s.max())(sum(mean[z, w[z]] for z in range(ZONES ** 2))[5:])
    for _ in range(60):
        w = rng.integers(0, 8, ZONES ** 2)
        for _ in range(4):
            for z in rng.permutation(ZONES ** 2):
                w[z] = min(range(8), key=lambda how: uneven(np.where(np.arange(ZONES ** 2) == z, how, w)))
        best = min(best, (uneven(w), tuple(int(x) for x in w)))
    for w in (WALKS, best[1]):
        s = sum(mean[z, w[z]] for z in range(ZONES ** 2))
        print(w, 'worst group', round(s[5:].max(), 2), 'spread', round(s[5:].std(), 3), s.round(2).tolist())


if __name__ == '__main__':
    if sys.argv[1:] == ['walks']:
        choose_walks()

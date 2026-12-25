"""An error-correcting code with light and heavy bits.  Made like ../../wave/ldpc.py, read by the same decoders.

A data bit sits in q sums, and q differs from bit to bit.  A parity bit is the running total of the sums, so encoding stays one pass over the data.
Which bit gets which q may go by where it lands in the picture (design.py): then the code also says which place every coded bit has.
"""
import ctypes, os, shutil, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))


def shares(total, want):
    """whole numbers in proportion to `want` that add up to total"""
    f = np.cumsum(np.asarray(want, float))
    return np.diff(np.round(np.r_[0, f / f[-1] * total]).astype(int))


class Mixed:
    def __init__(self, k, n, Q, x, y, kind, seed=7):
        """k data bits of n.  Q: numbers of sums.  x (len(Q), K), y (K): shares as in design.py.  kind (n): which kind of place each place is."""
        self.k, self.n, self.m = k, n, n - k
        m, K = self.m, len(y)
        rng = np.random.default_rng(seed)
        places = [rng.permutation(np.flatnonzero(kind == a)) for a in range(K)]
        size = np.array([len(p) for p in places])
        # how many of each: parity bits first, then the data bits by q; every place is used once, and k and m come out exactly
        par = shares(m, y)
        over = par - size
        assert (over <= 0).all()
        count = np.stack([shares(size[a] - par[a], x[:, a]) if x[:, a].sum() > 0 else np.eye(len(Q), dtype=int)[0] * (size[a] - par[a]) for a in range(K)], 1)
        assert count.sum() == k
        at, data = par.copy(), []
        for i in range(len(Q)):
            mine = []
            for a in range(K):
                mine.append(places[a][at[a]:at[a] + count[i, a]])
                at[a] += count[i, a]
            data.append(rng.permutation(np.concatenate(mine)))
        self.many = count.sum(1)
        self.place = np.concatenate(data + [rng.permutation(np.concatenate([places[a][:par[a]] for a in range(K)]))])   # coded bit -> its place
        q = np.repeat(Q, self.many)                                       # of every data bit
        self.q = q
        # the sums are used as evenly as they can be
        edges = int(q.sum())
        slot = np.resize(rng.permutation(m), edges)[rng.permutation(edges)]
        bit = np.repeat(np.arange(k), q)
        for _ in range(100):                                              # no bit twice in one sum
            o = np.lexsort((slot, bit))
            twice = o[1:][(slot[o][1:] == slot[o][:-1]) & (bit[o][1:] == bit[o][:-1])]
            if not len(twice):
                break
            other = rng.integers(0, edges, len(twice))                    # change places with any other
            for a, b in zip(twice, other):
                slot[a], slot[b] = slot[b], slot[a]
        self.bit, self.slot = bit, slot
        self.finish()

    def finish(self):
        m, k = self.m, self.k
        chk = np.concatenate([self.slot, np.arange(m), np.arange(1, m)])
        var = np.concatenate([self.bit, k + np.arange(m), k + np.arange(m - 1)])
        o = np.argsort(chk, kind='stable')
        self.chk, self.var = chk[o], var[o]
        self.starts = np.searchsorted(self.chk, np.arange(m))

    def encode(self, data):
        data = np.asarray(data, np.uint8)
        s = np.bincount(self.slot, weights=data[self.bit], minlength=self.m).astype(np.int64) & 1
        return np.concatenate([data, (np.cumsum(s) & 1).astype(np.uint8)])

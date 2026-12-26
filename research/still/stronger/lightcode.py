"""The error-correcting code of x100: light and heavy bits, in groups that all follow one short table.

Like ../../wave/ldpc.py it is a "repeat-accumulate" code: a data bit sits in some of the sums, a parity bit is the running total of the sums, so encoding is one pass over the
data.  What is new:

  light and heavy   a data bit sits in 2, 3, 5 ... or 80 sums.  How many bits have how many is worked out by mix.py.
  groups            the data bits come in groups of Z.  All bits of a group sit in as many sums, and bit j of a group sits j x step further along the chain of sums than its
                    first bit.  So the whole code is one table with a line for each group (table(), some 15,000 numbers), as in the television standard DVB-S2.
  no short rings    bits in two sums and parity bits (also in two) make rings: a handful of them that can all be wrong while every sum still holds.  A code with its sums drawn
                    by lot had such rings, and a photo was once decoded but for a few bits (results/loop-9015-limit4-b1-c1.txt).  Here every new line of the table is only taken if it closes no ring of
                    fewer than RING bits.  Bits in three sums are kept from closing one but for a single sum in the same way, and no two bits share two sums.

The table comes from a seed and is made in some seconds.  It has the names ldpc.Code has (k, n, m, chk, var, starts, encode), so the decoders there are can take it.
"""
import numpy as np

RING, NEAR = 15, 9                                                        # least bits in a ring; least steps between two sums of a bit in three sums


class Light:
    def __init__(self, k, n, mix, Z, seed=1):
        """k data bits, n in all.  mix: {number of sums: share of the data bits}.  Z: bits in a group; the number of sums, n - k, must be a multiple."""
        self.k, self.n, self.m, self.Z = k, n, n - k, Z
        assert self.m % Z == 0
        self.step = self.m // Z
        groups = -(-k // Z)                                               # the last group may run over: those bits are noughts that both sides know
        q = np.array(sorted(mix))
        f = np.cumsum([mix[a] for a in q])
        many = np.diff(np.round(np.r_[0, f / f[-1] * groups]).astype(int))
        self.table = self.draw(np.repeat(q, many), np.random.default_rng(seed))
        first = np.concatenate(self.table)
        size = np.array([len(t) for t in self.table])
        bit = np.repeat(np.arange(groups), size)[:, None] * Z + np.arange(Z)
        slot = (first[:, None] + self.step * np.arange(Z)) % self.m
        real = bit < k
        self.bit, self.slot = bit[real], slot[real]
        m = self.m
        chk = np.concatenate([self.slot, np.arange(m), np.arange(1, m)])
        var = np.concatenate([self.bit, k + np.arange(m), k + np.arange(m - 1)])
        o = np.argsort(chk, kind='stable')
        self.chk, self.var = chk[o], var[o]
        self.starts = np.searchsorted(self.chk, np.arange(m))

    def draw(self, sizes, rng):
        m, step, Z = self.m, self.step, self.Z
        total = int(sizes.sum())
        # Which of the `step` sorts of sums each place in the table goes to.  Every sort as often as the others over all, but by lot which bits it gets.  Dealing the light
        # bits out evenly as well was tried first and is much worse (results/trials.txt): the reading starts at sums that happen to have few light bits.
        sort = rng.permutation(np.resize(rng.permutation(step), total))
        jumps = [[] for _ in range(step)]                                 # from a sum of this sort a bit in two sums leads so far along

        def ball(x, far):
            """sums that can be reached from x over at most `far` bits in two sums"""
            seen, edge = {x}, [x]
            for _ in range(far):
                new = []
                for a in edge:
                    for d in (1, -1, *jumps[a % step]):
                        b = (a + d) % m
                        if b not in seen:
                            seen.add(b)
                            new.append(b)
                edge = new
            return seen
        table, used, at = [], set(), 0
        for size in np.concatenate([sizes[sizes > 9][::-1], sizes[sizes <= 9]]):       # the heavy ones first, while there is much to choose from
            for tries in range(2000):
                mine = sort[at:at + size]
                if len(set(mine.tolist())) < size or tries % 50 == 49:    # twice the same sort, or no luck with these: others from further on
                    for a, b in enumerate(rng.integers(at, len(sort), size)):
                        sort[at + a], sort[b] = sort[b], sort[at + a]
                    continue
                t = [int(a) + step * int(b) for a, b in zip(mine, rng.integers(0, Z, size))]
                pairs = set()
                for a in range(size):
                    for b in range(a):
                        u, v = (t[a], t[b]) if t[a] % step < t[b] % step else (t[b], t[a])
                        pairs.add((u % step, v % step, (v - u) % m))
                if pairs & used or any(min(d, m - d) <= 2 for _, _, d in pairs):
                    continue
                if size <= 3:
                    far = RING - 1 if size == 2 else NEAR                 # so many steps apart at least
                    balls = [(ball(x, (far - 1) // 2), ball(x, far - 1 - (far - 1) // 2)) for x in t]
                    if any(balls[a][0] & balls[b][1] for a in range(size) for b in range(a)):
                        continue
                break
            else:
                raise ValueError(f'no place found for a group in {size} sums')
            used |= pairs
            at += size
            table.append(np.array(t))
            if size == 2:
                jumps[t[0] % step].append(t[1] - t[0])
                jumps[t[1] % step].append(t[0] - t[1])
        return table

    def encode(self, data):
        data = np.asarray(data, np.uint8)
        s = np.bincount(self.slot, weights=data[self.bit], minlength=self.m).astype(np.int64) & 1
        return np.concatenate([data, (np.cumsum(s) & 1).astype(np.uint8)])

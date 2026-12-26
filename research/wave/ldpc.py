"""A plain error-correcting code for the wave code experiments: LDPC of any length and rate, soft decisions.

Built the simple way (a "repeat-accumulate" shape): every data bit takes part in three parity sums chosen at random,
and each parity bit is the running total of those sums, so encoding is one pass.  The decoder is the usual
message passing (normalised min-sum).  Nothing here is tuned; a tuned code would do somewhat better.
"""
import numpy as np


class Code:
    def __init__(self, k, n, seed=7, colw=3):
        assert 0 < k < n
        self.k, self.n, self.m = k, n, n - k
        m = self.m
        rng = np.random.default_rng(seed)
        # each data bit in `colw` different sums, sums used as evenly as possible
        slots = np.resize(rng.permutation(m), k * colw)
        slots = slots[rng.permutation(k * colw)].reshape(k, colw)
        for _ in range(50):
            s = np.sort(slots, 1)
            bad = np.flatnonzero((s[:, 1:] == s[:, :-1]).any(1))
            if not len(bad):
                break
            slots[bad] = rng.integers(0, m, (len(bad), colw))
        self.slots = slots
        chk = np.concatenate([slots.ravel(), np.arange(m), np.arange(1, m)])                 # data edges, parity i in sum i, parity i-1 in sum i
        var = np.concatenate([np.repeat(np.arange(k), colw), k + np.arange(m), k + np.arange(m - 1)])
        order = np.argsort(chk, kind='stable')
        self.chk, self.var = chk[order], var[order]
        self.starts = np.searchsorted(self.chk, np.arange(m))

    def encode(self, data):
        data = np.asarray(data, np.uint8)
        s = np.bincount(self.slots.ravel(), weights=np.repeat(data, self.slots.shape[1]), minlength=self.m).astype(np.int64) & 1
        return np.concatenate([data, (np.cumsum(s) & 1).astype(np.uint8)])

    def decode(self, llr, iters=60, scale=0.8):
        """llr > 0 means the bit is more likely 0.  Returns (data bits, True if every parity sum holds, iterations)."""
        llr = np.asarray(llr, np.float32)
        c2v = np.zeros(len(self.chk), np.float32)
        ne = len(self.chk)
        for it in range(1, iters + 1):
            total = llr + np.bincount(self.var, weights=c2v, minlength=self.n).astype(np.float32)
            v2c = total[self.var] - c2v
            a = np.abs(v2c)
            neg = v2c < 0
            par = np.add.reduceat(neg.astype(np.int32), self.starts) & 1
            m1 = np.minimum.reduceat(a, self.starts)
            m1e = m1[self.chk]
            ismin = a == m1e
            cnt = np.add.reduceat(ismin.astype(np.int32), self.starts)
            m2 = np.minimum.reduceat(np.where(ismin, np.float32(np.inf), a), self.starts)
            m2 = np.where(cnt > 1, m1, m2)
            mag = np.where(ismin, m2[self.chk], m1e)
            sign = 1 - 2 * (par[self.chk] ^ neg).astype(np.float32)
            c2v = scale * sign * mag
            hard = (llr + np.bincount(self.var, weights=c2v, minlength=self.n) < 0)
            if not (np.add.reduceat(hard[self.var].astype(np.int32), self.starts) & 1).any():
                return hard[:self.k].astype(np.uint8), True, it
        return hard[:self.k].astype(np.uint8), False, iters


if __name__ == '__main__':
    # a check of the code by itself: random data through plain noise, at a few strengths
    rng = np.random.default_rng(1)
    k, n = 40000, 50000
    code = Code(k, n)
    for snr_db in (4.5, 5.0, 5.5, 6.0, 6.5):
        d = rng.integers(0, 2, k).astype(np.uint8)
        c = code.encode(d)
        sd = 10 ** (-snr_db / 20)
        y = (1 - 2.0 * c) + rng.normal(0, sd, n)
        out, ok, it = code.decode(2 * y / sd ** 2)
        cap = 1 - np.mean(np.log2(1 + np.exp(-(2 * y / sd ** 2) * (1 - 2.0 * c))))
        print(f"rate {k / n:.2f}  signal over noise {snr_db} dB  (the noise leaves {cap:.3f} of a bit): decoded {ok} in {it} passes, {int((out != d).sum())} bits wrong")

"""The two improvements joined: the rounds of ../../coding/chaintalk.py, started from the answers of ../../focus/field.py.

../cage.py puts it together (reader "joined"): read.py, cellcode.py and chaincode.py from ../../coding, talk.py, field.py and fast.c
from ../../focus, and ../../coding/chaintalk.py under the name chaintalk_base.py.  Because talk.py is the one of ../../focus, the first
guesses are already field.py's.  What is added here is that every later fit is also given field.py's answers, and that the photo and
the neighbours may count for more or less towards the corners, as in field.py's mend().  Nothing is told to it that the reader does
not work out from the photo.  It also has what ../mended/chaintalk.py mends.
"""
import os
import numpy as np
import chaincode
import chaintalk_base as base

PLAIN = os.environ.get('PLAIN')                                    # only the better first guesses, nothing else


class Decoder(chaincode.Decoder):
    def run(self, llr, passes, groups):
        self.llr = llr
        super().run(llr, passes, groups)


class ChainTalk(base.ChainTalk):
    def rounds(self, code, *a, **k):
        plain, chaincode.Decoder = chaincode.Decoder, Decoder
        try:
            bits, good, r = super().rounds(code, *a, **k)
        finally:
            chaincode.Decoder = plain
        for _ in range(6):
            if good:
                break
            self.dec.run(self.dec.llr, 10, np.ones(self.lay.L + 2, bool))
            bits, odd = self.dec.holds(self.dec.llr)
            good = not odd.any()
            self.say(f'going on over the whole picture: {int(odd.sum())} sums do not hold')
        return bits, good, r

    def prepare(self):
        super().prepare()
        if self.field is None:
            self.say('field.py was not used: as in coding')
            return
        f = self.field
        c = np.clip(f.c, -1, 2)
        if not PLAIN:
            i, j = base.I + 0.5 - base.SIDE / 2, base.J + 0.5 - base.SIDE / 2
            self.out = (((i * i + j * j) / (base.SIDE / 2) ** 2 - 0.67)[:, None]).astype(np.float32)
            self.near = np.concatenate([self.near, 3 * (c - 0.5), 3 * (c - 0.5) * self.out, np.minimum(f.s, 0.3), 0.7 * self.Z[:, -60:] * self.out], 1).astype(np.float32)
        # how much more the answers spread, place by place, from field.py's answers in place of the first fit's
        for q in range(3):
            y, s = c[self.known, q], self.sym[self.known, q]
            mu = np.array([y[s == k].mean() for k in range(self.lay.M[q])])
            va = np.array([y[s == k].var() for k in range(self.lay.M[q])])
            off = np.minimum((y - mu[s]) ** 2 / (0.7 * va + 0.3 * va.mean())[s], 9)
            self.rough[:, q] = sum(w * np.average(off, weights=w[self.known] + 1e-9) for w in self.places) / off.mean()

    def features(self, x, cells):
        F = super().features(x, cells)
        if self.field is None or PLAIN:
            return F
        near = self.neighbours(x, cells)
        w = 2 * self.REACH + 1
        close = [c + 3 * q for q, (a, b) in enumerate((a, b) for a in range(w) for b in range(w) if (a, b) != (w // 2, w // 2))
                 if max(abs(a - w // 2), abs(b - w // 2)) == 1 for c in range(3)]
        return np.concatenate([(near[:, close] - 0.5) * 3 * self.out[cells], F], 1)      # the cell's own three stay last

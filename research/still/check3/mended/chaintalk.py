"""../../coding/chaintalk.py with one thing mended: it gave up too soon at the very end.

When every group counts as finished, ../../coding only looks at the sums and never works on them again, so one last wrong bit (a
parity bit, in the photo this was found on: ../residue-c103a.txt) loses the whole code.  Here the error-correcting code goes on over
the whole picture for up to 60 passes before the reader gives up.  ../cage.py puts it together (reader "mended").
"""
import numpy as np
import chaincode
import chaintalk_base as base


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

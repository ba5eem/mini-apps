#!/usr/bin/env python3
"""read2.py with one more mend: the reader no longer stops for ever.  EXPERIMENT, tried on pretend photos only.

    python3 read3.py photo [photo ...] [out.bin]

Why: one raw close-up with the bend of a 15 Pro (seed 8002) was never finished.  The slow step learns in the middle of the picture how the photo mixes the cells, then tries that on the whole
picture.  Where the edges are bent another way that can go so wrong that the sums come out as no numbers at all, and the next piece of arithmetic (../final/pixels.py, line 619, a library's
least squares) then goes round and round and never returns.  The reader has an answer to a bad first try, which is to learn again from the whole picture, but it never got there.
Here a cell whose sums are no numbers counts as not known, and the reader goes on.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location('raw_read2', os.path.join(HERE, 'read2.py'))
two = importlib.util.module_from_spec(spec)
spec.loader.exec_module(two)
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
import numpy as np                                                                      # noqa: E402
trust, found, lost = two.trust, two.found, []
pixels = sys.modules['pixels']
fit = np.linalg.lstsq


def careful_fit(A, b, *more, **names):
    if np.isfinite(A).all() and np.isfinite(b).all():
        return fit(A, b, *more, **names)
    good = np.isfinite(A).all(1) & np.isfinite(b.reshape(len(b), -1)).all(1)
    if good.sum() > 2 * A.shape[1]:
        return fit(A[good], b[good], *more, **names)
    return np.zeros((A.shape[1],) + b.shape[1:]), None, 0, None


np.linalg.lstsq = careful_fit


class Joint(pixels.Joint):
    def judge(self, *a, **k):
        with np.errstate(invalid='ignore', over='ignore'):
            super().judge(*a, **k)
        bad = ~(np.isfinite(self.c) & np.isfinite(self.s) & np.isfinite(self.mu) & (self.s > 0))
        if bad.any():
            lost.append(int(bad.any(1).sum()))
            self.c[bad], self.s[bad], self.mu[bad], self.raw[bad] = .5, 1e3, .5, 1e3


pixels.Joint = Joint
if __name__ == '__main__':
    trust.main(sys.argv[1:])
    print('photosites filled in:', found, 'cells whose sums were no numbers, each time it happened:', lost)

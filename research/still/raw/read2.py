#!/usr/bin/env python3
"""read.py with one more step for raw photos: photosites that show a wrong number are found and filled in before anything else.  EXPERIMENT, tried on pretend photos only.

    python3 read2.py photo [photo ...] [out.bin]

Why: the fits that learn how the photo makes a cell are plain least squares.  One photosite with a number ten times too high spoils a few cells by many levels, and forty of those among the few
thousand known cells make the whole fit cautious: in one pretend photo (seed 8003) red was typically off by a whole level, and by a third to a half without the spots (why.txt).
In 220 real raw photos of iPhones there was none (dead-spots.txt): the phone mends them before.  So this is a safety net, not something the count hangs on.

What counts as wrong: a photosite that is more than 1.5 times the brightest, or less than half the darkest, of the 8 nearest photosites of its own colour, and stands apart from the 16 next ones
too.  Cells are at least 2.7 camera pixels wide and blurred by a lens, so light can't do that, or so seldom that filling it in does no harm.  It is filled in with the middle one of the 8.
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import importlib.util
spec = importlib.util.spec_from_file_location('raw_read', os.path.join(HERE, 'read.py'))
one = importlib.util.module_from_spec(spec)
spec.loader.exec_module(one)
sys.path[:] = [p for p in sys.path if os.path.abspath(p or '.') != HERE]
import numpy as np                                                                      # noqa: E402
from scipy import ndimage as ndi                                                        # noqa: E402
lean, trust = one.trust.one.lean, one.trust
FAR = .006                                                                              # of the sensor's range: noise in the dark makes no spot


def mend(raw, colour, say=None):
    """raw: rows x columns, one number a photosite, 0 black.  colour: 0, 1, 2 for each.  -> the same with the wrong ones filled in, how many"""
    out, count = raw.astype(np.float32), 0
    for i in range(2):
        for j in range(2):
            v = out[i::2, j::2]                                                         # one colour of the 2 x 2; its neighbours are its own colour
            near = np.ones((3, 3), bool)
            near[1, 1] = False
            big, small = ndi.maximum_filter(v, footprint=near, mode='mirror'), ndi.minimum_filter(v, footprint=near, mode='mirror')
            odd = (v > 1.5 * np.maximum(big, 0) + FAR) | (v < .5 * small - FAR)
            y, x = np.nonzero(odd)
            if len(y) == 0:
                continue
            wide = np.pad(v, 2, mode='reflect')
            at = [(a, b) for a in range(5) for b in range(5) if (a, b) != (2, 2)]
            around = np.stack([wide[y + a, x + b] for a, b in at], 1)
            m = v[y, x]
            keep = (m > 1.25 * around.max(1) + FAR) | (m < .8 * around.min(1) - FAR)
            eight = np.stack([wide[y + a, x + b] for a, b in at if 1 <= a <= 3 and 1 <= b <= 3], 1)
            v[y[keep], x[keep]] = np.median(eight, 1)[keep]
            count += int(keep.sum())
    return out, count


plain, found = lean.open_photo, []


def open_photo(path):
    img, processed, sites = plain(path)
    if processed or sites is None:
        return img, processed, sites
    raw, n = mend(*sites)
    found.append(n)
    out = np.empty(raw.shape + (3,), np.float32)                                         # the colours filled in again, the plain way
    for c, k in ((0, [[1, 2, 1], [2, 4, 2], [1, 2, 1]]), (1, [[0, 1, 0], [1, 4, 1], [0, 1, 0]]), (2, [[1, 2, 1], [2, 4, 2], [1, 2, 1]])):
        m = (sites[1] == c).astype(np.float32)
        k = np.array(k, np.float32)
        out[:, :, c] = ndi.convolve(raw * m, k, mode='mirror') / ndi.convolve(m, k, mode='mirror')
    return out, processed, (raw, sites[1])


lean.open_photo = open_photo
if __name__ == '__main__':
    trust.main(sys.argv[1:])
    print('photosites filled in:', found)

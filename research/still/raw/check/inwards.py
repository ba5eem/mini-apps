#!/usr/bin/env python3
"""../read4.py with a trial mend by the checker: a code whose sides bow INWARDS is found too.  EXPERIMENT, tried on pretend photos only.

    python3 inwards.py photo [photo ...] [out.bin]

Why: check2.jobs.  A raw photo is not straightened.  The step that finds the code's sides (sides() in ../../final/frame.py) looks for them from the straight line between two corners up to 12
cells outwards but only 5 cells inwards, and knows one kind of bend only, r^2.  With the bend of check2.jobs the sides bow in by 10 cells and the bend is more like r^4: none of four codes was found.
If nothing is found the usual way, this one looks again, 16 cells inwards and with a bend of r^2 and r^4.
(Looking further inwards alone was tried first, on the photo of line 8516: the sides were found, but the middle of the code was placed wrong and no known cells were seen.)
"""
import importlib.util, inspect, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('raw_read4', os.path.join(HERE, '..', 'read4.py'))
four = importlib.util.module_from_spec(spec)
spec.loader.exec_module(four)
import numpy as np
frame, places, trust = four.frame, four.places, four.trust


def bent(k, r2):
    return 1 + (k[0] * r2 + k[1] * r2 * r2 if isinstance(k, tuple) else k * r2)


def coarse(self, u, v):
    q = np.stack([u, v, np.ones_like(u)], -1) @ self.Hinv.T
    xu, yu = q[..., 0] / q[..., 2] * 1000, q[..., 1] / q[..., 2] * 1000
    x, y = xu, yu
    for _ in range(14 if isinstance(self.k1, tuple) else 6):
        s = bent(self.k1, (x * x + y * y) / self.half ** 2)
        x, y = xu / s, yu / s
    return x + self.centre[0], y + self.centre[1]


def back(self, x, y):
    x, y = x - self.centre[0], y - self.centre[1]
    k = bent(self.k1, (x * x + y * y) / self.half ** 2) / 1000
    q = np.stack([x * k, y * k, np.ones_like(x)], -1) @ np.linalg.inv(self.Hinv).T
    return q[..., 0] / q[..., 2], q[..., 1] / q[..., 2]


plain = places.Places.__mro__[1]                                                  # the first Places, of ../../final/frame.py
plain.coarse, plain.back = coarse, back
text = inspect.getsource(frame.sides)
usual = frame.sides
for old, new in (('s = np.arange(reach * m0, -5 * m0, -0.25)', 's = np.arange(reach * m0, -(16 if pl is None else 5) * m0, -0.25)'),
                 ('q = 1 + k1 * (xc * xc + yc * yc) / half ** 2', 'q = bent(k1, (xc * xc + yc * yc) / half ** 2)'),
                 ('ravel()[:8], 0.0)', 'ravel()[:8], [0.0, 0.0])'),
                 ('pts[:, 1], q[8])', 'pts[:, 1], (q[8], q[9]))'),
                 ('np.abs(q0[:8]) + 1e-3, 0.01)', 'np.abs(q0[:8]) + 1e-3, [0.01, 0.01])'),
                 ('fit.x[8], centre, half)', '(float(fit.x[8]), float(fit.x[9])), centre, half)')):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
frame.bent = bent
exec(text.replace('def sides(', 'def sides_inwards('), frame.__dict__)
before = places.find_frames


def find_frames(img):
    found = before(img)
    if not found:
        frame.sides = frame.sides_inwards
        try:
            found = before(img)
        finally:
            frame.sides = usual
    return found


places.find_frames = find_frames
if __name__ == '__main__':
    trust.main(sys.argv[1:])
    print('photosites filled in:', four.three.found, 'cells whose sums were no numbers, each time it happened:', four.three.lost)

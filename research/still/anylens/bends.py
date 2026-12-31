#!/usr/bin/env python3
"""../raw/check/harsher.py with a bend of any size, inwards or outwards.  SIMULATION ONLY.  Neither harsher.py nor ../raw/camera.py is touched.

    python3 bends.py ...        the words of ../raw/camera.py and harsher.py, and these besides (raw photos taken from near only)
      bow=-10      how far the middle of a side of the code lies outside (+) or inside (-) the straight line between its two corners, in cells, with the code straight in the middle
      mix=.3       the part of the bend that goes with r^4 (r = 1 at the photo's corner); the part that goes with r^2 is what then makes the bow (lens.py).  0: r^2 alone
      midx= midy=  how far the middle of the bend lies off the photo's middle, in camera pixels
Give barrel=0 with them.  Past the place where the numbers would fold the picture over itself the bend goes on straight.
Whoever holds the phone stands back until all of the code and 4 cells round it are in the photo, in steps of half a hundredth.  The phone moves between the photos of a set, so up to 12 cells for those.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
from lens import SIDE, lens_for                                        # noqa: E402
theirs = os.path.join(HERE, '..', 'raw', 'check', 'harsher.py')
code = open(theirs).read()
last = "exec(compile(text, 'camera.py, changed by check/harsher.py', 'exec'), names)"
assert code.count(last) == 1
had = dict(__name__='harsher', __file__=theirs)
exec(compile(code.replace(last, ''), 'harsher.py, without its last line', 'exec'), had)
text = had['text']
for old, new in (("missed=-99.0,", "missed=-99.0, bow=99.0, mix=0.0, midx=0.0, midy=0.0,"),
                 ("CHANGES = (\n", "CHANGES = (\n    (\"d = np.stack([x * k, y * k, np.full(x.shape, f)], -1)\\n\", \"d = np.stack([*bowed(a, x, y, k), np.full(x.shape, f)], -1)\\n\"),\n"),
                 ("D.update(asfile=asfile,", "D.update(bowed=bowed, asfile=asfile,"),
                 ("        real = bright * light ", "        stand_back(a, near and raw, len(photos))\n        real = bright * light ")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
lens = None


def stand_back(a, bare, many):
    """Sets the bend, and makes the code smaller until it is in the photo."""
    global lens
    if a['bow'] == 99:
        return
    assert bare and a['barrel'] == 0 and not a['asfile'] and not a['barrel4'], 'bow= is for raw photos from near, with barrel=0 and no other bend'
    lens = lens_for(a['bow'], a['mix'], a['m'], np.hypot(a['wide'], a['high']) / 2, a['midx'], a['midy'])
    assert lens, 'this bend would fold the picture over itself inside the code: another mix='
    rot, tx, ty = np.deg2rad([a['rotate'], a['tiltx'], a['tilty']])
    c, s = np.cos, np.sin
    R = np.array([[c(ty), 0, s(ty)], [0, 1, 0], [-s(ty), 0, c(ty)]]) @ np.array([[1, 0, 0], [0, c(tx), -s(tx)], [0, s(tx), c(tx)]]) @ np.array([[c(rot), -s(rot), 0], [s(rot), c(rot), 0], [0, 0, 1]])
    e, room = np.linspace(-1, 1, 41), SIDE / 2 + (4 if many == 1 else 12)
    u, v = np.r_[e, e, e * 0 - 1, e * 0 + 1] * room, np.r_[e * 0 - 1, e * 0 + 1, e, e] * room
    first = a['m']
    while True:
        X = u[:, None] * R[:, 0] + v[:, None] * R[:, 1] + [a['shiftx'], a['shifty'], a['f'] / a['m']]
        x, y = lens.bent(a['f'] * X[:, 0] / X[:, 2], a['f'] * X[:, 1] / X[:, 2])
        if np.abs(x).max() < a['wide'] / 2 - 2 and np.abs(y).max() < a['high'] / 2 - 2:
            break
        a['m'] *= .995
    print(f"  bend: bow {a['bow']:+.1f} cells, 1 {lens.a:+.3f} r^2 {lens.b:+.3f} r^4 round a middle {lens.x:.0f} {lens.y:.0f} pixels off, m {first:.2f} -> {a['m']:.2f} (simulation)")


def bowed(a, x, y, k):
    if lens is None:
        return x * k, y * k
    return tuple(q.astype(np.float32) for q in lens.straight(x, y))


names = dict(__name__='__main__', __file__=had['path'], asfile=had['asfile'], bowed=bowed, stand_back=stand_back)
exec(compile(text, 'camera.py, changed by bends.py', 'exec'), names)

#!/usr/bin/env python3
"""../camera.py with two of its limits taken off and one flaw more.  SIMULATION ONLY.  Written by the checker of ../; ../camera.py itself is not touched.

    python3 harsher.py ...        the words of ../camera.py, and these besides
      missed=10     the lens is focused so many mm behind the screen, exactly.  ../camera.py draws it at random, up to 2 mm at 0.5x and 5 mm at 1x
      burn=1        a page that is too bright for the time burns out.  ../camera.py holds the white at .9 of the range at the most, so that it never can (no line of its counts came near: .58 was the most)
      split=.03     the green photosites beside red ones get so much more light than those beside blue ones at the photo's corner, less towards the middle (a guess; seen on many small sensors with slanted light)
      asfile=1      (from check4.jobs on) the bend by the five numbers a 15 Pro writes into its files, used the way round that the format says, and smooth out to the corner; give barrel=0 with it.
                    barrel4= of ../camera.py stops growing at 0.707 of the way to the corner, and a code that reaches further gets a corner with a kink in it, which no lens makes: see check2.jobs
Dead photosites are off here unless dead= is given.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
path = os.path.join(HERE, '..', 'camera.py')
text = open(path).read()
for old, new in (
        ("dead=2e-5,", "dead=0.0, missed=-99.0, burn=0.0, split=0.0,"),
        ("missed=-99.0,", "missed=-99.0, asfile=0.0,"),
        ("np.minimum(r2, .5) ** 2 if a['raw'] else 0)\\n\"),", "np.minimum(r2, .5) ** 2 if a['raw'] else 0) + (asfile(r2) if a['asfile'] else 0)\\n\"),"),
        ("D.update(further_out=further_out,", "D.update(asfile=asfile, further_out=further_out,"),
        ("miss=focus * miss)", "miss=focus * miss if set_.get('missed', -99) == -99 else set_['missed'])"),
        ("float(min(.9, np.pi", "float(min(99 if set_.get('burn') else .9, np.pi"),
        ("    return (np.where(cfa == 0, 1 - side, np.where(cfa == 2, 1 + .5 * side, 1)) / gain).astype(np.float32)\n",
         "    out = (np.where(cfa == 0, 1 - side, np.where(cfa == 2, 1 + .5 * side, 1)) / gain).astype(np.float32)\n"
         "    if a['split'] and a['raw']:\n        out[0::2] *= np.where(cfa[0::2] == 1, 1 + a['split'] * q[0::2] / 2, 1)\n        out[1::2] *= np.where(cfa[1::2] == 1, 1 - a['split'] * q[1::2] / 2, 1)\n"
         "    return out\n")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)


def asfile(r2):
    """straight place / photo place - 1, for places r of the photo, r = 1 at its corner.  DNG 1.6, WarpRectilinear2 with reciprocalRadial = 1: photo place = straight place / f(straight place)"""
    s = np.linspace(1e-3, 1, 2001)
    f = (1.003484 + .115341 * s ** 2 - .659395 * s ** 4) / 1.003484
    return (np.interp(np.sqrt(r2), s / f, f) - 1).astype(np.float32)


names = dict(__name__='__main__', __file__=path, asfile=asfile)
exec(compile(text, 'camera.py, changed by check/harsher.py', 'exec'), names)

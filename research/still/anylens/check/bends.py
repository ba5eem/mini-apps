#!/usr/bin/env python3
"""../bends.py with the bends of wild.py.  SIMULATION ONLY.  ../bends.py and the cameras under it are not touched.

    python3 bends.py ...        the words of ../bends.py, and these besides (give barrel=0 bow=0 with them)
      wild=1   which kind: 1 moustache, 2 aside, 3 slanted, 4 ripple, 5 rows (wild.py)
      lot=1    which bend of that kind, by lot
      from= to=   between how many cells the sides should bow on average, + outwards, - inwards; the first bend by lot that does so is taken
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.append(HERE)
import wild                                                            # noqa: E402
theirs = os.path.join(HERE, '..', 'bends.py')
text = open(theirs).read()
KINDS = 'moustache', 'aside', 'slanted', 'ripple', 'rows'


def wild_lens(a, m=5.9):
    for lot in range(400):
        lens = wild.draw(KINDS[int(a['wild']) - 1], np.random.default_rng([int(a['lot']), lot, 77]), m, 25)
        bow = wild.bow(lens, m * 187.5) / m
        if a['from'] <= bow.mean() <= a['to']:
            break
    else:
        raise SystemExit('no such bend')
    lens.x, lens.y = lens.x0, lens.y0
    print(f'  wild bend: {KINDS[int(a["wild"]) - 1]}, sides bow by {bow.round(1).tolist()} cells, r2 r4 r6 at the corner of the code {np.round(lens.c, 3).tolist()}, middle {lens.x0:.0f} {lens.y0:.0f}, '
          f'slant {np.round(lens.slant, 4).tolist()}, waves {np.round(lens.waves, 1).tolist()}, rows {np.round(lens.rows, 1).tolist()} (simulation)')
    return lens


for old, new in (('mix=0.0, midx=0.0, midy=0.0,', "mix=0.0, midx=0.0, midy=0.0, wild=0.0, lot=0.0, to=99.0, **{'from': -99.0},"),
                 ("    lens = lens_for(", "    lens = wild_lens(a) if a['wild'] else lens_for(")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
exec(compile(text, 'bends.py, changed by check/bends.py', 'exec'), dict(__name__='__main__', __file__=os.path.abspath(theirs), wild_lens=wild_lens))

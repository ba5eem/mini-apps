#!/usr/bin/env python3
"""The finding alone on one more kind of bend: everything at once.  r^2 and r^4 of opposite sign, a middle 60 to 250 camera pixels off, and a ripple of 2 to 5 camera pixels over it.  SIMULATION ONLY.

    python3 find-waves.py > find-waves.txt        24 quick photos, seeds 21101 to 21124, every one reported

Written down on 26 December 2026 before it was run.  Expected: always found, the corners within a cell on about 10 of 24, the inside within three cells on 20 or more; the usual way finds nothing on a few.
find-wild.py says what the numbers in a line are.
"""
import importlib.util, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('find_wild', os.path.join(HERE, 'find-wild.py'))
fw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fw)
wild = fw.wild


def draw(kind, rng, m, most=12.):
    half = m * 375 / 2
    for _ in range(500):
        d, w, one, size = rng.uniform(60, 250), rng.uniform(0, 2 * np.pi), rng.choice([-1, 1]), rng.uniform(.03, .16)
        lens = wild.Wild(half * 2 ** .5, d * np.cos(w), d * np.sin(w), c=(one * size * rng.uniform(.6, 1.2), -one * size * rng.uniform(.6, 1.8), 0.),
                         waves=[(rng.uniform(1, 2.5), rng.uniform(500, 1200), *rng.uniform(0, 6.28, 3)) for _ in range(2)])
        if not wild.folds(lens, 1.2 * half * 2 ** .5) and np.abs(wild.bow(lens, half)).max() < most * m:
            return lens
    raise ValueError('no such bend')


if __name__ == '__main__':
    print('SIMULATED: quick pretend photos, brightness only (../quick.py).  Numbers in cells: worst corner, worst place inside')
    wild.draw, fw.KINDS['waves'] = draw, 'near'
    fw.main(21101, 21125, 'waves')

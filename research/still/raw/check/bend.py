#!/usr/bin/env python3
"""Which way round does the bend go that a 15 Pro writes into its raw files?  COMPUTED.    python3 bend.py > bend.txt

The file's words (../sources.txt part 4): WarpRectilinear2, kr0..kr4 = 1.003484 0 0.115341 0 -0.659395, reciprocalRadial = 1.  The format (DNG specification 1.6.0.0, page 104, December 2021) says
        r_real = r_ideal / f(r_ideal)        r_ideal: the place in the straightened picture, r_real: the place in the raw photo, both 1 at the corner
../camera.py used 1 / f as the way FROM the photo TO the straight picture, that is, the wrong way round.  The format has room for numbers up to kr14, and only the first five are published,
so what is worked out here is what those five say and not surely what the lens does.
"""
import numpy as np
f = lambda r: (1.003484 + .115341 * r ** 2 - .659395 * r ** 4) / 1.003484
ideal = np.linspace(0, .9, 4001)
real = ideal / f(ideal)
at = np.array([.2, .3, .4, .5, .6, .7, .75, .8])
right = np.interp(at, real, ideal) / at                                          # straight place / photo place
ours = 1 - .115 * at ** 2 + .67 * np.minimum(at ** 2, .5) ** 2
use = np.linspace(.05, .72, 200)
want = np.interp(use, real, ideal) / use - 1
A = np.stack([use ** 2, np.minimum(use ** 2, .5) ** 2], 1)
a, b = np.linalg.lstsq(A, want, rcond=None)[0]
line = lambda v: ' '.join(f'{x:7.3f}' for x in v)
print('COMPUTED.  straight place = photo place x ...')
print('photo place, 1 = the corner           ', line(at))
print('the format\'s way round                 ', line(right))
print('../camera.py, bendlike=15pro          ', line(ours))
print('our own old guess, barrel=.12         ', line(1 + .12 * at ** 2))
print(f'the format\'s way in ../camera.py\'s words: barrel={a:.3f} barrel4={b:.3f}', line(1 + a * at ** 2 + b * np.minimum(at ** 2, .5) ** 2))
half = np.hypot(4032, 3024) / 2
for m in (5.9,):
    s = 187.5 * 2 ** .5 * m / half
    print(f'The corner of the code ({m} camera pixels a cell) lies at {s:.2f} in the straight picture and at {s / f(s):.2f} in the raw photo: {(s / f(s) - s) * half:+.0f} camera pixels, that is outwards.')
print(f'But by these five numbers the straight picture\'s own corner would have to be fetched from {1 / f(1.):.2f} in the raw photo, far outside it.  No phone would write that.  So the five are hardly all there are,')
print('and neither way round is surely what the lens does.  Until a file is opened, call all of these shapes guesses.')
print('\nHow far the middle of a side of the code lies from the straight line between its two corners in the raw photo (the code in the middle of the photo, 5.9 camera pixels a cell; + is outwards, in cells).')
print('../../final/frame.py looks up to 12 cells outwards and 5 inwards.')
grid = np.linspace(0, 1, 4001)
smooth = np.interp(grid, real, ideal)
for name, straight in (('our own old guess, barrel=.12', grid * (1 + .12 * grid ** 2)), ('../camera.py, bendlike=15pro', grid * (1 - .115 * grid ** 2 + .67 * np.minimum(grid ** 2, .5) ** 2)),
                       ('check2.jobs, barrel=.075 barrel4=-.46', grid * (1 + .075 * grid ** 2 - .46 * np.minimum(grid ** 2, .5) ** 2)), ('check4.jobs, asfile=1', smooth)):
    corner, middle = np.interp([187.5 * 2 ** .5 * 5.9 / half, 187.5 * 5.9 / half], straight, grid)
    print(f'{name:40s} {(middle - corner / 2 ** .5) * half / 5.9:+.1f}')

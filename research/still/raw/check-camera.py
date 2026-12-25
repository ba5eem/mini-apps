#!/usr/bin/env python3
"""Has the noise of camera.py the size and the likeness of neighbours that files/ measured on real raw photos?  SIMULATED: an evenly lit grey field put through camera.py's own noise.

    python3 check-camera.py > check-camera.txt

The rule of files/results/noise-law.txt (measured on five iPhone cameras): spread^2 = 3.95e-4 / width^2 x ISO / 50 x light, for a red photosite, light as a share of the range.
Green's noise as measured (13 Pro): at one photosite 1.18 to 1.29 where red has 1.35, over a cell 1.31 times as much as single photosites let expect, and its corner neighbours alike by .30.
"""
import numpy as np
from scipy import ndimage as ndi
import camera
import sys
sys.path[:0] = [camera.os.path.join(camera.STILL, 'nearer')]
from close import noise_of
H, W = 1536, 1536
yy, xx = np.mgrid[0:H, 0:W]
cfa = (yy % 2 + xx % 2).astype(np.int8)
SENS = np.array(camera.SENS)
print('SIMULATED.  Spread at one photosite as a share of the light there, and over a cell of 6 x 6 photosites against what independent photosites would give')
for way in ('close', 'main13p', 'main20'):
    w = camera.WAYS[way]
    for nits, t in ((300, .0083), (300, .025)):
        fill = np.pi * nits * .9 / (4 * w['stop'] ** 2) * t / (78 / w['iso'])
        a = dict(camera.MINE, white=fill)
        n = noise_of(nits * .51, t, w['stop'], w['site'])
        light = .95                                                       # the page's white
        raw = np.full((H, W), light, np.float32) * SENS[cfa]
        e = camera.noise(a, raw, cfa, SENS[cfa], n, np.random.default_rng(1))
        law = lambda share: np.sqrt(3.95e-4 / w['site'] ** 2 * w['iso'] / 50 * fill * share + camera.FLOOR ** 2) / (fill * share)
        row = []
        for c, name in enumerate(('red', 'green', 'blue')):
            k = cfa == c
            one = e[k].std() / (light * SENS[c])
            m = lambda z: ndi.uniform_filter(z, 6)[3::6, 3::6]
            cell = (m(e * k) / m(k.astype(float))).std() / (light * SENS[c]) * np.sqrt(36 * [.25, .5, .25][c]) / one
            row.append(f'{name} {one:.4f} (over a cell {cell:.2f} times)')
        g = e * (cfa == 1)
        k = (cfa == 1)[1:-1, 1:-1]
        alike = np.mean((g[1:-1, 1:-1] * g[2:, 2:])[k]) / np.mean(g[1:-1, 1:-1][k] ** 2)
        print(f'{way:8s} {nits} nits, 1/{1 / t:.0f} s: white fills {fill:.2f}, noise {n:.4f} | {", ".join(row)} | green and its corner neighbour alike by {alike:+.2f} | the rule for red: {law(SENS[0]):.4f}, for blue: {law(SENS[2]):.4f}')

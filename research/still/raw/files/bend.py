#!/usr/bin/env python3
"""How much does the main camera's lens bend a bare raw photo, and how dark are its corners?   python3 -I bend.py unprocessed.npz [step] > results/bend.txt

The monitor showed 12 x 9 discs on a straight grid.  Their middles in the raw photo are fitted with a flat picture seen from anywhere, plus close.py's bend: straight = x (1 + bend r^2 + more r^4),
r = 1 at the photo's corner.  Darkness: the all white photo against its middle (the monitor's own unevenness and its dimmer light to the side are in it).
"""
import os, sys, zipfile
import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import least_squares
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import discs
z = zipfile.ZipFile(sys.argv[1])
s = int(sys.argv[2]) if len(sys.argv) > 2 else 11
b, w, d = (discs.slice_of(z, n, s) for n in ('black_capture', 'white_capture', 'dots'))
half = np.hypot(3024, 4032) / 2
print(f'MEASURED: iPhone 12 Pro, main camera, bare raw, focus step {s}')
for name, (y0, x0) in dict(red=(0, 0), green=(0, 1), blue=(1, 1)).items():
    v = ((d - b) / np.maximum(w - b, 1))[y0::2, x0::2]
    l, n = ndi.label(ndi.gaussian_filter(v, 1) > .5)
    a = ndi.sum(np.ones_like(v), l, range(1, n + 1))
    keep = [i + 1 for i in range(n) if 2000 < a[i] < 9000]
    c = np.array(ndi.center_of_mass(np.clip(v, 0, 1), ndi.grey_dilation(l, size=5), keep)) * 2 + (y0, x0)
    # which place of the grid each is: nearest of the known middles 168 + 336 k
    g = np.round((c - 168) / 336)
    use = np.all(np.abs(c - 168 - 336 * g) < 150, 1)
    p, q = c[use][:, ::-1] - ((4032 - 1) / 2, (3024 - 1) / 2), g[use][:, ::-1] - (5.5, 4)

    def miss(t, both=True):
        r2 = (p ** 2).sum(1) / half ** 2
        u = p * (1 + t[8] * r2 + t[9] * r2 ** 2)[:, None] / 336
        den = 1 + t[6] * q[:, 0] + t[7] * q[:, 1]
        h = np.stack([(t[0] * q[:, 0] + t[1] * q[:, 1] + t[2]) / den, (t[3] * q[:, 0] + t[4] * q[:, 1] + t[5]) / den], 1)
        return ((u - h) * 336).ravel()
    t0 = [1, 0, 0, 0, 1, 0, 0, 0, 0, 0]
    r = least_squares(miss, t0, x_scale=[1, 1, 1, 1, 1, 1, .01, .01, .1, .1])
    flat = least_squares(lambda t: miss(list(t) + [0, 0]), t0[:8], x_scale=[1, 1, 1, 1, 1, 1, .01, .01])
    f = lambda x: r.x[8] * x ** 2 + r.x[9] * x ** 4
    print(f'{name:<6} {len(p)} discs.  Bend {r.x[8]:+.4f} r^2 {r.x[9]:+.4f} r^4: a place at 0.34 of the way to the corner is off by {f(.34) * .34 * half:+.1f} photosites, at 0.7 by {f(.7) * .7 * half:+.1f}, at the corner {f(1) * half:+.1f}'
          f'; left over {np.sqrt(np.mean(r.fun ** 2)):.2f} photosites, without a bend {np.sqrt(np.mean(flat.fun ** 2)):.2f}')
    m = ndi.uniform_filter((w - b)[y0::2, x0::2], 41)
    yy, xx = np.mgrid[0:m.shape[0], 0:m.shape[1]]
    rad = np.hypot(yy * 2 - 1511, xx * 2 - 2015) / half
    print('       light against the middle: ' + ', '.join(f'{np.median(m[np.abs(rad - x) < .02]) / np.median(m[rad < .03]):.2f} at {x}' for x in (.2, .34, .5, .7, .9, .98)))

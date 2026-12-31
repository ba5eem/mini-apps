#!/usr/bin/env python3
"""Is noise3.py right?  SIMULATED: a scene of soft shapes with some grain, on a bare raw sensor, with noise of known size; once also smoothed or with stripes.

    python3 noise3-test.py > results/noise3-test.txt
"""
import os, sys
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import noise3
H, W = 2016, 2688


def scene(rng, grain):
    """Even walls of many brightnesses with a slow slope, and a texture of the given strength on two thirds of them."""
    y, x = np.mgrid[0:H, 0:W]
    b = np.zeros((H, W))
    for i in range(0, H, 224):
        for j in range(0, W, 224):
            base = np.exp(rng.uniform(np.log(.01), np.log(.8)))
            t = ndi.gaussian_filter(rng.normal(size=(224, 224)), 1.2)
            b[i:i + 224, j:j + 224] = base * (1 + .1 * (x[i:i + 224, j:j + 224] - j) / 224) * (1 + grain * (rng.random() < .67) * t / t.std())
    return b


def main():
    rng = np.random.default_rng(5)
    c = np.array([[0, 1], [1, 2]], np.int8)[np.arange(H)[:, None] % 2, np.arange(W)[None] % 2]
    share = np.array([.55, 1., .7])[c]
    S, O = 1.2e-4, 1.5e-6
    print('SIMULATED.  Put in: spread^2 = 1.2e-4 x light + 1.5e-6 for every colour, which is 1.43% at a filling of 0.6 and 3.69% at 0.1')
    for name, grain, rowsd, smooth in (('plain', 0, 0, 0), ('texture of 5% on two walls of three', .05, 0, 0), ('fine texture of 2% everywhere it is', .02, 0, 0), ('rows a third as uneven as one photosite', .05, .33, 0), ('smoothed a little by the phone', .05, 0, .35)):
        light = scene(rng, grain) * share
        sd = np.sqrt(S * light + O)
        v = light + sd * rng.normal(size=light.shape)
        if rowsd:
            v += sd * rowsd * rng.normal(size=(H, 1))
        if smooth:
            q = v.copy()
            for y in (0, 1):
                for x in (0, 1):
                    q[y::2, x::2] = ndi.gaussian_filter(v[y::2, x::2], smooth * 1.2)
            v = q
        v = np.round(v * 3567) / 3567
        r = noise3.one(v.astype(np.float32), c)
        print(f'{name}:')
        for k, d in r.items():
            print(f"   {k:<7} {noise3.at(d['S'], d['O'], .6) * 100:.2f}% at 0.6, {noise3.at(d['S'], d['O'], .1) * 100:.2f}% at 0.1, greens alike {d['grain']:+.3f}, neighbours alike {d['next'][0]:+.3f} {d['next'][1]:+.3f} {d['next'][2]:+.3f}, rows {d['rows']:.2f}, columns {d['columns']:.2f}, cell {d['cell']:.2f}")


if __name__ == '__main__':
    main()

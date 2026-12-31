#!/usr/bin/env python3
"""edge3.py's fit alone, on single drawn edges of exactly known blur.  SIMULATED.   python3 fit-test.py > results/fit-test.txt"""
import os, sys
import numpy as np
from scipy.special import ndtr
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge3
N = edge3.N
c = np.empty((N, N), np.int8)
c[0::2, 0::2], c[0::2, 1::2], c[1::2, 0::2], c[1::2, 1::2] = 0, 1, 1, 2
rng = np.random.default_rng(1)


def disc(e, s):
    """what an evenly lit disc of spread s (radius 2 s), and the photosite's own width, make of an edge"""
    q = np.linspace(-10, 10, 4001)
    u = np.clip(q / (2 * s), -1, 1)
    step = .5 + (u * np.sqrt(1 - u * u) + np.arcsin(u)) / np.pi
    k = np.exp(-q ** 2 * 6); k /= k.sum()
    return np.interp(e, q, np.convolve(np.pad(step, 2000, mode='edge'), k, mode='same')[2000:-2000])


print('SIMULATED.  60 edges each: straight, any direction, contrast 0.25 on 0.35, noise 0.012 a photosite.  Blur put in for red, green, blue and what the fit says (middle value)')
for shape in ('bell', 'disc'):
    for s in (.5, .8, 1.2, 1.7, 2.4):
        put = np.array([s * 1.2, s, s * 1.4])
        got, sh = [], []
        for _ in range(60):
            th, d = rng.uniform(.06, np.pi / 2 - .06) + np.pi / 2 * rng.integers(4), rng.uniform(-3, 3)
            e = edge3.XX * np.cos(th) + edge3.YY * np.sin(th) - d
            shift = np.array([.2, 0, -.2])
            v = np.empty((N, N))
            for p in range(3):
                q = e - shift[p]
                v[c == p] = (.35 + .25 * (ndtr(q / np.hypot(put[p], 12 ** -.5)) if shape == 'bell' else disc(q, put[p])))[c == p]
            v += rng.normal(0, .012, v.shape)
            r = edge3.fit(v, c, th + rng.normal(0, .02), d + rng.normal(0, .3))
            if r and edge3.good(r):
                got.append(np.sqrt(np.maximum(0, np.array(r['sig']) ** 2 - 1 / 12))); sh.append(r['shift'])
        if len(got) < 5:
            print(shape, s, 'only', len(got), 'passed'); continue
        g, h = np.median(got, 0), np.median(sh, 0)
        print(f'{shape}  put in {put[0]:.2f} {put[1]:.2f} {put[2]:.2f}   says {g[0]:.2f} {g[1]:.2f} {g[2]:.2f}   times {g[0] / put[0]:.2f} {g[1] / put[1]:.2f} {g[2] / put[2]:.2f}   two in three within {np.percentile(np.abs(np.array(got) - g), 68, axis=0).round(2)}   shift +0.20 -0.20 says {h[0]:+.2f} {h[1]:+.2f}   {len(got)} of 60 passed')

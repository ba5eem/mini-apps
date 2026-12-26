#!/usr/bin/env python3
"""Is star.py right?  Drawn stars with a blur that is known, read by star.py.  COMPUTED: no camera in it.

    python3 -I star-test.py FOLDER_FOR_THE_PICTURES

A star of 36 spokes is drawn four times too fine, blurred by a Gaussian of a known sigma (in pixels of the final picture), averaged down
to pixels, given a little noise, with a white block over one quarter as on the real chart and its middle off the pixel grid.
A Gaussian of sigma s and a pixel one wide keep  exp(-2 pi^2 s^2 f^2) x sin(pi f) / (pi f)  of the contrast at f cycles a pixel.
"""
import os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.optimize import brentq
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import star                                                     # noqa: E402


def draw(path, sigma, cx, cy, sharpen=0.0, size=900, ss=4, noise=0.004, seed=1):
    n = size * ss
    Y, X = np.mgrid[0:n, 0:n].astype(np.float32)
    dx, dy = (X + .5) / ss - cx - .5, (Y + .5) / ss - cy - .5
    r, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    a = np.where(np.sin(36 * th + 0.3) > 0, 0.80, 0.03).astype(np.float32)
    a[r > 300] = 0.22                                           # grey paper round the star
    a[r < 5] = 0.80                                             # a dot in the very middle
    a[(dx > 6) & (dy > 9)] = 0.80                               # the block printed over one quarter
    a = ndi.gaussian_filter(a, sigma * ss)
    a = a.reshape(size, ss, size, ss).mean((1, 3))
    if sharpen:
        a = a + sharpen * (a - ndi.gaussian_filter(a, 1.2))
    a = a + np.random.default_rng(seed).normal(0, noise, a.shape)
    v = np.clip(a, 0, 1)
    v = np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)
    Image.fromarray(np.stack([np.round(v * 255).astype(np.uint8)] * 3, -1)).save(path, quality=95, subsampling=0)


def main():
    folder = sys.argv[1]
    print('sigma sharpen | f50 true  read | f10 true  read | peak | middle off by (pixels)')
    for sigma, sharpen, cx, cy in ((0.5, 0, 450.3, 441.7), (0.7, 0, 447.6, 452.2), (1.0, 0, 450.3, 441.7), (1.4, 0, 452.9, 449.4), (2.0, 0, 450.3, 441.7), (1.0, 0.6, 447.6, 452.2), (1.4, 1.0, 450.3, 441.7)):
        p = os.path.join(folder, f'star-{sigma}-{sharpen}.jpg')
        draw(p, sigma, cx, cy, sharpen)
        r = star.measure(p)
        keep = lambda f: np.exp(-2 * np.pi ** 2 * sigma ** 2 * f * f) * np.sinc(f) * (1 + sharpen * (1 - np.exp(-2 * np.pi ** 2 * 1.44 * f * f)))
        true = [brentq(lambda f: keep(f) - q, 0.02, 0.9) if keep(0.9) < q else None for q in (0.5, 0.1)]
        t = lambda v: '  -  ' if v is None else f'{v:.3f}'
        print(f'{sigma:5.1f} {sharpen:7.1f} |    {t(true[0])} {t(r["f50"])} |    {t(true[1])} {t(r["f10"])} | {r["peak"]:.2f} | {np.hypot(r["middle"][0] - cx, r["middle"][1] - cy):.2f}   spokes {r["spokes"]}, free slices {r["free_slices"]}')


main()

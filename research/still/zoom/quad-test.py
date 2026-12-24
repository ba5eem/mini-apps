#!/usr/bin/env python3
"""How much fine detail does the pretend phone keep when its sensor has four photosites under each colour patch (quad=1)?  SIMULATED.

    python3 -I quad-test.py FOLDER_FOR_THE_PICTURES

A black and white star of 36 spokes is put through the pretend phone's own filling in of colours, sharpening, tone curve and saving
(../check2/make.py, writer(), unchanged: it is what ../nearer/close.py and ../desk/trial.py use), once with the ordinary pattern of
colours and once with blocks of 2 x 2.  Then star.py reads it as it reads the real photos.  The lens is a Gaussian of a known sigma in
photosites; no screen, no noise worth the name, nothing tipped.  So this is only the question: what does the filling in cost?
"""
import os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'check2'), os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', 'chart')]
import make, pretend, star                                       # noqa: E402


def shot(path, sigma, quad, size=900, ss=4, cx=450.3, cy=441.7, white=0.6, sharpen=0.6, contrast=0.8, quality=60, seed=1):
    n = size * ss
    Y, X = np.mgrid[0:n, 0:n].astype(np.float32)
    dx, dy = (X + .5) / ss - cx - .5, (Y + .5) / ss - cy - .5
    r, th = np.hypot(dx, dy), np.arctan2(dy, dx)
    a = np.where(np.sin(36 * th + 0.3) > 0, 0.80, 0.03).astype(np.float32)
    a[r > 300] = 0.22
    a[r < 5] = 0.80
    a[(dx > 6) & (dy > 9)] = 0.80
    a = ndi.gaussian_filter(a, sigma * ss).reshape(size, ss, size, ss).mean((1, 3)) * pretend.HI      # light on each photosite
    yy, xx = np.mgrid[0:size, 0:size]
    cfa = ((yy // 2 % 2 + xx // 2 % 2) if quad else (yy % 2 + xx % 2)).astype(np.int8)
    raw = a * pretend.SENS[cfa]                                   # a grey thing: every colour of photosite sees the same light
    raw = raw + np.random.default_rng(seed).normal(0, 0.003, raw.shape) * pretend.SENS[cfa]
    raw = raw * white / (pretend.HI * pretend.SENS[1])
    dn = np.clip(np.round(pretend.BLACK + raw * (pretend.WHITE - pretend.BLACK)), 0, pretend.WHITE).astype(np.uint16)
    args = type('A', (), dict(white=white, sharpen=sharpen, contrast=contrast, quality=quality, sensor=(size, size)))
    make.writer({'quad': 1.0} if quad else {})(path, dn, cfa, args)


def main():
    folder = sys.argv[1]
    print('lens blur (sigma, photosites) | colours        | f50    f10   peak   kept at .15  .2  .25  .3  .35  .4 cycles a photosite')
    for sigma in (0.5, 0.7, 1.0, 1.2, 1.5, 2.0):
        for quad in (0, 1):
            p = os.path.join(folder, f'quad-{sigma}-{quad}.heic')
            old = sys.stdout; sys.stdout = open(os.devnull, 'w')
            try:
                shot(p, sigma, quad)
            finally:
                sys.stdout = old
            r = star.measure(p)
            k = r['kept']
            t = lambda v: '  -  ' if v is None else f'{v:.3f}'
            print(f"{sigma:28.1f}  | {'blocks of 2 x 2' if quad else 'ordinary       '} | {t(r['f50'])}  {t(r['f10'])}  {r['peak']:.2f}   " + '  '.join(f"{k[q]:.2f}" for q in ('0.15', '0.2', '0.25', '0.3', '0.35', '0.4')), flush=True)


main()

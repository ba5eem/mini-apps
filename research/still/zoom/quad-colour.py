#!/usr/bin/env python3
"""How wide are edges between colours in the pretend phone's photos, with the ordinary pattern of colour patches and with blocks of 2 x 2?  SIMULATED.

    python3 -I quad-colour.py FOLDER_FOR_THE_PICTURES

Tilted colour patches on grey, as a printed chart has them, go through the pretend sensor and the pretend phone's own filling in, sharpening,
tone curve and saving (../check2/make.py, writer(), unchanged).  Then chart-edges.py measures the edges as it measures the real photos:
in brightness, and in the two colour differences the file stores.  The lens is a Gaussian of a known sigma in photosites.  No screen.
"""
import os, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('OMP_NUM_THREADS', '1')
import numpy as np
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'check2'), os.path.join(HERE, '..'), os.path.join(HERE, '..', '..', 'chart')]
import importlib.util, make, pretend                             # noqa: E402
spec = importlib.util.spec_from_file_location('chart_edges', os.path.join(HERE, 'chart-edges.py'))
CE = importlib.util.module_from_spec(spec); spec.loader.exec_module(CE)


def shot(path, sigma, quad, size=1000, ss=3, white=0.6, sharpen=0.6, contrast=0.8, quality=60, seed=1):
    rng = np.random.default_rng(7)                               # the same patches every time
    n = size * ss
    Y, X = np.mgrid[0:n, 0:n].astype(np.float32) / ss
    t = np.deg2rad(7.0)
    u, v = X * np.cos(t) + Y * np.sin(t), -X * np.sin(t) + Y * np.cos(t)
    iu, iv = np.floor(u / 140).astype(int), np.floor((v + 200) / 140).astype(int)
    inside = ((u % 140) > 20) & (((v + 200) % 140) > 20)
    cols = np.where(rng.random((40, 40, 3)) < 0.5, 0.08, 0.60).astype(np.float32)   # strong colours as a chart prints them, as light; nothing near black or white
    a = np.where(inside[:, :, None], cols[iv % 40, iu % 40], np.float32(0.35))
    a = np.stack([ndi.gaussian_filter(a[:, :, c], sigma * ss) for c in range(3)], -1).reshape(size, ss, size, ss, 3).mean((1, 3))
    yy, xx = np.mgrid[0:size, 0:size]
    cfa = ((yy // 2 % 2 + xx // 2 % 2) if quad else (yy % 2 + xx % 2)).astype(np.int8)
    raw = np.zeros((size, size), np.float32)
    for p in range(3):
        me = cfa == p
        raw[me] = (a[me] @ pretend.XT[p]) * pretend.HI * pretend.SENS[p]
    raw = raw + np.random.default_rng(seed).normal(0, 0.003, raw.shape) * pretend.SENS[cfa]
    raw = raw * white / (pretend.HI * pretend.SENS[1])
    dn = np.clip(np.round(pretend.BLACK + raw * (pretend.WHITE - pretend.BLACK)), 0, pretend.WHITE).astype(np.uint16)
    args = type('A', (), dict(white=white, sharpen=sharpen, contrast=contrast, quality=quality, sensor=(size, size)))
    make.writer({'quad': 1.0} if quad else {})(path, dn, cfa, args)


def main():
    folder = sys.argv[1]
    print('Width of an edge in pixels of the photo (photosites): the sharpest tenth, quarter and half.  n: edges found.')
    print('lens blur | colour patches  | brightness                   | blue minus brightness        | red minus brightness')
    CE.KEEP = 1500                                                # the picture is small: 1,500 places are enough
    for sigma in (0.7, 1.0, 1.5):
        for quad in (0, 1):
            p = os.path.join(folder, f'colour-{sigma}-{quad}.heic')
            old = sys.stdout; sys.stdout = open(os.devnull, 'w')
            try:
                shot(p, sigma, quad)
            finally:
                sys.stdout = old
            P = CE.planes(p)
            row = []
            for name in ('light', 'blue', 'red'):
                m = CE.measure(P[name], 0.95 + 0.002 * (name == 'light'))
                w = m.get('all')
                row.append(f"{w['width'][0]:5.2f} {w['width'][1]:5.2f} {w['width'][2]:5.2f}  n {w['n']:<5d}" if w else f"too few            n {m['edges']:<5d}")
            print(f"{sigma:9.1f} | {'blocks of 2 x 2' if quad else 'ordinary       '} | " + ' | '.join(f'{r:28s}' for r in row), flush=True)


main()

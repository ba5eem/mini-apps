#!/usr/bin/env python3
"""Is a phone's smearing a straight filter in light, or on the numbers of the file?  And how much of it happens in light first?

    python3 -I where-smooth.py LAID.npz [...]          files made by pair.py

Each way is fitted on four fifths of the tiles and judged on the rest, on the numbers of the file (sRGB's curve on), in the finest detail (what a bell of 1.2 pixels leaves and one of 8 takes away).
In light the pixels are weighted by the steepness of the curve, so that both ways try to be right on the same scale.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
import lay as L, learn as Q
enc = lambda v: L.number(np.clip(v, 0, 1)).astype(np.float32)
hp = lambda a: np.stack([ndi.gaussian_filter(a[..., k], 1.2) - ndi.gaussian_filter(a[..., k], 8) for k in range(a.shape[-1])], -1)
rms = lambda e, q: ' '.join(f'{100 * v:5.2f}' for v in np.sqrt((e[q] ** 2).mean(0)))


def judged(z, n=120000):
    P, X = z['P'].astype(np.float32), z['X'].astype(np.float32)
    H, W = P.shape[:2]
    yy, xx = np.ogrid[:H, :W]
    ok = z['ok'] & (yy > 20) & (xx > 20) & (yy < H - 21) & (xx < W - 21)
    tile = ((yy // 128) * 7 + (xx // 128) * 3) % 5
    y = enc(X) @ L.W3
    act = np.sqrt(np.maximum(ndi.gaussian_filter((y - ndi.gaussian_filter(y, 3)) ** 2, 8), 0))
    busy = np.quantile(act[ok][::17], [.3, .5])
    sel = np.flatnonzero(ok & (tile != 0) & (act > busy[0]))
    return P, X, np.random.default_rng(1).choice(sel, min(len(sel), n), replace=False), ok & (tile == 0) & (act > busy[1])


if __name__ == '__main__':
    print('what is left over in the finest detail, % of white on the numbers of the file: brightness, R - Y, B - Y')
    back = np.linalg.inv(Q.TO)
    for name in sys.argv[1:]:
        P, X, at, q = judged(np.load(name))
        B = enc(P) @ Q.TO.T
        print(f'{os.path.basename(name)[:-4]}\n    detail in the photo                {rms(hp(B), q)}')
        for s in (0, .7, 1.2, 2.0):
            A = enc(X if not s else np.stack([ndi.gaussian_filter(X[..., k], s) for k in range(3)], -1)) @ Q.TO.T
            print(f'    on the numbers, after {s:.1f} in light  {rms(hp(B - Q.through(A, Q.solve(Q.lesson(A, B, at)))), q)}', flush=True)
        A, Bl = X @ Q.TO.T, P @ Q.TO.T
        y = np.clip(P @ L.W3, .003, 1).ravel()
        w = np.where(y < .0031308, 12.92, 1.055 / 2.4 * y ** (1 / 2.4 - 1))
        for t, ww in (('all in light, every pixel alike ', None), ('all in light, weighted          ', w)):
            K = Q.solve(Q.lesson(A, Bl, at, ww))
            print(f'    {t}    {rms(hp(B - enc(Q.through(A, K) @ back.T) @ Q.TO.T), q)}', flush=True)

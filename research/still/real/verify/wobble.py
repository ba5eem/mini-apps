#!/usr/bin/env python3
"""Does the shown picture wobble against the photo inside a tile, so that a sharp photo reads as soft?

    python3 -I wobble.py photo.jpg shown.jpg [...]

One published set (DCID) laid the shown picture over the photo with a method that may shift each spot a little
differently.  ../softness.py lays each 256-pixel tile with one straight map, so any wobble left over dulls its answer.
Here the leftover shift is worked out for every 32-pixel patch of the tile, by least squares on both pictures softened
by 1.5 pixels.  Its spread, taken as extra blur, is what the wobble can have added.  It holds the fit's own error too,
so it is the most the wobble can be.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import softness as S
from scipy import ndimage as ndi
T, W = S.T, S.WIN
if __name__ == '__main__':
    a = sys.argv[1:]
    for ph, sh in zip(a[::2], a[1::2]):
        Y0, S0 = S.light(ph), S.light(sh); H, Wd = Y0.shape; sp = ndi.spline_filter(S0, order=5, output=np.float32); spots = []
        for y in range(0, H - T + 1, 256):
            for x in range(0, Wd - T + 1, 256):
                X = S0[y:y + T, x:x + T]; P = abs(np.fft.rfft2((X - X.mean()) * W)) ** 2; spots.append((P[(S.FR > .1) & (S.FR < .25)].sum(), y, x))
        left, before, after = [], [], []
        for _, y, x in sorted(spots, reverse=True)[:20]:
            Y = Y0[y:y + T, x:x + T]; dy, dx, _ = S.shift_of(Y, S0[y:y + T, x:x + T])
            if abs(dy) > 60 or abs(dx) > 60: continue
            p = np.array([-dy, 0, 0, -dx, 0, 0], float)
            for soft, ex in ((4, 0), (2, 0), (1.2, 1.0)):
                p = S.lie(Y, sp, y, x, p, soft, ex)
                if p is None or abs(p).max() > 90: p = None; break
            X = S.lay(sp, y, x, p) if p is not None else None
            if X is None: continue
            u, v = ndi.gaussian_filter(Y, 1.5), ndi.gaussian_filter(X, 1.9)
            gy, gx = np.gradient(v); f = np.zeros((2, 8, 8)); ok = np.zeros((8, 8), bool)
            for i in range(8):
                for j in range(8):
                    c = np.s_[i * 32:i * 32 + 32, j * 32:j * 32 + 32]; A = np.stack([gy[c].ravel(), gx[c].ravel(), v[c].ravel(), np.ones(1024)], 1); b = u[c].ravel()
                    q, r = np.linalg.lstsq(A, b, rcond=None)[:2]
                    if q[2] < .2 or np.corrcoef(A @ q, b)[0, 1] < .93: continue
                    f[:, i, j] = q[:2] / q[2]; ok[i, j] = True
            if ok.sum() < 20: continue
            left.append(np.sqrt((np.median(f[0][ok] ** 2) + np.median(f[1][ok] ** 2)) / 2 / .455))
        if left: print(f"{os.path.basename(ph):<40} {len(left)} tiles: wobble left {np.median(left):.2f} pixels (a tenth over {np.percentile(left, 90):.2f}); at a total sigma of 1.0 it can account for {1 - np.sqrt(max(0, 1 - np.median(left) ** 2)):.2f}", flush=True)
        else: print(os.path.basename(ph), 'no tile good enough')

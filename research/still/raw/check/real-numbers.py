#!/usr/bin/env python3
"""The same plain measurement on real raw photos and on pretend ones: is the pretend camera as noisy as the real one?  Written by the checker without looking at ../files/noise3.py.

    python3 -I real-numbers.py NAME photo.dng [photo.dng ...]

Each colour of the 2 x 2 is taken by itself.  It is cut into tiles of 16 x 16 of its own photosites.  In a tile the light is the mean, and the spread is taken from second differences along
the rows and the columns (a slope in the light does not count).  Only the evenest tiles are used: those where the spread is no more than the lowest quarter in their class of light.  For a fair
comparison that choice is made the same way in both kinds of photo.  spread^2 / light, with light as a share of the range above black, is the number S of ../files/results/noise-law.txt.
"""
import sys
import numpy as np
import rawpy
name, files = sys.argv[1], sys.argv[2:]
rows = {}
near = []
for f in files:
    with rawpy.imread(f) as r:
        a, c = r.raw_image_visible.astype(np.float64), r.raw_colors_visible.copy()
        black, white = float(np.mean(r.black_level_per_channel)), float(r.white_level)
    v = (a - black) / (white - black)
    planes = {}
    for i in range(2):
        for j in range(2):
            planes[(i, j)] = v[i::2, j::2]
            colour = {0: 'red', 1: 'green', 2: 'blue', 3: 'green'}[int(c[i, j])]
            p = v[i::2, j::2]
            H, W = (p.shape[0] // 16) * 16, (p.shape[1] // 16) * 16
            p = p[:H, :W]
            dx = (p[:, :-2] - 2 * p[:, 1:-1] + p[:, 2:]) ** 2 / 6
            t = lambda q: q[:, :W - 16].reshape(H // 16, 16, -1, 16).mean((1, 3))
            dx = np.pad(dx, ((0, 0), (1, 1)))
            dy = np.pad((p[:-2] - 2 * p[1:-1] + p[2:]) ** 2 / 6, ((1, 1), (0, 0)))
            m, sx, sy = t(p), t(dx) * 16 / 16, t(dy) * 16 / 16
            sx, sy, m = sx[1:-1, 1:-1], sy[1:-1, 1:-1], m[1:-1, 1:-1]
            ok = (m > .02) & (m < .8) & (np.abs(sx - sy) < .35 * (sx + sy) / 2)
            rows.setdefault(colour, []).append(np.stack([m[ok], ((sx + sy) / 2)[ok]], 1))
    g = [k for k in planes if int(c[k]) in (1, 3)]
    # do greens share noise?  Take off a local mean, then compare each green with its corner neighbour of the other green kind, in even tiles
    A, B = planes[g[0]], planes[g[1]]
    H, W = min(A.shape[0], B.shape[0]) // 16 * 16, min(A.shape[1], B.shape[1]) // 16 * 16
    A, B = A[:H, :W], B[:H, :W]
    dA, dB = np.zeros_like(A), np.zeros_like(B)
    dA[:, 1:-1], dB[:, 1:-1] = A[:, :-2] - 2 * A[:, 1:-1] + A[:, 2:], B[:, :-2] - 2 * B[:, 1:-1] + B[:, 2:]
    # with noise z = part of its own + part of each corner neighbour, the second differences of the two kinds are alike too; -1 lag 0 and lag 1 along the row
    T = lambda q: q.reshape(H // 16, 16, W // 16, 16).mean((1, 3))
    vA, vB, cAB, m = T(dA * dA), T(dB * dB), T(dA * dB), T(A)
    ok = (m > .05) & (m < .8)
    s = (vA + vB)[ok] / m[ok]
    if ok.sum() < 60:
        continue
    ok2 = s < np.quantile(s, .25)
    near.append(np.median((cAB[ok] / np.sqrt(vA[ok] * vB[ok]))[ok2]))
print(f'{name}: {len(files)} photos')
for colour in ('red', 'green', 'blue'):
    d = np.concatenate(rows[colour])
    out = []
    for lo, hi in ((.02, .05), (.05, .1), (.1, .2), (.2, .4), (.4, .8)):
        k = d[(d[:, 0] >= lo) & (d[:, 0] < hi)]
        if len(k) < 60:
            out.append('     -   ')
            continue
        S = k[:, 1] / k[:, 0]
        out.append(f'{np.quantile(S, .1) * 1e4:4.2f}..{np.quantile(S, .25) * 1e4:4.2f}')
    print(f'   {colour:6s} S x 10^4, the evenest tenth .. quarter of tiles, light .02-.05 .05-.1 .1-.2 .2-.4 .4-.8:  ' + '  '.join(out))
print('   greens: how alike the second differences of corner neighbours are:', np.round(np.median(near), 3))

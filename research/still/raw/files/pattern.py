#!/usr/bin/env python3
"""Do some photosites stand out at regular places (photosites used for focusing), or for good?   python3 -I pattern.py photo.dng [...] > results/pattern-<camera>.txt

Every photosite is compared with the middle value of its eight nearest of the same colour, in shares of the light there.  Averaged over all the photos given: a photosite that always
stands out is a fault or a focusing one.  Then averaged again over places a fixed step apart (up to 64), to see a pattern.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import edge3
tot = cnt = None
for f in sys.argv[1:]:
    v, c = edge3.load(f)
    d = np.zeros_like(v); w = np.zeros(v.shape, bool)
    for y in (0, 1):
        for x in (0, 1):
            p = v[y::2, x::2]
            s = np.stack([np.roll(p, (a, b), (0, 1)) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b])
            m, spread = np.median(s, 0), np.percentile(s, 75, 0) - np.percentile(s, 25, 0)
            ok = (m > .03) & (m < .8) & (spread < .12 * m)
            d[y::2, x::2] = np.where(ok, (p - m) / np.maximum(m, .01), 0)
            w[y::2, x::2] = ok
    d = np.clip(d, -.5, .5)
    tot = d if tot is None else tot + d
    cnt = w.astype(np.int32) if cnt is None else cnt + w
a = np.where(cnt >= max(3, len(sys.argv) // 4), tot / np.maximum(cnt, 1), np.nan)
print(f'MEASURED: {len(sys.argv) - 1} photos.  {np.isfinite(a).mean() * 100:.0f}% of the photosites seen in enough even places, in the middle {np.nanmedian(cnt):.0f} times')
for col, name in enumerate(('red', 'green', 'blue')):
    q = a[(c == col) & np.isfinite(a)]
    n = 1.4826 * np.median(np.abs(q - np.median(q)))
    print(f'   {name:<6} usual spread of the average {n * 100:.2f}%;  always off by more than 5%: {np.mean(np.abs(q) > .05) * 1e6:.0f} in a million, by more than 10%: {np.mean(np.abs(q) > .1) * 1e6:.0f} in a million; more than 5% darker {np.mean(q < -.05) * 1e6:.0f}, brighter {np.mean(q > .05) * 1e6:.0f}')
best = []
H, W = a.shape
for p in (4, 8, 12, 16, 24, 32, 48, 64):
    b = a[:H // p * p, :W // p * p].reshape(H // p, p, W // p, p)
    with np.errstate(all='ignore'):
        m, n = np.nanmean(b, (0, 2)), np.sqrt(np.nanvar(b, (0, 2)) / np.maximum(1, np.isfinite(b).sum((0, 2))))
    k = np.unravel_index(np.nanargmax(np.abs(m - np.nanmedian(m)) / n), m.shape)
    print(f'   pattern of {p:>2}: the place that stands out most is ({k[0]}, {k[1]}), {["red", "green", "blue"][c[k]]}: {m[k] * 100:+.2f}% ({(m[k] - np.nanmedian(m)) / n[k]:+.1f} times its uncertainty)')

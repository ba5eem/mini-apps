#!/usr/bin/env python3
"""Does the camera treat dark and bright, calm and busy, dull and coloured parts alike?  How much of the shown brightness and colour comes through at each fineness, for each kind of tile.

    python3 -I parts.py FOLDER PREFIX [...]          FOLDER holds NAME-k.npz from measure.py
Calm to busy: the detail of the shown brightness in the tile (measure.py, BUSY).  dark, middle, bright: the tile's mean number.  dull to coloured: the detail of the shown colour.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from rings import split, gather
from measure import NF1
f = np.arange(NF1) / (NF1 - 1) / 2
BANDS = ((.03, .06), (.06, .10), (.10, .16), (.16, .24))


def through(S):
    H, N, A = split(S[None])
    h, a = np.real(H[0]), A[0]
    out = []
    for c in range(3):
        for lo, hi in BANDS[:4 if c == 0 else 2]:
            q = (f >= lo) & (f < hi); out.append((h[q, c, c] * a[q, c]).sum() / a[q, c].sum())
    return ' '.join(f'{v:5.2f}' for v in out[:4]) + ' | ' + ' '.join(f'{v:5.2f}' for v in out[4:6]) + ' | ' + ' '.join(f'{v:5.2f}' for v in out[6:])


for pre in sys.argv[2:]:
    T, names = gather(sys.argv[1], [pre])
    print(f'\n{pre} {len(names)} pairs.  Comes through: brightness at .03 to .06, .06 to .10, .10 to .16, .16 to .24 cycles a pixel | R - Y at the first two | B - Y')
    for b, n in enumerate(('calmest', 'calm', 'middle', 'busy', 'busiest')):
        for l, m in enumerate(('dark', 'middle', 'bright')):
            if T['nkind'][b, l] >= 12:
                print(f"  {n:8s} {m:7s} {T['nkind'][b, l]:5.0f} tiles  {through(T['kind'][b, l])}")
    for c in range(len(T['ncolour'])):
        if T['ncolour'][c] >= 12:
            print(f"  colour detail {c} of 4 {T['ncolour'][c]:5.0f} tiles  {through(T['colour'][c])}")

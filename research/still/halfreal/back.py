#!/usr/bin/env python3
"""Does halfreal.py give back what was put in?  How much comes through at each fineness, by distance from the middle, measured on a half-real photo of our own picture (codepair.py, measure.py), beside the table.

    python3 -I back.py KERNELS.json CAMERA FOCAL NAME-k.npz [...]
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from rings import split
from build import radial, extra
from measure import NF2
B, F = json.load(open(sys.argv[1]))[sys.argv[2]], float(sys.argv[3])
row = lambda v: ' '.join(f'{x:5.2f}' for x in v)
o, a = np.meshgrid(np.arange(NF2) / 32, np.arange(NF2) / 32, indexing='ij')
print('cycles a pixel:          ', row(np.arange(9) / 32))
m = np.array(B['mid'])
for c, n in enumerate(('Y', 'R-Y', 'B-Y')):
    print(f'the table, {n:14s}', row(m[:9, c, c]))
for p in sys.argv[4:]:
    z = np.load(p); print(os.path.basename(p)); first = None
    for r in range(len(z['nring'])):
        if z['nring'][r] < 12:
            continue
        H, N, A = split(z['ring'][r]); h = np.real(split(radial(z['ring'][r]))[0]); G = np.real(H[..., 0, 0]); first = G if first is None else first; ext = extra(G, first, A[..., 0], o, a)
        print(f"  {np.degrees(np.arctan(z['far'][r] / F)):4.1f} degrees  Y      ", row(h[:9, 0, 0]), f'| sigma on top of the first ring: outwards {ext[0]:.2f}, across {ext[1]:.2f}, height {ext[2]:.2f}')
        if r in (1, 5):
            for c in (1, 2):
                print('                ' + ('R-Y    ', 'B-Y    ')[c - 1], row(h[:9, c, c]))

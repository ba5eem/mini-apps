#!/usr/bin/env python3
"""Why did one kind of cell read lower with tiles of 32?  The three guesses tested on 22 December 2026.  SIMULATION ONLY.

These ran against the first version 2 of the test picture, which had ten kinds of cell in tiles of 32 (pattern.js
with TILE = 32).  To run them again, set TILE = 32 in ../../../pattern.js first, and put it back afterwards.

    python3 ../../../pretend.py blurred.dng --blur 3                       the out-of-focus photo of the self-test
    python3 why.py kinds blurred.dng all            the rule learnt from every kind             -> all-kinds.txt
    python3 why.py kinds blurred.dng 0,1,2,4,5,7,8  ... without the three new kinds             -> without-the-new-kinds.txt
    python3 why.py kinds blurred.dng 7,8,9          ... from the 4,096-colour kinds only        -> only-4096.txt
    python3 why.py kinds blurred.dng 4,5,6,7,8,9    ... from 512 and 4,096 colours only         -> only-512-and-4096.txt
    python3 why.py levels blurred.dng 0.73          each kind's levels learnt from 73% of its cells -> levels-from-73-percent.txt
    python3 why.py levels blurred.dng 0.4           ... from 40%                                -> levels-from-40-percent.txt
    python3 ../../../pretend.py flat.dng --blur 3 --corners 0 --tilt 0 0 --rotate 0 --shift 0 0 --bend 0 --fringe 0
    python3 why.py kinds flat.dng all               no dark corners, square on                  -> flat-photo.txt
    python3 ../../../pretend.py novig.dng --blur 3 --corners 0
    python3 why.py kinds novig.dng all              no dark corners only                        -> no-dark-corners.txt
    python3 ../../../pretend.py notilt.dng --blur 3 --tilt 0 0 --rotate 0 --shift 0 0
    python3 why.py kinds notilt.dng all             square on only                              -> square-on.txt

Kind 8 is "4,096 colours, dark-weighted".  The direct simulation gives it 7.88 bits a cell.
"""
import os, sys, tempfile
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
import check

what, photo, arg = sys.argv[1], sys.argv[2], sys.argv[3]
if what == 'kinds' and arg != 'all':
    only, real = [int(v) for v in arg.split(',')], check.read_cells
    def read_cells(rect, T, light, known, xy, sparse, taps=None):
        T2 = dict(T)
        T2['scored'] = T['scored'] & np.isin(T['kind'], only)          # the reader learns from these kinds alone
        return real(rect, T2, light, known, xy, sparse, taps)
    check.read_cells = read_cells
    said = f'rule learnt from kinds {only}'
elif what == 'kinds':
    only, said = None, 'rule learnt from all kinds'
else:
    share, real, rng, only = float(arg), check.level_model, np.random.default_rng(3), None
    def level_model(y, s, M, nominal):
        keep = rng.random(len(y)) < share
        return real(y[keep], s[keep], M, nominal)
    check.level_model = level_model
    said = f'level model from {share} of the known cells'
with tempfile.TemporaryDirectory() as tmp:
    r = check.check(photo, tmp, say=lambda *a: None, picture=False)
if 'failed' in r:
    sys.exit('FAILED ' + r['failed'])
print(os.path.basename(photo), said)
for i, k in enumerate(r['carried']['kinds']):
    if only is None or i in only:
        print(f"  {i} {k['name']:32s} half {k['half']['bits_per_cell']:6.2f}  few {k['few']['bits_per_cell']:6.2f}")

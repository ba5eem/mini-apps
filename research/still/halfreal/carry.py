#!/usr/bin/env python3
"""May one go from ordinary pictures to ours?  What is left over grows with the detail that is shown, and our picture has far more of it than any photo's subject.  Here the law found on ordinary pictures
(build.py: still + grows x detail) is asked what our picture should leave, and that is held against what it did leave (codepair.py, measure.py).

    python3 -I carry.py KERNELS.json CAMERA NAME-k.npz [...]
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from measure import NF1
from rings import split
W2 = (np.hanning(128) ** 2).sum() ** 2
B = json.load(open(sys.argv[1]))[sys.argv[2]]
for p in sys.argv[3:]:
    z = np.load(p)
    S = np.concatenate([z['kind'].sum(1), z['colour']]).sum(0); n = z['nkind'].sum() + z['ncolour'].sum()
    _, N, A = split(S[None]); k = 2 / n / W2 / 128 ** 2
    N, A = np.real(np.einsum('fcc->fc', N[0])) * k, A[0] * k
    y, c = A[2:14, 0].sum(), A[2:14, 1:].sum()
    said = np.array(B['still']) + np.array(B['grows_y']) * y + np.array(B['grows_c']) * c
    r = lambda v, a, b: (100 * np.sqrt(v[a:b].sum(0))).round(2)
    print(os.path.basename(p), f'{n:.0f} tiles; shown detail, % of white: brightness {100 * y ** .5:.1f} colours {100 * c ** .5:.1f}')
    for a, b, w in ((2, 5, '.03 to .08'), (5, 11, '.08 to .16'), (11, 24, '.17 to .37')):
        print(f'   {w}: left over Y RY BY {r(N, a, b)}   foretold {r(said, a, b)}')

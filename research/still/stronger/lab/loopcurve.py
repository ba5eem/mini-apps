"""Mixes for the kept photos as the reader really climbs: told -> carried taken from the rounds in results/loop-*.txt, not from guesses.py, which looks at each step only three rounds long.  COMPUTED.
python3 loopcurve.py [w-half w-full w-9001 w-9015 w-9012x2 [mix to begin with]]"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from mix import *
import design
one = np.zeros((9, 8), int)


def lifted(name, told, more):
    """The kept photo `name`, every place made surer until the whole carries so much more when told so much."""
    p = kept(name)
    at = p.at.copy() if hasattr(p, 'at') else None
    t, a, many = design.curves(name)
    a = np.concatenate([a, a[-1:] + (a[-1:] - a[-2:-1]) * (1 - t[-1]) / (t[-1] - t[-2])])
    t = np.r_[t, 1.]
    a = np.clip(a, .003, .999)
    out = []
    grid = np.unique(np.r_[t, told])
    for g in grid:
        row = np.stack([[np.interp(g, t, a[:, i, j]) for j in range(8)] for i in range(9)])
        want, v = (row * many).sum() + np.interp(g, told, more), V(row)
        lo, hi = .5, 2.
        for _ in range(40):
            m = (lo * hi) ** .5
            lo, hi = (m, hi) if (J2(m * v) * many).sum() < want else (lo, m)
        out.append(np.clip(J2(lo * v), .003, .999))
    return design.Photo(name + 'L', grid, np.stack(out), many, one, 1.0)


P = [even('half', .5, one), even('full', 1, one), lifted('9001', [0, .05, .09, .4, .45, 1], [0, .002, .006, .007, .009, .010]), lifted('9015', [0, .05, .25, 1], [0, .001, .004, .002]), kept('9012x2')]
if len(sys.argv) == 1:
    print(' ' * 10, ' '.join(p.name for p in P))
    print('perfect   ', ' '.join(f'{p.perfect():.4f}' for p in P))
    for n, m in (('p100', '3:1'), ('x100', '2:.291 3:.485 5:.046 6:.108 30:.053 80:.016'), ('z100', '2:.316 3:.530 6:.040 8:.059 22:.034 80:.021')):
        print(f'{n:10s}', ' '.join(f'{needs(p, words(m), 1e-5, .02):.4f}' for p in P), flush=True)
else:
    w = np.array([float(v) for v in sys.argv[1:6]])
    for p, v in zip(P, w / w.sum()):
        p.weight = v
    b = optimise([p for p in P if p.weight], words(sys.argv[6] if len(sys.argv) > 6 else '2:.316 3:.530 6:.040 8:.059 22:.034 80:.021'), d=.0006, end=.12, trust=.04)
    print(sys.argv[1:], show(b[1]), '|', ' '.join(f'{needs(p, b[1], 1e-5, .02):.4f}' for p in P), flush=True)

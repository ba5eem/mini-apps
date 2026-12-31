"""Mixes for the three kept photos, one of them a pair, whose guesses get better faster.  COMPUTED.
python3 steep3.py [w-flat w-half w-full w-9001 w-9015 w-9012x2]     nothing: what the known mixes need"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from mix import *
one = np.zeros((9, 8), int)
P = [even('flat', 0, one), even('half', .5, one), even('full', 1, one), kept('9001'), kept('9015'), kept('9012x2')]
if len(sys.argv) == 1:
    print(' ' * 10, ' '.join(p.name for p in P))
    print('perfect   ', ' '.join(f'{p.perfect():.4f}' for p in P))
    for n, m in (('p100', '3:1'), ('x100', '2:.291 3:.485 5:.046 6:.108 30:.053 80:.016'), ('c1', '2:.299 3:.428 5:.123 6:.078 22:.025 30:.019 60:.028'), ('s1', '2:.331 3:.538 5:.072 22:.024 30:.016 80:.019'),
                 ('s2', '2:.354 3:.591 30:.027 40:.015 80:.013')):
        print(f'{n:10s}', ' '.join(f'{needs(p, words(m), 1e-5, .02):.4f}' for p in P), flush=True)
else:
    w = np.array([float(v) for v in sys.argv[1:7]])
    for p, v in zip(P, w / w.sum()):
        p.weight = v
    b = optimise([p for p in P if p.weight], words(sys.argv[7] if len(sys.argv) > 7 else '2:.29 3:.50 6:.13 10:.02 30:.04 80:.02'), d=.0006, end=.12, trust=.04)
    print(sys.argv[1:], show(b[1]), '|', ' '.join(f'{needs(p, b[1], 1e-5, .02):.4f}' for p in P), flush=True)

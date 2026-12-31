"""Mixes that also do well where the guesses get better fast.  COMPUTED.  python3 steep2.py w-half w-full w-x1.25 w-x1.5 w-9001 w-9015"""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from mix import *
one = np.zeros((9, 8), int)
T, M = (0, .13, .25, .5, .75, .9, 1), (0, .022, .045, .098, .14, .155, .17)
P = [even('half', .5, one), even('full', 1, one), even('x1.25', 1.25, one, T, M, .60), even('x1.5', 1.5, one, T, M, .60), kept('9001'), kept('9015')]
w = np.array([float(v) for v in sys.argv[1:7]])
for p, v in zip(P, w / w.sum()):
    p.weight = v
b = optimise([p for p in P if p.weight], words('2:.25 3:.55 6:.12 10:.05 30:.03'), d=.0006, end=.12, trust=.04)
print(sys.argv[1:], show(b[1]), ' '.join(f'{p.name} {needs(p, b[1], 1e-5, .02):.4f}' for p in P), flush=True)

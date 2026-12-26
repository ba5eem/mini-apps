"""What the designs need on photos whose guesses get better faster than in 9001 and 9015.  COMPUTED."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import numpy as np
from mix import *
one = np.zeros((9, 8), int)
T = (0, .13, .25, .5, .75, .9, 1)
P = [even(f'x{k}', k, one, T, (0, .022, .045, .098, .14, .155, .17), .60) for k in (1, 1.25, 1.5)] + [even('full', 1, one)]
for n, m in (('p100', '3:1'), ('x100', '2:.291 3:.485 5:.046 6:.108 30:.053 80:.016'), ('c1', '2:.299 3:.428 5:.123 6:.078 22:.025 30:.019 60:.028'), ('mean 4', '2:.25 3:.65 10:.1')):
    print(n, ' '.join(f'{p.name} {needs(p, words(m), 1e-5, .02):.4f}' for p in P), flush=True)
print('perfect', [round(float(p.perfect()), 4) for p in P])

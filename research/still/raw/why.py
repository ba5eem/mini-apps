#!/usr/bin/env python3
"""Where does the first look lose?  SIMULATED.  A diagnosis with the true bytes in hand, not a reader: it takes the reader's first look and compares its answers with the levels that were really shown.

    S=folder python3 why.py TRIAL [TRIAL ...] > why.txt          TRIAL: a folder of trial.py, kept with KEEP=1
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import importlib.util
import numpy as np
spec = importlib.util.spec_from_file_location('raw_read', os.path.join(HERE, 'read.py'))
one = importlib.util.module_from_spec(spec)
spec.loader.exec_module(one)
row, col = np.mgrid[0:375, 0:375] + .5
r = np.hypot(row - 187.5, col - 187.5) / 265
print('SIMULATED.  How far the answers for red, green and blue are from the levels shown, in shares of the step between two levels (8 levels).  Typical: two cells in three are nearer than this.')
for name in sys.argv[1:]:
    d = os.path.join(os.environ['S'], name)
    rd = one.Reader(f'{d}/given/{sorted(os.listdir(d + "/given"))[0]}')
    rd.look()
    lay = rd.lay
    sym = lay.symbols(lay.coded(open(d + '/truth', 'rb').read()))
    T = np.stack([lay.level[c][sym[:, :, c]] for c in range(3)], -1)
    step = np.array([lay.level[c][1] - lay.level[c][0] for c in range(3)])
    inside = 1.0 - lay.frame

    def show(what, Y):
        for lo, hi, where in ((0, .5, 'inner half'), (.5, 1.01, 'outer half')):
            k = (r >= lo) & (r < hi) & (lay.frame == 0)
            e = (Y - T)[k] / step
            q = np.percentile(e, [16, 84], 0)
            print(f'   {what:52s} {where}: typical {(q[1] - q[0])[0] / 2:.2f} {(q[1] - q[0])[1] / 2:.2f} {(q[1] - q[0])[2] / 2:.2f}   off by more than 5 steps: {(np.abs(e) > 5).any(1).sum()} cells')
    print(name)
    show('the first look as it is', rd.Y)
    rd.X = None
    show('the same places, but the fit taught by the true levels', rd.answers(lay, T, inside, blocks=3))
    sys.stdout.flush()

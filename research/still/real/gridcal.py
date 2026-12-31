#!/usr/bin/env python3
"""How strongly does the screen's own pixel grid show in pretend photos of known blur?  (SIMULATION ONLY)

    python3 gridcal.py folder results/gridcal.txt 1.93,2.07 0.4,0.5,0.6,0.7,0.8,0.9,1.0,1.2
    python3 gridcal.py folder results/gridcal-3.8.txt 3.8 0.5,0.7,1.0,1.25,1.5,2,2.5,3.5

An even grey screen is photographed by pretend.py with p camera pixels to a screen pixel, and grid.py looks for the grid.
"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'chart')]
import pretend as P, grid as G
folder, out = sys.argv[1:3]
os.makedirs(folder, exist_ok=True)
log = open(out, 'w')
say = lambda s: (print(s, flush=True), log.write(s + '\n'), log.flush())
say('SIMULATED.  Strength of the screen grid (share of the local brightness) in pretend HEIC photos, contrast 0.8, sharpen 0.6')
say('  p   blur  tiles  pitch  across   down   both   sigma at most (grid.py)')
for p in map(float, sys.argv[3].split(',')):
    rgb = np.full((int(1024 / p), int(1280 / p), 3), 170, np.uint8)
    for blur in map(float, sys.argv[4].split(',')):
        name = os.path.join(folder, f'g{p}-{blur}.heic')
        P.pretend(P.arguments().parse_args([name, '--sub', '1', '--ss', '6', '--m', str(p), '--blur', str(blur), '--sensor', '1280', '1024', '--contrast', '0.8', '--uneven', '0.02']), rgb)
        r = G.look(name)
        if len(r) < 3:
            say(f'{p:5} {blur:5}  no grid seen'); continue
        f = np.median(r[:, 1])
        say(f'{p:5} {blur:5} {len(r):5}  {1 / f:5.2f}  {np.median(r[:, 2]):.3f}  {np.median(r[:, 3]):.3f}  {np.median(np.hypot(r[:, 2], r[:, 3])):.3f}  {G.bound(np.median(r[:, 2]), f):.2f}')

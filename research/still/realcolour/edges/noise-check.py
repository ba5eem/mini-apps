#!/usr/bin/env python3
"""SIMULATED: is "what the shown picture does not explain" (fir.py) right?  On the made-up photos the noise put in is known.

    python3 -I noise-check.py FOLDER-OF-MADE-UP-TILES results/raw/fir-sim.jsonl > results/noise-check.txt

Put in (sim.py), before the phone's tones: in each of red, green and blue a fine noise and a grain of 1.5 pixels, both growing with the root of the light.  Worked out here for the light of
the middling tiles, with the made-up phone's colour mix undone, as strength at each fineness, % of white a pixel; and what fir.py found, in light.  Not in the "put in" figure: the coloured
moire (coarser than .03), what the saving takes away (it halves the colour, so it takes colour noise beyond about .12), rounding, and what is left of the lining up.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import lib as L, sim
M = np.array([[.9, .12, .02], [.05, .85, .06], [.02, .13, .95]])
FB = [.02, .03, .04, .05, .06, .08, .10, .12, .14, .16, .18, .20, .22, .25, .28, .30]
at = (.05, .10, .16, .20, .25)
print(__doc__.split('\n\n')[0]); print(__doc__.split('\n\n')[2])
print(f"{'':<34}" + ''.join(f"{k:<62}" for k in ('brightness: put in, found', 'R - Y', 'B - Y')) + '\n' + f"{'cycles a pixel':<34}" + (' '.join(f'{f:>11.2f}' for f in at) + '   ') * 3)
R = []
for q in map(json.loads, open(sys.argv[2])):
    z = np.load(f"{sys.argv[1]}/{q['name']}.npz")
    s = .015 if q['name'].split('-')[1] not in sim.MORE else sim.MORE[q['name'].split('-')[1]]['noise']
    i = [j for j, k in enumerate(z['kinds']) if 'middling' in k]
    U = L.TO.astype(float) @ np.linalg.inv(M)
    put = np.zeros((3, len(at)))
    for a, f in enumerate(at):
        v = []
        for j in i:
            ph = np.clip(z['X'][j].reshape(-1, 3).mean(0) @ M.T + .008, .02, 1)
            sd2 = s ** 2 * ph * (1 + (.7 * 5) ** 2 * np.exp(-4 * (np.pi * 1.5 * f) ** 2))
            v.append((U ** 2) @ sd2)
        put[:, a] = np.sqrt(np.median(v, 0))
    got = np.array([[q[k]['noise'][FB.index(f)] for f in at] for k in ('Y', 'RY', 'BY')])
    R.append(got / put)
    print(f"{q['name']:<34}" + '   '.join(' '.join(f'{100 * p:5.2f} {100 * g:5.2f}' for p, g in zip(put[k], got[k])) for k in range(3)))
R = np.array(R)
for k, n in enumerate(('brightness', 'R - Y', 'B - Y')):
    print(f'found / put in, {n}: ' + '   '.join(f'{f}: {np.median(R[:, k, a]):.2f} ({np.percentile(R[:, k, a], 10):.2f} to {np.percentile(R[:, k, a], 90):.2f})' for a, f in enumerate(at)))

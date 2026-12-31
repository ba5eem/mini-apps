#!/usr/bin/env python3
"""Real against pretend, fairly: sharpening lifts the picture and what is left over alike, so what is left over is divided by how much of the shown picture comes through at that fineness.

    python3 -I compare.py REAL.json PRETEND.json          both from build.py

For a picture with as much detail as the busiest real ones (brightness 6 % of white, colours 2.5 %), by the law of build.py: left over / share that comes through, % of white, in the shown picture's own measure.
Small is good.  Where less than .1 comes through, "-".
"""
import json, sys
import numpy as np
NAMES = dict(w_='14 Pro 0.5x, real', c_i='near.py close, pretend', m_='14 Pro 1x, real', u_='XR and 13 1x, real', p_='near.py main15, pretend', pu_='near.py main15, pretend, UHDM pictures')
Y, C = .06 ** 2, .025 ** 2
B = {}
for p in sys.argv[1:]:
    B.update(json.load(open(p)))
bands = ((2, 4), (4, 6), (6, 9), (9, 13), (13, 18))
print('cycles a pixel:', '  '.join(f'{a / 64:.2f} to {(b - 1) / 64:.2f}' for a, b in bands))
for k in NAMES:
    if k not in B:
        continue
    b = B[k]; mid = np.array(b['mid']); N = np.array(b['still']) + np.array(b['grows_y']) * Y + np.array(b['grows_c']) * C
    print(f"{NAMES[k]} ({b['pairs']} pairs)")
    f = np.arange(33) / 64
    for c, n in enumerate(('brightness', 'R - Y', 'B - Y')):
        H = np.interp(f, np.arange(mid.shape[0]) / 2 / (mid.shape[0] - 1), mid[:, c, c])
        h = [H[a:b_].mean() for a, b_ in bands]; e = [100 * np.sqrt(N[a:b_, c].sum()) for a, b_ in bands]
        print(f'   {n:10s} comes through ' + ' '.join(f'{x:5.2f}' for x in h) + ' | left over ' + ' '.join(f'{x:5.2f}' for x in e) + ' | divided ' + ' '.join(f'{x / y:5.2f}' if y > .1 else '    -' for x, y in zip(e, h)))

#!/usr/bin/env python3
"""Tests edges.py on pretend photos of known blur (SIMULATION ONLY).   python3 edgecal.py folder results/edgecal.txt
Big tilted squares on a very fine pretend screen (0.6 camera pixels to a screen pixel, so the screen adds little)."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'chart')]
import pretend as P, edges as E
folder, out = sys.argv[1:3]
os.makedirs(folder, exist_ok=True)
log = open(out, 'w')
def say(s): print(s, flush=True); log.write(s + '\n'); log.flush()
say('SIMULATED.  edges.py on pretend photos; "should be" for raw is sqrt(blur^2 + 1/12 + screen 0.03)')
p = 0.6
H, W = int(1000 / p), int(1300 / p)
v = np.full((H, W, 3), 225, np.uint8)
Y, X = np.mgrid[0:H, 0:W]
s = int(200 / p)
for i in range(H // s + 1):
    for j in range(W // s + 1):
        a = np.deg2rad(4 + 7 * ((i * 7 + j * 3) % 12))
        y, x = Y - (i + .5) * s, X - (j + .5) * s
        u, w = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a)
        v[(np.abs(u) < .29 * s) & (np.abs(w) < .29 * s)] = 120
for kind, sharpen in (('dng', .6), ('heic', .6), ('heic', 1.2), ('heic', 2.0)):
    for blur in (0.5, 0.7, 1.0, 1.5) + ((2.5,) if kind == 'dng' else ()):
        n = os.path.join(folder, f'e{blur}-{sharpen}.{kind}')
        os.path.exists(n) or P.pretend(P.arguments().parse_args([n, '--sub', '1', '--ss', '3', '--m', str(p), '--blur', str(blur), '--sharpen', str(sharpen), '--contrast', '0.8', '--sensor', '1200', '900', '--bend', '-0.003']), v)
        r = E.find(n, 16)
        if len(r) < 5: say(f'{kind} sharpened {sharpen} blur {blur}: {len(r)} edges only'); continue
        say(f'{kind:<5}' + (f'sharpened {sharpen}' if kind != 'dng' else ' ' * 13) + f'  blur {blur}' + (f'  should be {np.sqrt(blur ** 2 + 1 / 12 + .03):.2f}' if kind == 'dng' else '') +
            f'  sigma {np.median(r[:, 0]):.2f} (tenth {np.percentile(r[:, 0], 10):.2f}, nine tenths {np.percentile(r[:, 0], 90):.2f}, {len(r)} edges)  overshoot {np.median(r[:, 3]) * 100:.0f}%  sharpening found {np.median(r[:, 9]):.1f}')

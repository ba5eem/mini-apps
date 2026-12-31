#!/usr/bin/env python3
"""One rule for the noise of every iPhone camera measured, and what it says for the 0.5x cameras.   python3 noise-law.py > results/noise-law.txt"""
import numpy as np
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nearer'))
print('MEASURED (results/noise.txt, red photosites, ISO 50): spread^2 = S x light.  The photosites\' width is PUBLISHED by others.')
M = [('13 Pro main', 1.9, 1.09e-4), ('13 main', 1.7, 1.30e-4), ('11 main', 1.4, 2.10e-4), ('XR main', 1.4, 2.14e-4), ('13 Pro long', 1.0, 3.74e-4)]
for n, a, s in M:
    print(f'   {n:<12} {a} micrometres   S {s:.2e}   S x width^2 {s * a * a * 1e4:.2f}e-4')
K = np.mean([s * a * a for _, a, s in M])
print(f'So S x width^2 is the same for all, {K * 1e4:.2f}e-4 at ISO 50: noise is the graininess of light, and a full photosite holds {1 / K:.0f} electrons a square micrometre at ISO 50.')
print('Green: over a cell of our code its noise is that of root(1.18^2 to 1.29^2) x 1.31 = 1.62% where red has 1.35 x 1.03 = 1.39% (13 Pro), so 1.17 times red\'s at the same light.')
print()
print('COMPUTED from that rule, no 0.5x camera of an iPhone was measured.  Noise of a white page on green, over a cell, as close.py\'s noise= counts it.  "fills": how much of the range white takes')
from close import noise_of
for name, a, iso in (('0.5x of 14 Pro and later, 1.4 micrometres', 1.4, 32), ('the same at ISO 50', 1.4, 50), ('0.5x of 13 Pro, 1.0 micrometre', 1.0, 32), ('the same at ISO 50', 1.0, 50),
                     ('main of 14 Pro and later, 2.44 micrometres (four joined)', 2.44, 55), ('main of 13 Pro, 1.9 micrometres', 1.9, 50), ('main of 12 and 12 Pro, 1.4 micrometres', 1.4, 32)):
    S = K / a ** 2 * iso / 50
    print(f'   {name:<58} ISO {iso}: ' + ', '.join(f'fills {f}: {1.17 * 1.03 * np.sqrt(S / f):.3f}' for f in (.6, .45, .3, .15)))
print()
print('Against close.py\'s nits= and time= (noise_of), if white fills what the textbook says (78 / ISO, see ../falloff.txt), 300 nits:')
for t, f in ((1 / 40, .45), (1 / 80, .22), (1 / 125, .14)):
    real, ours = 1.17 * 1.03 * np.sqrt(K / 1.96 * 32 / 50 / f), noise_of(300, t)
    print(f'   0.5x, 1/{round(1 / t)} s: by the rule {real:.4f}, noise_of {ours:.4f}: the phone {real / ours:.2f} times noisier.  To get it with nits= and time=, give {(ours / real) ** 2:.2f} of the true nits')
print()
print('Red and blue against green on the same white page.  A white monitor gave the bare 12 Pro photo red 0.43 and blue 0.55 of green (MEASURED).  Noise as a share of its own white, against green\'s:')
g = 1.62
for n, share, s, cell in (('red', .43, 1.35, 1.03), ('blue', .55, 1.40, 1.04)):
    print(f'   {n:<5} {s * cell / np.sqrt(share) / g:.2f} times (close.py takes {dict(red=1.6, blue=1.5)[n]})')
print('In the dark: root(O) = 0.0006 of the range, 0.1% of a white that fills 0.6.  close.py takes a fifth of noise=, 0.4%.')

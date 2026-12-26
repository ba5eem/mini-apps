#!/usr/bin/env python3
"""Compares the pictures page.js took of ../../show.html with the code itself, pixel for pixel:   python3 page.py FOLDER >> page.txt"""
import glob, os, sys
import numpy as np
from PIL import Image
d = sys.argv[1]
code = np.asarray(Image.open(f'{d}/show-code.png').convert('RGB'))
AT = {1: (772, 287), 1.25: (725, 221), 1.5: (1638, 693), 1.75: (1590, 633), 2: (1544, 574)}             # where page.js found it, in the screen's own pixels
print('MEASURED in Chromium without a screen: the pixels it would send to the screen for p100, against the code')
for n in sorted(glob.glob(f'{d}/show-*-*.png')):
    a, r, odd = np.asarray(Image.open(n).convert('RGB')), float(n.split('-')[-2]), n.split('-')[-1][0]
    k = max(1, int(r + .5))
    c, (L, T) = np.repeat(np.repeat(code, k, 0), k, 1), AT[r]
    d_, x, y = min(((a[y:y + 375 * k, x:x + 375 * k] != c).any(-1).mean(), x, y) for y in range(T - 3, T + 4) for x in range(L - 3, L + 4))
    print(f'  display scale {100 * r:.0f}%, window {"one pixel smaller" if odd == "1" else "as it is"}: a cell is {k} x {k} real pixels, the code {375 * k / r:.0f} page pixels wide; {100 * (1 - d_):.2f}% of its pixels are exactly right')

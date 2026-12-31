#!/usr/bin/env python3
"""COMPUTED, not tried: how much of its bits the code could still carry at best, for a time the photo is open and a number of raw photos.  A guide for choosing the second list, nothing more.

    python3 light.py > light.txt

Eight levels of red, green and blue, evenly spaced in light from .03 to .95.  Blur (camera pixels), light, noise and dark corners are those of camera.py; the hand smears by speed x time.
For each of 7 x 7 places in the code and each colour, two sums.  "plain": every cell is freed from its neighbours as well as a plain filter can do it, then judged by itself.
"best": the mean over all finenesses up to half a wave a cell of 1/2 log2(1 + signal x blur^2 / noise), at most 3 bits: what no reader can pass.  Moire, glare, wrong places and clipping are
left out, so the truth lies below.  p100 needs .668 of its 9 bits.
"""
import numpy as np
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'nearer'))
import camera
from close import noise_of
f = (np.arange(16) + .5) / 32
FX, FY = np.meshgrid(np.r_[-f[::-1], f], np.r_[-f[::-1], f])
LEVELS = np.linspace(.03, .95, 8)
S = LEVELS.var()


def told(sigma):
    """bits that one of the 8 levels tells through even noise of this spread"""
    x = np.linspace(-1, 2, 1500)
    p = np.exp(-(x[None] - LEVELS[:, None]) ** 2 / 2 / sigma ** 2)
    p /= p.sum(1, keepdims=True)
    return float(np.sum(p / 8 * np.log2(np.maximum(p, 1e-300) / np.maximum(p.mean(0), 1e-300))))


TOLD = np.geomspace(.004, 3, 60), np.array([told(s) for s in np.geomspace(.004, 3, 60)])


def share(way, lens, time, photos, cell_mm, speed, m):
    w = camera.WAYS[way]
    s = {k: float(v) for k, v in (e.split('=') for e in camera.LENS['close' if way == 'close' else 'main'][lens].split())}
    fill = np.pi * s['bright'] * .9 / (4 * w['stop'] ** 2) * time / (78 / w['iso'])
    n = noise_of(s['bright'] * .51, time, w['stop'], w['site'])
    smear = speed * time / cell_mm                                                                   # cells
    H1 = np.sinc(FX) * np.sinc(FY) * np.sinc(smear * FX)
    plain, best = [], []
    for u in np.linspace(-170, 170, 7):
        for v in np.linspace(-170, 170, 7):
            d = np.hypot(u, v) * m
            r = d / 2520
            light = 1 / (1 + sum(c * r ** (2 * i + 2) for i, c in enumerate(camera.DARK[w['own']])))
            g = min(4, (np.arctan(d / w['f']) / np.deg2rad(35)) ** 2)
            blur = np.sqrt(s['mid'] ** 2 + (s['side'] ** 2 - s['mid'] ** 2) * g)
            for c, (part, wider, louder) in enumerate(((.25, s['red'], s.get('rednoise', 1.31)), (.5, 1, 1), (.25, s['blue'], s.get('bluenoise', 1.21)))):
                H = H1 * np.exp(-2 * (np.pi * blur * wider / m) ** 2 * (FX ** 2 + FY ** 2))
                N = ((n * louder) ** 2 * .5 / light + (camera.FLOOR / fill / light / camera.SENS[c]) ** 2) / (part * m * m * photos)
                left = np.mean(1 / (1 / S + H ** 2 / N))                                             # what a plain filter leaves
                plain.append(np.interp(np.sqrt(left / max(1 - left / S, 1e-6)), *TOLD) / 3)
                best.append(min(3.0, .5 * np.mean(np.log2(1 + S * H ** 2 / N))) / 3)
    return np.mean(plain), np.mean(best), fill, smear


if __name__ == '__main__':
    print('COMPUTED, not tried.  The share of its bits the code could carry: by a plain reader / at best.  p100 needs .668')
    for way, lens in (('close', 'likely'), ('close', 'careful'), ('main13p', 'likely'), ('main13p', 'careful'), ('main20', 'likely'), ('main20', 'careful')):
        cell, m = dict(close=(.2, 5.8), main13p=(.2745, 5.3), main20=(.2, 2.75))[way]
        print(f'\n{way}, {lens} lens, {cell} mm and {m} camera pixels a cell, a hand of 5 mm a second')
        print('open for (s)   1 photo       3 photos      6 photos      white fills   smear in cells')
        for t in (1 / 120, 1 / 60, 1 / 40, 1 / 25):
            row = [share(way, lens, t, p, cell, 5.0, m) for p in (1, 3, 6)]
            print(f'1/{1 / t:<12.0f} ' + ''.join(f'{a:.2f} / {b:.2f}   ' for a, b, _, _ in row) + f'{row[0][2]:.2f}          {row[0][3]:.2f}' + ('   too bright: clipped' if row[0][2] > 1 else ''))

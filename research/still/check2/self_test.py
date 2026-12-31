"""Checks make.py's own parts on small made-up pictures (computed, no photo)."""
import types
import numpy as np
import make
from scipy import ndimage as ndi

a = types.SimpleNamespace(blur=3.5, m=6.6)
sig = np.sqrt(a.blur ** 2 + 1 / 12) * 12 / a.m
x = np.random.default_rng(1).random((480, 480)).astype(np.float32)
mine, theirs = make.Lens({}, a).gaussian_filter(x, sig, mode='reflect'), ndi.gaussian_filter(x, sig, mode='wrap')
print('with no effect, the lens is pretend.py\'s own Gaussian: biggest difference', float(np.abs(mine - theirs).max()), 'of', float(np.ptp(theirs)))
dot = np.zeros((481, 481), np.float32)
dot[240, 240] = 1
y, xx = np.mgrid[-240:241, -240:241] * a.m / 12                       # camera pixels
for fx in ({}, {'disc': 1}, {'disc': .5}, {'disc': 1, 'red': 1.2}, {'shake': 4}):
    k = make.Lens(fx, a).gaussian_filter(dot, sig, mode='reflect')
    print(f'{str(fx):<26} light kept {k.sum():.4f}, spread across {np.sqrt((k * xx ** 2).sum()):.3f}, down {np.sqrt((k * y ** 2).sum()):.3f} camera pixels, '
          f'share of light more than 7.7 away {k[np.hypot(y, xx) > 7.7].sum():.3f}')
rng = np.random.default_rng(2)
flat = np.full((6, 6, 3), 255, np.uint8)
f, m, ss = make.diamond(flat, 4, 3, 0, rng)
g, _, _ = make.real_screen(flat, 6, 2, 0, rng)
print('white on the diamond screen, mean of red, green, blue:', f.mean((0, 1)).round(3), '; on the striped one:', g.mean((0, 1)).round(3), '; samples to a cell', ss)
print('light in one block of 2 x 2 real pixels, red:'); print(f[:8, :8, 0].round(1))
print('green:'); print(f[:8, :8, 1].round(1))

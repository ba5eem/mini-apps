#!/usr/bin/env python3
"""How well a smooth surface can follow each of trial.py's bends at the very best, in cells, and so whether the reader's map could.  COMPUTED.
The code lies straight and in the middle here, 5.9 camera pixels to a cell.  Order 0 is the bend as it is, its mean left out.  "net": what is left over after order 8, on a net of 15 x 15."""
import numpy as np
from trial import bent
q = (np.arange(75) + .5) / 75 * 2 - 1
b, a = (z.ravel() for z in np.meshgrid(q, q, indexing='ij'))
x, y = a * 187.5 * 5.9, b * 187.5 * 5.9
t = lambda s: np.abs(1 + (s[:, None] + 1) / 2 * 12 - np.arange(15))
h = lambda s: (lambda d: np.where(d < 1, 2 / 3 - d * d + d ** 3 / 2, np.where(d < 2, (2 - d) ** 3 / 6, 0)))(t(s))
N = (h(b)[:, :, None] * h(a)[:, None, :]).reshape(len(a), -1)


def lens(size):
    r = np.hypot(x, y) / 2520 + 1e-6
    return size * np.sin(2 * np.pi * r) / (r * 2520) * np.stack([x, y])


print('bend            ' + ''.join(f'  order {o}    ' for o in (0, 4, 6, 8)) + '  net')
for name, g in [('wave=12', lens(12))] + [(' '.join(f'{k}={v}' for k, v in w.items()), np.stack(bent(x, y, **w))) for w in
                                         (dict(one=12), dict(ripple=6), dict(ripple=3), dict(kink=12), dict(kink=12, tear=3), dict(slip=5))]:
    g, line = g.T / 5.9, f'{name:16}'
    for o in (0, 4, 6, 8):
        P = np.stack([a ** i * b ** j for i in range(o + 1) for j in range(o + 1 - i)], -1)
        left = g - P @ np.linalg.lstsq(P, g, rcond=None)[0]
        e = np.hypot(*left.T)
        line += f'{np.sqrt((e ** 2).mean()):.3f} {e.max():.2f}   '
    e = np.hypot(*(left - N @ np.linalg.lstsq(N, left, rcond=None)[0]).T)
    print(line + f'{np.sqrt((e ** 2).mean()):.3f} {e.max():.2f}')

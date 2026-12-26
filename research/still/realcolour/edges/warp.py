#!/usr/bin/env python3
"""How did the makers of the sets warp the shown picture onto the photo?  That step softens the shown file, and by as much makes the photo look sharper than it is.

    python3 warp.py FOLDER-OF-PHOTOS name [name ...]

A picture of screen pixels p photo pixels wide that is drawn finer by a rule between neighbours keeps weak mirror copies of its detail beyond the screen's own limit, at 1/p - f for each f.
How weak they are tells the rule.  Power along the rows and columns of the shown file (green, coded values, the 12 tiles with the most fine detail): at .28 to .42 against its mirror place,
the floor (what is left at 1/p) taken off.  Computed for each rule: "straight line" (bilinear), "cubic" (a = -.75 as in OpenCV, -.5), "nearest".  --test makes known ones first.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
import lib as L
T = 256
f1 = np.fft.rfftfreq(T)


def kernel(rule, f, p):
    x = np.linspace(-2, 2, 4001)
    a = np.abs(x)
    if rule == 'nearest': k = (a <= .5) * 1.
    elif rule == 'straight line': k = np.clip(1 - a, 0, None)
    else:
        q = float(rule.split()[1])
        k = np.where(a <= 1, (q + 2) * a ** 3 - (q + 3) * a ** 2 + 1, np.where(a < 2, q * a ** 3 - 5 * q * a ** 2 + 8 * q * a - 4 * q, 0))
    return np.array([(k * np.cos(2 * np.pi * v * p * x)).sum() / k.sum() for v in np.atleast_1d(f)])


def power(g):
    """Power along rows and columns, over the tiles with the most fine detail."""
    H, W = g.shape
    w = np.hanning(T)
    c = []
    for y in range(0, H - T + 1, T):
        for x in range(0, W - T + 1, T):
            q = g[y:y + T, x:x + T]
            q = q - q.mean()
            P = np.abs(np.fft.fft2(q * np.outer(w, w))) ** 2
            n = 10                                                 # within .04 of the axis
            low = np.r_[0:n + 1, T - n:T]
            c.append((P[low][:, 26:52].sum(), P[low][:, :T // 2 + 1].mean(0), P[:T // 2 + 1][:, low].mean(1)))
    c.sort(key=lambda q: -q[0])
    return [np.mean([q[k] for q in c[:12]], 0) for k in (1, 2)]


FS = np.arange(.29, .43, .02)


def mirror(P, p):
    at = lambda f: np.interp(f, f1, ndi.uniform_filter1d(P, 5))
    floor = at(1 / p)
    return np.clip(at(FS) - floor, 0, None) / np.clip(at(1 / p - FS) - floor, 1e-9, None)


def say(name, g, p):
    r = [mirror(P, p) for P in power(g)]
    m = np.median(np.log10(np.maximum(np.mean(r, 0), 1e-6)))
    rules = {k: np.median(np.log10(np.maximum((kernel(k, FS, p) / kernel(k, 1 / p - FS, p)) ** 2, 1e-7))) for k in ('nearest', 'straight line', 'cubic -.5', 'cubic -.75')}
    print(f"{name:<34} mirror copies 10^{m:.2f}   computed: " + ', '.join(f'{k} 10^{v:.2f}' for k, v in rules.items()) + f"   nearest rule: {min(rules, key=lambda k: abs(rules[k] - m))}", flush=True)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == '--test':
        from PIL import Image
        import io
        for n in a[2:]:
            v = np.asarray(Image.open(f'{a[1]}/{n}_shown.jpg').convert('RGB'), np.float32)
            p = 2.04
            h, w = [int(s / p) for s in v.shape[:2]]
            small = ndi.map_coordinates(ndi.gaussian_filter(v[..., 1], .6), np.meshgrid((np.arange(h) + .5) * p - .5, (np.arange(w) + .5) * p - .5, indexing='ij'), order=1)
            at = np.meshgrid((np.arange(v.shape[0]) + .5) / p - .5, (np.arange(v.shape[1]) + .5) / p - .5, indexing='ij')
            for rule, o in (('straight line', 1), ('spline of order 3', 3)):
                b = io.BytesIO()
                Image.fromarray(np.uint8(np.clip(np.round(ndi.map_coordinates(small, at, order=o, mode='nearest')), 0, 255))).save(b, 'JPEG', quality=95)
                say(f'made with {rule}: {n[:14]}', np.asarray(Image.open(b), np.float32), p)
    else:
        from PIL import Image
        for n in a[1:]:
            say(n, np.asarray(Image.open(f'{a[0]}/{n}_shown.jpg').convert('RGB'), np.float32)[..., 1], 2.03)

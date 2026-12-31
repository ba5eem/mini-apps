#!/usr/bin/env python3
"""What keeping colour at half size does by itself.  COMPUTED: coloured noise on even grey, saved as JPEG (4:2:0) and read back by an ordinary reader, and by jpeg.py.

    python3 half.py > results/half.txt
"""
import importlib.util, io, os
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
s = importlib.util.spec_from_file_location('waves', os.path.join(HERE, 'waves.py'))
V = importlib.util.module_from_spec(s); s.loader.exec_module(V)
J = V.J


def once(v, quality):
    b = io.BytesIO(); Image.fromarray(np.uint8(np.round(np.clip(v, 0, 255)))).save(b, 'JPEG', quality=quality, subsampling=2)
    return b


rng = np.random.default_rng(1); n = 768; g = V.Grid(256)
Cr = rng.normal(0, 22, (n, n)); Cb = rng.normal(0, 22, (n, n)); Y = 128 + rng.normal(0, 12, (n, n))
rgb = np.stack([Y + 1.402 * Cr, Y - .344136 * Cb - .714136 * Cr, Y + 1.772 * Cb], -1)
F = (.02, .05, .08, .10, .125, .15, .175, .20, .25, .30)


def through(a, b):
    """b as a multiple of a, wave by wave"""
    h = np.zeros(V.NR)
    A = B = 0
    for y in range(0, n - 255, 128):
        for x in range(0, n - 255, 128):
            p, q = [np.fft.rfft2((c[y:y + 256, x:x + 256] - c.mean()) * g.win).ravel() for c in (a, b)]
            A = A + np.array([(np.abs(p[k]) ** 2).sum() for k in g.at]); B = B + np.array([np.real((q[k] * p[k].conj()).sum()) for k in g.at])
    return B / A


say = lambda h: ' '.join(f'{np.interp(f, V.MID, h):.2f}' for f in F) + f'   as a Gaussian: sigma {V.sigma(h, .20)[0]:.2f}'
colour = lambda v: (v[..., 0] - v @ np.array([.299, .587, .114])) / 1.402
print('COMPUTED.  Share of a colour difference (red minus brightness, in the file\'s own numbers) that comes through, at', ' '.join(f'{f:.3f}' for f in F), 'cycles a pixel')
for q in (100, 95):
    b = once(rgb, q)
    r = np.asarray(Image.open(b).convert('RGB'), np.float64)
    print(f'JPEG {q}, ordinary reader           ', say(through(Cr, colour(r))), '  brightness', ' '.join(f'{np.interp(f, V.MID, through(Y, r @ np.array([.299, .587, .114]))):.2f}' for f in (.05, .15, .30)))
    b.seek(0); r2 = J.light(b); r2 = 255 * V.ST.encode(r2)
    print(f'JPEG {q}, jpeg.py                   ', say(through(Cr, colour(r2))))
    b2 = once(r, q); r3 = np.asarray(Image.open(b2).convert('RGB'), np.float64)
    print(f'JPEG {q}, twice, ordinary reader    ', say(through(Cr, colour(r3))))
print('by hand, 2 x 2 averaging alone         ', say(np.array(V.ST.smooth_box(V.MID))))

#!/usr/bin/env python3
"""How far away the tray photos were taken, from the golf ball in each (42.7 mm wide).

    python3 -I ball.py photo...          a yellow ball, a 24 mm iPhone main camera, 12 megapixels
"""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
sys.path.insert(0, __file__.rsplit('/', 1)[0])
from facts import facts

for p in sys.argv[1:]:
    z = 2 if facts(open(p, 'rb').read(70000)).get('focal35') == 48 else 1
    im = Image.open(p); k = 4; r, g, b = (np.asarray(im.resize((im.width // k, im.height // k), Image.BOX).convert('RGB')).astype(float)[..., i] for i in range(3))
    m = nd.binary_opening((g > 120) & (b < .55 * g) & (r > .7 * g), iterations=6); L, n = nd.label(m)
    if not n:
        print(p[-9:], 'no ball found'); continue
    a = nd.sum(m, L, range(1, n + 1)); q = nd.binary_fill_holes(L == a.argmax() + 1); ys, xs = np.nonzero(q); d = max(np.ptp(ys), np.ptp(xs)) * k + k
    round_ = q.sum() / (np.pi / 4 * (d / k) ** 2)
    print(f'{p[-9:-4]}  ball {d} pixels wide (roundness {round_:.2f}): {d / 42.7:.1f} pixels to a millimetre, {2806 * z * 42.7 / d / 10:.0f} cm away; a cell of 0.227 mm would be {d / 42.7 * .2268:.1f} pixels')

#!/usr/bin/env python3
"""What the saving alone does: a picture saved once as JPEG at quality 95 with the colour at half size, as every file of both sets is, against the same picture not saved.  SIMULATED.

    python3 -I saving.py [FOLDER-OF-PHOTOS name ...] > results/saving.txt

Also: both the photo and the shown file saved so, as in the sets, after a smear of colour that is known.  Measured with local.py's sums on coded values and on light.
"""
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from scipy import ndimage as ndi
from PIL import Image
import lib as L, local as Lo, sim
T = L.T


def saved(v, times=1):
    for _ in range(times):
        b = io.BytesIO()
        Image.fromarray(np.uint8(np.round(255 * L.number(v)))).save(b, 'JPEG', quality=95, subsampling='4:2:0')
        v = L.light(b)
    return v


def light(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(np.float32)


def smear(x, e):
    v = L.number(x)
    y = (v @ np.array([.299, .587, .114]))[..., None]
    return light(y + np.stack([ndi.gaussian_filter((v - y)[..., q], e) for q in range(3)], -1))


def found(p, x):
    out = []
    for k in range(3):
        M = sum(Lo.sums(p[a:a + T, b:b + T], x[a:a + T, b:b + T], k, .3, (0, 0))[0] for a in range(0, x.shape[0] - T + 1, T) for b in range(0, x.shape[1] - T + 1, T))
        A = M[:12, :12]
        h = np.linalg.solve(A + 1e-3 * np.diag(np.diag(A)), M[:12, 12])
        out.append((Lo.gauss(M)[0], h))
    return out


if __name__ == '__main__':
    pics = [('drawn', sim.drawn()[200:1480, 100:1636])]
    for n in sys.argv[2:]:
        x = L.light(f'{sys.argv[1]}/{n}_shown.jpg')
        h, w = x.shape[:2]
        q = x[h // 2 - 768:h // 2 + 768, w // 2 - 1024:w // 2 + 1024]
        pics.append((f'{n}, made half as big so that its colour is whole', q.reshape(768, 2, 1024, 2, 3).mean((1, 3))))
    print(__doc__.split('\n\n')[0])
    print(f"what comes through at {' '.join(f'{v:g}' for v in Lo.C[2:10])} cycles a pixel")
    for name, x in pics:
        x = x.astype(np.float32)
        for what, p, y in (('saved once, against not saved', saved(x), x), ('saved twice, against not saved', saved(x, 2), x),
                           ('colour smeared by 2.5 on coded values, both saved', saved(smear(x, 2.5)), saved(x)), ('colour not smeared, both saved, the photo twice (its phone saved it too)', saved(x, 2), saved(x))):
            for c in (True, False):
                Lo.CODED = c
                r = found(p, y)
                print(f"{name[:46]:<46} {what:<74} {'coded' if c else 'light'}: " + '  |  '.join(f"{k} sigma {s:.2f}: " + ' '.join(f'{v:.2f}' for v in h[2:10]) for k, (s, h) in zip(('Y', 'RY', 'BY'), r)), flush=True)

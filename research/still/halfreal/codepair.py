#!/usr/bin/env python3
"""Our own picture through a camera whose place is known, laid on itself without any fitting, in the form measure.py reads.  To see (1) what a pretend camera leaves over on OUR picture, against what the same
camera leaves on ordinary pictures: may one go from those to ours?  and (2) whether halfreal.py gives back what was put in.

    python3 codepair.py CAMERA CELLS.npy SEED OUT.npz [screen=exact name=value ...]        CAMERA: near-close, near-main (../zoom/check/near.py as it is), or close, close13, main, main13 of halfreal.py
The light the screen loses to the side is taken off with what is known of it (rough: a smooth factor from the photo itself, 60 pixels wide).
"""
import os, sys, tempfile
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import halfreal as H                                                                  # noqa: E402
import lay as L, learn as Q                                                           # noqa: E402


def main(which, cells, seed, out, *words):
    import pillow_heif
    pillow_heif.register_heif_opener()
    code = np.load(cells); words = dict(w.split('=') for w in words)
    screen = words.pop('screen', 'desk24' if 'main' in which else 'usual')
    N = H.load('near', '..', 'zoom', 'check', 'near.py')
    if which.startswith('near-'):
        phone = 'close' if which == 'near-close' else 'main15'
        m, rng = N.load(phone), np.random.default_rng([int(seed), 77])
        s = N.draw(rng, screen, phone, 'near-' + phone); s.update((k, type(s[k])(v)) for k, v in words.items())
        while not N.camera.inside(m, s):
            s['mm'] *= 1.005
        p, notes = N.camera.shoot(m, code, s, rng)
    else:
        p, s = H.photo(code, int(seed), which, screen, **words)
        m = N.load(s['phone'] if s['phone'] in N.PHONES else 'close'); m.W, m.H, m.FOCAL = 4032, 3024, s['f']
    with tempfile.TemporaryDirectory() as d:
        m.save(p, d + '/p.heic', 60)
        P = L.LIGHT[np.asarray(Image.open(d + '/p.heic').convert('RGB'))]
    m.W, m.H, m.FOCAL = 4032, 3024, s['f']
    seat = m.Seat(s); c = seat.corners(m.half_mm(s))
    y0, y1, x0, x1 = [int(v) for v in (max(0, c[:, 1].min() - 30), min(3024, c[:, 1].max() + 30), max(0, c[:, 0].min() - 30), min(4032, c[:, 0].max() + 30))]
    P = P[y0:y1, x0:x1]
    X, inside = np.zeros((y1 - y0, x1 - x0, 3), np.float32), np.ones((y1 - y0, x1 - x0), bool)
    lin = L.LIGHT[code]; half = m.half_mm(s)
    for a in (1 / 6, .5, 5 / 6):
        for b in (1 / 6, .5, 5 / 6):
            sx, sy = seat.look(np.arange(x0, x1)[None] + b, np.arange(y0, y1)[:, None] + a)[:2]
            u, v = (sx + half) / (2 * half) * 375, (sy + half) / (2 * half) * 375
            inside &= (u > 0) & (v > 0) & (u < 375) & (v < 375)
            X += lin[np.clip(v, 0, 374.99).astype(int), np.clip(u, 0, 374.99).astype(int)] / 9
    soft = lambda q: ndi.gaussian_filter(q * inside, 60)
    P = P * (soft(X @ L.W3) / np.maximum(soft(P @ L.W3), 1e-4))[..., None]
    z = Q.mixed(P, X)
    ok = ndi.minimum_filter(inside, 31) & (P.max(-1) < 2)
    P = np.clip(z.use(P), -.2, 1.5)
    np.savez(out, P=P.astype(np.float16), X=X.astype(np.float16), ok=ok, d=np.zeros((2, 4, 4), np.float32), where=(y0, x0, y1 - y0, x1 - x0), full=(3024, 4032), base=L.BASE, at=z.at, to=z.to, M=z.M, o=z.o, left=z.left, kind='code')
    print(which, 'degrees at the corners', np.degrees(np.arctan(np.hypot(c[:, 0] - 2016, c[:, 1] - 1512) / s['f'])).round(1), 'mix left', round(z.left, 4), {k: s[k] for k in ('noise_y', 'shown_y', 'shown_c') if k in s}, flush=True)


if __name__ == '__main__':
    main(*sys.argv[1:])

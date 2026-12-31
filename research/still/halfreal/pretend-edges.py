#!/usr/bin/env python3
"""A picture full of straight edges at every angle, "photographed" with the project's pretend 0.5x camera, whose softness towards the sides is known: what does sides.py say of it?  SIMULATED.

    python3 pretend-edges.py OUT.jpg SEED [name=value ...]          e.g. blur_corner=1.15

The picture: grey and coloured triangles on grey, drawn at half a photo pixel, so that no screen pixels are to be seen; the whole frame of 4032 x 3024 is covered.  ../zoom/check/near.py, "close".
"""
import importlib.util, os, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from pretend import theirs                                                            # noqa: E402


def main():
    import pillow_heif
    pillow_heif.register_heif_opener()
    out, seed, words = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    N = theirs('near', 'zoom', 'check', 'near.py')
    m, rng = N.load('close'), np.random.default_rng(seed)
    s = N.draw(rng, 'tablet', 'close', 'near-close')
    cell = N.camera.CELL['tablet']
    s.update(tip=0., turn=0., off_x=0., off_y=0., nits=200., focus_off=0., shake=0., bend=0.)
    W, H = 4032 * 2 + 160, 3024 * 2 + 160
    im = Image.new('RGB', (W, H), (120, 120, 120)); d = ImageDraw.Draw(im)
    for _ in range(2600):
        x, y, a, r = rng.uniform(0, W), rng.uniform(0, H), rng.uniform(0, 2 * np.pi), rng.uniform(70, 170)
        c = tuple(int(v) for v in np.clip(rng.choice([45, 75, 165, 205]) + rng.normal(0, 12, 3), 0, 255))
        d.polygon([(x + r * np.cos(a + k), y + r * np.sin(a + k)) for k in (0, 2.0 + rng.uniform(-.3, .3), 4.2 + rng.uniform(-.3, .3))], fill=c)
    light = np.empty((H, W, 3), np.float32)
    table = np.where(np.arange(256) / 255 <= .04045, np.arange(256) / 255 / 12.92, ((np.arange(256) / 255 + .055) / 1.055) ** 2.4).astype(np.float32)
    light[:] = table[np.asarray(im)]
    ppmm = 2 * s['f'] / s['mm']                                                       # two picture points to a photo pixel
    s.update((k, float(v)) for k, v in (w.split('=') for w in words))
    m.panel, m.half_mm = lambda code, s: (light, ppmm, (W / 2, H / 2)), lambda s: W / 2 / ppmm
    photo, notes = N.camera.shoot(m, np.zeros((375, 375, 3)), s, rng)
    with tempfile.TemporaryDirectory() as t:
        m.save(photo, t + '/p.heic', s['quality'])
        Image.open(t + '/p.heic').convert('RGB').save(out, quality=95, subsampling=2)
    print(out, words, photo.shape, s['blur'], s['blur_corner'], 'white electrons', notes['white_electrons'], flush=True)


if __name__ == '__main__':
    main()
